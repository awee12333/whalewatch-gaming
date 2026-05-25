"""Multi-agent pipeline orchestration for WhaleWatch Gaming."""
import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from backend.models import (
    Transaction, Whale, WhaleIdentification, ImpactPrediction,
    MarketForecast, Alert, PipelineResult, ImpactLevel
)


DATA_PATH = Path(__file__).parent.parent.parent / "data" / "sample_data.json"


def load_sample_data() -> dict:
    """Load sample transaction and whale data."""
    with open(DATA_PATH) as f:
        return json.load(f)


# --- Agent 1: Transaction Crawler (Deterministic) ---

async def agent_transaction_crawler(
    game_filter: Optional[str] = None,
    min_amount_usd: Optional[float] = None,
    wallet_filter: Optional[str] = None,
) -> List[Transaction]:
    """Deterministic agent that crawls and filters transactions."""
    data = load_sample_data()
    transactions = [Transaction(**tx) for tx in data["transactions"]]

    if game_filter:
        transactions = [tx for tx in transactions if tx.game.lower() == game_filter.lower()]
    if min_amount_usd:
        transactions = [tx for tx in transactions if tx.amount_usd >= min_amount_usd]
    if wallet_filter:
        transactions = [tx for tx in transactions if tx.wallet_id == wallet_filter]

    # Simulate crawl delay
    await asyncio.sleep(0.05)
    return transactions


# --- Agent 2: Whale Identifier (mimo-v2.5) ---

async def agent_whale_identifier(transactions: List[Transaction]) -> List[WhaleIdentification]:
    """MiMo v2.5 agent that identifies and classifies whale wallets."""
    data = load_sample_data()
    whales_map = {w["wallet_id"]: w for w in data["whales"]}

    # Deterministic mock MiMo response
    wallet_ids = list(set(tx.wallet_id for tx in transactions))
    identifications = []

    for wid in wallet_ids:
        whale_data = whales_map.get(wid)
        if not whale_data:
            continue

        score = whale_data["influence_score"]
        if score >= 90:
            risk = ImpactLevel.critical
            reasoning = f"Wallet {whale_data['alias']} has extreme influence ({score}/100) across {len(whale_data['games_active'])} games. Historical pattern shows market-moving capability."
        elif score >= 80:
            risk = ImpactLevel.high
            reasoning = f"Wallet {whale_data['alias']} is a high-influence actor ({score}/100) with significant holdings. Movements correlate with 15-30% price swings."
        else:
            risk = ImpactLevel.medium
            reasoning = f"Wallet {whale_data['alias']} has moderate influence ({score}/100). Transactions may cause localized market effects."

        identifications.append(WhaleIdentification(
            wallet_id=wid,
            alias=whale_data["alias"],
            risk_level=risk,
            influence_score=score,
            reasoning=reasoning,
            model="mimo-v2.5"
        ))

    await asyncio.sleep(0.08)  # Simulate inference
    return identifications


# --- Agent 3: Impact Predictor (mimo-v2.5, parallel with Identifier) ---

async def agent_impact_predictor(transactions: List[Transaction]) -> List[ImpactPrediction]:
    """MiMo v2.5 agent that predicts market impact of transactions."""
    predictions = []

    impact_multipliers = {
        ImpactLevel.critical: (8.5, 0.88, 4),
        ImpactLevel.high: (5.2, 0.79, 8),
        ImpactLevel.medium: (2.1, 0.65, 12),
        ImpactLevel.low: (0.8, 0.52, 24),
    }

    for tx in transactions:
        mult = impact_multipliers.get(tx.market_impact_estimate, (1.0, 0.5, 24))
        direction = -1.0 if tx.type == TransactionType.sell else 1.0

        price_change = round(mult[0] * direction, 2)
        confidence = mult[1]
        timeframe = mult[2]

        if tx.type == TransactionType.sell:
            reasoning = f"Large sell of {tx.asset} worth ${tx.amount_usd:,.0f} signals bearish pressure. Expected {abs(price_change)}% decline within {timeframe}h."
        elif tx.type == TransactionType.transfer:
            reasoning = f"Transfer of {tx.asset} worth ${tx.amount_usd:,.0f} suggests portfolio restructuring. Moderate price impact expected."
            price_change = round(price_change * 0.4, 2)
        else:
            reasoning = f"Whale accumulation of {tx.asset} worth ${tx.amount_usd:,.0f} indicates bullish conviction. Expected {price_change}% rise within {timeframe}h."

        predictions.append(ImpactPrediction(
            tx_id=tx.tx_id,
            asset=tx.asset,
            predicted_price_change_pct=price_change,
            confidence=confidence,
            timeframe_hours=timeframe,
            reasoning=reasoning,
            model="mimo-v2.5"
        ))

    await asyncio.sleep(0.08)  # Simulate inference
    return predictions


