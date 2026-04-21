from __future__ import annotations

import json
from typing import Dict, List, Optional

import httpx

from app.config import settings
from app.models.schemas import ChatResponse, ChartResponse, PredictionResponse


class LLMService:
    async def generate_prediction(self, chart: ChartResponse) -> PredictionResponse:
        prompt = self._build_prediction_prompt(chart)
        if settings.huggingface_api_key:
            answer = await self._query_huggingface(prompt)
            if answer:
                parsed = self._structured_prediction_from_text(answer, "huggingface")
                if parsed:
                    return parsed

        return self._deterministic_prediction(chart, "local-rules")

    async def chat(
        self,
        chart: ChartResponse,
        question: str,
        history: List[Dict[str, str]],
    ) -> ChatResponse:
        prompt = self._build_chat_prompt(chart, question, history)
        if settings.huggingface_api_key:
            answer = await self._query_huggingface(prompt)
            if answer:
                return ChatResponse(answer=answer.strip(), model_used="huggingface")

        fallback = self._deterministic_chat(chart, question)
        return ChatResponse(answer=fallback, model_used="local-rules")

    async def _query_huggingface(self, prompt: str) -> Optional[str]:
        headers = {"Authorization": f"Bearer {settings.huggingface_api_key}"}
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 450,
                "temperature": 0.4,
                "return_full_text": False,
            },
        }
        url = f"https://api-inference.huggingface.co/models/{settings.huggingface_model}"
        try:
            async with httpx.AsyncClient(timeout=settings.opennotify_timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
                response.raise_for_status()
        except httpx.HTTPError:
            return None

        data = response.json()
        if isinstance(data, list) and data and "generated_text" in data[0]:
            return data[0]["generated_text"]
        if isinstance(data, dict) and "generated_text" in data:
            return data["generated_text"]
        return None

    def _build_prediction_prompt(self, chart: ChartResponse) -> str:
        return (
            "You are an expert Vedic astrologer.\n"
            "Analyze the kundli data and return valid JSON only.\n"
            'Use this exact schema: {"overview":"","career":"","relationships":"","finance":"","health":"","daily_horoscope":""}.\n'
            "Each value should be 2-4 sentences, specific, practical, and not vague.\n\n"
            f"Kundli JSON:\n{json.dumps(chart.model_dump(mode='json'), indent=2)}"
        )

    def _build_chat_prompt(
        self,
        chart: ChartResponse,
        question: str,
        history: List[Dict[str, str]],
    ) -> str:
        return (
            "You are AstroAI, a helpful astrology assistant.\n"
            "Use the user's chart and prior chat context to answer clearly, kindly, and specifically.\n\n"
            f"Chart:\n{json.dumps(chart.model_dump(mode='json'), indent=2)}\n\n"
            f"History:\n{json.dumps(history[-6:], indent=2)}\n\n"
            f"Question: {question}"
        )

    def _deterministic_prediction(self, chart: ChartResponse, model_name: str) -> PredictionResponse:
        asc = chart.ascendant
        moon = chart.moon_sign
        sun = chart.sun_sign
        tenth_house = chart.houses["10"]
        seventh_house = chart.houses["7"]
        sixth_house = chart.houses["6"]

        return PredictionResponse(
            overview=(
                f"With {asc} ascendant, {sun} Sun, and {moon} Moon, this chart leans toward "
                "steady growth through disciplined effort and sharp timing."
            ),
            career=(
                f"The 10th house emphasis in {tenth_house} supports visibility, leadership, and "
                "career progress when you take ownership instead of waiting for permission."
            ),
            relationships=(
                f"The 7th house in {seventh_house} suggests relationships improve with honest communication "
                "and a partner who respects ambition and emotional depth."
            ),
            finance=(
                "Financial gains are likely to come from consistency, skill-building, and long-term planning "
                "rather than risky shortcuts."
            ),
            health=(
                f"The 6th house tone in {sixth_house} points to stress management, sleep rhythm, and digestion "
                "as areas where small daily habits make a big difference."
            ),
            daily_horoscope=(
                "Today favors practical action. Finish one delayed task, avoid emotional overreaction, and say yes "
                "to conversations that create clarity."
            ),
            model_used=model_name,
        )

    def _structured_prediction_from_text(self, text: str, model_name: str) -> Optional[PredictionResponse]:
        parsed = self._extract_json_object(text)
        if not parsed:
            return None

        try:
            return PredictionResponse(
                overview=str(parsed.get("overview", "")).strip(),
                career=str(parsed.get("career", "")).strip(),
                relationships=str(parsed.get("relationships", "")).strip(),
                finance=str(parsed.get("finance", "")).strip(),
                health=str(parsed.get("health", "")).strip(),
                daily_horoscope=str(parsed.get("daily_horoscope", "")).strip(),
                model_used=model_name,
            )
        except Exception:
            return None

    def _deterministic_chat(self, chart: ChartResponse, question: str) -> str:
        question_lower = question.lower()
        if "job" in question_lower or "career" in question_lower:
            return (
                f"Your {chart.ascendant} ascendant and {chart.sun_sign} Sun suggest stronger job progress when you "
                "combine visibility with skill depth. The next favorable phase is best used for focused applications, "
                "networking, and one concrete upskilling move."
            )
        if "marriage" in question_lower or "relationship" in question_lower:
            return (
                f"With the Moon in {chart.moon_sign}, emotional certainty matters before commitment. Marriage-related "
                "progress looks more supportive when communication is calm, families are aligned, and timelines are not rushed."
            )
        if "health" in question_lower:
            return (
                "Your chart points more toward lifestyle management than sudden disruption. Protect sleep, digestion, "
                "and stress balance, and treat routine as your strongest remedy."
            )
        return (
            f"Based on your {chart.ascendant} rising pattern, this question is best approached with patience and practical timing. "
            "Use the current phase to make grounded choices, clear delays, and avoid all-or-nothing thinking."
        )

    @staticmethod
    def _extract_json_object(text: str) -> Optional[Dict[str, str]]:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None

        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None

        if not isinstance(parsed, dict):
            return None
        return parsed
