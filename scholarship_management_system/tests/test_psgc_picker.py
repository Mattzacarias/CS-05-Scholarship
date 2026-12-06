"""Province -> city/municipality picker: service logic and API routes (external HTTP is mocked)."""
from unittest.mock import patch

import pytest

import database as db
import services.psgc as psgc

PROVINCES = [
    {"name": "Pampanga", "code": "0305400000"},
    {"name": "Tarlac", "code": "0306900000"},
    {"name": "Zambales", "code": "0307100000"},
    {"name": "Cagayan", "code": "0201500000"},
    {"name": "Palawan", "code": "1705300000"},
    {"name": "Zamboanga del Sur", "code": "0907300000"},
    {"name": "Cebu", "code": "0702200000"},
]
CITIES = [
    {"name": "City of Angeles", "code": "0330100000", "type": "City", "zip_code": "2009", "district": "1st"},
    {"name": "Mabalacat City", "code": "0305409000", "type": "City", "zip_code": "2010", "district": "1st"},
    {"name": "City of San Fernando ", "code": "0305416000", "type": "City", "zip_code": "2000", "district": "3rd"},
    {"name": "City of Tarlac ", "code": "0306916000", "type": "City", "zip_code": "2300", "district": "1st"},
    {"name": "City of Olongapo", "code": "0331400000", "type": "City", "zip_code": "2200", "district": "Lone"},
    {"name": "City of Cebu ", "code": "0730600000", "type": "City", "zip_code": "6000", "district": "2nd"},
    {"name": "City of Puerto Princesa ", "code": "1731500000", "type": "City", "zip_code": "5300", "district": "Lone"},
    {"name": "City of Zamboanga", "code": "0931700000", "type": "City", "zip_code": "7000", "district": "Lone"},
    {"name": "City of Pagadian ", "code": "0907322000", "type": "City", "zip_code": "7016", "district": "1st"},
    {"name": "City of Manila", "code": "1380600000", "type": "City", "zip_code": "", "district": "Lone"},
    {"name": "Quezon City", "code": "1381300000", "type": "City", "zip_code": "", "district": "Lone"},
]
MUNICIPALITIES = [
    {"name": "Guagua", "code": "0305407000", "type": "Mun", "zip_code": "2003", "district": "3rd"},
    {"name": "Lubao", "code": "0305408000", "type": "Mun", "zip_code": "2018", "district": "2nd"},
    {"name": "Apalit", "code": "0305401000", "type": "Mun"},
    {"name": "Camiling", "code": "0306903000", "type": "Mun"},
    {"name": "Pe\u00c3\u00b1ablanca", "code": "0201519000", "type": "Mun", "zip_code": "", "district": "3rd"},
    {"name": "El Nido", "code": "1705312000", "type": "Mun"},
    {"name": "Pateros", "code": "1381701000", "type": "Mun", "zip_code": "", "district": "Lone"},
]


def fake_fetch(path):
    return {"provinces": PROVINCES, "cities": CITIES, "municipalities": MUNICIPALITIES}[path]


@pytest.fixture(autouse=True)
def reset_caches():
    for name in (
        "_PROVINCES_CACHE",
        "_CITIES_CACHE",
        "_MUNICIPALITIES_CACHE"
    ):
        setattr(psgc, name, None)

    psgc._BARANGAYS_CACHE.clear()

    yield

    for name in (
        "_PROVINCES_CACHE",
        "_CITIES_CACHE",
        "_MUNICIPALITIES_CACHE"
    ):
        setattr(psgc, name, None)

    psgc._BARANGAYS_CACHE.clear()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "psgc.db"))
    db.init_db()
    import app as app_module
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


# ---------------------------------------------------------------- service
def test_clean_name_trims_spaces_and_repairs_broken_accents():
    assert psgc.clean_name("City of Laoag ") == "City of Laoag"
    assert psgc.clean_name("City of Dasmari\u00c3\u00b1as") == "City of Dasmari\u00f1as"
    assert psgc.clean_name("City of Las Pi\u00f1as") == "City of Las Pi\u00f1as"  # already correct
    assert psgc.clean_name(None) == ""


def test_provinces_are_sorted_and_include_metro_manila():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        names = [p["name"] for p in psgc.get_provinces()]
    assert names == sorted(names, key=str.lower)
    assert "Metro Manila (NCR)" in names and "Pampanga" in names


def test_places_for_pampanga_include_cities_municipalities_and_independent_city():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        names = [p["name"] for p in psgc.get_places_for_province("0305400000")]
    assert names == ["Apalit", "City of Angeles", "City of San Fernando", "Guagua", "Lubao", "Mabalacat City"]
    assert "City of Tarlac" not in names and "Camiling" not in names


