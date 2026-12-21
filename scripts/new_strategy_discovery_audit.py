#!/usr/bin/env python3
"""Audit whether NEW_STRATEGY discovery is broad enough.

Research-only. Reads existing artifacts and writes a Markdown/JSON audit.
Never starts paper/live services and never places orders.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _latest_meta(name: str) -> dict[str, Any]:
    return _read_json(STATE_DIR / name)


def _latest_payload(meta_name: str) -> tuple[Path, dict[str, Any]]:
    meta = _latest_meta(meta_name)
    path = ROOT / str(meta["json"])
    return path, _read_json(path)


def _status(ok: bool, warn: bool = False) -> str:
    if ok:
        return "PASS"
    return "WARN" if warn else "FAIL"


def _source_artifacts() -> dict[str, Any]:
    patterns = {
        "cpu_max": "new_strategy_cpu_max_search_*.json",
        "continuous_frontier": "new_strategy_continuous_expansion_run_*.json",
        "funding_oi": "new_strategy_funding_oi_meta_coarse_scout_*.json",
        "microstructure": "new_strategy_microstructure_proxy_scout_*.json",
    }
    out: dict[str, Any] = {}
    for key, pattern in patterns.items():
        paths = [
            p
            for p in OUT.glob(pattern)
            if p.is_file() and "latest" not in p.name and "smoketest" not in p.name
        ]
        paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        out[key] = {
            "count": len(paths),
            "latest": str(paths[0].relative_to(ROOT)) if paths else None,
        }
    return out


def build_audit() -> dict[str, Any]:
    catalog_path, catalog = _latest_payload("family_candidate_catalog_latest.json")
    proxy_path, proxy = _latest_payload("proxy_pass_consolidated_latest.json")
    pipeline_path, pipeline = _latest_payload("latest.json")
    frontier = _latest_meta("frontier_state.json")

    family_reps = list(catalog.get("family_representatives") or [])
    proxy_shortlist = list(proxy.get("shortlist") or [])
    all_rows = list(catalog.get("all") or [])
    family_counts = Counter(str(r.get("family")) for r in all_rows)
    shape_counts = Counter(str(r.get("strategy_shape")) for r in all_rows)
    proxy_family_counts = Counter(str(r.get("family")) for r in proxy_shortlist)
    proxy_symbol_counts = Counter(str(r.get("symbol")) for r in proxy_shortlist)

    checks = []
    family_count = int(catalog.get("family_count") or 0)
    shape_count = int(catalog.get("strategy_shape_count") or 0)
    candidate_count = int(catalog.get("candidate_count") or 0)
    checks.append(
        {
            "name": "broad_family_count",
            "status": _status(family_count >= 30, warn=family_count >= 15),
            "detail": {"family_count": family_count, "target": ">=30"},
        }
    )
    checks.append(
        {
            "name": "strategy_shape_coverage",
            "status": _status(shape_count >= 5, warn=shape_count >= 4),
            "detail": {"strategy_shape_count": shape_count, "target": ">=5"},
        }
    )
    checks.append(
        {
            "name": "candidate_count",
            "status": _status(candidate_count >= 200, warn=candidate_count >= 100),
            "detail": {"candidate_count": candidate_count, "target": ">=200"},
        }
    )
    checks.append(
        {
            "name": "strict_proxy_not_final_due_concentration",
            "status": "WARN" if proxy.get("concentration_warnings") else "PASS",
            "detail": {
                "warnings": proxy.get("concentration_warnings"),
                "strict_family_counts": dict(proxy_family_counts),
                "strict_symbol_counts": dict(proxy_symbol_counts),
            },
        }
    )
    source_artifacts = _source_artifacts()
    checks.append(
        {
            "name": "source_diversity",
            "status": _status(
                source_artifacts["continuous_frontier"]["count"] >= 10
                and source_artifacts["funding_oi"]["count"] >= 1
                and source_artifacts["microstructure"]["count"] >= 1,
                warn=source_artifacts["continuous_frontier"]["count"] >= 5,
            ),
            "detail": source_artifacts,
        }
    )
    checks.append(
        {
            "name": "cpu_max_scope",
            "status": "WARN",
            "detail": {
                "reason": "CPU-max exhaustive runner currently covers 5 single-symbol families only; max cycle now skips fresh full CPU reruns and prioritizes repeated frontier cycles for strategy-family breadth.",
            },
        }
    )
    checks.append(
        {
            "name": "runtime_safety",
            "status": "PASS",
            "detail": {
                "no_live_trading_started": True,
                "no_paper_service_started": True,
                "no_orders_placed": True,
                "oracle_slot_decision": "NO_NEW_PAPER_SLOT",
            },
        }
    )

    status_counts = Counter(row["status"] for row in checks)
    verdict = "PASS_WITH_WARNINGS" if not status_counts.get("FAIL") else "FAIL"
    if status_counts.get("WARN", 0) >= 3:
        verdict = "NEEDS_CORRECTION"

    top_reps = []
    for row in family_reps[:25]:
        metrics = dict(row.get("summary_metrics") or {})
        top_reps.append(
            {
                "stage": row.get("candidate_stage"),
                "shape": row.get("strategy_shape"),
                "family": row.get("family"),
                "symbol": row.get("symbol"),
                "mean60": metrics.get("test60_mean_bps"),
                "n": metrics.get("test60_n"),
                "cost120": metrics.get("test120_mean_bps"),
                "mdd": metrics.get("test60_mdd_bps"),
                "failed_checks": row.get("failed_checks"),
            }
        )

    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "verdict": verdict,
        "status_counts": dict(status_counts),
        "catalog_path": str(catalog_path.relative_to(ROOT)),
        "proxy_path": str(proxy_path.relative_to(ROOT)),
        "pipeline_path": str(pipeline_path.relative_to(ROOT)),
        "catalog_summary": {
            "candidate_count": candidate_count,
            "family_count": family_count,
            "strategy_shape_count": shape_count,
            "stage_counts": catalog.get("stage_counts"),
            "shape_counts": catalog.get("shape_counts"),
        },
        "proxy_summary": {
            "unique_proxy_pass_count": proxy.get("unique_proxy_pass_count"),
            "shortlist_count": len(proxy_shortlist),
            "watchlist_count": len(proxy.get("watchlist") or []),
            "concentration_warnings": proxy.get("concentration_warnings"),
        },
        "pipeline_summary": {
            "candidate_count": pipeline.get("candidate_count"),
            "passed_proxy_gate_count": pipeline.get("passed_proxy_gate_count"),
            "live_ready_count": pipeline.get("live_ready_count"),
        },
        "frontier_next_cells": frontier.get("next_frontier_cells"),
        "family_counts_top": dict(family_counts.most_common(20)),
        "shape_counts": dict(shape_counts),
        "checks": checks,
        "top_family_representatives": top_reps,
        "required_corrections": [
            "Do not treat strict proxy-pass shortlist as final because it remains single-symbol/family concentrated.",
            "Use family candidate catalog as the primary report.",
            "After a fresh full CPU run, spend subsequent cycles on repeated frontier source generation rather than re-running the same 5-family CPU grid.",
            "Promote only after candidate-specific no-order runtime adapter dry-run, TP/SL lifecycle replay, restart/reentry replay, and open-order reconciliation replay.",
        ],
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY discovery audit {payload['run_id']}",
        "",
        f"- Verdict: {payload['verdict']}",
        f"- Catalog: {payload['catalog_path']}",
        f"- Proxy: {payload['proxy_path']}",
        f"- Pipeline: {payload['pipeline_path']}",
        f"- Catalog summary: {payload['catalog_summary']}",
        f"- Proxy summary: {payload['proxy_summary']}",
        "",
        "## Checks",
    ]
    for check in payload["checks"]:
        lines.append(f"- {check['status']} {check['name']}: {check['detail']}")
    lines.extend(["", "## Top Family Representatives"])
    for row in payload["top_family_representatives"]:
        lines.append(
            f"- {row['stage']} | {row['shape']} | {row['family']} | {row['symbol']} | "
            f"mean60={row['mean60']} n={row['n']} cost120={row['cost120']} mdd={row['mdd']} "
            f"failed={row['failed_checks']}"
        )
    lines.extend(["", "## Required Corrections"])
    for item in payload["required_corrections"]:
        lines.append(f"- {item}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    payload = build_audit()
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_discovery_audit_{rid}.json"
    md_path = OUT / f"new_strategy_discovery_audit_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    print(json_path)
    print(md_path)
    print(f"verdict={payload['verdict']} status_counts={payload['status_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
