#!/usr/bin/env python3
"""Checkpointed continuous portfolio search for G1167 replacement.

Research only. Uses public Bitget data through ccxt; never sends orders and
never starts live/paper services.
"""

from __future__ import annotations

import argparse
import importlib.util
import itertools
import json
import math
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import ccxt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
BROAD_SCRIPT = ROOT / "scripts/g1167_broad_market_search.py"
OUT_DIR = ROOT / "quant_runtime/output"
STATE_DIR = OUT_DIR / "g1167_continuous"


def load_broad_module():
    spec = importlib.util.spec_from_file_location("g1167_broad_market_search", BROAD_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {BROAD_SCRIPT}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stress_net(pnls: list[float], trades: int, base_cost_bps: float, stress_bps: float) -> float:
    return sum(pnls) - max(0.0, stress_bps - base_cost_bps) * 10.0 / 100.0 * trades


def max_drawdown(pnls: list[float]) -> float:
    peak = 0.0
    cur = 0.0
    mdd = 0.0
    for p in pnls:
        cur += p
        peak = max(peak, cur)
        mdd = min(mdd, cur - peak)
    return mdd


def profit_factor(pnls: list[float]) -> float:
    wins = sum(p for p in pnls if p > 0)
    losses = -sum(p for p in pnls if p < 0)
    if losses <= 1e-12:
        return 999.0 if wins > 0 else 0.0
    return wins / losses


def month_key(dt: str) -> str:
    return dt[:7]


def week_key(dt: str) -> str:
    return pd.Timestamp(dt).strftime("%G-W%V")


def combined_summary(combo: list[dict[str, Any]], *, base_cost_bps: float) -> dict[str, Any]:
    trades: list[dict[str, Any]] = []
    for leg_i, leg in enumerate(combo):
        for t in leg["trades_detail"]:
            x = dict(t)
            x["leg"] = leg_i
            x["leg_id"] = leg["id"]
            trades.append(x)
    trades.sort(key=lambda t: (t["entry_dt"], t["exit_dt"], t["leg_id"]))
    pnls = [float(t["pnl"]) for t in trades]
    months: dict[str, float] = {}
    weeks: dict[str, float] = {}
    for t in trades:
        months[month_key(t["exit_dt"])] = months.get(month_key(t["exit_dt"]), 0.0) + float(t["pnl"])
        weeks[week_key(t["exit_dt"])] = weeks.get(week_key(t["exit_dt"]), 0.0) + float(t["pnl"])

    if trades:
        lo = min(int(t["entry_i"]) for t in trades)
        hi = max(int(t["entry_i"]) for t in trades)
        span = max(1, hi - lo + 1)
        folds = [0.0] * 5
        for t in trades:
            idx = min(4, int((int(t["entry_i"]) - lo) / span * 5))
            folds[idx] += float(t["pnl"])
    else:
        folds = []
    symbols = [leg["symbol"] for leg in combo]
    families = [leg["family"] for leg in combo]
    return {
        "legs": len(combo),
        "leg_ids": [leg["id"] for leg in combo],
        "symbols": symbols,
        "families": families,
        "trades": len(trades),
        "net": round(sum(pnls), 6),
        "stress40_net": round(stress_net(pnls, len(trades), base_cost_bps, 40.0), 6),
        "stress60_net": round(stress_net(pnls, len(trades), base_cost_bps, 60.0), 6),
        "stress80_net": round(stress_net(pnls, len(trades), base_cost_bps, 80.0), 6),
        "win_rate": round(sum(1 for p in pnls if p > 0) / len(pnls), 4) if pnls else 0.0,
        "pf": round(profit_factor(pnls), 4),
        "mdd": round(max_drawdown(pnls), 6),
        "months": {k: round(v, 6) for k, v in sorted(months.items())},
        "weeks": {k: round(v, 6) for k, v in sorted(weeks.items())},
        "folds5": [round(v, 6) for v in folds],
        "negative_month_count": sum(1 for v in months.values() if v <= 0),
        "negative_week_count": sum(1 for v in weeks.values() if v <= 0),
        "negative_fold_count": sum(1 for v in folds if v <= 0),
    }


def portfolio_pass(
    row: dict[str, Any],
    *,
    min_trades: int,
    required_stress_bps: int,
    max_negative_weeks: int,
) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if row["trades"] < min_trades:
        reasons.append("trades")
    if row["net"] <= 0:
        reasons.append("net")
    if row["stress40_net"] <= 0:
        reasons.append("stress40")
    if row["stress60_net"] <= 0:
        reasons.append("stress60")
    if required_stress_bps >= 80 and row["stress80_net"] <= 0:
        reasons.append("stress80")
    if row["pf"] < 1.5:
        reasons.append("pf")
    if row["negative_month_count"] > 0:
        reasons.append("months")
    if row["negative_week_count"] > max_negative_weeks:
        reasons.append("weeks")
    if row["negative_fold_count"] > 0:
        reasons.append("folds")
    if len(set(row["symbols"])) != len(row["symbols"]):
        reasons.append("duplicate_symbol")
    return not reasons, reasons


def candidate_pass(row: dict[str, Any]) -> bool:
    return (
        row["trades"] >= 20
        and row["net"] > 0
        and row["stress40_net"] > 0
        and row["pf"] >= 1.25
        and all(v > -150 for v in row["splits"].values())
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=120)
    ap.add_argument("--bars", type=int, default=5000)
    ap.add_argument("--timeframe", default="1h")
    ap.add_argument("--base-cost-bps", type=float, default=12.0)
    ap.add_argument("--min-portfolio-trades", type=int, default=140)
    ap.add_argument("--max-candidates", type=int, default=120)
    ap.add_argument("--random-combos", type=int, default=120000)
    ap.add_argument("--exhaustive-max-size", type=int, default=3)
    ap.add_argument("--required-stress-bps", type=int, default=60, choices=[40, 60, 80])
    ap.add_argument("--max-negative-weeks", type=int, default=999)
    ap.add_argument("--max-kept-portfolios", type=int, default=60000)
    ap.add_argument("--seed", type=int, default=1167)
    args = ap.parse_args()

    random.seed(args.seed)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    broad = load_broad_module()
    ex = ccxt.bitget({"enableRateLimit": True, "options": {"defaultType": "swap"}})
    selected, universe_meta = broad.list_universe(ex, args.top_n)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_out = OUT_DIR / f"g1167_continuous_portfolio_search_{run_id}.json"
    md_out = OUT_DIR / f"g1167_continuous_portfolio_search_{run_id}.md"
    checkpoint = STATE_DIR / "portfolio_search_latest.json"

    candidates: list[dict[str, Any]] = []
    fetch_meta: dict[str, Any] = {}
    for idx, sym in enumerate(selected, 1):
        print(f"[candidate {idx}/{len(selected)}] {sym}", flush=True)
        try:
            bars = broad.fetch_ohlcv_cached(ex, sym, args.timeframe, args.bars)
            meta = broad.validate_bars(bars, args.timeframe)
            fetch_meta[broad.symbol_id(sym)] = meta
            if meta["bars"] < min(args.bars, 3000) or meta["gaps"]:
                continue
            df = broad.to_frame(bars)
            rows_for_symbol: list[dict[str, Any]] = []
            for spec, signal in broad.strategy_grid(df):
                trades = broad.simulate(
                    df,
                    signal,
                    spec.side,
                    tp_roe=float(spec.params["tp"]),
                    sl_roe=float(spec.params["sl"]),
                    hold=int(spec.params["hold"]),
                    leverage=10.0,
                    cost_bps=args.base_cost_bps,
                )
                if len(trades) < 10:
                    continue
                row = broad.summarize(sym, spec, trades, args.base_cost_bps, 40.0)
                if not candidate_pass(row):
                    continue
                row["id"] = f"{row['symbol']}::{row['strategy']}"
                row["trades_detail"] = trades
                row["stress60_net"] = round(stress_net([t["pnl"] for t in trades], len(trades), args.base_cost_bps, 60.0), 6)
                row["stress80_net"] = round(stress_net([t["pnl"] for t in trades], len(trades), args.base_cost_bps, 80.0), 6)
                rows_for_symbol.append(row)
            rows_for_symbol.sort(key=lambda r: (r["stress60_net"], r["stress40_net"], r["net"], r["trades"]), reverse=True)
            candidates.extend(rows_for_symbol[:10])
        except Exception as exc:
            fetch_meta[broad.symbol_id(sym)] = {"error": repr(exc)}

    # Add live-suitability gates after signal evaluation to keep API calls small.
    liquid_candidates: list[dict[str, Any]] = []
    ticker_by_id = {r["id"]: r for r in universe_meta["selected"]}
    for row in candidates:
        if row.get("synthetic_flag"):
            continue
        sym = row["ccxt_symbol"]
        liq = {
            **{k: ticker_by_id.get(row["symbol"], {}).get(k) for k in ["quote_volume", "spread_bps"]},
            **broad.fetch_depth(ex, sym),
        }
        time.sleep(ex.rateLimit / 1000 if getattr(ex, "rateLimit", 0) else 0.05)
        spread = liq.get("orderbook_spread_bps")
        if spread is None:
            spread = liq.get("spread_bps")
        depth = broad.safe_float(liq.get("depth_top5_min_usd"), -1)
        row["liquidity"] = liq
        if spread is not None and spread <= 2.5 and depth >= 30000:
            liquid_candidates.append(row)

    liquid_candidates.sort(key=lambda r: (r["stress60_net"], r["stress40_net"], r["net"], r["trades"]), reverse=True)
    liquid_candidates = liquid_candidates[: args.max_candidates]

    portfolios: list[dict[str, Any]] = []
    checked = 0
    deterministic_pool = liquid_candidates[:42]
    for size in range(2, args.exhaustive_max_size + 1):
        for combo_idx in itertools.combinations(range(len(deterministic_pool)), size):
            combo = [deterministic_pool[i] for i in combo_idx]
            if len({c["symbol"] for c in combo}) != len(combo):
                checked += 1
                continue
            row = combined_summary(combo, base_cost_bps=args.base_cost_bps)
            ok, reasons = portfolio_pass(
                row,
                min_trades=args.min_portfolio_trades,
                required_stress_bps=args.required_stress_bps,
                max_negative_weeks=args.max_negative_weeks,
            )
            row["pass"] = ok
            row["reject_reasons"] = reasons
            if ok or row[f"stress{args.required_stress_bps}_net"] > 0:
                portfolios.append(row)
                if len(portfolios) > args.max_kept_portfolios:
                    portfolios.sort(key=lambda r: (r["pass"], r[f"stress{args.required_stress_bps}_net"], r["stress60_net"], r["net"]), reverse=True)
                    portfolios = portfolios[: args.max_kept_portfolios // 2]
            checked += 1
            if checked % 25000 == 0:
                print(f"[portfolio checked] {checked} kept={len(portfolios)}", flush=True)

    pool_size = len(liquid_candidates)
    for _ in range(args.random_combos):
        if pool_size < 4:
            break
        size = random.choice([3, 4, 5])
        combo = random.sample(liquid_candidates, min(size, pool_size))
        if len({c["symbol"] for c in combo}) != len(combo):
            checked += 1
            continue
        row = combined_summary(combo, base_cost_bps=args.base_cost_bps)
        ok, reasons = portfolio_pass(
            row,
            min_trades=args.min_portfolio_trades,
            required_stress_bps=args.required_stress_bps,
            max_negative_weeks=args.max_negative_weeks,
        )
        row["pass"] = ok
        row["reject_reasons"] = reasons
        if ok or row[f"stress{args.required_stress_bps}_net"] > 0:
            portfolios.append(row)
            if len(portfolios) > args.max_kept_portfolios:
                portfolios.sort(key=lambda r: (r["pass"], r[f"stress{args.required_stress_bps}_net"], r["stress60_net"], r["net"]), reverse=True)
                portfolios = portfolios[: args.max_kept_portfolios // 2]
        checked += 1
        if checked % 25000 == 0:
            print(f"[portfolio checked] {checked} kept={len(portfolios)}", flush=True)

    # Deduplicate portfolios by leg set.
    dedup: dict[tuple[str, ...], dict[str, Any]] = {}
    for p in portfolios:
        key = tuple(sorted(p["leg_ids"]))
        old = dedup.get(key)
        if old is None or (p["pass"], p["stress60_net"], p["net"]) > (old["pass"], old["stress60_net"], old["net"]):
            dedup[key] = p
    portfolios = list(dedup.values())
    portfolios.sort(key=lambda r: (r["pass"], r["stress60_net"], r["stress40_net"], r["net"], -r["mdd"]), reverse=True)
    passers = [p for p in portfolios if p["pass"]]

    result = {
        "generated_at": now_iso(),
        "safety": {"orders_sent": False, "paper_services_started": False, "data_source": "public Bitget via ccxt"},
        "settings": vars(args),
        "universe": {"total_active_usdt_swaps": universe_meta["total_active_usdt_swaps"], "evaluated_symbols": len(selected)},
        "fetch_meta": fetch_meta,
        "candidate_summary": {
            "raw_candidates": len(candidates),
            "liquid_candidates": len(liquid_candidates),
            "portfolio_checked": checked,
            "portfolio_kept": len(portfolios),
            "portfolio_passers": len(passers),
        },
        "top_liquid_candidates": [
            {k: v for k, v in c.items() if k != "trades_detail"} for c in liquid_candidates[:50]
        ],
        "portfolio_passers": passers[:50],
        "top_portfolios": portfolios[:80],
    }
    json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    checkpoint.write_text(json.dumps({"latest_json": str(json_out), "latest_md": str(md_out), **result["candidate_summary"]}, ensure_ascii=False, indent=2))

    lines = [
        "# G1167 Continuous Portfolio Search",
        "",
        "## Safety",
        "",
        "- Live orders: not sent.",
        "- Oracle paper services: not started.",
        "- Data: public Bitget USDT-FUTURES through ccxt.",
        "",
        "## Scope",
        "",
        f"- Evaluated symbols: {len(selected)} / active USDT swaps {universe_meta['total_active_usdt_swaps']}",
        f"- Bars/timeframe: {args.bars} {args.timeframe}",
        f"- Liquid strategy candidates: {len(liquid_candidates)}",
        f"- Portfolio combinations checked: {checked}",
        f"- Portfolio passers: {len(passers)}",
        f"- Required stress: {args.required_stress_bps}bps",
        f"- Max negative weeks: {args.max_negative_weeks}",
        "",
    ]
    if passers:
        lines += [
            "## Passers",
            "",
            "| Rank | Legs | Symbols | Trades | Net | S40 | S60 | S80 | WR | PF | MDD | NegM/W/F |",
            "|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
        for i, p in enumerate(passers[:20], 1):
            lines.append(
                f"| {i} | {p['legs']} | {','.join(p['symbols'])} | {p['trades']} | {p['net']:+.2f} | "
                f"{p['stress40_net']:+.2f} | {p['stress60_net']:+.2f} | {p['stress80_net']:+.2f} | "
                f"{p['win_rate']:.1%} | {p['pf']:.2f} | {p['mdd']:+.2f} | "
                f"{p['negative_month_count']}/{p['negative_week_count']}/{p['negative_fold_count']} |"
            )
    lines += [
        "## Diagnostic Top Portfolios",
        "",
        "| Rank | Pass | Symbols | Trades | Net | S40 | S60 | S80 | WR | PF | MDD | Rejects |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for i, p in enumerate(portfolios[:30], 1):
        lines.append(
            f"| {i} | {p['pass']} | {','.join(p['symbols'])} | {p['trades']} | {p['net']:+.2f} | "
            f"{p['stress40_net']:+.2f} | {p['stress60_net']:+.2f} | {p['stress80_net']:+.2f} | "
            f"{p['win_rate']:.1%} | {p['pf']:.2f} | {p['mdd']:+.2f} | {','.join(p['reject_reasons']) or '-'} |"
        )
    lines += [
        "",
        "## Output",
        "",
        f"- JSON: `{json_out.relative_to(ROOT)}`",
        f"- Markdown: `{md_out.relative_to(ROOT)}`",
    ]
    md_out.write_text("\n".join(lines) + "\n")
    print(json.dumps(result["candidate_summary"], ensure_ascii=False, indent=2))
    print(md_out.relative_to(ROOT))
    print(json_out.relative_to(ROOT))


if __name__ == "__main__":
    main()
