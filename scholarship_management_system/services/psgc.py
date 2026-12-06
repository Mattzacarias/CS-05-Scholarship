"""PSGC API client for Philippine administrative-area lookup (standard library only)."""
import json
import ssl
import certifi

from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
BASE_URL = "https://psgc.cloud/api"

SSL_CONTEXT = ssl.create_default_context(
    cafile=certifi.where()
)
_REGIONS_CACHE = None
class PSGCServiceError(Exception):
    """Raised when the PSGC service cannot provide data."""

def get_regions():
    global _REGIONS_CACHE
    if _REGIONS_CACHE is not None:
        return list(_REGIONS_CACHE)
    request = Request(f"{BASE_URL}/regions", headers={"User-Agent": "ScholarshipManagementSystem/1.0"})
    try:
        with urlopen(request, timeout=15, context=SSL_CONTEXT) as response:
            payload = json.loads(response.read().decode("utf-8"))
        _REGIONS_CACHE = [{"code": row.get("code"), "name": row.get("name")} for row in payload]
        return list(_REGIONS_CACHE)
    except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError) as exc:
        raise PSGCServiceError("The location directory is temporarily unavailable. Please try again later.") from exc


# ---------------------------------------------------------------------------
# Province -> city/municipality lookup used by the application form address picker.
# Verified response shapes: /provinces -> [{"name", "code"}],
# /cities -> [{"name", "code", "type", "zip_code", "district"}].
# /municipalities is read defensively (a list of objects with "name" and "code").
# ---------------------------------------------------------------------------
NCR_CODE = "1300000000"  # Metro Manila has no provinces in PSGC, so it gets one entry
NCR_PROVINCE = {"name": "Metro Manila (NCR)", "code": NCR_CODE}

# Highly urbanized / independent cities have their own codes that do not start with their
# province code, so they are mapped to the province they sit in geographically.
INDEPENDENT_CITY_PROVINCE = {
    "0330100000": "0305400000",  # Angeles -> Pampanga
    "0331400000": "0307100000",  # Olongapo -> Zambales
    "0431200000": "0405600000",  # Lucena -> Quezon
    "0631000000": "0603000000",  # Iloilo City -> Iloilo
    "0630200000": "0604500000",  # Bacolod -> Negros Occidental
    "0730600000": "0702200000",  # Cebu City -> Cebu
    "0731100000": "0702200000",  # Lapu-Lapu -> Cebu
    "0731300000": "0702200000",  # Mandaue -> Cebu
    "0831600000": "0803700000",  # Tacloban -> Leyte
    "1030900000": "1003500000",  # Iligan -> Lanao del Norte
    "1030500000": "1004300000",  # Cagayan de Oro -> Misamis Oriental
    "1130700000": "1102400000",  # Davao City -> Davao del Sur
    "1230800000": "1206300000",  # General Santos -> South Cotabato
    "1430300000": "1401100000",  # Baguio -> Benguet
    "1630400000": "1600200000",  # Butuan -> Agusan del Norte
    "0990101000": "1900700000",  # City of Isabela -> Basilan
    "1731500000": "1705300000",  # Puerto Princesa -> Palawan
    "0931700000": "0907300000",  # Zamboanga City -> Zamboanga del Sur
}

_PROVINCES_CACHE = None
_CITIES_CACHE = None
_MUNICIPALITIES_CACHE = None
_UNAVAILABLE = "The location directory is temporarily unavailable. Please try again later."


def clean_name(name):
    """Trim spaces and repair UTF-8 text that the API returned as Latin-1 (Mu\u00c3\u00b1oz -> Mu\u00f1oz)."""
    text = str(name or "").strip()
    try:
        text = text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    return " ".join(text.split())


def _fetch_list(path):
    """GET one PSGC list. Raises PSGCServiceError for timeouts, bad status codes and bad JSON."""
    request = Request(f"{BASE_URL}/{path}", headers={"User-Agent": "ScholarshipManagementSystem/1.0"})
    try:
        with urlopen(request, timeout=15, context=SSL_CONTEXT) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError) as exc:
        raise PSGCServiceError(_UNAVAILABLE) from exc
    if isinstance(payload, dict):
        payload = payload.get("data", [])
    if not isinstance(payload, list):
        raise PSGCServiceError(_UNAVAILABLE)
    return payload


def _clean_rows(rows, place_type=None):
    """Keep only rows that have a code and a name; return {code, name, type} dictionaries."""
    cleaned = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("code") or not row.get("name"):
            continue
        cleaned.append({"code": str(row["code"]), "name": clean_name(row["name"]),
                        "type": row.get("type") or place_type})
    return cleaned


def get_provinces():
    """All provinces, plus Metro Manila, sorted by name. Cached after the first success."""
    global _PROVINCES_CACHE
    if _PROVINCES_CACHE is None:
        rows = _clean_rows(_fetch_list("provinces"), "Province")
        rows.append({**NCR_PROVINCE, "type": "Province"})
        _PROVINCES_CACHE = sorted(
            ({"code": r["code"], "name": r["name"]} for r in rows), key=lambda r: r["name"].lower())
    return list(_PROVINCES_CACHE)


def _get_cities():
    global _CITIES_CACHE
    if _CITIES_CACHE is None:
        _CITIES_CACHE = _clean_rows(_fetch_list("cities"), "City")
    return _CITIES_CACHE


def _get_municipalities():
    global _MUNICIPALITIES_CACHE
    if _MUNICIPALITIES_CACHE is None:
        _MUNICIPALITIES_CACHE = _clean_rows(_fetch_list("municipalities"), "Municipality")
    return _MUNICIPALITIES_CACHE


def _province_prefix(province_code):
    """Cities/municipalities share the first 5 digits of their province code (NCR: first 2)."""
    return province_code[:2] if province_code == NCR_CODE else province_code[:5]


def get_places_for_province(province_code):
    """Cities and municipalities inside one province, sorted by name.

    Returns None when the province code is not in the PSGC list (the route turns this into 404).
    """
    if province_code not in {p["code"] for p in get_provinces()}:
        return None
    prefix = _province_prefix(province_code)
    places = {}
    for row in _get_cities() + _get_municipalities():
        belongs = (row["code"].startswith(prefix)
                   or INDEPENDENT_CITY_PROVINCE.get(row["code"]) == province_code)
        if belongs:
            places[row["code"]] = {"code": row["code"], "name": row["name"], "type": row["type"]}
    return sorted(places.values(), key=lambda r: r["name"].lower())


# ==========================================
# BARANGAY LOOKUP
# ==========================================

_BARANGAYS_CACHE = {}


def get_barangays(city_code):
    """Retrieve barangays for a city or municipality."""

    city_code = str(city_code).strip()

    if len(city_code) != 10 or not city_code.isdigit():
        return None

    if city_code not in _BARANGAYS_CACHE:

        rows = _fetch_list(
            f"v2/cities-municipalities/{city_code}/barangays"
        )

        cleaned = _clean_rows(rows, "Barangay")

        if not cleaned:
            raise PSGCServiceError(_UNAVAILABLE)

        _BARANGAYS_CACHE[city_code] = sorted(
            [
                {
                    "code": row["code"],
                    "name": row["name"]
                }
                for row in cleaned
            ],
            key=lambda row: row["name"].lower()
        )

    return list(_BARANGAYS_CACHE[city_code])