def test_places_for_other_province_exclude_pampanga_towns():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        assert [p["name"] for p in psgc.get_places_for_province("0306900000")] == ["Camiling", "City of Tarlac"]
        assert [p["name"] for p in psgc.get_places_for_province("0307100000")] == ["City of Olongapo"]
        assert [p["name"] for p in psgc.get_places_for_province("0702200000")] == ["City of Cebu"]


def test_metro_manila_lists_ncr_cities():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        assert [p["name"] for p in psgc.get_places_for_province(psgc.NCR_CODE)] == ["City of Manila", "Pateros", "Quezon City"]


def test_independent_cities_without_province_prefix_are_listed_under_their_province():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        palawan = [p["name"] for p in psgc.get_places_for_province("1705300000")]
        zamboanga_del_sur = [p["name"] for p in psgc.get_places_for_province("0907300000")]
    assert palawan == ["City of Puerto Princesa", "El Nido"]
    assert zamboanga_del_sur == ["City of Pagadian", "City of Zamboanga"]


def test_every_independent_city_mapping_points_to_a_real_province_prefix_format():
    for city_code, province_code in psgc.INDEPENDENT_CITY_PROVINCE.items():
        assert len(city_code) == 10 and len(province_code) == 10
        assert province_code.endswith("00000")          # provinces end in five zeros
        assert not city_code.startswith(province_code[:5])  # otherwise no mapping would be needed


def test_broken_accents_in_place_names_are_repaired_in_results():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        names = [p["name"] for p in psgc.get_places_for_province("0201500000")]
    assert names == ["Pe\u00f1ablanca"]


def test_unknown_province_returns_none():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        assert psgc.get_places_for_province("9999900000") is None


def test_results_are_cached():
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch) as mocked:
        psgc.get_places_for_province("0305400000")
        psgc.get_places_for_province("0306900000")
        psgc.get_provinces()
    assert mocked.call_count == 3  # provinces, cities, municipalities - each fetched once


def test_rows_without_code_or_name_are_ignored():
    rows = [{"name": "No code"}, {"code": "1"}, "junk", {"name": "Ok", "code": "0305401000"}]
    assert [r["name"] for r in psgc._clean_rows(rows)] == ["Ok"]


def test_fetch_failure_raises_friendly_error():
    from urllib.error import URLError
    with patch("services.psgc.urlopen", side_effect=URLError("offline")):
        with pytest.raises(psgc.PSGCServiceError, match="temporarily unavailable"):
            psgc.get_provinces()


def test_unexpected_payload_shape_raises_friendly_error():
    with patch.object(psgc, "_fetch_list", side_effect=psgc.PSGCServiceError("bad")):
        with pytest.raises(psgc.PSGCServiceError):
            psgc.get_places_for_province("0305400000")


# ----------------------------------------------------------------- routes
def test_provinces_route_returns_200_and_list(client):
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        response = client.get("/api/psgc/provinces")
    body = response.get_json()
    assert response.status_code == 200
    assert body["source"] == "PSGC API"
    assert {"name": "Pampanga", "code": "0305400000"} in body["data"]


def test_cities_route_returns_places_for_province(client):
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        response = client.get("/api/psgc/provinces/0305400000/cities")
    assert response.status_code == 200
    assert "City of Angeles" in [p["name"] for p in response.get_json()["data"]]


def test_cities_route_rejects_bad_code_with_400(client):
    assert client.get("/api/psgc/provinces/abc/cities").status_code == 400
    assert client.get("/api/psgc/provinces/123/cities").status_code == 400


def test_cities_route_returns_404_for_unknown_province(client):
    with patch.object(psgc, "_fetch_list", side_effect=fake_fetch):
        response = client.get("/api/psgc/provinces/9999900000/cities")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_routes_return_503_when_provider_is_down(client):
    from urllib.error import URLError
    with patch("services.psgc.urlopen", side_effect=URLError("offline")):
        assert client.get("/api/psgc/provinces").status_code == 503
        response = client.get("/api/psgc/provinces/0305400000/cities")
    assert response.status_code == 503
    assert "error" in response.get_json()



# ==========================================================
# BARANGAY LOOKUP — SERVICE AND API ROUTE TESTS
# ==========================================================

BUGALLON_CODE = "0105515000"

# Synthetic provider responses used for isolated testing.
BARANGAYS = [
    {
        "name": "Salasa ",
        "code": "0105515003"
    },
    {
        "name": "Poblacion",
        "code": "0105515002"
    },
    {
        "name": "  Bolaoen  ",
        "code": "0105515001"
    }
]

