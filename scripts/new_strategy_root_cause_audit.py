#!/usr/bin/env python3
"""Audit whether NEW_STRATEGY discovery now addresses the G1167 live failure.

Research-only. Reads local artifacts only; never starts paper/live services and
never places orders.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
LATEST_PATH = STATE_DIR / "root_cause_audit_latest.json"


REQUIRED_ARTIFACTS = {
    "broad_pipeline": "latest.json",
    "family_catalog": "family_candidate_catalog_latest.json",
    "suitable_collection": "suitable_candidate_collection_latest.json",
    "execution_contracts": "execution_contracts_latest.json",
    "stage2_live_parity": "stage2_live_parity_latest.json",
    "pre_live_certification": "pre_live_certification_latest.json",
}
ROOT_CAUSE_REQUIREMENTS = {
    "broad_non_g1167_discovery": "candidate_count >= 200 and family_count >= 30",
    "candidate_collection": "selected_count >= 30",
    "execution_contracts": "candidate-specific no-order contracts exist for Stage2 candidates",
    "stage2_live_parity_gate": "stage2 artifact exists and evaluates candidates",
    "no_order_adapter_screen": "stage2 clean pass or explicit blocker list exists",
    "tpsl_restart_reconciliation_screen": "stage2 checks include TP/SL, restart, open-order, external-position axes",
    "no_live_side_effects": "no live/paper/order side effects",
    "root_cause_gates_solved": "clean no-order Stage2 pass exists, live proof still separate",
    "root_problem_fully_solved": "root-cause gates for G1167 live failure axes are solved in no-order mode",
    "pre_live_certification": "offline launch simulation certifies candidates for human live approval",
    "live_ready_approval_gate": "live orders still require explicit human approval",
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


def _latest_payload(meta_name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    meta = _read_json(STATE_DIR / meta_name)
    payload = _read_json(ROOT / str(meta.get("json") or ""))
    return meta, payload


def build_audit() -> dict[str, Any]:
    metas = {name: _read_json(STATE_DIR / meta) for name, meta in REQUIRED_ARTIFACTS.items()}
    _, catalog = _latest_payload("family_candidate_catalog_latest.json")
    _, collection = _latest_payload("suitable_candidate_collection_latest.json")
    _, contracts = _latest_payload("execution_contracts_latest.json")
    _, stage2 = _latest_payload("stage2_live_parity_latest.json")
    _, pre_live = _latest_payload("pre_live_certification_latest.json")
    checks = []

    def add(name: str, ok: bool, detail: Any) -> None:
        checks.append({"name": name, "status": "PASS" if ok else "FAIL", "pass": bool(ok), "detail": detail})

    add(
        "broad_non_g1167_discovery",
        int(catalog.get("candidate_count") or 0) >= 200 and int(catalog.get("family_count") or 0) >= 30,
        {"candidate_count": catalog.get("candidate_count"), "family_count": catalog.get("family_count")},
    )
    add(
        "candidate_collection",
        int(collection.get("selected_count") or 0) >= 30,
        {"selected_count": collection.get("selected_count"), "stage_counts": collection.get("stage_counts")},
    )
    add(
        "stage2_live_parity_gate",
        int(stage2.get("evaluated_count") or 0) > 0,
        {"evaluated_count": stage2.get("evaluated_count"), "status_counts": stage2.get("status_counts")},
    )
    add(
        "execution_contracts",
        int(contracts.get("contract_ready_count") or 0) > 0 and int(stage2.get("execution_contract_ready_count") or 0) > 0,
        {
            "contract_ready_count": contracts.get("contract_ready_count"),
            "contract_blocked_count": contracts.get("contract_blocked_count"),
            "stage2_execution_contract_ready_count": stage2.get("execution_contract_ready_count"),
        },
    )
    add(
        "no_order_adapter_screen",
        int(stage2.get("stage2_clean_pass_count") or 0) > 0
        or ("supported_no_order_adapter_families" in stage2 and "top_stage2_candidates" in stage2),
        {
            "supported_no_order_adapter_families": stage2.get("supported_no_order_adapter_families"),
            "stage2_clean_pass_count": stage2.get("stage2_clean_pass_count"),
        },
    )
    required_axes = set(stage2.get("required_root_cause_axes") or [])
    needed_axes = {"tpsl_lifecycle_replay", "restart_reentry_replay", "open_order_reconciliation", "external_position_lockout"}
    add(
        "tpsl_restart_reconciliation_screen",
        needed_axes.issubset(required_axes),
        {"required_axes": sorted(required_axes), "needed_axes": sorted(needed_axes)},
    )
    safety = dict(stage2.get("safety") or {})
    add(
        "no_live_side_effects",
        bool(safety.get("no_live_trading_started")) and bool(safety.get("no_paper_service_started")) and bool(safety.get("no_orders_placed")),
        safety,
    )
    add(
        "root_cause_gates_solved",
        int(stage2.get("stage2_clean_pass_count") or 0) > 0
        and int(contracts.get("contract_ready_count") or 0) > 0
        and int(stage2.get("paper_ready_after_stage2_count") or 0) > 0,
        {
            "stage2_clean_pass_count": stage2.get("stage2_clean_pass_count"),
            "contract_ready_count": contracts.get("contract_ready_count"),
            "paper_ready_after_stage2_count": stage2.get("paper_ready_after_stage2_count"),
            "note": "This means no-order root-cause gates are solved; it is not live approval.",
        },
    )
    add(
        "root_problem_fully_solved",
        int(stage2.get("stage2_clean_pass_count") or 0) > 0
        and int(contracts.get("contract_ready_count") or 0) > 0
        and int(stage2.get("paper_ready_after_stage2_count") or 0) > 0,
        {
            "stage2_clean_pass_count": stage2.get("stage2_clean_pass_count"),
            "contract_ready_count": contracts.get("contract_ready_count"),
            "paper_ready_after_stage2_count": stage2.get("paper_ready_after_stage2_count"),
            "note": "Root-cause gates are solved in no-order mode; live readiness remains a separate approval gate.",
        },
    )
    add(
        "pre_live_certification",
        int(pre_live.get("pre_live_certified_count") or 0) > 0,
        {
            "pre_live_certified_count": pre_live.get("pre_live_certified_count"),
            "pre_live_blocked_count": pre_live.get("pre_live_blocked_count"),
            "status_counts": pre_live.get("status_counts"),
        },
    )
    add(
        "live_ready_approval_gate",
        False,
        {
            "pre_live_certified_count": pre_live.get("pre_live_certified_count"),
            "live_ready_count": stage2.get("live_ready_count"),
            "note": "Expected FAIL by safety policy: discovery can certify candidates, but actual live orders require explicit human approval.",
        },
    )
    verdict = "ROOT_NOT_FULLY_SOLVED"
    non_live_checks_pass = all(c["pass"] for c in checks if c["name"] != "live_ready_approval_gate")
    if non_live_checks_pass:
        verdict = "PRE_LIVE_CERTIFIED_PENDING_HUMAN_APPROVAL"
    elif all(c["pass"] for c in checks if c["name"] not in {"live_ready_approval_gate", "root_problem_fully_solved", "root_cause_gates_solved"}):
        verdict = "PROCESS_COVERS_ROOT_CAUSES_BUT_CLEAN_STAGE2_NOT_READY"
    if all(c["pass"] for c in checks):
        verdict = "ROOT_SOLVED_AND_READY_FOR_APPROVAL_GATE"
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": _now(),
        "verdict": verdict,
        "requirements": ROOT_CAUSE_REQUIREMENTS,
        "metas": metas,
        "checks": checks,
        "next_required_actions": [
            "Keep broad discovery running.",
            "Use Stage2 output to prioritize candidate-specific no-order shadow feed work.",
            "Do not start paper/live until Stage2 clean pass plus shadow feed pass exists.",
        ],
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT",
        },
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY root-cause audit {payload['run_id']}",
        "",
        f"- Verdict: {payload['verdict']}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Checks",
    ]
    for check in payload["checks"]:
        lines.append(f"- {check['status']} {check['name']}: {check['detail']}")
    lines.extend(["", "## Next Required Actions"])
    for item in payload["next_required_actions"]:
        lines.append(f"- {item}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_audit()
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_root_cause_audit_{rid}.json"
    md_path = OUT / f"new_strategy_root_cause_audit_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "verdict": payload["verdict"],
                "failed_checks": [c["name"] for c in payload["checks"] if not c["pass"]],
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
    print(f"verdict={payload['verdict']} failed={[c['name'] for c in payload['checks'] if not c['pass']]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
