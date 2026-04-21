---
title: AstroAI
emoji: stars
colorFrom: orange
colorTo: yellow
sdk: docker
pinned: false
---

# AstroAI

AstroAI is an MVP AI astrology webapp built with FastAPI. It collects birth details, generates a chart snapshot, produces personalized predictions, and supports follow-up astrology chat.

## What is included

- FastAPI backend with JSON API endpoints
- Server-rendered frontend using Jinja templates, CSS, and vanilla JavaScript
- Swiss Ephemeris-based sidereal chart generation using Lahiri ayanamsha
- Optional OpenCage geocoding and Hugging Face Inference API integration
- Docker setup for local container runs or Hugging Face Spaces deployment

## Run locally

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Deploy to Hugging Face Spaces

1. Create a new Space at [Hugging Face Spaces](https://huggingface.co/spaces).
2. Choose `Docker` as the SDK.
3. Push this project to the Space repository.
4. Add your secrets in the Space settings if you want live model or geocoding calls.

### Git push flow

```bash
git init
git add .
git commit -m "Initial AstroAI app"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/astro-ai.git
git push -u origin main
git remote add hf https://huggingface.co/spaces/YOUR_HF_USERNAME/astro-ai
git push hf main
```

### Required Hugging Face Space type

- SDK: `Docker`
- Port exposed by app: `7860`
- Python runtime is handled by the Docker image

## Environment variables

Create a `.env` file if you want live model calls and live place lookup:

```env
HUGGINGFACE_API_KEY=your_token_here
HUGGINGFACE_MODEL=mistralai/Mistral-7B-Instruct-v0.3
OPENCAGE_API_KEY=your_opencage_key_here
```

On Hugging Face Spaces, add those as repository secrets instead of committing `.env`.

## API endpoints

- `POST /api/generate-chart`
- `POST /api/predict`
- `POST /api/chat`

## How it works

- `app/services/astrology.py` uses `pyswisseph` to calculate sidereal planetary longitudes, ascendant, and house placements.
- `app/services/geocoding.py` uses OpenCage when `OPENCAGE_API_KEY` is present, then falls back to a local city map or derived coordinates so development is never blocked.
- `app/services/llm.py` uses Hugging Face Inference when `HUGGINGFACE_API_KEY` is present, and falls back to local rule-based responses when it is not.

## Suggested next steps

1. Persist session history if you want long-lived chat or premium report generation.
2. Add divisional charts, dasha calculations, and transit overlays for deeper astrology features.
3. Introduce user accounts and paid report generation once the MVP flow feels solid.
