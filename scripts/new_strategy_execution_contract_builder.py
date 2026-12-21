#!/usr/bin/env python3
"""Build no-order execution contracts for NEW_STRATEGY candidates.

Research-only. This script does not start live trading, does not start paper
services, does not place orders, and does not allocate Oracle slots. It turns
candidate rows into explicit execution contracts so Stage2 can test the same
failure axes that caused prior live/runtime issues: TP/SL lifecycle, restart
dedupe, open-order reconciliation, external-position lockout, and state
serialization.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
LATEST_PATH = STATE_DIR / "execution_contracts_latest.json"

SUPPORTED_NO_ORDER_ADAPTER_FAMILIES = {
    "atr_expansion_breakout",
    "multi_tf_momentum",
    "range_expansion_continuation",
    "vol_contraction_breakout",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _safe_float(value: Any, default: float = float("nan")) -> float:
    try:
        if value in (None, ""):
            return default
        out = float(value)
        return out if math.isfinite(out) else default
    except (TypeError, ValueError):
        return default


def _latest_collection() -> tuple[Path, dict[str, Any]]:
    meta = _read_json(STATE_DIR / "suitable_candidate_collection_latest.json")
    path = ROOT / str(meta.get("json") or "")
    return path, _read_json(path)


def _strategy_key(row: dict[str, Any]) -> str:
    return f"{row.get('strategy_shape')}|{row.get('family')}|{row.get('symbol')}"


def _hold_bars(params: dict[str, Any]) -> int | None:
    for key in ("hold", "hold_h", "hold_hours"):
        if key not in params:
            continue
        value = _safe_float(params.get(key))
        if math.isfinite(value) and value > 0:
            return int(round(value))
    return None


def _is_json_serializable(value: Any) -> bool:
    try:
        json.dumps(value, sort_keys=True)
    except (TypeError, ValueError):
        return False
    return True


def _derive_exit_policy(metrics: dict[str, Any], hold_bars: int | None) -> dict[str, Any]:
    mean60 = _safe_float(metrics.get("test60_mean_bps"), 50.0)
    median60 = _safe_float(metrics.get("test60_median_bps"), mean60)
    mae = abs(_safe_float(metrics.get("mae_p10_bps"), -500.0))
    mdd = abs(_safe_float(metrics.get("test60_mdd_bps"), -800.0))
    edge_anchor = max(mean60 if math.isfinite(mean60) else 50.0, median60 if math.isfinite(median60) else 50.0)
    take_profit_bps = round(max(60.0, min(400.0, edge_anchor * 0.75)), 3)
    stop_loss_bps = round(max(40.0, min(300.0, min(mae * 0.5, mdd * 0.35))), 3)
    if stop_loss_bps >= take_profit_bps:
        stop_loss_bps = round(max(30.0, take_profit_bps * 0.65), 3)
    return {
        "exit_type": "explicit_tp_sl_or_max_hold",
        "take_profit_bps": take_profit_bps,
        "stop_loss_bps": stop_loss_bps,
        "max_hold_bars": hold_bars,
        "stop_first_if_same_bar": True,
        "source": "derived_from_backtest_metrics_for_no_order_contract",
    }


def _contract_for(row: dict[str, Any]) -> dict[str, Any]:
    family = str(row.get("family") or "")
    stage = str(row.get("candidate_stage") or "")
    symbol = str(row.get("symbol") or "")
    params = dict(row.get("params") or {})
    metrics = dict(row.get("summary_metrics") or {})
    source_paths = [str(x) for x in list(row.get("source_paths") or [])]
    hold_bars = _hold_bars(params)
    strategy_key = _strategy_key(row)
    adapter_supported = family in SUPPORTED_NO_ORDER_ADAPTER_FAMILIES
    sample_ok = _safe_float(metrics.get("test60_n"), 0.0) >= 15
    cost_ok = _safe_float(metrics.get("test100_mean_bps"), -999.0) > 0 and _safe_float(metrics.get("test120_mean_bps"), -999.0) > 0
    latency_ok = _safe_float(metrics.get("latency15_cost60_mean_bps"), -999.0) > 0 and _safe_float(metrics.get("latency30_cost60_mean_bps"), -999.0) > -25
    mae_ok = _safe_float(metrics.get("mae_p10_bps"), -9999.0) >= -1500
    serializable = _is_json_serializable({"family": family, "symbol": symbol, "params": params})

    blockers: list[str] = []
    if stage != "PROXY_PASS":
        blockers.append("candidate_stage_not_proxy_pass")
    if not adapter_supported:
        blockers.append("no_supported_no_order_adapter")
    if hold_bars is None:
        blockers.append("missing_hold_contract")
    if not source_paths:
        blockers.append("missing_source_artifact")
    if not sample_ok:
        blockers.append("insufficient_sample")
    if not cost_ok:
        blockers.append("cost_stress_not_positive")
    if not latency_ok:
        blockers.append("latency_stress_not_positive")
    if not mae_ok:
        blockers.append("mae_too_large")
    if not serializable:
        blockers.append("state_not_serializable")

    contract_status = "CONTRACT_READY" if not blockers else "CONTRACT_BLOCKED"
    dedupe_key = f"NEW_STRATEGY::{strategy_key}"
    contract = {
        "strategy_key": strategy_key,
        "candidate_id": row.get("id"),
        "strategy_shape": row.get("strategy_shape"),
        "family": family,
        "symbol": symbol,
        "candidate_stage": stage,
        "contract_status": contract_status,
        "blockers": blockers,
        "market_data_contract": {
            "exchange": "bitget",
            "market_type": "usdt_futures",
            "source": "cached_offline_backtest_artifacts",
            "same_exchange_as_live_target": True,
        },
        "signal_adapter": {
            "adapter_id": f"new_strategy_no_order::{family}",
            "no_order_adapter_supported": adapter_supported,
            "no_order_mode_only": True,
        },
        "entry_policy": {
            "side_source": "strategy_signal",
            "one_position_per_strategy_symbol": True,
            "dedupe_key": dedupe_key,
        },
        "exit_policy": _derive_exit_policy(metrics, hold_bars),
        "reentry_policy": {
            "dedupe_key": dedupe_key,
            "cooldown_bars_after_exit": max(hold_bars or 0, 6),
            "block_duplicate_entry_while_state_open": True,
            "restore_open_state_on_restart": True,
        },
        "open_order_reconciliation_policy": {
            "cancel_stale_strategy_orders_before_entry": True,
            "reconcile_after_submit": True,
            "do_not_adopt_unknown_external_orders": True,
            "no_order_contract_only": True,
        },
        "external_position_policy": {
            "lockout_if_external_position_exists": True,
            "do_not_average_or_merge_external_position": True,
        },
        "state_serialization_payload": {
            "strategy_key": strategy_key,
            "family": family,
            "symbol": symbol,
            "params": params,
            "dedupe_key": dedupe_key,
            "hold_bars": hold_bars,
        },
        "validation_inputs": {
            "summary_metrics": metrics,
            "source_paths": source_paths,
        },
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: execution contract only.",
        },
    }
    return contract


def build_payload(limit: int) -> dict[str, Any]:
    collection_path, collection = _latest_collection()
    rows = list(collection.get("selected") or [])[:limit]
    contracts = [_contract_for(dict(row)) for row in rows]
    status_counts = Counter(str(row.get("contract_status")) for row in contracts)
    family_counts = Counter(str(row.get("family")) for row in contracts if row.get("contract_status") == "CONTRACT_READY")
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": _now(),
        "scope": "No-order execution contracts for broad NEW_STRATEGY replacement candidates.",
        "collection_path": str(collection_path.relative_to(ROOT)) if collection_path.exists() else str(collection_path),
        "evaluated_count": len(contracts),
        "contract_ready_count": int(status_counts.get("CONTRACT_READY") or 0),
        "contract_blocked_count": int(status_counts.get("CONTRACT_BLOCKED") or 0),
        "status_counts": dict(status_counts),
        "ready_family_counts": dict(family_counts),
        "supported_no_order_adapter_families": sorted(SUPPORTED_NO_ORDER_ADAPTER_FAMILIES),
        "contracts": contracts,
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: contract generation only.",
        },
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY execution contracts {payload['run_id']}",
        "",
        f"- Evaluated: {payload['evaluated_count']}",
        f"- Contract ready: {payload['contract_ready_count']}",
        f"- Contract blocked: {payload['contract_blocked_count']}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Ready Contracts",
    ]
    ready = [row for row in payload["contracts"] if row.get("contract_status") == "CONTRACT_READY"]
    for row in ready:
        exit_policy = dict(row.get("exit_policy") or {})
        lines.append(
            "- "
            f"{row['strategy_shape']} | {row['family']} | {row['symbol']} | "
            f"TP={exit_policy.get('take_profit_bps')}bps SL={exit_policy.get('stop_loss_bps')}bps "
            f"hold={exit_policy.get('max_hold_bars')}"
        )
    lines.extend(["", "## Blocked Summary"])
    blockers = Counter()
    for row in payload["contracts"]:
        for blocker in list(row.get("blockers") or []):
            blockers[str(blocker)] += 1
    for name, count in blockers.most_common():
        lines.append(f"- {name}: {count}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=120)
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload(limit=args.limit)
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_execution_contracts_{rid}.json"
    md_path = OUT / f"new_strategy_execution_contracts_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "evaluated_count": payload["evaluated_count"],
                "contract_ready_count": payload["contract_ready_count"],
                "contract_blocked_count": payload["contract_blocked_count"],
                "status_counts": payload["status_counts"],
                "oracle_slot_decision": payload["safety"]["oracle_slot_decision"],
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json_path)
    print(md_path)
    print(
        f"evaluated={payload['evaluated_count']} ready={payload['contract_ready_count']} "
        f"blocked={payload['contract_blocked_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