EXPECTED_BARANGAYS = [
    {
        "code": "0105515001",
        "name": "Bolaoen"
    },
    {
        "code": "0105515002",
        "name": "Poblacion"
    },
    {
        "code": "0105515003",
        "name": "Salasa"
    }
]


# ----------------------------------------------------------
# SERVICE TESTS
# ----------------------------------------------------------

def test_barangays_are_normalized_and_sorted():

    with patch.object(
        psgc,
        "_fetch_list",
        return_value=BARANGAYS
    ) as mocked:

        result = psgc.get_barangays(BUGALLON_CODE)

    assert result == EXPECTED_BARANGAYS

    mocked.assert_called_once_with(
        f"v2/cities-municipalities/{BUGALLON_CODE}/barangays"
    )


def test_barangays_are_cached():

    with patch.object(
        psgc,
        "_fetch_list",
        return_value=BARANGAYS
    ) as mocked:

        first = psgc.get_barangays(BUGALLON_CODE)
        second = psgc.get_barangays(BUGALLON_CODE)

    assert first == second
    assert first == EXPECTED_BARANGAYS
    assert mocked.call_count == 1


def test_barangay_cache_is_separate_for_each_city():

    another_city = "0105516000"

    other_barangays = [
        {
            "name": "Sample Barangay",
            "code": "0105516001"
        }
    ]

    with patch.object(
        psgc,
        "_fetch_list",
        side_effect=[BARANGAYS, other_barangays]
    ) as mocked:

        first = psgc.get_barangays(BUGALLON_CODE)
        second = psgc.get_barangays(another_city)

        psgc.get_barangays(BUGALLON_CODE)
        psgc.get_barangays(another_city)

    assert first == EXPECTED_BARANGAYS
    assert second == other_barangays
    assert mocked.call_count == 2


def test_barangays_ignore_incomplete_provider_rows():

    rows = [
        {"name": "Missing code"},
        {"code": "0105515004"},
        "invalid row",
        {
            "name": "Bolaoen",
            "code": "0105515001"
        }
    ]

    with patch.object(
        psgc,
        "_fetch_list",
        return_value=rows
    ):

        result = psgc.get_barangays(BUGALLON_CODE)

    assert result == [
        {
            "code": "0105515001",
            "name": "Bolaoen"
        }
    ]


def test_barangays_reject_invalid_city_codes():

    with patch.object(psgc, "_fetch_list") as mocked:

        for code in (
            "abc",
            "123",
            "123456789",
            "12345678901",
            "01055abc00"
        ):
            assert psgc.get_barangays(code) is None

        mocked.assert_not_called()


def test_empty_barangay_results_raise_service_error():

    with patch.object(
        psgc,
        "_fetch_list",
        return_value=[]
    ):

        with pytest.raises(psgc.PSGCServiceError):
            psgc.get_barangays(BUGALLON_CODE)


def test_barangay_provider_failure_raises_service_error():

    from urllib.error import URLError

    with patch(
        "services.psgc.urlopen",
        side_effect=URLError("offline")
    ):

        with pytest.raises(
            psgc.PSGCServiceError,
            match="temporarily unavailable"
        ):
            psgc.get_barangays(BUGALLON_CODE)


# ----------------------------------------------------------
# API ROUTE TESTS
# ----------------------------------------------------------

def test_barangays_route_returns_200_and_list(client):

    with patch.object(
        psgc,
        "_fetch_list",
        return_value=BARANGAYS
    ):

        response = client.get(
            f"/api/psgc/cities/{BUGALLON_CODE}/barangays"
        )

    assert response.status_code == 200
    assert response.get_json()["data"] == EXPECTED_BARANGAYS


def test_barangays_route_rejects_invalid_codes(client):

    assert client.get(
        "/api/psgc/cities/abc/barangays"
    ).status_code == 400

    assert client.get(
        "/api/psgc/cities/123/barangays"
    ).status_code == 400

    assert client.get(
        "/api/psgc/cities/12345678901/barangays"
    ).status_code == 400


def test_barangays_route_returns_503_for_empty_results(client):

    with patch.object(
        psgc,
        "_fetch_list",
        return_value=[]
    ):

        response = client.get(
            f"/api/psgc/cities/{BUGALLON_CODE}/barangays"
        )

    assert response.status_code == 503
    assert "error" in response.get_json()


def test_barangays_route_returns_503_when_provider_is_down(client):

    from urllib.error import URLError

    with patch(
        "services.psgc.urlopen",
        side_effect=URLError("offline")
    ):

        response = client.get(
            f"/api/psgc/cities/{BUGALLON_CODE}/barangays"
        )

    assert response.status_code == 503
    assert "error" in response.get_json()
