from dataclasses import dataclass
from typing import Optional

import httpx

from app.config import settings


@dataclass
class Coordinates:
    latitude: float
    longitude: float
    timezone: str
    utc_offset_seconds: int
    source: str
    resolved_name: str


CITY_COORDINATES = {
    "delhi": Coordinates(28.6139, 77.2090, "Asia/Kolkata", 19800, "local-db", "Delhi"),
    "new delhi": Coordinates(28.6139, 77.2090, "Asia/Kolkata", 19800, "local-db", "New Delhi"),
    "mumbai": Coordinates(19.0760, 72.8777, "Asia/Kolkata", 19800, "local-db", "Mumbai"),
    "bengaluru": Coordinates(12.9716, 77.5946, "Asia/Kolkata", 19800, "local-db", "Bengaluru"),
    "bangalore": Coordinates(12.9716, 77.5946, "Asia/Kolkata", 19800, "local-db", "Bangalore"),
    "kolkata": Coordinates(22.5726, 88.3639, "Asia/Kolkata", 19800, "local-db", "Kolkata"),
    "chennai": Coordinates(13.0827, 80.2707, "Asia/Kolkata", 19800, "local-db", "Chennai"),
    "hyderabad": Coordinates(17.3850, 78.4867, "Asia/Kolkata", 19800, "local-db", "Hyderabad"),
    "pune": Coordinates(18.5204, 73.8567, "Asia/Kolkata", 19800, "local-db", "Pune"),
    "jaipur": Coordinates(26.9124, 75.7873, "Asia/Kolkata", 19800, "local-db", "Jaipur"),
    "ahmedabad": Coordinates(23.0225, 72.5714, "Asia/Kolkata", 19800, "local-db", "Ahmedabad"),
    "lucknow": Coordinates(26.8467, 80.9462, "Asia/Kolkata", 19800, "local-db", "Lucknow"),
}


def lookup_coordinates(place: str) -> Coordinates:
    normalized = place.strip().lower()
    if normalized in CITY_COORDINATES:
        return CITY_COORDINATES[normalized]

    if settings.opencage_api_key:
        live_coordinates = _lookup_with_opencage(place)
        if live_coordinates:
            return live_coordinates

    seed = sum(ord(char) for char in normalized)
    latitude = 8.0 + (seed % 2400) / 100
    longitude = 68.0 + (seed % 2900) / 100
    return Coordinates(
        latitude=round(latitude, 4),
        longitude=round(longitude, 4),
        timezone="Asia/Kolkata",
        utc_offset_seconds=19800,
        source="derived-fallback",
        resolved_name=place.strip(),
    )


def _lookup_with_opencage(place: str) -> Optional[Coordinates]:
    try:
        with httpx.Client(timeout=settings.opennotify_timeout) as client:
            response = client.get(
                "https://api.opencagedata.com/geocode/v1/json",
                params={
                    "q": place,
                    "key": settings.opencage_api_key,
                    "limit": 1,
                    "no_annotations": 0,
                },
            )
            response.raise_for_status()
    except httpx.HTTPError:
        return None

    data = response.json()
    results = data.get("results") or []
    if not results:
        return None

    result = results[0]
    geometry = result.get("geometry", {})
    annotations = result.get("annotations", {})
    timezone_info = annotations.get("timezone", {})
    formatted = result.get("formatted") or place.strip()

    latitude = geometry.get("lat")
    longitude = geometry.get("lng")
    if latitude is None or longitude is None:
        return None

    return Coordinates(
        latitude=float(latitude),
        longitude=float(longitude),
        timezone=timezone_info.get("name", "Asia/Kolkata"),
        utc_offset_seconds=int(timezone_info.get("offset_sec", 19800)),
        source="opencage",
        resolved_name=formatted,
    )
