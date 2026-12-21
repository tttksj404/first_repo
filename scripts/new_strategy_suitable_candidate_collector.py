#!/usr/bin/env python3
"""Maintain a rolling collection of suitable broad NEW_STRATEGY candidates.

Research-only. This collector is intentionally broader than the strict proxy
shortlist: it keeps distinct strategy families that are already proxy-passed
or close enough to repair, while preserving the live-parity blockers that must
be fixed before any paper/live consideration.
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
LATEST_PATH = STATE_DIR / "suitable_candidate_collection_latest.json"

KEEP_STAGES = {
    "PROXY_PASS",
    "NEAR_PASS_REPAIR",
    "LOW_SAMPLE_EDGE",
    "EDGE_PRESENT_BUT_UNSTABLE",
    "FRONTIER_EXPLORE",
}
STAGE_RANK = {
    "PROXY_PASS": 5,
    "NEAR_PASS_REPAIR": 4,
    "EDGE_PRESENT_BUT_UNSTABLE": 3,
    "LOW_SAMPLE_EDGE": 2,
    "FRONTIER_EXPLORE": 1,
}
SHAPE_BONUS = {
    "single_symbol": 0.0,
    "funding_oi_basis": 45.0,
    "microstructure_flow": 35.0,
    "cross_sectional": 40.0,
    "multi_asset_basket": 50.0,
    "pair_or_stat_arb": 50.0,
    "ensemble_or_meta": 30.0,
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_latest(meta_name: str) -> tuple[Path, dict[str, Any]]:
    meta = _read_json(STATE_DIR / meta_name)
    path = ROOT / str(meta["json"])
    return path, _read_json(path)


def _safe_float(value: Any, default: float = float("nan")) -> float:
    try:
        if value in (None, ""):
            return default
        out = float(value)
        return out if math.isfinite(out) else default
    except (TypeError, ValueError):
        return default


def _strategy_id(row: dict[str, Any]) -> str:
    return f"{row.get('strategy_shape')}|{row.get('family')}|{row.get('symbol')}"


def _candidate_id(row: dict[str, Any]) -> str:
    return f"{_strategy_id(row)}|{json.dumps(dict(row.get('params') or {}), sort_keys=True, separators=(',', ':'))}"


def _collection_score(row: dict[str, Any]) -> float:
    metrics = dict(row.get("summary_metrics") or {})
    stage = str(row.get("candidate_stage") or row.get("tier") or "FRONTIER_EXPLORE")
    score = 100.0 * STAGE_RANK.get(stage, 0)
    score += SHAPE_BONUS.get(str(row.get("strategy_shape")), 0.0)
    score += 0.35 * _safe_float(metrics.get("test60_mean_bps"), -250.0)
    score += 0.15 * _safe_float(metrics.get("test120_mean_bps"), -250.0)
    score += 0.02 * max(_safe_float(metrics.get("test60_mdd_bps"), -4000.0), -4000.0)
    score += 2.0 * min(_safe_float(row.get("occurrences"), 0.0), 10.0)
    if str(row.get("runtime_environment_status") or "").startswith("READY"):
        score += 30.0
    return round(score, 3)


def _frontier_collectable(row: dict[str, Any]) -> bool:
    metrics = dict(row.get("summary_metrics") or {})
    mean60 = _safe_float(metrics.get("test60_mean_bps"), -999.0)
    n60 = _safe_float(metrics.get("test60_n"), 0.0)
    shape = str(row.get("strategy_shape") or "")
    if mean60 <= 0:
        return False
    if n60 >= 10:
        return True
    return shape != "single_symbol" and n60 >= 5


def _source_rows(catalog: dict[str, Any], proxy: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    for row in list(catalog.get("family_representatives") or []):
        stage = str(row.get("candidate_stage") or "")
        if stage in KEEP_STAGES and (stage != "FRONTIER_EXPLORE" or _frontier_collectable(row)):
            item = dict(row)
            item["collection_source"] = "family_candidate_catalog"
            rows.append(item)

    for row in list(catalog.get("all") or []):
        stage = str(row.get("candidate_stage") or "")
        if stage in KEEP_STAGES and (stage != "FRONTIER_EXPLORE" or _frontier_collectable(row)):
            item = dict(row)
            item["collection_source"] = "family_candidate_catalog.all"
            rows.append(item)

    for key in ("diversified_shortlist", "shortlist", "watchlist", "diversity_frontier_not_proxy_passed"):
        for row in list(proxy.get(key) or []):
            item = dict(row)
            tier = str(item.get("tier") or "")
            if tier == "SHORTLIST_STRICT":
                item["candidate_stage"] = "PROXY_PASS"
            elif tier == "WATCHLIST_NEAR_PASS":
                item["candidate_stage"] = "NEAR_PASS_REPAIR"
            elif key == "diversity_frontier_not_proxy_passed":
                failed = list(item.get("failed_checks") or [])
                item["candidate_stage"] = "LOW_SAMPLE_EDGE" if "sample_size" in failed else "FRONTIER_EXPLORE"
            item["collection_source"] = f"proxy_consolidator.{key}"
            stage = str(item.get("candidate_stage") or "")
            if stage in KEEP_STAGES and (stage != "FRONTIER_EXPLORE" or _frontier_collectable(item)):
                rows.append(item)

    return rows


def _merge_rows(rows: list[dict[str, Any]], per_family: int, per_symbol: int, top: int) -> list[dict[str, Any]]:
    best_by_candidate: dict[str, dict[str, Any]] = {}
    for row in rows:
        row = dict(row)
        row["collection_score"] = _collection_score(row)
        key = _candidate_id(row)
        prev = best_by_candidate.get(key)
        if not prev or _safe_float(row.get("collection_score"), -9999) > _safe_float(prev.get("collection_score"), -9999):
            best_by_candidate[key] = row

    sorted_rows = sorted(best_by_candidate.values(), key=lambda r: _safe_float(r.get("collection_score"), -9999), reverse=True)
    family_counts: Counter[str] = Counter()
    symbol_counts: Counter[str] = Counter()
    strategy_seen: set[str] = set()
    selected: list[dict[str, Any]] = []

    def add(row: dict[str, Any], *, strict_caps: bool = True) -> bool:
        strategy = _strategy_id(row)
        family = str(row.get("family"))
        symbol = str(row.get("symbol"))
        if strategy in strategy_seen:
            return False
        if strict_caps and family_counts[family] >= per_family:
            return False
        if strict_caps and symbol_counts[symbol] >= per_symbol:
            return False
        selected.append(row)
        strategy_seen.add(strategy)
        family_counts[family] += 1
        symbol_counts[symbol] += 1
        return True

    stage_targets = {
        "PROXY_PASS": 12,
        "NEAR_PASS_REPAIR": 16,
        "EDGE_PRESENT_BUT_UNSTABLE": 8,
        "LOW_SAMPLE_EDGE": 16,
        "FRONTIER_EXPLORE": 24,
    }
    for stage, target in stage_targets.items():
        for row in [r for r in sorted_rows if str(r.get("candidate_stage")) == stage]:
            if len(selected) >= top:
                break
            if sum(1 for r in selected if str(r.get("candidate_stage")) == stage) >= target:
                break
            add(row, strict_caps=True)

    for row in sorted_rows:
        strategy = _strategy_id(row)
        if len(selected) >= top:
            break
        if strategy in strategy_seen:
            continue
        add(row, strict_caps=True)

    covered_shapes = {str(r.get("strategy_shape")) for r in selected}
    for row in sorted_rows:
        if len(selected) >= top:
            break
        shape = str(row.get("strategy_shape"))
        strategy = _strategy_id(row)
        if shape in covered_shapes or strategy in strategy_seen:
            continue
        add(row, strict_caps=False)
        covered_shapes.add(shape)
    return selected


def build_collection(top: int, per_family: int, per_symbol: int) -> dict[str, Any]:
    catalog_path, catalog = _read_latest("family_candidate_catalog_latest.json")
    proxy_path, proxy = _read_latest("proxy_pass_consolidated_latest.json")
    rows = _source_rows(catalog, proxy)
    selected = _merge_rows(rows, per_family=per_family, per_symbol=per_symbol, top=top)
    scored_rows = []
    seen_candidate: set[str] = set()
    for row in rows:
        item = dict(row)
        item["collection_score"] = _collection_score(item)
        key = _candidate_id(item)
        if key in seen_candidate:
            continue
        seen_candidate.add(key)
        scored_rows.append(item)
    scored_rows.sort(key=lambda r: _safe_float(r.get("collection_score"), -9999), reverse=True)
    stage_queues: dict[str, list[dict[str, Any]]] = {}
    for stage in ["PROXY_PASS", "NEAR_PASS_REPAIR", "EDGE_PRESENT_BUT_UNSTABLE", "LOW_SAMPLE_EDGE", "FRONTIER_EXPLORE"]:
        seen_strategy: set[str] = set()
        stage_rows: list[dict[str, Any]] = []
        for row in scored_rows:
            if str(row.get("candidate_stage")) != stage:
                continue
            strategy = _strategy_id(row)
            if strategy in seen_strategy:
                continue
            seen_strategy.add(strategy)
            stage_rows.append(row)
            if len(stage_rows) >= 24:
                break
        stage_queues[stage] = stage_rows
    stage_counts = Counter(str(r.get("candidate_stage")) for r in selected)
    shape_counts = Counter(str(r.get("strategy_shape")) for r in selected)
    family_counts = Counter(str(r.get("family")) for r in selected)
    symbol_counts = Counter(str(r.get("symbol")) for r in selected)
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": _now(),
        "scope": "Rolling collection of broad non-overlay NEW_STRATEGY candidates suitable for the user's replacement-search situation.",
        "suitability_policy": {
            "must_be_non_overlay": True,
            "must_not_be_g1167_variant": True,
                "collects_stages": sorted(KEEP_STAGES),
                "frontier_explore_filter": "keep only positive mean60 with sufficient sample proxy, to collect new shapes without filling the queue with noise",
            "strict_proxy_pass_is_not_required_for_collection": True,
            "dedupe_level": "strategy_shape|family|symbol; parameter variants are not counted as separate replacement strategies",
            "per_family_cap": per_family,
            "per_symbol_cap": per_symbol,
            "requires_before_paper_or_live": [
                "candidate-specific no-order runtime adapter dry-run",
                "TP/SL lifecycle replay",
                "restart duplicate-entry replay",
                "external-position/open-order reconciliation replay",
                "fresh independent broad source artifact",
            ],
        },
        "catalog_path": str(catalog_path.relative_to(ROOT)),
        "proxy_path": str(proxy_path.relative_to(ROOT)),
        "input_candidate_count": len(rows),
        "selected_count": len(selected),
        "stage_counts": dict(stage_counts),
        "shape_counts": dict(shape_counts),
        "family_counts": dict(family_counts),
        "symbol_counts": dict(symbol_counts),
        "selected": selected,
        "stage_queues": stage_queues,
        "stage_queue_counts": {stage: len(items) for stage, items in stage_queues.items()},
        "paper_live_ready": False,
        "oracle_slot_decision": "NO_NEW_PAPER_SLOT: collection only; strict runtime gates remain required.",
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
        },
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY suitable candidate collection {payload['run_id']}",
        "",
        f"- Selected: {payload['selected_count']} / input {payload['input_candidate_count']}",
        f"- Stages: {payload['stage_counts']}",
        f"- Stage queues: {payload['stage_queue_counts']}",
        f"- Shapes: {payload['shape_counts']}",
        f"- Paper/live ready: {payload['paper_live_ready']}",
        f"- Oracle: {payload['oracle_slot_decision']}",
        "",
        "## Policy",
    ]
    policy = dict(payload["suitability_policy"])
    for key, value in policy.items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Collected Candidates"])
    for row in payload["selected"]:
        metrics = dict(row.get("summary_metrics") or {})
        lines.extend(
            [
                f"- {row.get('candidate_stage')} | {row.get('strategy_shape')} | {row.get('family')} | {row.get('symbol')} | score={row.get('collection_score')}",
                f"  id={row.get('id')} source={row.get('collection_source')}",
                f"  mean60={metrics.get('test60_mean_bps')} n={metrics.get('test60_n')} cost120={metrics.get('test120_mean_bps')} mdd={metrics.get('test60_mdd_bps')}",
                f"  failed={', '.join(row.get('failed_checks') or row.get('blockers') or []) or 'none'}",
            ]
        )
    lines.extend(["", "## Stage Queues"])
    for stage, rows in dict(payload["stage_queues"]).items():
        lines.extend(["", f"### {stage}"])
        for row in rows:
            metrics = dict(row.get("summary_metrics") or {})
            lines.append(
                f"- {row.get('strategy_shape')} | {row.get('family')} | {row.get('symbol')} | "
                f"score={row.get('collection_score')} mean60={metrics.get('test60_mean_bps')} "
                f"n={metrics.get('test60_n')} failed={', '.join(row.get('failed_checks') or row.get('blockers') or []) or 'none'}"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top", type=int, default=120)
    parser.add_argument("--per-family", type=int, default=10)
    parser.add_argument("--per-symbol", type=int, default=20)
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_collection(top=args.top, per_family=args.per_family, per_symbol=args.per_symbol)
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_suitable_candidate_collection_{rid}.json"
    md_path = OUT / f"new_strategy_suitable_candidate_collection_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "selected_count": payload["selected_count"],
                "stage_counts": payload["stage_counts"],
                "stage_queue_counts": payload["stage_queue_counts"],
                "shape_counts": payload["shape_counts"],
                "paper_live_ready": payload["paper_live_ready"],
                "oracle_slot_decision": payload["oracle_slot_decision"],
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
        f"selected={payload['selected_count']} stages={payload['stage_counts']} "
        f"shapes={payload['shape_counts']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
