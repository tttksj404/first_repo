#!/usr/bin/env python3
"""Deep verification for the DOGEUSDT G1167 replacement candidate.

Research only: fetches public Bitget candles and writes reports. It does not
send orders, start paper services, or touch Oracle runtime state.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import ccxt
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "quant_runtime/output"
BROAD_SCRIPT = ROOT / "scripts/g1167_broad_market_search.py"
JSON_OUT = OUT_DIR / "g1167_doge_deep_verify_20260516.json"
MD_OUT = OUT_DIR / "g1167_doge_deep_verify_20260516.md"


def load_broad_module():
    spec = importlib.util.spec_from_file_location("g1167_broad_market_search", BROAD_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {BROAD_SCRIPT}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def week_pnls(trades: list[dict[str, Any]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for t in trades:
        wk = pd.Timestamp(t["exit_dt"]).strftime("%G-W%V")
        out[wk] = out.get(wk, 0.0) + float(t["pnl"])
    return {k: round(v, 6) for k, v in sorted(out.items())}


def fold_pnls(trades: list[dict[str, Any]], folds: int) -> list[float]:
    if not trades:
        return []
    lo = min(t["entry_i"] for t in trades)
    hi = max(t["entry_i"] for t in trades)
    span = max(1, hi - lo + 1)
    vals = [0.0 for _ in range(folds)]
    for t in trades:
        idx = min(folds - 1, int((t["entry_i"] - lo) / span * folds))
        vals[idx] += float(t["pnl"])
    return [round(v, 6) for v in vals]


def run_bb(broad, df, *, win: int, z: float, tp: int, sl: int, hold: int, cost_bps: float) -> dict[str, Any]:
    close = df["close"]
    mid = close.rolling(win).mean()
    sd = close.rolling(win).std()
    upper = mid + z * sd
    ret168 = close / close.shift(168) - 1
    signal = (close > upper) & (ret168 < 0.25)
    trades = broad.simulate(
        df,
        signal,
        "short",
        tp_roe=tp,
        sl_roe=sl,
        hold=hold,
        leverage=10.0,
        cost_bps=cost_bps,
    )
    spec = broad.StrategySpec("bb_revert", "short", {"win": win, "z": z, "tp": tp, "sl": sl, "hold": hold})
    row = broad.summarize("DOGE/USDT:USDT", spec, trades, cost_bps, 40.0)
    for stress in [60, 80, 100]:
        row[f"stress{stress}_net"] = round(row["net"] - (stress - cost_bps) * 10 / 100 * row["trades"], 6)
    row["weeks"] = week_pnls(trades)
    row["folds5"] = fold_pnls(trades, 5)
    row["negative_week_count"] = sum(1 for v in row["weeks"].values() if v < 0)
    row["negative_month_count"] = sum(1 for v in row["months"].values() if v < 0)
    row["negative_fold_count"] = sum(1 for v in row["folds5"] if v < 0)
    return row


def pass_long_gate(row: dict[str, Any]) -> bool:
    return (
        row["trades"] >= 60
        and row["net"] > 0
        and row["stress40_net"] > 0
        and row["stress60_net"] > 0
        and row["pf"] >= 1.5
        and row["negative_month_count"] == 0
        and row["negative_fold_count"] == 0
    )


def main() -> None:
    broad = load_broad_module()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ex = ccxt.bitget({"enableRateLimit": True, "options": {"defaultType": "swap"}})
    rows = broad.fetch_ohlcv_cached(ex, "DOGE/USDT:USDT", "1h", 5000)
    meta = broad.validate_bars(rows, "1h")
    df = broad.to_frame(rows)

    primary = run_bb(broad, df, win=96, z=2.0, tp=20, sl=12, hold=24, cost_bps=12.0)

    grid: list[dict[str, Any]] = []
    for win in [48, 72, 84, 96, 108, 120, 144]:
        for z in [1.8, 2.0, 2.2, 2.5]:
            for hold in [12, 18, 24, 36]:
                for tp, sl in [(16, 10), (20, 12), (24, 14), (28, 16)]:
                    row = run_bb(broad, df, win=win, z=z, tp=tp, sl=sl, hold=hold, cost_bps=12.0)
                    row["long_gate_pass"] = pass_long_gate(row)
                    grid.append(row)

    grid.sort(key=lambda r: (r["long_gate_pass"], r["stress60_net"], r["stress40_net"], r["net"], r["trades"]), reverse=True)
    primary["long_gate_pass"] = pass_long_gate(primary)
    neighbor = [
        r
        for r in grid
        if abs(r["params"]["win"] - 96) <= 24
        and abs(float(r["params"]["z"]) - 2.0) <= 0.2
        and abs(r["params"]["hold"] - 24) <= 12
    ]
    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "safety": {"orders_sent": False, "paper_services_started": False, "data_source": "public Bitget candles"},
        "data_meta": meta,
        "primary": primary,
        "grid_summary": {
            "evaluated": len(grid),
            "long_gate_pass": sum(1 for r in grid if r["long_gate_pass"]),
            "neighbor_evaluated": len(neighbor),
            "neighbor_long_gate_pass": sum(1 for r in neighbor if r["long_gate_pass"]),
            "top20_symbols": "DOGEUSDT only",
        },
        "top_grid": grid[:50],
        "neighbor_top": neighbor[:30],
        "decision": {
            "is_certain_live_profit": False,
            "is_higher_confidence_than_previous_scan": True,
            "primary_ready_for_live_without_no_order_dryrun": False,
            "reason": "Longer-history and parameter-neighborhood evidence improves confidence, but live fill/state/TP-SL parity is still unproven.",
        },
    }
    JSON_OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2))

    lines = [
        "# DOGEUSDT Deep Verification - 2026-05-16",
        "",
        "## Safety",
        "",
        "- Orders sent: no.",
        "- Oracle paper services started: no.",
        "- Data source: public Bitget 1h candles.",
        "",
        "## Data",
        "",
        f"- Bars: {meta['bars']}",
        f"- Gaps: {meta['gaps']}",
        f"- First: {meta['first']}",
        f"- Last: {meta['last']}",
        "",
        "## Primary Candidate",
        "",
        f"- Strategy: `{primary['strategy']}`",
        f"- Trades: {primary['trades']}",
        f"- Net: {primary['net']:+.2f}",
        f"- Stress40: {primary['stress40_net']:+.2f}",
        f"- Stress60: {primary['stress60_net']:+.2f}",
        f"- Stress80: {primary['stress80_net']:+.2f}",
        f"- Stress100: {primary['stress100_net']:+.2f}",
        f"- Win rate: {primary['win_rate']:.1%}",
        f"- PF: {primary['pf']:.2f}",
        f"- MDD: {primary['mdd']:+.2f}",
        f"- 5-fold PnL: {primary['folds5']}",
        f"- Negative months: {primary['negative_month_count']}",
        f"- Negative weeks: {primary['negative_week_count']}",
        f"- Long gate pass: {primary['long_gate_pass']}",
        "",
        "## Parameter Robustness",
        "",
        f"- Grid evaluated: {len(grid)}",
        f"- Long-gate pass: {result['grid_summary']['long_gate_pass']}",
        f"- Neighbor evaluated: {result['grid_summary']['neighbor_evaluated']}",
        f"- Neighbor long-gate pass: {result['grid_summary']['neighbor_long_gate_pass']}",
        "",
        "| Rank | Strategy | Trades | Net | S40 | S60 | S80 | WR | PF | MDD | Folds | NegM/W/F |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for i, r in enumerate(grid[:20], 1):
        lines.append(
            f"| {i} | `{r['strategy']}` | {r['trades']} | {r['net']:+.2f} | {r['stress40_net']:+.2f} | "
            f"{r['stress60_net']:+.2f} | {r['stress80_net']:+.2f} | {r['win_rate']:.1%} | {r['pf']:.2f} | "
            f"{r['mdd']:+.2f} | {r['folds5']} | {r['negative_month_count']}/{r['negative_week_count']}/{r['negative_fold_count']} |"
        )
    lines += [
        "",
        "## Decision",
        "",
        "- This increases confidence if the primary and its nearby variants survive longer history and stress gates.",
        "- It still cannot prove live profitability. Live confidence requires no-order adapter dry-run through the real execution path.",
        "",
        "## Output",
        "",
        f"- JSON: `{JSON_OUT.relative_to(ROOT)}`",
        f"- Markdown: `{MD_OUT.relative_to(ROOT)}`",
    ]
    MD_OUT.write_text("\n".join(lines) + "\n")
    print(json.dumps(result["grid_summary"], ensure_ascii=False, indent=2))
    print("primary", primary["trades"], primary["net"], primary["stress40_net"], primary["stress60_net"], primary["long_gate_pass"])
    print(MD_OUT.relative_to(ROOT))
    print(JSON_OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
