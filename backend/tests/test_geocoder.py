import httpx

from app.config import settings
from app.integrations import geocoder
from test_reserve import API, customer


def _response(status: int, payload: dict | None = None) -> httpx.Response:
    request = httpx.Request("GET", "https://catalog.api.2gis.com/3.0/items/geocode")
    return httpx.Response(status, json=payload, request=request)


def test_geocoder_disabled_without_key(monkeypatch):
    monkeypatch.setattr(settings, "twogis_api_key", "")

    def fail(*args, **kwargs):
        raise AssertionError("2GIS must not be called without a key")

    monkeypatch.setattr(geocoder.httpx, "get", fail)
    response = customer().get(API + "/public/geocode", params={"lat": 43.25, "lon": 76.9})
    assert response.status_code == 200
    assert response.json() == {"configured": False, "city_id": None}


def test_geocoder_matches_directory_city(monkeypatch):
    client = customer()
    city = next(
        c for c in client.get(API + "/public/directory").json()["cities"] if c["latitude"] is not None
    )
    seen = {}

    def fake_get(url, params, timeout):
        seen.update(url=url, params=params, timeout=timeout)
        return _response(
            200,
            {"result": {"items": [{"adm_div": [{"type": "city", "name": city["name"]}]}]}},
        )

    monkeypatch.setattr(settings, "twogis_api_key", "test-2gis-key")
    monkeypatch.setattr(geocoder.httpx, "get", fake_get)
    response = client.get(
        API + "/public/geocode",
        params={"lat": city["latitude"], "lon": city["longitude"]},
    )
    assert response.status_code == 200
    assert response.json() == {"configured": True, "city_id": city["id"]}
    assert seen["url"] == settings.twogis_base_url
    assert seen["params"]["key"] == "test-2gis-key"
    assert seen["params"]["lat"] == f"{city['latitude']:.6f}"
    assert seen["params"]["fields"] == "items.adm_div"
    assert seen["params"]["locale"] == "ru_KZ"


def test_geocoder_provider_error_and_invalid_coordinates(monkeypatch):
    monkeypatch.setattr(settings, "twogis_api_key", "test-2gis-key")
    monkeypatch.setattr(geocoder.httpx, "get", lambda *a, **k: _response(500))
    client = customer()
    response = client.get(API + "/public/geocode", params={"lat": 43.25, "lon": 76.9})
    assert response.status_code == 200
    assert response.json() == {"configured": True, "city_id": None}
    assert (
        client.get(API + "/public/geocode", params={"lat": 200, "lon": 76.9}).status_code == 422
    )
