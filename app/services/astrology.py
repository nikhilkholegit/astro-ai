from datetime import datetime, timedelta
from typing import Dict

import swisseph as swe

from app.models.schemas import BirthDetails, ChartResponse, PlanetPosition
from app.services.geocoding import lookup_coordinates

SIGNS = [
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
]

PLANET_IDS = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mars": swe.MARS,
    "mercury": swe.MERCURY,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
}


class AstrologyService:
    def __init__(self) -> None:
        swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)

    def generate_chart(self, payload: BirthDetails) -> ChartResponse:
        coordinates = lookup_coordinates(payload.birth_place)
        timestamp = datetime.combine(payload.birth_date, payload.birth_time)
        utc_timestamp = self._to_utc(timestamp, coordinates.utc_offset_seconds)
        julian_day = swe.julday(
            utc_timestamp.year,
            utc_timestamp.month,
            utc_timestamp.day,
            self._decimal_hours(utc_timestamp),
        )
        flags = swe.FLG_MOSEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
        house_cusps, ascmc = swe.houses_ex(
            julian_day,
            coordinates.latitude,
            coordinates.longitude,
            b"P",
            flags,
        )
        ascendant_longitude = self._normalize_degree(ascmc[0])
        ascendant_index = int(ascendant_longitude // 30)

        planets: Dict[str, PlanetPosition] = {}
        for planet, planet_id in PLANET_IDS.items():
            absolute_degree = self._planet_longitude(julian_day, planet_id, flags)
            sign_index = int(absolute_degree // 30)
            house = self._house_for_longitude(absolute_degree, house_cusps)
            planets[planet] = PlanetPosition(
                sign=SIGNS[sign_index],
                house=house,
                degree=round(absolute_degree % 30, 2),
            )

        rahu_longitude = self._planet_longitude(julian_day, swe.TRUE_NODE, flags)
        ketu_longitude = self._normalize_degree(rahu_longitude + 180.0)
        for name, longitude in (("rahu", rahu_longitude), ("ketu", ketu_longitude)):
            planets[name] = PlanetPosition(
                sign=SIGNS[int(longitude // 30)],
                house=self._house_for_longitude(longitude, house_cusps),
                degree=round(longitude % 30, 2),
            )

        houses = {
            str(index + 1): SIGNS[int(self._normalize_degree(house_cusps[index]) // 30)]
            for index in range(12)
        }
        ascendant = SIGNS[ascendant_index]
        sun_sign = planets["sun"].sign
        moon_sign = planets["moon"].sign

        summary = (
            f"{payload.name}'s sidereal chart shows {ascendant} rising, the Sun in {sun_sign}, "
            f"and the Moon in {moon_sign}. This reading is generated using Lahiri ayanamsha "
            f"with Swiss Ephemeris calculations."
        )

        return ChartResponse(
            input=payload,
            location={
                "place": payload.birth_place,
                "resolved_place": coordinates.resolved_name,
                "latitude": coordinates.latitude,
                "longitude": coordinates.longitude,
                "timezone": coordinates.timezone,
                "utc_offset_seconds": coordinates.utc_offset_seconds,
                "source": coordinates.source,
            },
            ascendant=ascendant,
            moon_sign=moon_sign,
            sun_sign=sun_sign,
            houses=houses,
            planets=planets,
            summary=summary,
        )

    @staticmethod
    def _to_utc(timestamp: datetime, utc_offset_seconds: int) -> datetime:
        return timestamp - timedelta(seconds=utc_offset_seconds)

    @staticmethod
    def _decimal_hours(timestamp: datetime) -> float:
        return (
            timestamp.hour
            + timestamp.minute / 60.0
            + timestamp.second / 3600.0
            + timestamp.microsecond / 3600000000.0
        )

    @staticmethod
    def _normalize_degree(value: float) -> float:
        return value % 360.0

    def _planet_longitude(self, julian_day: float, planet_id: int, flags: int) -> float:
        position, _ = swe.calc_ut(julian_day, planet_id, flags)
        return self._normalize_degree(position[0])

    def _house_for_longitude(self, longitude: float, cusps: tuple) -> int:
        normalized = self._normalize_degree(longitude)
        cusp_values = [self._normalize_degree(cusp) for cusp in cusps[:12]]
        for index in range(12):
            start = cusp_values[index]
            end = cusp_values[(index + 1) % 12]
            if self._longitude_in_segment(normalized, start, end):
                return index + 1
        return 1

    @staticmethod
    def _longitude_in_segment(longitude: float, start: float, end: float) -> bool:
        if start <= end:
            return start <= longitude < end
        return longitude >= start or longitude < end
