"""WhaleWatch Gaming — FastAPI application."""
import asyncio
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from typing import Optional
from pathlib import Path

from backend.models import PipelineResult, PipelineRequest, HealthResponse
from backend.services.pipeline import run_pipeline

app = FastAPI(
    title="WhaleWatch Gaming",
    description="AI whale movement monitor for GameFi economies",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        agents=[
            "transaction_crawler",
            "whale_identifier",
            "impact_predictor",
            "market_forecaster",
            "alert_reporter",
        ],
    )


@app.post("/api/analyze", response_model=PipelineResult)
async def analyze(request: PipelineRequest):
    """Run the full multi-agent analysis pipeline."""
    result = await run_pipeline(
        game_filter=request.game_filter,
        min_amount_usd=request.min_amount_usd,
        wallet_filter=request.wallet_filter,
    )
    return result


@app.get("/api/analyze", response_model=PipelineResult)
async def analyze_get(
    game_filter: Optional[str] = Query(None, description="Filter by game name"),
    min_amount_usd: Optional[float] = Query(None, description="Minimum transaction amount"),
    wallet_filter: Optional[str] = Query(None, description="Filter by wallet ID"),
):
    """Run analysis pipeline via GET (convenience endpoint)."""
    result = await run_pipeline(
        game_filter=game_filter,
        min_amount_usd=min_amount_usd,
        wallet_filter=wallet_filter,
    )
    return result


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    """Serve the demo dashboard."""
    demo_path = Path(__file__).parent / "demo.html"
    if demo_path.exists():
        return demo_path.read_text()
    return "<h1>WhaleWatch Gaming API</h1><p>Visit /docs for API documentation.</p>"