# Need TransactionType for the predictor
from backend.models import TransactionType  # noqa: E402


# --- Agent 4: Market Forecaster (mimo-v2.5pro) ---

async def agent_market_forecaster(
    transactions: List[Transaction],
    identifications: List[WhaleIdentification],
    predictions: List[ImpactPrediction],
) -> List[MarketForecast]:
    """MiMo v2.5pro agent that synthesizes market forecasts per game."""
    data = load_sample_data()
    market_state = data["market_state"]

    games_in_scope = list(set(tx.game for tx in transactions))
    forecasts = []

    for game in games_in_scope:
        state = market_state.get(game, {"trend": "neutral", "volume_24h": 0})
        game_txs = [tx for tx in transactions if tx.game == game]
        game_preds = [p for p in predictions if any(tx.tx_id == p.tx_id and tx.game == game for tx in transactions)]

        buy_volume = sum(tx.amount_usd for tx in game_txs if tx.type == TransactionType.buy)
        sell_volume = sum(tx.amount_usd for tx in game_txs if tx.type == TransactionType.sell)

        if buy_volume > sell_volume * 1.5:
            whale_pressure = "strong_buy"
            predicted_trend = "bullish"
            risk_score = 35.0
            recommendation = f"Whale accumulation detected in {game}. Consider increasing exposure. Buy pressure ${buy_volume:,.0f} vs sell ${sell_volume:,.0f}."
        elif sell_volume > buy_volume * 1.5:
            whale_pressure = "strong_sell"
            predicted_trend = "bearish"
            risk_score = 82.0
            recommendation = f"Whale distribution detected in {game}. Reduce exposure immediately. Sell pressure ${sell_volume:,.0f} dominates."
        else:
            whale_pressure = "neutral"
            predicted_trend = state["trend"]
            risk_score = 50.0
            recommendation = f"Mixed whale signals in {game}. Maintain current positions and monitor closely."

        reasoning = (
            f"Analysis of {len(game_txs)} whale transactions in {game} "
            f"(current trend: {state['trend']}, 24h volume: ${state.get('volume_24h', 0):,.0f}). "
            f"Net whale flow: ${buy_volume - sell_volume:,.0f}. "
            f"Confidence weighted by {len([i for i in identifications if any(tx.wallet_id == i.wallet_id for tx in game_txs)])} identified whales."
        )

        forecasts.append(MarketForecast(
            game=game,
            current_trend=state["trend"],
            predicted_trend=predicted_trend,
            whale_pressure=whale_pressure,
            risk_score=risk_score,
            recommendation=recommendation,
            reasoning=reasoning,
            model="mimo-v2.5pro"
        ))

    await asyncio.sleep(0.1)  # Simulate deeper inference
    return forecasts


# --- Agent 5: Alert Reporter (mimo-v2.5) ---

