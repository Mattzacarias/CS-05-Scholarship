"""PSGC API client for Philippine administrative-area lookup (standard library only)."""
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
BASE_URL = "https://psgc.cloud/api"
_REGIONS_CACHE = None
class PSGCServiceError(Exception):
    """Raised when the PSGC service cannot provide data."""

def get_regions():
    global _REGIONS_CACHE
    if _REGIONS_CACHE is not None:
        return list(_REGIONS_CACHE)
    request = Request(f"{BASE_URL}/regions", headers={"User-Agent": "ScholarshipManagementSystem/1.0"})
    try:
        with urlopen(request, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        _REGIONS_CACHE = [{"code": row.get("code"), "name": row.get("name")} for row in payload]
        return list(_REGIONS_CACHE)
    except (URLError, HTTPError, TimeoutError, ValueError, TypeError, OSError) as exc:
        raise PSGCServiceError("The location directory is temporarily unavailable. Please try again later.") from exc
