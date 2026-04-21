from datetime import date, time
from typing import Any, Dict, List

from pydantic import BaseModel, Field, field_validator


class BirthDetails(BaseModel):
    name: str = Field(default="Friend", min_length=1, max_length=80)
    birth_date: date
    birth_time: time
    birth_place: str = Field(min_length=2, max_length=120)

    @field_validator("birth_place")
    @classmethod
    def normalize_place(cls, value: str) -> str:
        return " ".join(value.split())


class PlanetPosition(BaseModel):
    sign: str
    house: int
    degree: float


class ChartResponse(BaseModel):
    input: BirthDetails
    location: Dict[str, Any]
    ascendant: str
    moon_sign: str
    sun_sign: str
    houses: Dict[str, str]
    planets: Dict[str, PlanetPosition]
    summary: str


class PredictionRequest(BaseModel):
    chart: ChartResponse


class PredictionResponse(BaseModel):
    overview: str
    career: str
    relationships: str
    finance: str
    health: str
    daily_horoscope: str
    model_used: str


class ChatRequest(BaseModel):
    chart: ChartResponse
    question: str = Field(min_length=3, max_length=500)
    history: List[Dict[str, str]] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    model_used: str