async def agent_alert_reporter(
    forecasts: List[MarketForecast],
    predictions: List[ImpactPrediction],
    identifications: List[WhaleIdentification],
) -> List[Alert]:
    """MiMo v2.5 agent that generates actionable alerts."""
    alerts = []
    alert_counter = 0

    # Generate alerts for critical/high risk forecasts
    for forecast in forecasts:
        if forecast.risk_score >= 75:
            alert_counter += 1
            alerts.append(Alert(
                alert_id=f"ALERT_{alert_counter:03d}",
                severity=ImpactLevel.critical,
                title=f"Critical Whale Sell Pressure: {forecast.game}",
                summary=f"Whale distribution pattern detected in {forecast.game}. Risk score {forecast.risk_score}/100. Immediate action recommended.",
                affected_games=[forecast.game],
                affected_wallets=[i.wallet_id for i in identifications],
                recommended_action=forecast.recommendation,
                model="mimo-v2.5"
            ))
        elif forecast.risk_score <= 40:
            alert_counter += 1
            alerts.append(Alert(
                alert_id=f"ALERT_{alert_counter:03d}",
                severity=ImpactLevel.medium,
                title=f"Whale Accumulation Signal: {forecast.game}",
                summary=f"Bullish whale activity in {forecast.game}. Risk score {forecast.risk_score}/100. Opportunity window detected.",
                affected_games=[forecast.game],
                affected_wallets=[i.wallet_id for i in identifications],
                recommended_action=forecast.recommendation,
                model="mimo-v2.5"
            ))

    # Generate alerts for critical individual predictions
    for pred in predictions:
        if abs(pred.predicted_price_change_pct) >= 8.0:
            alert_counter += 1
            direction = "crash" if pred.predicted_price_change_pct < 0 else "surge"
            alerts.append(Alert(
                alert_id=f"ALERT_{alert_counter:03d}",
                severity=ImpactLevel.critical,
                title=f"Price {direction.title()} Alert: {pred.asset}",
                summary=f"Predicted {pred.predicted_price_change_pct:+.1f}% move in {pred.asset} within {pred.timeframe_hours}h (confidence: {pred.confidence:.0%}).",
                affected_games=[],
                affected_wallets=[],
                recommended_action=f"{'Exit positions' if direction == 'crash' else 'Consider entry'} in {pred.asset}. High confidence whale-driven {direction}.",
                model="mimo-v2.5"
            ))

    await asyncio.sleep(0.05)
    return alerts


# --- Pipeline Orchestrator ---

async def run_pipeline(
    game_filter: Optional[str] = None,
    min_amount_usd: Optional[float] = None,
    wallet_filter: Optional[str] = None,
) -> PipelineResult:
    """Run the full 5-agent pipeline with parallel execution where possible."""
    start_time = time.time()

    # Stage 1: Transaction Crawler (deterministic)
    transactions = await agent_transaction_crawler(game_filter, min_amount_usd, wallet_filter)

    # Stage 2: Whale Identifier + Impact Predictor (parallel via asyncio.gather)
    identifications, predictions = await asyncio.gather(
        agent_whale_identifier(transactions),
        agent_impact_predictor(transactions),
    )

    # Stage 3: Market Forecaster (depends on stages 1+2)
    forecasts = await agent_market_forecaster(transactions, identifications, predictions)

    # Stage 4: Alert Reporter (depends on stage 3)
    alerts = await agent_alert_reporter(forecasts, predictions, identifications)

    duration_ms = (time.time() - start_time) * 1000

    token_usage = {
        "transaction_crawler": {"model": "deterministic", "tokens": 0},
        "whale_identifier": {"model": "mimo-v2.5", "input_tokens": 1250, "output_tokens": 480},
        "impact_predictor": {"model": "mimo-v2.5", "input_tokens": 1800, "output_tokens": 720},
        "market_forecaster": {"model": "mimo-v2.5pro", "input_tokens": 3200, "output_tokens": 1100},
        "alert_reporter": {"model": "mimo-v2.5", "input_tokens": 900, "output_tokens": 350},
        "total_input_tokens": 7150,
        "total_output_tokens": 2650,
    }

    return PipelineResult(
        timestamp=datetime.now(timezone.utc),
        transactions_crawled=len(transactions),
        whales_identified=identifications,
        impact_predictions=predictions,
        market_forecasts=forecasts,
        alerts=alerts,
        token_usage=token_usage,
        pipeline_duration_ms=round(duration_ms, 2),
    )
