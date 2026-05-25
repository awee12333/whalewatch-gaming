"""Pydantic schemas for WhaleWatch Gaming pipeline."""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class TransactionType(str, Enum):
    buy = "buy"
    sell = "sell"
    transfer = "transfer"


class ImpactLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Transaction(BaseModel):
    tx_id: str
    wallet_id: str
    type: TransactionType
    asset: str
    game: str
    amount_usd: float
    timestamp: datetime
    market_impact_estimate: ImpactLevel


class Whale(BaseModel):
    wallet_id: str
    alias: str
    influence_score: float = Field(ge=0, le=100)
    total_holdings_usd: float
    games_active: List[str]
    last_seen: datetime


class MarketState(BaseModel):
    floor_price_usd: float
    volume_24h: float
    trend: str


class WhaleIdentification(BaseModel):
    wallet_id: str
    alias: str
    risk_level: ImpactLevel
    influence_score: float
    reasoning: str
    model: str = "mimo-v2.5"


class ImpactPrediction(BaseModel):
    tx_id: str
    asset: str
    predicted_price_change_pct: float
    confidence: float = Field(ge=0, le=1)
    timeframe_hours: int
    reasoning: str
    model: str = "mimo-v2.5"


class MarketForecast(BaseModel):
    game: str
    current_trend: str
    predicted_trend: str
    whale_pressure: str
    risk_score: float = Field(ge=0, le=100)
    recommendation: str
    reasoning: str
    model: str = "mimo-v2.5pro"


class Alert(BaseModel):
    alert_id: str
    severity: ImpactLevel
    title: str
    summary: str
    affected_games: List[str]
    affected_wallets: List[str]
    recommended_action: str
    model: str = "mimo-v2.5"


class PipelineResult(BaseModel):
    timestamp: datetime
    transactions_crawled: int
    whales_identified: List[WhaleIdentification]
    impact_predictions: List[ImpactPrediction]
    market_forecasts: List[MarketForecast]
    alerts: List[Alert]
    token_usage: dict = Field(default_factory=dict)
    pipeline_duration_ms: float


class PipelineRequest(BaseModel):
    game_filter: Optional[str] = None
    min_amount_usd: Optional[float] = None
    wallet_filter: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    version: str
    agents: List[str]
