"""REST API server for GPT / Gemini / any HTTP client.

Run: .venv/bin/uvicorn api:app --host 0.0.0.0 --port 8377
OpenAPI spec: http://localhost:8377/docs  (GPT Actions import)
"""
from __future__ import annotations

from fastapi import FastAPI, Query

from core import (
    bot_overview, list_strategies, strategy_detail, strategy_state,
    recent_decisions, kill_switch_status, tail_log, runtime_summary,
    active_positions, strategy_backtest_runs,
)

app = FastAPI(
    title="Quant Binance Bot API",
    description="Read-only API for monitoring a crypto trading bot (Bitget/Binance). "
                "Exposes positions, PnL, strategies, logs, and kill switch status.",
    version="0.1.0",
)


@app.get("/overview", summary="Bot overview", tags=["status"])
def get_overview():
    """Current bot status: positions, PnL, kill switch, heartbeat, balances."""
    return bot_overview()


@app.get("/positions", summary="Active positions", tags=["status"])
def get_positions():
    """Currently open futures positions with symbol, side, PnL, ROE."""
    return active_positions()


@app.get("/kill-switch", summary="Kill switch status", tags=["status"])
def get_kill_switch():
    """Check if kill switch is armed and reasons."""
    return kill_switch_status()


@app.get("/decisions", summary="Recent decisions", tags=["status"])
def get_decisions(count: int = Query(5, ge=1, le=50)):
    """Recent trading decisions."""
    return recent_decisions(count)


@app.get("/summary", summary="Runtime summary", tags=["status"])
def get_summary():
    """Full runtime summary with all details."""
    return runtime_summary()


@app.get("/strategies", summary="List strategies", tags=["strategies"])
def get_strategies():
    """All strategies with ID, parent, setup, lock status."""
    return list_strategies()


@app.get("/strategies/{strategy_dir}", summary="Strategy detail", tags=["strategies"])
def get_strategy_detail(strategy_dir: str):
    """Full overrides.json for a strategy."""
    return strategy_detail(strategy_dir)


@app.get("/strategies/{strategy_dir}/state", summary="Strategy state", tags=["strategies"])
def get_strategy_state(strategy_dir: str):
    """Paper live state (positions, PnL, cycles) for a strategy."""
    return strategy_state(strategy_dir)


@app.get("/strategies/{strategy_dir}/backtests", summary="Backtest runs", tags=["strategies"])
def get_strategy_backtests(strategy_dir: str):
    """List backtest run directories for a strategy."""
    return strategy_backtest_runs(strategy_dir)


@app.get("/strategies/{strategy_dir}/log", summary="Tail log", tags=["logs"])
def get_strategy_log(
    strategy_dir: str,
    log_type: str = Query("daemon", pattern="^(daemon|paper_live)$"),
    lines: int = Query(30, ge=1, le=200),
):
    """Tail daemon.log or paper_live.log for a strategy."""
    return {"log": tail_log(strategy_dir, log_type, lines)}


@app.get("/health", summary="Health check", tags=["meta"])
def health():
    """Simple health check."""
    return {"status": "ok", "service": "quant-binance-api"}
