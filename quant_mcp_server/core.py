"""Shared business logic for quant_binance MCP + REST server."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
QUANT_ROOT = REPO_ROOT / "quant_binance"
STRATEGIES_DIR = QUANT_ROOT / "strategies"
RUNTIME_OUTPUT = REPO_ROOT / "quant_runtime" / "output" / "latest"


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def bot_overview() -> dict[str, Any]:
    data = _read_json(RUNTIME_OUTPUT / "overview.json")
    if not data:
        return {"error": "No overview.json found. Bot may not be running."}
    keep = [
        "updated_at", "status", "decision_count", "heartbeat_count",
        "live_order_count", "realized_pnl_usd_estimate",
        "unrealized_pnl_usd_estimate", "kill_switch",
        "exchange_live_futures_position_count",
        "exchange_live_futures_positions",
        "futures_available_balance_usd",
        "futures_total_reusable_balance_usd",
    ]
    return {k: data[k] for k in keep if k in data}


def list_strategies() -> list[dict[str, Any]]:
    results = []
    if not STRATEGIES_DIR.exists():
        return [{"error": "strategies/ directory not found"}]
    for d in sorted(STRATEGIES_DIR.iterdir()):
        ov = _read_json(d / "overrides.json")
        if not ov:
            continue
        results.append({
            "dir": d.name,
            "strategy_id": ov.get("_strategy_id", ""),
            "parent_id": ov.get("_parent_id", ""),
            "setup": ov.get("_setup", ""),
            "locked": bool(ov.get("_lock")),
            "deployment_gate": ov.get("deployment_gate", ""),
        })
    return results


def strategy_detail(strategy_dir: str) -> dict[str, Any]:
    path = STRATEGIES_DIR / strategy_dir / "overrides.json"
    data = _read_json(path)
    if not data:
        return {"error": f"overrides.json not found for {strategy_dir}"}
    return data


def strategy_state(strategy_dir: str) -> dict[str, Any]:
    path = STRATEGIES_DIR / strategy_dir / "paper_live_state.json"
    data = _read_json(path)
    if not data:
        return {"error": f"paper_live_state.json not found for {strategy_dir}"}
    return data


def recent_decisions(count: int = 5) -> list[dict[str, Any]]:
    data = _read_json(RUNTIME_OUTPUT / "overview.json")
    if not data:
        return [{"error": "No overview.json found"}]
    return data.get("recent_decisions", [])[:count]


def kill_switch_status() -> dict[str, Any]:
    data = _read_json(RUNTIME_OUTPUT / "overview.json")
    if not data:
        return {"error": "No overview.json found"}
    return data.get("kill_switch", {"armed": False, "reasons": []})


def tail_log(strategy_dir: str, log_type: str = "daemon", lines: int = 30) -> str:
    filename = "daemon.log" if log_type == "daemon" else "paper_live.log"
    path = STRATEGIES_DIR / strategy_dir / filename
    if not path.exists():
        return f"{filename} not found for {strategy_dir}"
    try:
        result = subprocess.run(
            ["tail", f"-{lines}", str(path)],
            capture_output=True, text=True, timeout=5,
        )
        return result.stdout or "(empty)"
    except subprocess.TimeoutExpired:
        return "(timeout reading log)"


def runtime_summary() -> dict[str, Any]:
    data = _read_json(RUNTIME_OUTPUT / "summary.json")
    if not data:
        return {"error": "No summary.json found"}
    return data


def active_positions() -> list[dict[str, Any]]:
    data = _read_json(RUNTIME_OUTPUT / "overview.json")
    if not data:
        return [{"error": "No overview.json found"}]
    return data.get("exchange_live_futures_positions", [])


def strategy_backtest_runs(strategy_dir: str) -> list[str]:
    base = STRATEGIES_DIR / strategy_dir
    if not base.exists():
        return [f"{strategy_dir} not found"]
    runs = []
    for item in sorted(base.iterdir()):
        if item.is_dir() and item.name not in ("__pycache__",):
            runs.append(item.name)
    return runs
