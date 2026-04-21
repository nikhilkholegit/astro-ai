from fastapi import APIRouter, HTTPException

from app.models.schemas import BirthDetails, ChatRequest, ChatResponse, ChartResponse, PredictionRequest, PredictionResponse
from app.services.astrology import AstrologyService
from app.services.llm import LLMService

router = APIRouter(tags=["astroai"])

astrology_service = AstrologyService()
llm_service = LLMService()


@router.post("/generate-chart", response_model=ChartResponse)
async def generate_chart(payload: BirthDetails) -> ChartResponse:
    return astrology_service.generate_chart(payload)


@router.post("/predict", response_model=PredictionResponse)
async def predict(payload: PredictionRequest) -> PredictionResponse:
    return await llm_service.generate_prediction(payload.chart)


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    return await llm_service.chat(payload.chart, payload.question, payload.history)
