#!/usr/bin/env python3
"""Build a broad NEW_STRATEGY candidate queue with live-parity gates.

This script is research-only. It never starts paper/live services and never
places orders. It consolidates broad non-overlay scouts, rejects G1167 tuning
or execution-overlay-only rows, applies a live-like no-order backtest gate, and
persists the next exploration frontier so repeated runs keep widening scope.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
STATE_PATH = STATE_DIR / "frontier_state.json"
LATEST_PATH = STATE_DIR / "latest.json"
DEFAULT_MONITOR_STATUS = ROOT / "quant_runtime_paper50" / "_monitor_status.json"

OVERLAY_MARKERS = ("overlay", "g1167")
MIN_TEST_TRADES = 15
MIN_POSITIVE_SEGMENTS = 3
MAX_MDD_BPS = -1200.0
MAX_MAE_P10_BPS = -1500.0


FRONTIER_CATALOG = [
    "range_expansion_continuation",
    "multi_tf_momentum",
    "vol_contraction_breakout",
    "ema_pullback_continuation",
    "rsi_range_reversion",
    "donchian_pullback_breakout",
    "bbw_squeeze_expansion_breakout",
    "relative_volume_impulse_continuation",
    "updown_skew_regime_reversal",
    "liquidation_wick_reversal_proxy",
    "vwap_deviation_mean_reversion",
    "anchored_vwap_reclaim_reject",
    "pair_stat_arb_zscore_reversion",
    "cross_sectional_rotation_ls",
    "cross_sectional_dispersion_reversion",
    "time_of_day_momentum_continuation",
    "weekday_hour_shock_reversal",
    "vol_regime_switch_momentum_reversion",
    "beta_residual_reversion",
    "trend_intensity_acceleration",
    "atr_expansion_breakout",
    "breakout_retest_continuation",
    "range_compression_fakeout_reversal",
    "funding_rate_momentum",
    "funding_rate_contrarian",
    "oi_price_divergence_lag",
    "basis_funding_dislocation",
    "depth_imbalance_microstructure",
    "large_trade_absorption",
    "liquidation_cascade_reversal",
    "regime_switching_meta_model",
    "ensemble_vote_non_overlay",
]


@dataclass
class Candidate:
    family: str
    symbol: str
    params: dict[str, Any]
    source: str
    source_path: str
    metrics: dict[str, Any]

    @property
    def key(self) -> str:
        params = json.dumps(self.params, sort_keys=True, separators=(",", ":"))
        return f"{self.family}|{self.symbol}|{params}"


def _safe_float(value: Any, default: float = float("nan")) -> float:
    try:
        if value in (None, ""):
            return default
        out = float(value)
        return out if math.isfinite(out) else default
    except (TypeError, ValueError):
        return default


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _latest_files(patterns: list[str], limit: int) -> list[Path]:
    files: list[Path] = []
    for pattern in patterns:
        files.extend(OUT.glob(pattern))
    files = [p for p in files if p.is_file() and not p.name.endswith("_latest.json")]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[:limit]


def _is_non_overlay(family: str, source: str, params: dict[str, Any]) -> bool:
    haystack = " ".join([family, source, json.dumps(params, sort_keys=True)]).lower()
    return not any(marker in haystack for marker in OVERLAY_MARKERS)


def _extract_cpu_candidates(path: Path, payload: dict[str, Any]) -> list[Candidate]:
    rows = list(payload.get("strict_passes") or []) + list(payload.get("top_results") or [])
    out: list[Candidate] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        family = str(row.get("family") or "")
        symbol = str(row.get("symbol") or "")
        params = dict(row.get("params") or {})
        if not family or not symbol or not _is_non_overlay(family, "cpu_max", params):
            continue
        c60 = dict(dict(dict(row.get("latency") or {}).get("5") or {}).get("costs") or {}).get("60") or {}
        test = dict(c60.get("test") or {})
        if test.get("n", 0) == 0:
            continue
        cand = Candidate(
            family=family,
            symbol=symbol,
            params=params,
            source="new_strategy_cpu_max_search",
            source_path=str(path),
            metrics=row,
        )
        if cand.key not in seen:
            seen.add(cand.key)
            out.append(cand)
    return out


def _extract_continuous_candidates(path: Path, payload: dict[str, Any]) -> list[Candidate]:
    out: list[Candidate] = []
    for row in list(payload.get("candidates") or []):
        if not isinstance(row, dict):
            continue
        family = str(row.get("family") or "")
        symbol = str(row.get("symbol") or "")
        params = dict(row.get("params") or {})
        if not family or not symbol or not _is_non_overlay(family, "continuous", params):
            continue
        out.append(
            Candidate(
                family=family,
                symbol=symbol,
                params=params,
                source="new_strategy_continuous_expansion",
                source_path=str(path),
                metrics=row,
            )
        )
    return out


def load_candidates(limit_files: int) -> list[Candidate]:
    candidates: list[Candidate] = []
    for path in _latest_files(
        [
            "new_strategy_cpu_max_search_*.json",
            "new_strategy_continuous_expansion_run_*.json",
            "new_strategy_funding_oi_meta_coarse_scout_*.json",
            "new_strategy_microstructure_proxy_scout_*.json",
        ],
        limit_files,
    ):
        payload = _read_json(path)
        if not isinstance(payload, dict):
            continue
        if "top_results" in payload or "strict_passes" in payload:
            candidates.extend(_extract_cpu_candidates(path, payload))
        elif "candidates" in payload:
            candidates.extend(_extract_continuous_candidates(path, payload))

    dedup: dict[str, Candidate] = {}
    for cand in candidates:
        old = dedup.get(cand.key)
        if old is None or _score_candidate(cand) > _score_candidate(old):
            dedup[cand.key] = cand
    return list(dedup.values())


def _cpu_metric(cand: Candidate, latency: str, cost: str, field: str) -> float:
    node = (
        dict(dict(dict(cand.metrics.get("latency") or {}).get(latency) or {}).get("costs") or {})
        .get(cost, {})
        .get("test", {})
    )
    return _safe_float(dict(node).get(field))


def _cpu_cost_node(cand: Candidate, latency: str, cost: str) -> dict[str, Any]:
    return dict(dict(dict(cand.metrics.get("latency") or {}).get(latency) or {}).get("costs") or {}).get(cost, {})


def _continuous_cost_node(cand: Candidate, cost: str) -> dict[str, Any]:
    return dict(dict(cand.metrics.get("cost_stress") or {}).get(cost) or {})


def _positive_segments(cand: Candidate) -> int | None:
    if cand.source == "new_strategy_cpu_max_search":
        c60 = _cpu_cost_node(cand, "5", "60")
        segs = list(c60.get("test_segments") or [])
        if not segs:
            return None
        return sum(1 for row in segs if _safe_float(dict(row).get("mean_bps"), -999.0) > 0)
    c60 = _continuous_cost_node(cand, "60")
    rob = dict(c60.get("robustness") or {})
    month = _safe_float(rob.get("month_positive_ratio"), -1.0)
    week = _safe_float(rob.get("week_positive_ratio"), -1.0)
    if month < 0 or week < 0:
        return None
    return int(month >= 0.5) + int(week >= 0.5) + int(month >= 0.65) + int(week >= 0.65)


def _summary_metrics(cand: Candidate) -> dict[str, Any]:
    if cand.source == "new_strategy_cpu_max_search":
        c5_60 = _cpu_cost_node(cand, "5", "60")
        c5_100 = _cpu_cost_node(cand, "5", "100")
        c5_120 = _cpu_cost_node(cand, "5", "120")
        c15_60 = _cpu_cost_node(cand, "15", "60")
        c30_60 = _cpu_cost_node(cand, "30", "60")
        mae = dict(dict(cand.metrics.get("latency") or {}).get("5") or {}).get("mae_test") or {}
        return {
            "test60_mean_bps": _safe_float(dict(c5_60.get("test") or {}).get("mean_bps")),
            "test60_median_bps": _safe_float(dict(c5_60.get("test") or {}).get("median_bps")),
            "test60_n": int(_safe_float(dict(c5_60.get("test") or {}).get("n"), 0)),
            "test100_mean_bps": _safe_float(dict(c5_100.get("test") or {}).get("mean_bps")),
            "test120_mean_bps": _safe_float(dict(c5_120.get("test") or {}).get("mean_bps")),
            "latency15_cost60_mean_bps": _safe_float(dict(c15_60.get("test") or {}).get("mean_bps")),
            "latency30_cost60_mean_bps": _safe_float(dict(c30_60.get("test") or {}).get("mean_bps")),
            "test60_mdd_bps": _safe_float(c5_60.get("test_mdd_bps")),
            "mae_p10_bps": _safe_float(dict(mae).get("p10_bps")),
            "positive_segments": _positive_segments(cand),
        }
    c60 = _continuous_cost_node(cand, "60")
    c100 = _continuous_cost_node(cand, "100")
    c120 = _continuous_cost_node(cand, "120")
    return {
        "test60_mean_bps": _safe_float(dict(c60.get("test") or {}).get("mean_bps")),
        "test60_median_bps": _safe_float(dict(c60.get("test") or {}).get("median_bps")),
        "test60_n": int(_safe_float(dict(c60.get("test") or {}).get("n"), 0)),
        "test100_mean_bps": _safe_float(dict(c100.get("test") or {}).get("mean_bps")),
        "test120_mean_bps": _safe_float(dict(c120.get("test") or {}).get("mean_bps")),
        "latency15_cost60_mean_bps": None,
        "latency30_cost60_mean_bps": None,
        "test60_mdd_bps": _safe_float(c60.get("test_mdd_bps")),
        "mae_p10_bps": None,
        "positive_segments": _positive_segments(cand),
    }


def _check_monitor_safety(monitor_status_path: Path) -> dict[str, Any]:
    payload = _read_json(monitor_status_path)
    if not isinstance(payload, dict):
        return {
            "status": "UNKNOWN",
            "safe": False,
            "blockers": ["monitor_status_missing"],
            "path": str(monitor_status_path),
        }
    heartbeats = dict(payload.get("heartbeats") or {})
    bitget = dict(payload.get("bitget") or {})
    positions = list(bitget.get("positions") or payload.get("positions") or [])
    live_orders = int(_safe_float(heartbeats.get("live_orders") or payload.get("live_order_count"), 0))
    tested_orders = int(_safe_float(heartbeats.get("tested_orders") or payload.get("tested_order_count"), 0))
    blockers = []
    if live_orders:
        blockers.append("live_orders_present")
    if tested_orders:
        blockers.append("tested_orders_present")
    if positions:
        blockers.append("bitget_positions_present")
    return {
        "status": "SAFE" if not blockers else "BLOCKED",
        "safe": not blockers,
        "blockers": blockers,
        "live_orders": live_orders,
        "tested_orders": tested_orders,
        "positions_count": len(positions),
        "path": str(monitor_status_path),
    }


def live_parity_gate(cand: Candidate, monitor_safety: dict[str, Any]) -> dict[str, Any]:
    m = _summary_metrics(cand)
    checks: dict[str, dict[str, Any]] = {}

    def add(name: str, ok: bool, detail: Any) -> None:
        checks[name] = {"pass": bool(ok), "detail": detail}

    add("non_overlay_new_strategy", _is_non_overlay(cand.family, cand.source, cand.params), cand.family)
    add("sample_size", m["test60_n"] >= MIN_TEST_TRADES, {"n": m["test60_n"], "min": MIN_TEST_TRADES})
    add(
        "edge_after_realistic_cost",
        m["test60_mean_bps"] > 0 and m["test60_median_bps"] > 0,
        {"mean": m["test60_mean_bps"], "median": m["test60_median_bps"], "cost_bps": 60},
    )
    add(
        "high_cost_stress",
        m["test100_mean_bps"] > 0 and m["test120_mean_bps"] > 0,
        {"cost100_mean": m["test100_mean_bps"], "cost120_mean": m["test120_mean_bps"]},
    )
    add("drawdown_guard", m["test60_mdd_bps"] >= MAX_MDD_BPS, {"mdd": m["test60_mdd_bps"], "floor": MAX_MDD_BPS})
    add(
        "segment_robustness",
        m["positive_segments"] is not None and int(m["positive_segments"]) >= MIN_POSITIVE_SEGMENTS,
        {"positive_segments": m["positive_segments"], "min": MIN_POSITIVE_SEGMENTS},
    )
    latency_available = m["latency15_cost60_mean_bps"] is not None and m["latency30_cost60_mean_bps"] is not None
    add(
        "latency_stress_15m_30m",
        bool(latency_available and m["latency15_cost60_mean_bps"] > 0 and m["latency30_cost60_mean_bps"] > -25),
        {
            "latency15_cost60_mean": m["latency15_cost60_mean_bps"],
            "latency30_cost60_mean": m["latency30_cost60_mean_bps"],
            "required": "15m positive and 30m not collapsed below -25bps",
        },
    )
    mae_available = m["mae_p10_bps"] is not None
    add(
        "intrabar_adverse_excursion",
        bool(mae_available and m["mae_p10_bps"] >= MAX_MAE_P10_BPS),
        {"mae_p10": m["mae_p10_bps"], "floor": MAX_MAE_P10_BPS},
    )
    runtime_environment_gate = {
        "name": "external_position_and_order_lockout",
        "pass": bool(monitor_safety.get("safe")),
        "detail": monitor_safety,
    }

    failed = [name for name, row in checks.items() if not row["pass"]]
    parity_status = "PASS_PROXY_NO_ORDER" if not failed else "FAIL_PROXY_NO_ORDER"
    runtime_status = "PASS_RUNTIME_ENV" if runtime_environment_gate["pass"] else "BLOCKED_RUNTIME_ENV"
    return {
        "status": parity_status,
        "passed": not failed,
        "failed_checks": failed,
        "checks": checks,
        "runtime_environment_gate": runtime_environment_gate,
        "runtime_environment_status": runtime_status,
        "summary_metrics": m,
        "live_ready": False,
        "live_ready_reason": "No live orders allowed; runtime adapter dry-run and explicit approval remain mandatory.",
        "paper_status": (
            "paper_candidate_after_backtest_gate_runtime_env_blocked"
            if not failed and runtime_status != "PASS_RUNTIME_ENV"
            else "paper_candidate_after_gate"
            if not failed
            else "do_not_promote_to_paper"
        ),
    }


def _score_candidate(cand: Candidate) -> float:
    m = _summary_metrics(cand)
    n = _safe_float(m.get("test60_n"), 0.0)
    mdd = _safe_float(m.get("test60_mdd_bps"), -5000.0)
    score = 0.0
    score += _safe_float(m.get("test60_mean_bps"), -999.0)
    score += 0.25 * _safe_float(m.get("test60_median_bps"), -999.0)
    score += 0.02 * min(n, 250.0)
    score += 15.0 if _safe_float(m.get("test120_mean_bps"), -999.0) > 0 else -25.0
    score += 10.0 if _safe_float(m.get("latency15_cost60_mean_bps"), -999.0) > 0 else -10.0
    score += 0.015 * max(mdd, -2500.0)
    if n < MIN_TEST_TRADES:
        score -= 250.0
    if mdd < MAX_MDD_BPS:
        score -= min(250.0, abs(mdd - MAX_MDD_BPS) * 0.04)
    if m.get("positive_segments") is not None and int(m["positive_segments"]) < MIN_POSITIVE_SEGMENTS:
        score -= 75.0
    return round(score, 3)


def update_frontier(candidates: list[Candidate], width: int) -> dict[str, Any]:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    prev = _read_json(STATE_PATH)
    if not isinstance(prev, dict):
        prev = {"runs": 0, "families_seen": [], "frontier_cursor": 0}
    seen = set(str(x) for x in prev.get("families_seen") or [])
    seen.update(c.family for c in candidates)
    cursor = int(_safe_float(prev.get("frontier_cursor"), 0))
    next_cells: list[str] = []
    for offset in range(len(FRONTIER_CATALOG)):
        fam = FRONTIER_CATALOG[(cursor + offset) % len(FRONTIER_CATALOG)]
        if fam not in seen or len(next_cells) < max(3, width // 3):
            next_cells.append(fam)
        if len(next_cells) >= width:
            break
    new_state = {
        "runs": int(_safe_float(prev.get("runs"), 0)) + 1,
        "updated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "families_seen": sorted(seen),
        "frontier_cursor": (cursor + width) % len(FRONTIER_CATALOG),
        "next_frontier_cells": next_cells,
        "rule": "Every run must include non-overlay families first and add unvisited cells before revisiting old families.",
    }
    STATE_PATH.write_text(json.dumps(new_state, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return new_state


def build_payload(args: argparse.Namespace) -> dict[str, Any]:
    candidates = load_candidates(args.limit_files)
    monitor_safety = _check_monitor_safety(Path(args.monitor_status))
    scored_rows = []
    for cand in candidates:
        gate = live_parity_gate(cand, monitor_safety)
        scored_rows.append(
            {
                "id": f"NEW_STRATEGY_{cand.family}_{cand.symbol}",
                "family": cand.family,
                "symbol": cand.symbol,
                "params": cand.params,
                "source": cand.source,
                "source_path": cand.source_path,
                "score": _score_candidate(cand),
                "live_parity_gate": gate,
            }
        )
    scored_rows.sort(key=lambda row: (row["live_parity_gate"]["passed"], row["score"]), reverse=True)
    frontier = update_frontier(candidates, args.frontier_width)
    passed = [row for row in scored_rows if row["live_parity_gate"]["passed"]]
    return {
        "run_id": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "Broad non-overlay NEW_STRATEGY discovery plus live-parity no-order gate.",
        "safety": {
            "no_live_trading_started": True,
            "no_paper_service_started": True,
            "no_orders_placed": True,
            "oracle_slot_decision": "NO_NEW_PAPER_SLOT: candidates must pass live-parity gate and explicit approval first.",
        },
        "candidate_count": len(scored_rows),
        "passed_proxy_gate_count": len(passed),
        "live_ready_count": 0,
        "paper_candidate_count": len(passed),
        "top_candidates": scored_rows[: args.top],
        "all_candidates": scored_rows,
        "frontier": frontier,
        "required_next_gate_before_live": [
            "candidate-specific quant_binance.runtime no-order adapter dry-run",
            "TP/SL payload lifecycle dry-run",
            "restart/reentry duplicate-prevention dry-run",
            "open-order reconciliation dry-run",
            "external-position lockout/adoption dry-run",
            "explicit human approval through live executor",
        ],
    }


def write_markdown(payload: dict[str, Any], path: Path) -> None:
    lines = [
        f"# NEW_STRATEGY broad live-parity pipeline {payload['run_id']}",
        "",
        f"- Scope: {payload['scope']}",
        f"- Candidates: {payload['candidate_count']}",
        f"- Proxy live-parity pass: {payload['passed_proxy_gate_count']}",
        f"- Paper candidates: {payload['paper_candidate_count']}",
        f"- Live-ready: {payload['live_ready_count']}",
        f"- Oracle: {payload['safety']['oracle_slot_decision']}",
        "",
        "## Top Candidates",
    ]
    for row in list(payload.get("top_candidates") or []):
        gate = dict(row.get("live_parity_gate") or {})
        m = dict(gate.get("summary_metrics") or {})
        lines.extend(
            [
                f"- {row['id']} | score={row['score']} | gate={gate.get('status')} | paper={gate.get('paper_status')}",
                f"  source={row['source']} symbol={row['symbol']} params={row['params']}",
                f"  test60_mean={m.get('test60_mean_bps')} median={m.get('test60_median_bps')} n={m.get('test60_n')} mdd={m.get('test60_mdd_bps')}",
                f"  latency15={m.get('latency15_cost60_mean_bps')} latency30={m.get('latency30_cost60_mean_bps')} mae_p10={m.get('mae_p10_bps')}",
                f"  failed_checks={', '.join(gate.get('failed_checks') or []) or 'none'}",
            ]
        )
    lines.extend(["", "## Next Frontier"])
    for cell in dict(payload.get("frontier") or {}).get("next_frontier_cells") or []:
        lines.append(f"- {cell}")
    lines.extend(["", "## Required Next Gate Before Live"])
    for gate in payload.get("required_next_gate_before_live") or []:
        lines.append(f"- {gate}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-files", type=int, default=12)
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--frontier-width", type=int, default=12)
    parser.add_argument("--monitor-status", default=str(DEFAULT_MONITOR_STATUS))
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload(args)
    rid = payload["run_id"]
    json_path = OUT / f"new_strategy_broad_live_parity_pipeline_{rid}.json"
    md_path = OUT / f"new_strategy_broad_live_parity_pipeline_{rid}.md"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_markdown(payload, md_path)
    LATEST_PATH.write_text(
        json.dumps(
            {
                "run_id": rid,
                "json": str(json_path.relative_to(ROOT)),
                "md": str(md_path.relative_to(ROOT)),
                "candidate_count": payload["candidate_count"],
                "passed_proxy_gate_count": payload["passed_proxy_gate_count"],
                "live_ready_count": payload["live_ready_count"],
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
    print(f"candidates={payload['candidate_count']} proxy_pass={payload['passed_proxy_gate_count']} live_ready=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
