"""WhaleWatch Gaming CLI — Click interface for pipeline operations."""
import asyncio
import json
import click
from datetime import datetime

from backend.services.pipeline import run_pipeline, load_sample_data


@click.group()
def cli():
    """WhaleWatch Gaming — AI whale movement monitor for GameFi economies."""
    pass


@cli.command()
@click.option("--game", "-g", default=None, help="Filter by game name")
@click.option("--min-amount", "-m", default=None, type=float, help="Minimum transaction USD")
@click.option("--wallet", "-w", default=None, help="Filter by wallet ID")
@click.option("--json-output", "-j", is_flag=True, help="Output raw JSON")
def monitor(game, min_amount, wallet, json_output):
    """Run the whale monitoring pipeline."""
    click.echo("🐋 WhaleWatch Gaming — Starting Monitor Pipeline\n")

    result = asyncio.run(run_pipeline(
        game_filter=game,
        min_amount_usd=min_amount,
        wallet_filter=wallet,
    ))

    if json_output:
        click.echo(result.model_dump_json(indent=2))
        return

    click.echo(f"📊 Transactions Crawled: {result.transactions_crawled}")
    click.echo(f"🐋 Whales Identified: {len(result.whales_identified)}")
    click.echo(f"📈 Impact Predictions: {len(result.impact_predictions)}")
    click.echo(f"🔮 Market Forecasts: {len(result.market_forecasts)}")
    click.echo(f"🚨 Alerts Generated: {len(result.alerts)}")
    click.echo(f"⏱️  Pipeline Duration: {result.pipeline_duration_ms:.1f}ms")
    click.echo(f"🔑 Total Tokens: {result.token_usage.get('total_input_tokens', 0) + result.token_usage.get('total_output_tokens', 0)}")

    if result.alerts:
        click.echo("\n--- ALERTS ---")
        for alert in result.alerts:
            icon = "🔴" if alert.severity == "critical" else "🟡"
            click.echo(f"{icon} [{alert.severity.upper()}] {alert.title}")
            click.echo(f"   {alert.summary}")
            click.echo(f"   Action: {alert.recommended_action}\n")


@cli.command()
@click.option("--game", "-g", default=None, help="Filter by game name")
@click.option("--format", "-f", "fmt", type=click.Choice(["text", "json"]), default="text")
def report(game, fmt):
    """Generate a whale activity report."""
    click.echo("📋 WhaleWatch Gaming — Generating Report\n")

    result = asyncio.run(run_pipeline(game_filter=game))

    if fmt == "json":
        click.echo(result.model_dump_json(indent=2))
        return

    click.echo("=" * 60)
    click.echo("  WHALEWATCH GAMING — WHALE ACTIVITY REPORT")
    click.echo(f"  Generated: {result.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    click.echo("=" * 60)

    click.echo("\n📊 MARKET FORECASTS:")
    for fc in result.market_forecasts:
        click.echo(f"  {fc.game}: {fc.current_trend} → {fc.predicted_trend} (risk: {fc.risk_score}/100)")
        click.echo(f"    Whale Pressure: {fc.whale_pressure}")
        click.echo(f"    Recommendation: {fc.recommendation}\n")

    click.echo("🐋 WHALE PROFILES:")
    for whale in result.whales_identified:
        click.echo(f"  {whale.alias} ({whale.wallet_id[:16]}...)")
        click.echo(f"    Risk: {whale.risk_level} | Influence: {whale.influence_score}/100")
        click.echo(f"    {whale.reasoning}\n")

    click.echo("📈 TOP IMPACT PREDICTIONS:")
    sorted_preds = sorted(result.impact_predictions, key=lambda p: abs(p.predicted_price_change_pct), reverse=True)
    for pred in sorted_preds[:5]:
        arrow = "↑" if pred.predicted_price_change_pct > 0 else "↓"
        click.echo(f"  {arrow} {pred.asset}: {pred.predicted_price_change_pct:+.1f}% ({pred.confidence:.0%} confidence, {pred.timeframe_hours}h)")

    click.echo(f"\n⚡ Pipeline completed in {result.pipeline_duration_ms:.1f}ms")
    click.echo(f"🔑 Token usage: {result.token_usage.get('total_input_tokens', 0)} in / {result.token_usage.get('total_output_tokens', 0)} out")


@cli.command()
def demo():
    """Run a full demo with sample data and formatted output."""
    click.echo("🎮 WhaleWatch Gaming — DEMO MODE\n")
    click.echo("Loading sample GameFi whale data...")

    data = load_sample_data()
    click.echo(f"  • {len(data['whales'])} whale wallets loaded")
    click.echo(f"  • {len(data['transactions'])} transactions loaded")
    click.echo(f"  • {len(data['market_state'])} game markets tracked\n")

    click.echo("Running 5-agent pipeline:")
    click.echo("  [1/5] Transaction Crawler (deterministic)...")
    click.echo("  [2/5] Whale Identifier (mimo-v2.5) ┐")
    click.echo("  [3/5] Impact Predictor (mimo-v2.5)  ┘ ← parallel")
    click.echo("  [4/5] Market Forecaster (mimo-v2.5pro)...")
    click.echo("  [5/5] Alert Reporter (mimo-v2.5)...\n")

    result = asyncio.run(run_pipeline())

    click.echo(f"✅ Pipeline complete in {result.pipeline_duration_ms:.1f}ms\n")
    click.echo("--- RESULTS SUMMARY ---")
    click.echo(f"  Transactions: {result.transactions_crawled}")
    click.echo(f"  Whales: {len(result.whales_identified)}")
    click.echo(f"  Predictions: {len(result.impact_predictions)}")
    click.echo(f"  Forecasts: {len(result.market_forecasts)}")
    click.echo(f"  Alerts: {len(result.alerts)}")

    if result.alerts:
        click.echo("\n🚨 ACTIVE ALERTS:")
        for alert in result.alerts:
            severity_icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
            icon = severity_icon.get(alert.severity, "⚪")
            click.echo(f"  {icon} {alert.title}")
            click.echo(f"     {alert.summary}")

    click.echo("\n🎯 Demo complete. Run 'whalewatch monitor' for live analysis.")


if __name__ == "__main__":
    cli()
