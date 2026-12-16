"""2GIS Catalog reverse geocoder used for city detection.

The browser sends coordinates once, the server asks 2GIS for the city and
matches it to the local city directory. Coordinates and the API key are never
logged or stored. An empty ``TWOGIS_API_KEY`` disables the call and the browser
falls back to its local GeoNames lookup.

Docs: https://docs.2gis.com/en/api/search/geocoding/overview
"""

from __future__ import annotations

import math
import re
from typing import Iterable

import httpx

from app.config import settings


class GeocoderError(RuntimeError):
    """The provider rejected the request or returned an unusable answer."""


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.replace("ё", "е").replace("Ё", "Е")).strip().lower()


def aliases(city: dict) -> set[str]:
    return {
        normalize(alias)
        for alias in re.split(r"[,;]", str(city.get("aliases") or ""))
        if alias.strip()
    }


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = math.pi / 180
    a = (
        math.sin((lat2 - lat1) * radius / 2) ** 2
        + math.cos(lat1 * radius)
        * math.cos(lat2 * radius)
        * math.sin((lon2 - lon1) * radius / 2) ** 2
    )
    return 6371 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def match_city(name: str, cities: Iterable[dict], lat: float, lon: float) -> int | None:
    wanted = normalize(name)
    candidates = [
        city
        for city in cities
        if wanted == normalize(str(city["name"])) or wanted in aliases(city)
    ]
    located = [city for city in candidates if city.get("latitude") is not None]
    pool = located or candidates
    if not pool:
        return None
    nearest = min(
        pool,
        key=lambda city: distance_km(
            lat,
            lon,
            float(city.get("latitude") or lat),
            float(city.get("longitude") or lon),
        ),
    )
    return int(nearest["id"])


def configured() -> bool:
    return bool(settings.twogis_api_key)


def reverse_city(lat: float, lon: float) -> str | None:
    if not configured():
        return None
    try:
        response = httpx.get(
            settings.twogis_base_url,
            params={
                "lat": f"{lat:.6f}",
                "lon": f"{lon:.6f}",
                "key": settings.twogis_api_key,
                "fields": "items.adm_div",
                "locale": settings.twogis_locale,
            },
            timeout=settings.twogis_timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise GeocoderError("Геокодер недоступен") from exc
    items = data.get("result", {}).get("items") if isinstance(data, dict) else None
    if not items:
        return None
    adm_div = items[0].get("adm_div") if isinstance(items[0], dict) else None
    if not isinstance(adm_div, list):
        return None
    for entry in adm_div:
        if isinstance(entry, dict) and entry.get("type") == "city" and entry.get("name"):
            return str(entry["name"])
    return None
