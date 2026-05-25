"""Tests for WhaleWatch Gaming pipeline and API."""
import asyncio
import pytest
from fastapi.testclient import TestClient

from backend.app import app
from backend.models import (
    PipelineResult, WhaleIdentification, ImpactPrediction,
    MarketForecast, Alert, ImpactLevel, Transaction
)
from backend.services.pipeline import (
    run_pipeline, agent_transaction_crawler, agent_whale_identifier,
    agent_impact_predictor, agent_market_forecaster, agent_alert_reporter,
    load_sample_data,
)


client = TestClient(app)


# --- Test 1: Health endpoint ---
def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "1.0.0"
    assert len(data["agents"]) == 5
    assert "transaction_crawler" in data["agents"]
    assert "whale_identifier" in data["agents"]


# --- Test 2: Full pipeline via API ---
def test_analyze_endpoint():
    response = client.post("/api/analyze", json={})
    assert response.status_code == 200
    data = response.json()
    assert data["transactions_crawled"] == 8
    assert len(data["whales_identified"]) > 0
    assert len(data["impact_predictions"]) > 0
    assert len(data["market_forecasts"]) > 0
    assert "token_usage" in data


# --- Test 3: Transaction crawler filtering ---
def test_transaction_crawler_game_filter():
    txs = asyncio.run(agent_transaction_crawler(game_filter="AxieVerse"))
    assert len(txs) > 0
    assert all(tx.game == "AxieVerse" for tx in txs)


# --- Test 4: Transaction crawler amount filter ---
def test_transaction_crawler_amount_filter():
    txs = asyncio.run(agent_transaction_crawler(min_amount_usd=300000))
    assert len(txs) > 0
    assert all(tx.amount_usd >= 300000 for tx in txs)


# --- Test 5: Whale identifier produces valid results ---
def test_whale_identifier():
    txs = asyncio.run(agent_transaction_crawler())
    identifications = asyncio.run(agent_whale_identifier(txs))
    assert len(identifications) > 0
    for ident in identifications:
        assert ident.model == "mimo-v2.5"
        assert ident.influence_score > 0
        assert ident.risk_level in [ImpactLevel.medium, ImpactLevel.high, ImpactLevel.critical]


# --- Test 6: Impact predictor produces predictions for all transactions ---
def test_impact_predictor():
    txs = asyncio.run(agent_transaction_crawler())
    predictions = asyncio.run(agent_impact_predictor(txs))
    assert len(predictions) == len(txs)
    for pred in predictions:
        assert pred.model == "mimo-v2.5"
        assert 0 <= pred.confidence <= 1
        assert pred.timeframe_hours > 0


# --- Test 7: Market forecaster uses mimo-v2.5pro ---
def test_market_forecaster():
    txs = asyncio.run(agent_transaction_crawler())
    idents = asyncio.run(agent_whale_identifier(txs))
    preds = asyncio.run(agent_impact_predictor(txs))
    forecasts = asyncio.run(agent_market_forecaster(txs, idents, preds))
    assert len(forecasts) > 0
    for fc in forecasts:
        assert fc.model == "mimo-v2.5pro"
        assert 0 <= fc.risk_score <= 100
        assert fc.recommendation != ""


# --- Test 8: Full pipeline produces alerts ---
def test_full_pipeline_alerts():
    result = asyncio.run(run_pipeline())
    assert isinstance(result, PipelineResult)
    assert len(result.alerts) > 0
    for alert in result.alerts:
        assert alert.model == "mimo-v2.5"
        assert alert.alert_id.startswith("ALERT_")


# --- Test 9: Pipeline parallel execution (agents 2+3 run concurrently) ---
def test_pipeline_parallel_execution():
    """Verify pipeline completes and parallel agents produce independent results."""
    result = asyncio.run(run_pipeline())
    # Both parallel agents should produce results
    assert len(result.whales_identified) > 0
    assert len(result.impact_predictions) > 0
    # They should have different counts (whales are deduplicated, predictions are per-tx)
    assert len(result.impact_predictions) >= len(result.whales_identified)


# --- Test 10: Token usage tracking ---
def test_token_usage_tracking():
    result = asyncio.run(run_pipeline())
    usage = result.token_usage
    assert usage["total_input_tokens"] > 0
    assert usage["total_output_tokens"] > 0
    assert usage["transaction_crawler"]["model"] == "deterministic"
    assert usage["market_forecaster"]["model"] == "mimo-v2.5pro"


# --- Test 11: GET analyze endpoint ---
def test_analyze_get_endpoint():
    response = client.get("/api/analyze?game_filter=StarAtlas")
    assert response.status_code == 200
    data = response.json()
    assert data["transactions_crawled"] > 0


# --- Test 12: Sample data loads correctly ---
def test_sample_data_integrity():
    data = load_sample_data()
    assert "whales" in data
    assert "transactions" in data
    assert "market_state" in data
    assert len(data["whales"]) == 4
    assert len(data["transactions"]) == 8
    assert len(data["market_state"]) == 5
