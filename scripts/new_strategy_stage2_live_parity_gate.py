#!/usr/bin/env python3
"""Stage-2 no-order live-parity gate for collected NEW_STRATEGY candidates.

Research-only. This does not start live trading, does not start paper services,
does not place orders, and does not allocate Oracle slots. It converts the
latest suitable-candidate collection into a stricter promotion queue that
explicitly checks the G1167 live failure axes before any paper/live request.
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
LATEST_PATH = STATE_DIR / "stage2_live_parity_latest.json"
DEFAULT_MONITOR_STATUS = ROOT / "quant_runtime_paper50" / "_monitor_status.json"

SUPPORTED_NO_ORDER_ADAPTER_FAMILIES = {
    "atr_expansion_breakout",
    "multi_tf_momentum",
    "range_expansion_continuation",
    "vol_contraction_breakout",
}
REQUIRED_ROOT_CAUSE_AXES = [
    "same_exchange_market_data",
    "no_order_runtime_adapter",
    "tpsl_lifecycle_replay",
    "restart_reentry_replay",
    "open_order_reconciliation",
    "external_position_lockout",
    "latency_and_cost_stress",
    "state_serialization",
]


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


def _latest_contracts() -> tuple[Path, dict[str, Any], dict[str, dict[str, Any]]]:
    meta = _read_json(STATE_DIR / "execution_contracts_latest.json")
    path = ROOT / str(meta.get("json") or "")
    payload = _read_json(path)
    by_key: dict[str, dict[str, Any]] = {}
    for row in list(payload.get("contracts") or []):
        if isinstance(row, dict) and row.get("strategy_key"):
            by_key[str(row["strategy_key"])] = row
    return path, payload, by_key


def _monitor_safety(path: Path) -> dict[str, Any]:
    payload = _read_json(path)
    heartbeats = dict(payload.get("heartbeats") or {})
    bitget = dict(payload.get("bitget") or {})
    positions = list(bitget.get("positions") or payload.get("exchange_live_futures_positions") or [])
    live_orders = int(_safe_float(heartbeats.get("live_orders") or payload.get("live_order_count"), 0))
    tested_orders = int(_safe_float(heartbeats.get("tested_orders") or payload.get("tested_order_count"), 0))
    blockers = []
    if live_orders:
        blockers.append("live_orders_present")
    if tested_orders:
        blockers.append("tested_orders_present")
    if positions:
        blockers.append("exchange_positions_present")
    return {
        "path": str(path),
        "status": "PASS_RUNTIME_LOCKOUT" if not blockers else "BLOCKED_RUNTIME_LOCKOUT",
        "pass": not blockers,
        "live_orders": live_orders,
        "tested_orders": tested_orders,
        "positions_count": len(positions),
        "blockers": blockers,
    }


def _strategy_key(row: dict[str, Any]) -> str:
    return f"{row.get('strategy_shape')}|{row.get('family')}|{row.get('symbol')}"


def _haystack(row: dict[str, Any]) -> str:
    return " ".join(
        [
            str(row.get("id") or ""),
            str(row.get("family") or ""),
            str(row.get("symbol") or ""),
            str(row.get("collection_source") or ""),
            json.dumps(dict(row.get("params") or {}), sort_keys=True),
        ]
    ).lower()


def _check(name: str, passed: bool, detail: Any, *, warning: bool = False) -> dict[str, Any]:
    status = "PASS" if passed else "WARN" if warning else "FAIL"
    if passed and warning:
        status = "WARN"
    return {
        "name": name,
        "status": status,
        "pass": bool(passed),
        "warning": bool(warning),
        "detail": detail,
    }


def _stage2_row(row: dict[str, Any], monitor: dict[str, Any], contract_by_key: dict[str, dict[str, Any]]) -> dict[str, Any]:
    metrics = dict(row.get("summary_metrics") or {})
    family = str(row.get("family") or "")
    stage = str(row.get("candidate_stage") or "")
    params = dict(row.get("params") or {})
    source_paths = [str(x) for x in list(row.get("source_paths") or [])]
    failed_stage1 = [str(x) for x in list(row.get("failed_checks") or row.get("blockers") or [])]
    strategy_key = _strategy_key(row)
    contract = dict(contract_by_key.get(strategy_key) or {})
    exit_policy = dict(contract.get("exit_policy") or {})
    reentry_policy = dict(contract.get("reentry_policy") or {})
    reconciliation_policy = dict(contract.get("open_order_reconciliation_policy") or {})
    external_position_policy = dict(contract.get("external_position_policy") or {})
    state_payload = dict(contract.get("state_serialization_payload") or {})
    contract_ready = contract.get("contract_status") == "CONTRACT_READY"
    has_hold = "hold" in params
    has_contract_tpsl = bool(exit_policy.get("take_profit_bps")) and bool(exit_policy.get("stop_loss_bps"))
    has_explicit_tpsl = has_contract_tpsl or any(k in params for k in ("tp", "sl", "tp_roe", "sl_roe", "take_profit", "stop_loss"))
    same_exchange_source = any("new_strategy_cpu_max_search" in p or "new_strategy_continuous_expansion" in p for p in source_paths)
    latency_ok = (
        _safe_float(metrics.get("latency15_cost60_mean_bps"), -999) > 0
        and _safe_float(metrics.get("latency30_cost60_mean_bps"), -999) > -25
    )
    cost_ok = (
        _safe_float(metrics.get("test100_mean_bps"), -999) > 0
        and _safe_float(metrics.get("test120_mean_bps"), -999) > 0
    )
    sample_ok = _safe_float(metrics.get("test60_n"), 0) >= 15
    mae_ok = _safe_float(metrics.get("mae_p10_bps"), -9999) >= -1500
    serializable = True
    try:
        json.dumps({"family": family, "symbol": row.get("symbol"), "params": params}, sort_keys=True)
    except (TypeError, ValueError):
        serializable = False

    checks = [
        _check("non_overlay_non_g1167", "g1167" not in _haystack(row) and "overlay" not in _haystack(row), _strategy_key(row)),
        _check("same_exchange_market_data", same_exchange_source, {"source_paths": source_paths[:5]}),
        _check(
            "no_order_runtime_adapter",
            contract_ready and family in SUPPORTED_NO_ORDER_ADAPTER_FAMILIES,
            {
                "family": family,
                "contract_status": contract.get("contract_status"),
                "supported_families": sorted(SUPPORTED_NO_ORDER_ADAPTER_FAMILIES),
                "note": "Static no-order adapter support gate; no live or paper process is started.",
            },
        ),
        _check(
            "tpsl_lifecycle_replay",
            contract_ready
            and has_hold
            and mae_ok
            and has_contract_tpsl
            and bool(exit_policy.get("max_hold_bars"))
            and bool(exit_policy.get("stop_first_if_same_bar")),
            {
                "has_hold": has_hold,
                "has_explicit_tpsl": has_explicit_tpsl,
                "exit_policy": exit_policy,
                "mae_p10_bps": metrics.get("mae_p10_bps"),
                "note": "Clean pass requires an explicit no-order execution contract with TP/SL and max-hold semantics.",
            },
        ),
        _check(
            "restart_reentry_replay",
            contract_ready
            and serializable
            and has_hold
            and bool(reentry_policy.get("dedupe_key"))
            and bool(reentry_policy.get("block_duplicate_entry_while_state_open")),
            {
                "serializable": serializable,
                "has_hold": has_hold,
                "reentry_policy": reentry_policy,
            },
        ),
        _check(
            "open_order_reconciliation",
            bool(monitor.get("pass"))
            and contract_ready
            and bool(reconciliation_policy.get("cancel_stale_strategy_orders_before_entry"))
            and bool(reconciliation_policy.get("do_not_adopt_unknown_external_orders")),
            {"monitor": monitor, "open_order_reconciliation_policy": reconciliation_policy},
        ),
        _check(
            "external_position_lockout",
            bool(monitor.get("pass"))
            and contract_ready
            and bool(external_position_policy.get("lockout_if_external_position_exists")),
            {"monitor": monitor, "external_position_policy": external_position_policy},
        ),
        _check(
            "latency_and_cost_stress",
            latency_ok and cost_ok,
            {
                "latency15_cost60_mean_bps": metrics.get("latency15_cost60_mean_bps"),
                "latency30_cost60_mean_bps": metrics.get("latency30_cost60_mean_bps"),
                "test100_mean_bps": metrics.get("test100_mean_bps"),
                "test120_mean_bps": metrics.get("test120_mean_bps"),
            },
        ),
        _check(
            "state_serialization",
            contract_ready and serializable and bool(state_payload.get("strategy_key")),
            {"params": params, "state_serialization_payload": state_payload},
        ),
        _check("stage1_proxy_quality", stage == "PROXY_PASS" and sample_ok and not failed_stage1, {"stage": stage, "failed_stage1": failed_stage1, "n": metrics.get("test60_n")}),
    ]
    failures = [c["name"] for c in checks if c["status"] == "FAIL"]
    warnings = [c["name"] for c in checks if c["status"] == "WARN"]
    all_root_axes_covered = all(any(c["name"] == axis for c in checks) for axis in REQUIRED_ROOT_CAUSE_AXES)
    if failures:
        status = "FAIL_STAGE2_LIVE_PARITY"
    elif warnings:
        status = "PASS_STAGE2_WITH_WARNINGS"
    else:
        status = "PASS_STAGE2_NO_ORDER_PROXY"
    return {
        "id": row.get("id"),
        "strategy_key": strategy_key,
        "family": family,
        "symbol": row.get("symbol"),
        "strategy_shape": row.get("strategy_shape"),
        "candidate_stage": stage,
        "execution_contract_status": contract.get("contract_status", "MISSING_CONTRACT"),
        "execution_contract_blockers": contract.get("blockers", ["missing_execution_contract"]),
        "execution_contract_exit_policy": exit_policy,
        "collection_score": row.get("collection_score"),
        "params": params,
        "summary_metrics": metrics,
        "status": status,
        "failed_checks": failures,
        "warning_checks": warnings,
        "checks": checks,
        "root_cause_axes_covered": all_root_axes_covered,
        "paper_ready_after_stage2": status == "PASS_STAGE2_NO_ORDER_PROXY",
        "live_ready": False,
        "live_ready_reason": "Stage2 is no-order proxy only; real live requires separate no-order shadow feed and explicit human approval.",
    }


def build_payload(limit: int, monitor_status: Path) -> dict[str, Any]:
    collection_path, collection = _latest_collection()
    contracts_path, contracts_payload, contract_by_key = _latest_contracts()
    rows = list(collection.get("selected") or [])[:limit]
    monitor = _monitor_safety(monitor_status)
    evaluated = [_stage2_row(dict(row), monitor, contract_by_key) for row in rows]
    status_counts = Counter(str(row.get("status")) for row in evaluated)
    pass_rows = [row for row in evaluated if str(row.get("status")).startswith("PASS_STAGE2")]
    clean_pass_rows = [row for row in evaluated if row.get("status") == "PASS_STAGE2_NO_ORDER_PROXY"]
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": _now(),
        "scope": "Stage2 no-order live-parity gate for broad NEW_STRATEGY replacement candidates.",
        "collection_path": str(collection_path.relative_to(ROOT)) if collection_path.exists() else str(collection_path),
        "execution_contracts_path": str(contracts_path.relative_to(ROOT)) if contracts_path.exists() else str(contracts_path),
        "execution_contract_ready_count": contracts_payload.get("contract_ready_count", 0),
        "execution_contract_blocked_count": contracts_payload.get("contract_blocked_count", 0),
        "evaluated_count": len(evaluated),
        "stage2_pass_count": len(pass_rows),
        "stage2_clean_pass_count": len(clean_pass_rows),
        "status_counts": dict(status_counts),
        "monitor_safety": monitor,
        "required_root_cause_axes": REQUIRED_ROOT_CAUSE_AXES,
        "supported_no_order_adapter_families": sorted(SUPPORTED_NO_ORDER_ADAPTER_FAMILIES),
        "top_stage2_candidates": evaluated,
        "paper_ready_after_stage2_count": len(clean_pass_rows),
        "live_ready_count": 0,
        "root_problem_fully_solved": False,
        "root_problem_verdict": (
            "STAGE2_CONTRACT_READY_FOR_SHADOW_FEED"
            if clean_pass_rows
            else "NOT_SOLVED_YET_STAGE2_BLOCKERS_REMAIN"
        ),
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: stage2 no-order gate only.",
        },
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY Stage2 live-parity gate {payload['run_id']}",
        "",
        f"- Evaluated: {payload['evaluated_count']}",
        f"- Stage2 pass incl warnings: {payload['stage2_pass_count']}",
        f"- Stage2 clean pass: {payload['stage2_clean_pass_count']}",
        f"- Paper-ready after Stage2: {payload['paper_ready_after_stage2_count']}",
        f"- Live-ready: {payload['live_ready_count']}",
        f"- Root problem fully solved: {payload['root_problem_fully_solved']}",
        f"- Verdict: {payload['root_problem_verdict']}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Required Root-Cause Axes",
    ]
    for axis in payload["required_root_cause_axes"]:
        lines.append(f"- {axis}")
    lines.extend(["", "## Candidates"])
    for row in payload["top_stage2_candidates"]:
        lines.extend(
            [
                f"- {row['status']} | {row['strategy_shape']} | {row['family']} | {row['symbol']} | stage={row['candidate_stage']}",
                f"  failed={', '.join(row['failed_checks']) or 'none'} warnings={', '.join(row['warning_checks']) or 'none'}",
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=80)
    parser.add_argument("--monitor-status", default=str(DEFAULT_MONITOR_STATUS))
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload(limit=args.limit, monitor_status=Path(args.monitor_status))
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_stage2_live_parity_{rid}.json"
    md_path = OUT / f"new_strategy_stage2_live_parity_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "evaluated_count": payload["evaluated_count"],
                "stage2_pass_count": payload["stage2_pass_count"],
                "stage2_clean_pass_count": payload["stage2_clean_pass_count"],
                "execution_contract_ready_count": payload["execution_contract_ready_count"],
                "paper_ready_after_stage2_count": payload["paper_ready_after_stage2_count"],
                "live_ready_count": payload["live_ready_count"],
                "root_problem_verdict": payload["root_problem_verdict"],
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
        f"evaluated={payload['evaluated_count']} stage2_pass={payload['stage2_pass_count']} "
        f"clean={payload['stage2_clean_pass_count']} live_ready=0 verdict={payload['root_problem_verdict']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
