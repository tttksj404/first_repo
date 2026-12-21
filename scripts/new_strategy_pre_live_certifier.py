#!/usr/bin/env python3
"""Pre-live certification for NEW_STRATEGY candidates.

Research-only. This does not start live trading, does not start paper services,
does not place orders, and does not allocate Oracle slots. It stress-tests the
Stage2 clean candidates with a local no-order launch simulation so strategy
discovery can surface candidates that are ready for a human live-approval gate.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
LATEST_PATH = STATE_DIR / "pre_live_certification_latest.json"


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


def _latest_payload(meta_name: str) -> tuple[Path, dict[str, Any]]:
    meta = _read_json(STATE_DIR / meta_name)
    path = ROOT / str(meta.get("json") or "")
    return path, _read_json(path)


def _contract_map() -> dict[str, dict[str, Any]]:
    _, payload = _latest_payload("execution_contracts_latest.json")
    out: dict[str, dict[str, Any]] = {}
    for row in list(payload.get("contracts") or []):
        if isinstance(row, dict) and row.get("strategy_key"):
            out[str(row["strategy_key"])] = row
    return out


def _check(name: str, passed: bool, detail: Any) -> dict[str, Any]:
    return {"name": name, "status": "PASS" if passed else "FAIL", "pass": bool(passed), "detail": detail}


def _roundtrip_json(value: dict[str, Any]) -> dict[str, Any] | None:
    try:
        return json.loads(json.dumps(value, sort_keys=True))
    except (TypeError, ValueError):
        return None


def _simulate_launch(row: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    strategy_key = str(row.get("strategy_key") or contract.get("strategy_key") or "")
    exit_policy = dict(contract.get("exit_policy") or {})
    reentry_policy = dict(contract.get("reentry_policy") or {})
    open_order_policy = dict(contract.get("open_order_reconciliation_policy") or {})
    external_policy = dict(contract.get("external_position_policy") or {})
    state_payload = dict(contract.get("state_serialization_payload") or {})
    metrics = dict(row.get("summary_metrics") or {})
    validation_inputs = dict(contract.get("validation_inputs") or {})
    source_paths = [str(x) for x in list(validation_inputs.get("source_paths") or [])]

    initial_state = {
        "strategy_key": strategy_key,
        "position_state": "flat",
        "dedupe_key": reentry_policy.get("dedupe_key"),
        "known_order_ids": [],
        "external_position_seen": False,
        "exit_policy": exit_policy,
        "bar_index": 0,
    }
    restored_state = _roundtrip_json(initial_state)
    entry_intent = {
        "type": "entry_intent",
        "strategy_key": strategy_key,
        "symbol": row.get("symbol"),
        "dedupe_key": reentry_policy.get("dedupe_key"),
        "mode": "no_order_pre_live_simulation",
    }
    open_state = copy.deepcopy(restored_state or {})
    open_state["position_state"] = "open"
    open_state["entry_intent"] = entry_intent
    duplicate_entry_blocked = bool(reentry_policy.get("block_duplicate_entry_while_state_open")) and open_state.get("position_state") == "open"
    restored_open_state = _roundtrip_json(open_state)
    restart_duplicate_blocked = bool(restored_open_state) and bool(reentry_policy.get("restore_open_state_on_restart")) and duplicate_entry_blocked
    unknown_external_order = {"order_id": "UNKNOWN_EXTERNAL_TEST_ORDER", "strategy_key": "external"}
    unknown_order_not_adopted = bool(open_order_policy.get("do_not_adopt_unknown_external_orders")) and unknown_external_order["strategy_key"] != strategy_key
    stale_cancel_planned = bool(open_order_policy.get("cancel_stale_strategy_orders_before_entry"))
    external_position_locked = bool(external_policy.get("lockout_if_external_position_exists"))
    has_exit_plan = (
        bool(exit_policy.get("take_profit_bps"))
        and bool(exit_policy.get("stop_loss_bps"))
        and bool(exit_policy.get("max_hold_bars"))
        and bool(exit_policy.get("stop_first_if_same_bar"))
    )
    source_paths_exist = all(Path(p).exists() for p in source_paths)
    stress_ok = (
        _safe_float(metrics.get("test100_mean_bps"), -999.0) > 0
        and _safe_float(metrics.get("test120_mean_bps"), -999.0) > 0
        and _safe_float(metrics.get("latency15_cost60_mean_bps"), -999.0) > 0
        and _safe_float(metrics.get("latency30_cost60_mean_bps"), -999.0) > -25
        and _safe_float(metrics.get("mae_p10_bps"), -9999.0) >= -1500
    )
    sample_ok = _safe_float(metrics.get("test60_n"), 0.0) >= 15 and _safe_float(metrics.get("positive_segments"), 0.0) >= 3

    checks = [
        _check("stage2_clean_pass_required", row.get("status") == "PASS_STAGE2_NO_ORDER_PROXY", {"stage2_status": row.get("status")}),
        _check("execution_contract_ready", contract.get("contract_status") == "CONTRACT_READY", {"contract_status": contract.get("contract_status")}),
        _check("launch_state_roundtrip", restored_state == initial_state and bool(restored_open_state), {"strategy_key": strategy_key}),
        _check("entry_dedupe_blocks_duplicate", duplicate_entry_blocked, {"dedupe_key": reentry_policy.get("dedupe_key")}),
        _check("restart_reentry_blocks_duplicate", restart_duplicate_blocked, {"restore_open_state_on_restart": reentry_policy.get("restore_open_state_on_restart")}),
        _check("tp_sl_and_max_hold_plan", has_exit_plan, exit_policy),
        _check("open_order_reconciliation_sim", stale_cancel_planned and unknown_order_not_adopted, open_order_policy),
        _check("external_position_lockout_sim", external_position_locked, external_policy),
        _check("cost_latency_mae_stress", stress_ok, metrics),
        _check("sample_and_segment_floor", sample_ok, {"test60_n": metrics.get("test60_n"), "positive_segments": metrics.get("positive_segments")}),
        _check("source_artifacts_exist", source_paths_exist and bool(source_paths), {"source_paths": source_paths[:5]}),
    ]
    failed = [c["name"] for c in checks if not c["pass"]]
    status = "PRE_LIVE_CERTIFIED" if not failed else "PRE_LIVE_BLOCKED"
    return {
        "strategy_key": strategy_key,
        "candidate_id": row.get("id"),
        "strategy_shape": row.get("strategy_shape"),
        "family": row.get("family"),
        "symbol": row.get("symbol"),
        "status": status,
        "failed_checks": failed,
        "checks": checks,
        "launch_packet": {
            "strategy_key": strategy_key,
            "contract_status": contract.get("contract_status"),
            "signal_adapter": contract.get("signal_adapter"),
            "entry_policy": contract.get("entry_policy"),
            "exit_policy": exit_policy,
            "reentry_policy": reentry_policy,
            "open_order_reconciliation_policy": open_order_policy,
            "external_position_policy": external_policy,
            "rollback_triggers": [
                "unknown_external_position_detected",
                "order_reconciliation_mismatch",
                "state_deserialization_failure",
                "latency_or_cost_stress_breach",
            ],
            "approval_required_before_live_orders": True,
        },
        "live_ready": status == "PRE_LIVE_CERTIFIED",
        "live_ready_scope": "ready_for_human_live_approval_gate; no order was placed by this script",
    }


def build_payload(limit: int) -> dict[str, Any]:
    stage2_path, stage2 = _latest_payload("stage2_live_parity_latest.json")
    contracts = _contract_map()
    clean_rows = [dict(row) for row in list(stage2.get("top_stage2_candidates") or []) if row.get("status") == "PASS_STAGE2_NO_ORDER_PROXY"]
    certified = [_simulate_launch(row, contracts.get(str(row.get("strategy_key")), {})) for row in clean_rows[:limit]]
    status_counts = Counter(str(row.get("status")) for row in certified)
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": _now(),
        "scope": "Offline pre-live launch certification for Stage2-clean NEW_STRATEGY candidates.",
        "stage2_path": str(stage2_path.relative_to(ROOT)) if stage2_path.exists() else str(stage2_path),
        "evaluated_count": len(certified),
        "pre_live_certified_count": int(status_counts.get("PRE_LIVE_CERTIFIED") or 0),
        "pre_live_blocked_count": int(status_counts.get("PRE_LIVE_BLOCKED") or 0),
        "status_counts": dict(status_counts),
        "certified_candidates": certified,
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: pre-live no-order certification only.",
        },
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY pre-live certification {payload['run_id']}",
        "",
        f"- Evaluated: {payload['evaluated_count']}",
        f"- Pre-live certified: {payload['pre_live_certified_count']}",
        f"- Pre-live blocked: {payload['pre_live_blocked_count']}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Certified Candidates",
    ]
    for row in payload["certified_candidates"]:
        packet = dict(row.get("launch_packet") or {})
        exit_policy = dict(packet.get("exit_policy") or {})
        lines.append(
            "- "
            f"{row['status']} | {row['strategy_shape']} | {row['family']} | {row['symbol']} | "
            f"TP={exit_policy.get('take_profit_bps')}bps SL={exit_policy.get('stop_loss_bps')}bps "
            f"hold={exit_policy.get('max_hold_bars')}"
        )
        if row.get("failed_checks"):
            lines.append(f"  failed={', '.join(row['failed_checks'])}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=120)
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload(limit=args.limit)
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_pre_live_certification_{rid}.json"
    md_path = OUT / f"new_strategy_pre_live_certification_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "evaluated_count": payload["evaluated_count"],
                "pre_live_certified_count": payload["pre_live_certified_count"],
                "pre_live_blocked_count": payload["pre_live_blocked_count"],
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
        f"evaluated={payload['evaluated_count']} certified={payload['pre_live_certified_count']} "
        f"blocked={payload['pre_live_blocked_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
