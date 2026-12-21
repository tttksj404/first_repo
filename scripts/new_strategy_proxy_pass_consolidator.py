#!/usr/bin/env python3
"""Consolidate NEW_STRATEGY proxy-pass candidates into a stricter shortlist.

Research-only. This script only reads prior broad live-parity pipeline JSON
artifacts and writes consolidated Markdown/JSON. It never starts paper/live
services and never places orders.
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
LATEST_PATH = STATE_DIR / "proxy_pass_consolidated_latest.json"


def _safe_float(value: Any, default: float = float("nan")) -> float:
    try:
        if value in (None, ""):
            return default
        out = float(value)
        return out if math.isfinite(out) else default
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    out = _safe_float(value, float(default))
    return int(out) if math.isfinite(out) else default


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _artifact_paths(limit: int) -> list[Path]:
    paths = list(OUT.glob("new_strategy_broad_live_parity_pipeline_*.json"))
    paths = [p for p in paths if p.is_file()]
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return paths[:limit]


def _candidate_key(row: dict[str, Any]) -> str:
    params = json.dumps(dict(row.get("params") or {}), sort_keys=True, separators=(",", ":"))
    return f"{row.get('family')}|{row.get('symbol')}|{params}"


def _metrics(row: dict[str, Any]) -> dict[str, Any]:
    return dict(dict(row.get("live_parity_gate") or {}).get("summary_metrics") or {})


def _runtime_status(row: dict[str, Any]) -> str:
    return str(dict(row.get("live_parity_gate") or {}).get("runtime_environment_status") or "UNKNOWN")


def _gate_status(row: dict[str, Any]) -> str:
    return str(dict(row.get("live_parity_gate") or {}).get("status") or "UNKNOWN")


def _is_non_overlay(row: dict[str, Any]) -> bool:
    haystack = " ".join(
        [
            str(row.get("id") or ""),
            str(row.get("family") or ""),
            str(row.get("symbol") or ""),
            json.dumps(dict(row.get("params") or {}), sort_keys=True),
            str(row.get("source") or ""),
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


def _cluster_key(row: dict[str, Any]) -> str:
    return f"{_strategy_shape(row)}|{row.get('family')}|{row.get('symbol')}"


def _counts(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    return {
        "by_family": dict(Counter(str(r.get("family")) for r in rows)),
        "by_symbol": dict(Counter(str(r.get("symbol")) for r in rows)),
        "by_strategy_shape": dict(Counter(str(r.get("strategy_shape")) for r in rows)),
    }


def _score(row: dict[str, Any], occurrences: int, independent_sources: int) -> float:
    m = _metrics(row)
    n = _safe_float(m.get("test60_n"), 0)
    mdd = _safe_float(m.get("test60_mdd_bps"), -9999)
    score = _safe_float(row.get("score"), 0)
    score += min(occurrences, 10) * 2.0
    score += min(independent_sources, 4) * 8.0
    if n >= 30:
        score += 20
    elif n < 20:
        score -= 35
    if mdd < -1000:
        score -= min(80, abs(mdd + 1000) * 0.06)
    if _safe_float(m.get("test120_mean_bps"), -999) < 50:
        score -= 20
    return round(score, 3)


def _classification(row: dict[str, Any]) -> tuple[str, list[str]]:
    gate = dict(row.get("live_parity_gate") or {})
    m = _metrics(row)
    blockers: list[str] = []
    if not bool(gate.get("passed")):
        blockers.append("proxy_gate_not_passed")
    if _safe_int(m.get("test60_n")) < 20:
        blockers.append("test60_n_lt_20")
    if _safe_float(m.get("test60_mean_bps"), -999) < 80:
        blockers.append("test60_mean_lt_80bps")
    if _safe_float(m.get("test60_median_bps"), -999) <= 0:
        blockers.append("test60_median_not_positive")
    if _safe_float(m.get("test100_mean_bps"), -999) <= 50:
        blockers.append("test100_mean_lte_50bps")
    if _safe_float(m.get("test120_mean_bps"), -999) <= 40:
        blockers.append("test120_mean_lte_40bps")
    if _safe_float(m.get("test60_mdd_bps"), -9999) < -1000:
        blockers.append("mdd_lt_-1000bps")
    if _safe_float(m.get("mae_p10_bps"), -9999) < -1000:
        blockers.append("mae_p10_lt_-1000bps")
    if _safe_float(m.get("latency15_cost60_mean_bps"), -999) <= 0:
        blockers.append("latency15_not_positive")
    if _safe_float(m.get("latency30_cost60_mean_bps"), -999) <= 0:
        blockers.append("latency30_not_positive")
    if _safe_int(m.get("positive_segments")) < 3:
        blockers.append("positive_segments_lt_3")

    strategy_blockers = [b for b in blockers if b != "proxy_gate_not_passed"]
    if not blockers:
        return "SHORTLIST_STRICT", []
    if bool(gate.get("passed")) and len(strategy_blockers) <= 2:
        return "WATCHLIST_NEAR_PASS", strategy_blockers
    return "REJECT_FOR_NOW", blockers


def _row_from_latest(
    row: dict[str, Any],
    *,
    occurrences: int = 1,
    independent_sources: int = 1,
    source_paths: list[str] | None = None,
    first_seen_run: str = "",
    last_seen_run: str = "",
) -> dict[str, Any]:
    tier, blockers = _classification(row)
    return {
        "id": row.get("id"),
        "family": row.get("family"),
        "symbol": row.get("symbol"),
        "params": dict(row.get("params") or {}),
        "strategy_shape": _strategy_shape(row),
        "cluster_key": _cluster_key(row),
        "tier": tier,
        "blockers": blockers,
        "occurrences": occurrences,
        "independent_source_count": independent_sources,
        "source_paths": source_paths or [str(row.get("source_path") or row.get("source") or "unknown")],
        "first_seen_run": first_seen_run,
        "last_seen_run": last_seen_run,
        "score": _score(row, occurrences, independent_sources),
        "pipeline_score": row.get("score"),
        "gate_status": _gate_status(row),
        "runtime_environment_status": _runtime_status(row),
        "failed_checks": list(dict(row.get("live_parity_gate") or {}).get("failed_checks") or []),
        "summary_metrics": _metrics(row),
    }


def _select_diversified(rows: list[dict[str, Any]], top: int = 16) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    family_counts: Counter[str] = Counter()
    symbol_counts: Counter[str] = Counter()
    cluster_counts: Counter[str] = Counter()
    tier_rank = {"SHORTLIST_STRICT": 3, "WATCHLIST_NEAR_PASS": 2, "REJECT_FOR_NOW": 1}

    def allowed(row: dict[str, Any], strict_caps: bool) -> bool:
        family = str(row.get("family"))
        symbol = str(row.get("symbol"))
        cluster = str(row.get("cluster_key"))
        if cluster_counts[cluster] >= 1:
            return False
        if strict_caps and family_counts[family] >= 2:
            return False
        if strict_caps and symbol_counts[symbol] >= 2:
            return False
        return True

    sorted_rows = sorted(
        rows,
        key=lambda r: (tier_rank.get(str(r.get("tier")), 0), _safe_float(r.get("score"), -9999)),
        reverse=True,
    )
    for row in sorted_rows:
        if len(selected) >= top:
            break
        if not allowed(row, strict_caps=True):
            continue
        selected.append(row)
        family_counts[str(row.get("family"))] += 1
        symbol_counts[str(row.get("symbol"))] += 1
        cluster_counts[str(row.get("cluster_key"))] += 1

    covered_shapes = {str(r.get("strategy_shape")) for r in selected}
    for row in sorted_rows:
        if len(selected) >= top:
            break
        shape = str(row.get("strategy_shape"))
        if shape in covered_shapes or row in selected:
            continue
        if not allowed(row, strict_caps=False):
            continue
        selected.append(row)
        covered_shapes.add(shape)
        family_counts[str(row.get("family"))] += 1
        symbol_counts[str(row.get("symbol"))] += 1
        cluster_counts[str(row.get("cluster_key"))] += 1
    return selected


def _cluster_representatives(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    tier_rank = {"SHORTLIST_STRICT": 3, "WATCHLIST_NEAR_PASS": 2, "REJECT_FOR_NOW": 1}
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[str(row.get("cluster_key"))].append(row)
    reps: list[dict[str, Any]] = []
    for key, members in groups.items():
        members = sorted(
            members,
            key=lambda r: (tier_rank.get(str(r.get("tier")), 0), _safe_float(r.get("score"), -9999)),
            reverse=True,
        )
        rep = dict(members[0])
        rep["cluster_size"] = len(members)
        rep["cluster_sibling_count"] = max(0, len(members) - 1)
        reps.append(rep)
    reps.sort(key=lambda r: (tier_rank.get(str(r.get("tier")), 0), _safe_float(r.get("score"), -9999)), reverse=True)
    return reps


def consolidate(limit_files: int) -> dict[str, Any]:
    grouped: dict[str, dict[str, Any]] = {}
    universe_grouped: dict[str, dict[str, Any]] = {}
    artifacts = _artifact_paths(limit_files)
    for path in reversed(artifacts):
        payload = _read_json(path)
        if not payload:
            continue
        run_id = str(payload.get("run_id") or path.stem)
        for row in list(payload.get("all_candidates") or []):
            if not isinstance(row, dict) or not _is_non_overlay(row):
                continue
            universe_key = _candidate_key(row)
            universe_item = universe_grouped.setdefault(
                universe_key,
                {
                    "key": universe_key,
                    "occurrences": 0,
                    "source_paths": set(),
                    "latest_row": row,
                    "first_seen_run": run_id,
                    "last_seen_run": run_id,
                },
            )
            universe_item["occurrences"] += 1
            universe_item["source_paths"].add(str(row.get("source_path") or row.get("source") or "unknown"))
            universe_item["latest_row"] = row
            universe_item["last_seen_run"] = run_id

            gate = dict(row.get("live_parity_gate") or {})
            if not gate.get("passed"):
                continue
            key = _candidate_key(row)
            item = grouped.setdefault(
                key,
                {
                    "key": key,
                    "id": row.get("id"),
                    "family": row.get("family"),
                    "symbol": row.get("symbol"),
                    "params": dict(row.get("params") or {}),
                    "occurrences": 0,
                    "source_paths": set(),
                    "run_ids": [],
                    "latest_row": row,
                    "first_seen_run": run_id,
                    "last_seen_run": run_id,
                },
            )
            item["occurrences"] += 1
            item["source_paths"].add(str(row.get("source_path") or row.get("source") or "unknown"))
            item["run_ids"].append(run_id)
            item["latest_row"] = row
            item["last_seen_run"] = run_id

    rows: list[dict[str, Any]] = []
    for item in grouped.values():
        latest = dict(item["latest_row"])
        source_paths = sorted(item["source_paths"])
        independent_sources = len(source_paths)
        rows.append(
            _row_from_latest(
                latest,
                occurrences=item["occurrences"],
                independent_sources=independent_sources,
                source_paths=source_paths,
                first_seen_run=item["first_seen_run"],
                last_seen_run=item["last_seen_run"],
            )
        )

    tier_rank = {"SHORTLIST_STRICT": 3, "WATCHLIST_NEAR_PASS": 2, "REJECT_FOR_NOW": 1}
    rows.sort(key=lambda r: (tier_rank.get(str(r["tier"]), 0), _safe_float(r["score"], -9999)), reverse=True)
    counts: dict[str, int] = {}
    for row in rows:
        counts[str(row["tier"])] = counts.get(str(row["tier"]), 0) + 1
    shortlist = [r for r in rows if r["tier"] == "SHORTLIST_STRICT"]
    watchlist = [r for r in rows if r["tier"] == "WATCHLIST_NEAR_PASS"]
    rejected = [r for r in rows if r["tier"] == "REJECT_FOR_NOW"]

    universe_rows = []
    for item in universe_grouped.values():
        latest = dict(item["latest_row"])
        source_paths = sorted(item["source_paths"])
        universe_rows.append(
            _row_from_latest(
                latest,
                occurrences=item["occurrences"],
                independent_sources=len(source_paths),
                source_paths=source_paths,
                first_seen_run=item["first_seen_run"],
                last_seen_run=item["last_seen_run"],
            )
        )
    universe_rows.sort(key=lambda r: _safe_float(r.get("score"), -9999), reverse=True)
    proxy_keys = {str(r["id"]) + "|" + str(r["params"]) for r in rows}
    strict_families = {str(r.get("family")) for r in shortlist}
    diversity_frontier_pool = [
        r
        for r in universe_rows
        if (str(r["id"]) + "|" + str(r["params"])) not in proxy_keys
        and (r.get("strategy_shape") != "single_symbol" or str(r.get("family")) not in strict_families)
    ]
    diversity_frontier = _cluster_representatives(diversity_frontier_pool)[:30]
    concentration = {
        "proxy_pass": _counts(rows),
        "strict_shortlist": _counts(shortlist),
        "candidate_universe": _counts(universe_rows),
    }
    concentration_warnings = []
    if len(shortlist) > 0:
        top_family_count = max(Counter(str(r.get("family")) for r in shortlist).values())
        top_symbol_count = max(Counter(str(r.get("symbol")) for r in shortlist).values())
        if top_family_count / len(shortlist) >= 0.5:
            concentration_warnings.append("strict_shortlist_family_concentrated")
        if top_symbol_count / len(shortlist) >= 0.5:
            concentration_warnings.append("strict_shortlist_symbol_concentrated")
        if all(str(r.get("strategy_shape")) == "single_symbol" for r in shortlist):
            concentration_warnings.append("strict_shortlist_single_symbol_only")

    diversified_pool = shortlist + watchlist
    diversified_shortlist = _select_diversified(diversified_pool, top=16)
    parameter_variant_clusters = _cluster_representatives(rows)[:30]

    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "Consolidated strict filter over proxy-passed non-overlay NEW_STRATEGY candidates with diversity controls.",
        "source_artifact_count": len(artifacts),
        "candidate_universe_count": len(universe_rows),
        "unique_proxy_pass_count": len(rows),
        "tier_counts": counts,
        "concentration": concentration,
        "concentration_warnings": concentration_warnings,
        "diversified_shortlist": diversified_shortlist,
        "parameter_variant_clusters": parameter_variant_clusters,
        "diversity_frontier_not_proxy_passed": diversity_frontier,
        "shortlist": shortlist,
        "watchlist": watchlist,
        "rejected_for_now": rejected,
        "all": rows,
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: consolidation only.",
        },
        "next_required_filter": [
            "candidate-specific runtime no-order adapter dry-run",
            "TP/SL lifecycle replay",
            "restart duplicate-entry replay",
            "open-order reconciliation replay",
            "fresh independent source artifact before paper slot request",
        ],
    }


def write_markdown(payload: dict[str, Any], path: Path, top: int) -> None:
    lines = [
        f"# NEW_STRATEGY proxy-pass consolidated shortlist {payload['run_id']}",
        "",
        f"- Source artifacts: {payload['source_artifact_count']}",
        f"- Candidate universe: {payload['candidate_universe_count']}",
        f"- Unique proxy-pass candidates: {payload['unique_proxy_pass_count']}",
        f"- Strict shortlist: {len(payload['shortlist'])}",
        f"- Diversified shortlist: {len(payload['diversified_shortlist'])}",
        f"- Watchlist near-pass: {len(payload['watchlist'])}",
        f"- Rejected for now: {len(payload['rejected_for_now'])}",
        f"- Concentration warnings: {', '.join(payload['concentration_warnings']) or 'none'}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Diversified Review Queue",
    ]
    for row in list(payload["diversified_shortlist"])[:top]:
        m = row["summary_metrics"]
        lines.extend(
            [
                f"- {row['id']} | tier={row['tier']} | shape={row['strategy_shape']} | score={row['score']} | runtime={row['runtime_environment_status']}",
                f"  symbol={row['symbol']} family={row['family']} params={row['params']}",
                f"  blockers={', '.join(row['blockers'] or row.get('failed_checks') or []) or 'none'}",
                f"  mean60={m.get('test60_mean_bps')} median60={m.get('test60_median_bps')} n={m.get('test60_n')} mdd={m.get('test60_mdd_bps')} cost120={m.get('test120_mean_bps')}",
            ]
        )
    lines.extend(
        [
            "",
            "## Concentration",
            "```json",
            json.dumps(payload["concentration"], ensure_ascii=False, indent=2, sort_keys=True),
            "```",
            "",
            "## Parameter Variant Clusters",
        ]
    )
    for row in list(payload["parameter_variant_clusters"])[:top]:
        lines.append(
            f"- {row['cluster_key']} | representative={row['id']} | tier={row['tier']} | cluster_size={row['cluster_size']} | score={row['score']}"
        )
    lines.extend(
        [
            "",
            "## Diversity Frontier Not Proxy-Passed",
        ]
    )
    for row in list(payload["diversity_frontier_not_proxy_passed"])[:top]:
        m = row["summary_metrics"]
        lines.extend(
            [
                f"- {row['id']} | shape={row['strategy_shape']} | score={row['score']} | failed={', '.join(row['failed_checks']) or 'none'}",
                f"  symbol={row['symbol']} family={row['family']} mean60={m.get('test60_mean_bps')} n={m.get('test60_n')} mdd={m.get('test60_mdd_bps')} cost120={m.get('test120_mean_bps')}",
            ]
        )
    lines.extend(
        [
            "",
        "## Strict Shortlist",
        ]
    )
    for row in list(payload["shortlist"])[:top]:
        m = row["summary_metrics"]
        lines.extend(
            [
                f"- {row['id']} | score={row['score']} | occurrences={row['occurrences']} | runtime={row['runtime_environment_status']}",
                f"  symbol={row['symbol']} family={row['family']} params={row['params']}",
                f"  mean60={m.get('test60_mean_bps')} median60={m.get('test60_median_bps')} n={m.get('test60_n')} mdd={m.get('test60_mdd_bps')}",
                f"  cost120={m.get('test120_mean_bps')} latency15={m.get('latency15_cost60_mean_bps')} latency30={m.get('latency30_cost60_mean_bps')} mae_p10={m.get('mae_p10_bps')}",
            ]
        )
    lines.extend(["", "## Watchlist Near-Pass"])
    for row in list(payload["watchlist"])[:top]:
        m = row["summary_metrics"]
        lines.extend(
            [
                f"- {row['id']} | score={row['score']} | blockers={', '.join(row['blockers'])}",
                f"  mean60={m.get('test60_mean_bps')} n={m.get('test60_n')} mdd={m.get('test60_mdd_bps')} cost120={m.get('test120_mean_bps')}",
            ]
        )
    lines.extend(["", "## Next Required Filter"])
    for item in payload["next_required_filter"]:
        lines.append(f"- {item}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-files", type=int, default=50)
    parser.add_argument("--top", type=int, default=30)
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = consolidate(args.limit_files)
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_proxy_pass_consolidated_{rid}.json"
    md_path = OUT / f"new_strategy_proxy_pass_consolidated_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path, args.top)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "candidate_universe_count": payload["candidate_universe_count"],
                "unique_proxy_pass_count": payload["unique_proxy_pass_count"],
                "shortlist_count": len(payload["shortlist"]),
                "diversified_shortlist_count": len(payload["diversified_shortlist"]),
                "watchlist_count": len(payload["watchlist"]),
                "concentration_warnings": payload["concentration_warnings"],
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
        f"unique_proxy_pass={payload['unique_proxy_pass_count']} "
        f"shortlist={len(payload['shortlist'])} diversified={len(payload['diversified_shortlist'])} "
        f"watchlist={len(payload['watchlist'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
