#!/usr/bin/env python3
"""Build a broad multi-strategy candidate catalog from live-parity artifacts.

Research-only. This script reads existing NEW_STRATEGY live-parity pipeline
artifacts and writes a family-diverse candidate report. It never starts paper
or live services and never places orders.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
LATEST_PATH = STATE_DIR / "family_candidate_catalog_latest.json"


def _safe_float(value: Any, default: float = float("nan")) -> float:
    try:
        if value in (None, ""):
            return default
        out = float(value)
        return out if math.isfinite(out) else default
    except (TypeError, ValueError):
        return default


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _artifact_paths(limit: int) -> list[Path]:
    paths = [p for p in OUT.glob("new_strategy_broad_live_parity_pipeline_*.json") if p.is_file()]
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return paths[:limit]


def _gate(row: dict[str, Any]) -> dict[str, Any]:
    return dict(row.get("live_parity_gate") or {})


def _metrics(row: dict[str, Any]) -> dict[str, Any]:
    return dict(_gate(row).get("summary_metrics") or {})


def _is_non_overlay(row: dict[str, Any]) -> bool:
    haystack = " ".join(
        [
            str(row.get("id") or ""),
            str(row.get("family") or ""),
            str(row.get("symbol") or ""),
            str(row.get("source") or ""),
            json.dumps(dict(row.get("params") or {}), sort_keys=True),
        ]
    ).lower()
    return "g1167" not in haystack and "overlay" not in haystack


def _strategy_shape(row: dict[str, Any]) -> str:
    family = str(row.get("family") or "").lower()
    symbol = str(row.get("symbol") or "").upper()
    params = dict(row.get("params") or {})
    if symbol == "BASKET" or isinstance(params.get("universe"), list):
        return "multi_asset_basket"
    if "-" in symbol or "pair" in family:
        return "pair_or_stat_arb"
    if "cross_sectional" in family or "rotation" in family or "dispersion" in family:
        return "cross_sectional"
    if "ensemble" in family or "meta" in family:
        return "ensemble_or_meta"
    if any(marker in family for marker in ("funding", "oi", "basis")):
        return "funding_oi_basis"
    if any(marker in family for marker in ("micro", "depth", "spread", "absorption", "liquidation")):
        return "microstructure_flow"
    return "single_symbol"


def _candidate_key(row: dict[str, Any]) -> str:
    params = json.dumps(dict(row.get("params") or {}), sort_keys=True, separators=(",", ":"))
    return f"{row.get('family')}|{row.get('symbol')}|{params}"


def _family_key(row: dict[str, Any]) -> str:
    return str(row.get("family") or "")


def _failed_checks(row: dict[str, Any]) -> list[str]:
    return [str(x) for x in _gate(row).get("failed_checks") or []]


def _candidate_stage(row: dict[str, Any]) -> str:
    failed = _failed_checks(row)
    m = _metrics(row)
    if bool(_gate(row).get("passed")):
        return "PROXY_PASS"
    if "sample_size" in failed and _safe_float(m.get("test60_mean_bps"), -999) > 0:
        return "LOW_SAMPLE_EDGE"
    if len(failed) <= 2 and _safe_float(m.get("test60_mean_bps"), -999) > 0:
        return "NEAR_PASS_REPAIR"
    if (
        _safe_float(m.get("test60_mean_bps"), -999) > 0
        and _safe_float(m.get("test120_mean_bps"), -999) > 0
        and _safe_float(m.get("test60_n"), 0) >= 15
    ):
        return "EDGE_PRESENT_BUT_UNSTABLE"
    return "FRONTIER_EXPLORE"


def _score(row: dict[str, Any], occurrences: int) -> float:
    m = _metrics(row)
    score = _safe_float(row.get("score"), 0.0)
    stage_bonus = {
        "PROXY_PASS": 500.0,
        "NEAR_PASS_REPAIR": 220.0,
        "LOW_SAMPLE_EDGE": 120.0,
        "EDGE_PRESENT_BUT_UNSTABLE": 90.0,
        "FRONTIER_EXPLORE": 0.0,
    }[_candidate_stage(row)]
    score += stage_bonus
    score += min(occurrences, 8) * 5.0
    score += 0.25 * _safe_float(m.get("test60_mean_bps"), -250.0)
    score += 0.10 * _safe_float(m.get("test120_mean_bps"), -250.0)
    score += 0.01 * max(_safe_float(m.get("test60_mdd_bps"), -4000.0), -4000.0)
    if _strategy_shape(row) != "single_symbol":
        score += 75.0
    return round(score, 3)


def _row(latest: dict[str, Any], *, occurrences: int, source_paths: list[str]) -> dict[str, Any]:
    m = _metrics(latest)
    return {
        "id": latest.get("id"),
        "family": latest.get("family"),
        "symbol": latest.get("symbol"),
        "strategy_shape": _strategy_shape(latest),
        "candidate_stage": _candidate_stage(latest),
        "params": dict(latest.get("params") or {}),
        "score": _score(latest, occurrences),
        "pipeline_score": latest.get("score"),
        "occurrences": occurrences,
        "source_paths": source_paths,
        "gate_status": _gate(latest).get("status"),
        "runtime_environment_status": _gate(latest).get("runtime_environment_status"),
        "failed_checks": _failed_checks(latest),
        "summary_metrics": m,
        "repair_focus": _repair_focus(_failed_checks(latest)),
    }


def _repair_focus(failed: list[str]) -> list[str]:
    mapping = {
        "sample_size": "sample/entry-frequency expansion",
        "edge_after_realistic_cost": "entry edge or fee/slippage sensitivity",
        "high_cost_stress": "120bps cost robustness",
        "drawdown_guard": "risk sizing/stop/regime filter",
        "segment_robustness": "walk-forward segment stability",
        "latency_stress_15m_30m": "latency/live-fill timing parity",
        "intrabar_adverse_excursion": "MAE/TP-SL path risk",
    }
    return [mapping.get(x, x) for x in failed]


def build_catalog(limit_files: int, per_family: int) -> dict[str, Any]:
    artifacts = _artifact_paths(limit_files)
    grouped: dict[str, dict[str, Any]] = {}
    for path in reversed(artifacts):
        payload = _read_json(path)
        if not payload:
            continue
        for row in list(payload.get("all_candidates") or []):
            if not isinstance(row, dict) or not _is_non_overlay(row):
                continue
            key = _candidate_key(row)
            item = grouped.setdefault(
                key,
                {
                    "latest": row,
                    "occurrences": 0,
                    "source_paths": set(),
                },
            )
            item["latest"] = row
            item["occurrences"] += 1
            item["source_paths"].add(str(row.get("source_path") or row.get("source") or path))

    rows = [
        _row(dict(item["latest"]), occurrences=int(item["occurrences"]), source_paths=sorted(item["source_paths"]))
        for item in grouped.values()
    ]
    rows.sort(key=lambda r: _safe_float(r.get("score"), -99999), reverse=True)

    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_family[_family_key(row)].append(row)

    family_representatives: list[dict[str, Any]] = []
    for family, members in by_family.items():
        members = sorted(members, key=lambda r: _safe_float(r.get("score"), -99999), reverse=True)
        for member in members[:per_family]:
            family_representatives.append(member)
    family_representatives.sort(key=lambda r: _safe_float(r.get("score"), -99999), reverse=True)

    shape_representatives: list[dict[str, Any]] = []
    seen_shape: set[str] = set()
    for row in rows:
        shape = str(row.get("strategy_shape"))
        if shape in seen_shape:
            continue
        seen_shape.add(shape)
        shape_representatives.append(row)

    stage_counts = Counter(str(r.get("candidate_stage")) for r in rows)
    family_counts = Counter(str(r.get("family")) for r in rows)
    shape_counts = Counter(str(r.get("strategy_shape")) for r in rows)
    symbol_counts = Counter(str(r.get("symbol")) for r in rows)

    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "Broad family-diverse NEW_STRATEGY candidate catalog, not a proxy-pass-only shortlist.",
        "source_artifact_count": len(artifacts),
        "candidate_count": len(rows),
        "family_count": len(family_counts),
        "strategy_shape_count": len(shape_counts),
        "stage_counts": dict(stage_counts),
        "family_counts": dict(family_counts),
        "shape_counts": dict(shape_counts),
        "symbol_counts": dict(symbol_counts),
        "family_representatives": family_representatives,
        "shape_representatives": shape_representatives,
        "all": rows,
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: catalog/report only.",
        },
        "next_action": [
            "Run focused expansion on families with EDGE_PRESENT_BUT_UNSTABLE or NEAR_PASS_REPAIR.",
            "Keep proxy-pass and live-runtime gates separate from broad candidate discovery.",
            "Do not treat parameter variants within one family/symbol as multiple replacement strategies.",
        ],
    }


def _format_row(row: dict[str, Any]) -> list[str]:
    m = row["summary_metrics"]
    return [
        f"- {row['family']} | {row['symbol']} | shape={row['strategy_shape']} | stage={row['candidate_stage']} | score={row['score']}",
        f"  id={row['id']} params={row['params']}",
        f"  mean60={m.get('test60_mean_bps')} median60={m.get('test60_median_bps')} n={m.get('test60_n')} cost120={m.get('test120_mean_bps')} mdd={m.get('test60_mdd_bps')}",
        f"  failed={', '.join(row['failed_checks']) or 'none'}",
        f"  repair_focus={', '.join(row['repair_focus']) or 'none'}",
    ]


def write_markdown(payload: dict[str, Any], path: Path, top: int) -> None:
    lines = [
        f"# NEW_STRATEGY family candidate catalog {payload['run_id']}",
        "",
        f"- Source artifacts: {payload['source_artifact_count']}",
        f"- Candidates: {payload['candidate_count']}",
        f"- Families: {payload['family_count']}",
        f"- Strategy shapes: {payload['strategy_shape_count']}",
        f"- Stage counts: {payload['stage_counts']}",
        f"- Shape counts: {payload['shape_counts']}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Strategy Family Representatives",
    ]
    for row in payload["family_representatives"][:top]:
        lines.extend(_format_row(row))
    lines.extend(["", "## Shape Representatives"])
    for row in payload["shape_representatives"]:
        lines.extend(_format_row(row))
    lines.extend(["", "## Next Action"])
    for item in payload["next_action"]:
        lines.append(f"- {item}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-files", type=int, default=50)
    parser.add_argument("--per-family", type=int, default=1)
    parser.add_argument("--top", type=int, default=60)
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_catalog(args.limit_files, args.per_family)
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_family_candidate_catalog_{rid}.json"
    md_path = OUT / f"new_strategy_family_candidate_catalog_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path, args.top)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "candidate_count": payload["candidate_count"],
                "family_count": payload["family_count"],
                "strategy_shape_count": payload["strategy_shape_count"],
                "stage_counts": payload["stage_counts"],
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
        f"candidates={payload['candidate_count']} families={payload['family_count']} "
        f"shapes={payload['strategy_shape_count']} stages={payload['stage_counts']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
