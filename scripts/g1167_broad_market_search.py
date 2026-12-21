#!/usr/bin/env python3
"""Broad Bitget USDT-FUTURES replacement search for G1167.

This is a research script only. It reads public Bitget market data through ccxt
and writes reproducible JSON/Markdown reports. It never sends orders and never
starts paper/live services.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import ccxt
import numpy as np
import pandas as pd


OUT_DIR = Path("quant_runtime/output")
CACHE_DIR = OUT_DIR / "g1167_broad_cache_20260516"
JSON_OUT = OUT_DIR / "g1167_broad_all_market_search_20260516.json"
MD_OUT = OUT_DIR / "g1167_broad_all_market_search_20260516.md"


SYNTHETIC_BASES = {
    "AAPL",
    "AMZN",
    "CL",
    "COIN",
    "CRCL",
    "GOOGL",
    "INTC",
    "IONQ",
    "META",
    "MSTR",
    "MSFT",
    "MU",
    "NVDA",
    "PAXG",
    "SLV",
    "SOXL",
    "TSLA",
    "XAG",
    "XAU",
    "XAUT",
}


@dataclasses.dataclass(frozen=True)
class StrategySpec:
    family: str
    side: str
    params: dict[str, Any]

    @property
    def name(self) -> str:
        p = ",".join(f"{k}={v}" for k, v in sorted(self.params.items()))
        return f"{self.family}:{self.side}:{p}"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def symbol_id(symbol: str) -> str:
    return symbol.split("/")[0] + "USDT"


def base_asset(symbol: str) -> str:
    return symbol.split("/")[0]


def safe_float(x: Any, default: float = 0.0) -> float:
    try:
        if x is None:
            return default
        v = float(x)
        if math.isfinite(v):
            return v
    except Exception:
        pass
    return default


def list_universe(ex: ccxt.Exchange, top_n: int) -> tuple[list[str], dict[str, Any]]:
    markets = ex.load_markets()
    symbols = [
        s
        for s, m in markets.items()
        if m.get("swap") and m.get("quote") == "USDT" and m.get("active")
    ]
    tickers = ex.fetch_tickers(symbols)
    rows: list[dict[str, Any]] = []
    for s in symbols:
        t = tickers.get(s) or {}
        bid = safe_float(t.get("bid"))
        ask = safe_float(t.get("ask"))
        mid = (bid + ask) / 2 if bid > 0 and ask > 0 else safe_float(t.get("last"))
        spread_bps = ((ask - bid) / mid * 10000) if bid > 0 and ask > 0 and mid > 0 else None
        qv = safe_float(t.get("quoteVolume") or (t.get("info") or {}).get("quoteVolume"))
        rows.append(
            {
                "symbol": s,
                "id": symbol_id(s),
                "base": base_asset(s),
                "quote_volume": qv,
                "bid": bid,
                "ask": ask,
                "spread_bps": spread_bps,
                "synthetic_flag": base_asset(s) in SYNTHETIC_BASES,
            }
        )
    rows.sort(key=lambda r: r["quote_volume"], reverse=True)
    selected = [r["symbol"] for r in rows[:top_n]]
    meta = {
        "total_active_usdt_swaps": len(symbols),
        "top_n": top_n,
        "selected": rows[:top_n],
        "top_20_by_quote_volume": rows[:20],
    }
    return selected, meta


def cache_path(symbol: str, timeframe: str, bars: int) -> Path:
    return CACHE_DIR / f"{symbol_id(symbol)}_{timeframe}_{bars}.json"


def fetch_ohlcv_cached(ex: ccxt.Exchange, symbol: str, timeframe: str, bars: int) -> list[list[float]]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    p = cache_path(symbol, timeframe, bars)
    if p.exists():
        data = json.loads(p.read_text())
        if len(data) >= min(500, bars):
            return data[-bars:]

    tf_ms = int(ex.parse_timeframe(timeframe) * 1000)
    now_ms = ex.milliseconds()
    since = now_ms - tf_ms * int(bars * 1.12)
    out: list[list[float]] = []
    seen: set[int] = set()
    empty = 0
    last_seen_ts = 0
    while since < now_ms - tf_ms:
        chunk = ex.fetch_ohlcv(symbol, timeframe, since=since, limit=200)
        if not chunk:
            empty += 1
            if empty >= 3:
                break
            since += tf_ms * 200
            continue
        for row in chunk:
            ts = int(row[0])
            if ts not in seen:
                out.append(row)
                seen.add(ts)
        out.sort(key=lambda x: x[0])
        next_since = int(chunk[-1][0])
        if next_since <= last_seen_ts:
            next_since = last_seen_ts + tf_ms
        last_seen_ts = next_since
        since = next_since
        time.sleep(ex.rateLimit / 1000 if getattr(ex, "rateLimit", 0) else 0.05)
        if len(chunk) < 2:
            break

    out = out[-bars:]
    p.write_text(json.dumps(out, separators=(",", ":")))
    return out


def validate_bars(rows: list[list[float]], timeframe: str) -> dict[str, Any]:
    if not rows:
        return {"bars": 0, "gaps": None, "first": None, "last": None}
    unit = timeframe[-1]
    value = int(timeframe[:-1])
    if unit == "m":
        tf_ms = value * 60 * 1000
    elif unit == "h":
        tf_ms = value * 60 * 60 * 1000
    elif unit == "d":
        tf_ms = value * 24 * 60 * 60 * 1000
    else:
        raise ValueError(f"unsupported timeframe: {timeframe}")
    ts = [int(r[0]) for r in rows]
    gaps = sum(1 for a, b in zip(ts, ts[1:]) if b - a != tf_ms)
    return {
        "bars": len(rows),
        "gaps": gaps,
        "first": datetime.fromtimestamp(ts[0] / 1000, timezone.utc).isoformat(timespec="seconds"),
        "last": datetime.fromtimestamp(ts[-1] / 1000, timezone.utc).isoformat(timespec="seconds"),
    }


def to_frame(rows: list[list[float]]) -> pd.DataFrame:
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume"])
    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["dt"] = pd.to_datetime(df["ts"], unit="ms", utc=True)
    return df.dropna().reset_index(drop=True)


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def max_drawdown(values: list[float]) -> float:
    peak = 0.0
    mdd = 0.0
    cur = 0.0
    for v in values:
        cur += v
        peak = max(peak, cur)
        mdd = min(mdd, cur - peak)
    return mdd


def profit_factor(pnls: list[float]) -> float:
    wins = sum(x for x in pnls if x > 0)
    losses = -sum(x for x in pnls if x < 0)
    if losses <= 1e-12:
        return 999.0 if wins > 0 else 0.0
    return wins / losses


def split_pnls(trades: list[dict[str, Any]]) -> dict[str, float]:
    if not trades:
        return {"train": 0.0, "val": 0.0, "test": 0.0}
    idxs = [t["entry_i"] for t in trades]
    lo, hi = min(idxs), max(idxs)
    a = lo + (hi - lo) / 3
    b = lo + (hi - lo) * 2 / 3
    out = {"train": 0.0, "val": 0.0, "test": 0.0}
    for t in trades:
        bucket = "train" if t["entry_i"] <= a else "val" if t["entry_i"] <= b else "test"
        out[bucket] += t["pnl"]
    return out


def monthly_pnls(trades: list[dict[str, Any]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for t in trades:
        m = str(t["exit_dt"])[:7]
        out[m] = out.get(m, 0.0) + t["pnl"]
    return out


def simulate(
    df: pd.DataFrame,
    signal: pd.Series,
    side: str,
    *,
    tp_roe: float,
    sl_roe: float,
    hold: int,
    leverage: float,
    cost_bps: float,
) -> list[dict[str, Any]]:
    sig = signal.fillna(False).to_numpy(dtype=bool)
    o = df["open"].to_numpy(float)
    h = df["high"].to_numpy(float)
    l = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    dt = df["dt"].astype(str).to_numpy()
    direction = 1 if side == "long" else -1
    tp_ret = tp_roe / (leverage * 100.0)
    sl_ret = sl_roe / (leverage * 100.0)
    cost_roe = cost_bps * leverage / 100.0
    trades: list[dict[str, Any]] = []
    i = 120
    n = len(df)
    while i < n - 2:
        if not sig[i]:
            i += 1
            continue
        entry_i = i + 1
        entry = o[entry_i]
        if not math.isfinite(entry) or entry <= 0:
            i += 1
            continue
        exit_i = min(entry_i + hold, n - 1)
        exit_price = c[exit_i]
        reason = "hold"
        for k in range(entry_i, min(entry_i + hold, n - 1) + 1):
            if direction == 1:
                sl_price = entry * (1 - sl_ret)
                tp_price = entry * (1 + tp_ret)
                if l[k] <= sl_price:
                    exit_i, exit_price, reason = k, sl_price, "sl"
                    break
                if h[k] >= tp_price:
                    exit_i, exit_price, reason = k, tp_price, "tp"
                    break
            else:
                sl_price = entry * (1 + sl_ret)
                tp_price = entry * (1 - tp_ret)
                if h[k] >= sl_price:
                    exit_i, exit_price, reason = k, sl_price, "sl"
                    break
                if l[k] <= tp_price:
                    exit_i, exit_price, reason = k, tp_price, "tp"
                    break
        gross_roe = direction * (exit_price - entry) / entry * leverage * 100.0
        pnl = gross_roe - cost_roe
        trades.append(
            {
                "entry_i": int(entry_i),
                "exit_i": int(exit_i),
                "entry_dt": str(dt[entry_i]),
                "exit_dt": str(dt[exit_i]),
                "entry": float(entry),
                "exit": float(exit_price),
                "pnl": float(pnl),
                "gross_roe": float(gross_roe),
                "reason": reason,
            }
        )
        i = exit_i + 1
    return trades


def strategy_grid(df: pd.DataFrame) -> list[tuple[StrategySpec, pd.Series]]:
    close = df["close"]
    high = df["high"]
    low = df["low"]
    ret24 = close / close.shift(24) - 1
    ret72 = close / close.shift(72) - 1
    ret168 = close / close.shift(168) - 1
    atr_proxy = (high - low).rolling(24).mean() / close
    out: list[tuple[StrategySpec, pd.Series]] = []

    for win in [20, 48, 72, 96]:
        mid = close.rolling(win).mean()
        sd = close.rolling(win).std()
        for z in [2.0, 2.5, 3.0]:
            upper = mid + z * sd
            lower = mid - z * sd
            for hold in [6, 12, 24]:
                for tp, sl in [(12, 8), (16, 10), (20, 12), (28, 16)]:
                    sig = (close > upper) & (ret168 < 0.25)
                    spec = StrategySpec("bb_revert", "short", {"win": win, "z": z, "tp": tp, "sl": sl, "hold": hold})
                    out.append((spec, sig))
                    sig = (close < lower) & (ret168 > -0.25)
                    spec = StrategySpec("bb_revert", "long", {"win": win, "z": z, "tp": tp, "sl": sl, "hold": hold})
                    out.append((spec, sig))

    r = rsi(close, 14)
    ma72 = close.rolling(72).mean()
    for hold in [6, 12, 24]:
        for tp, sl in [(10, 8), (14, 10), (18, 12)]:
            for thr in [20, 25, 30]:
                sig = (r < thr) & (ret72 > -0.18) & (atr_proxy > 0.003)
                out.append((StrategySpec("rsi_revert", "long", {"thr": thr, "tp": tp, "sl": sl, "hold": hold}), sig))
            for thr in [70, 75, 80]:
                sig = (r > thr) & (ret72 < 0.18) & (atr_proxy > 0.003)
                out.append((StrategySpec("rsi_revert", "short", {"thr": thr, "tp": tp, "sl": sl, "hold": hold}), sig))
            sig = (close > ma72) & (r < 40) & (ret24 < 0) & (ret168 > 0)
            out.append((StrategySpec("trend_pullback", "long", {"tp": tp, "sl": sl, "hold": hold}), sig))
            sig = (close < ma72) & (r > 60) & (ret24 > 0) & (ret168 < 0)
            out.append((StrategySpec("trend_pullback", "short", {"tp": tp, "sl": sl, "hold": hold}), sig))

    for look in [24, 48, 96]:
        hh = high.shift(1).rolling(look).max()
        ll = low.shift(1).rolling(look).min()
        for hold in [6, 12, 24]:
            for tp, sl in [(12, 8), (18, 12), (28, 16)]:
                sig = (close > hh) & (ret168 > -0.10)
                out.append((StrategySpec("donchian_break", "long", {"look": look, "tp": tp, "sl": sl, "hold": hold}), sig))
                sig = (close < ll) & (ret168 < 0.10)
                out.append((StrategySpec("donchian_break", "short", {"look": look, "tp": tp, "sl": sl, "hold": hold}), sig))

    for look in [12, 24, 48]:
        mom = close / close.shift(look) - 1
        for hold in [3, 6, 12]:
            for tp, sl in [(8, 7), (12, 9), (16, 12)]:
                for thr in [0.015, 0.025, 0.04]:
                    sig = (mom > thr) & (atr_proxy > 0.003)
                    out.append((StrategySpec("mom_continue", "long", {"look": look, "thr": thr, "tp": tp, "sl": sl, "hold": hold}), sig))
                    sig = (mom < -thr) & (atr_proxy > 0.003)
                    out.append((StrategySpec("mom_continue", "short", {"look": look, "thr": thr, "tp": tp, "sl": sl, "hold": hold}), sig))
    return out


def summarize(symbol: str, spec: StrategySpec, trades: list[dict[str, Any]], cost_bps: float, stress_bps: float) -> dict[str, Any]:
    pnls = [t["pnl"] for t in trades]
    stress_penalty = (stress_bps - cost_bps) * 10 / 100.0
    stress_pnls = [p - stress_penalty for p in pnls]
    months = monthly_pnls(trades)
    splits = split_pnls(trades)
    wins = sum(1 for p in pnls if p > 0)
    return {
        "symbol": symbol_id(symbol),
        "ccxt_symbol": symbol,
        "base": base_asset(symbol),
        "synthetic_flag": base_asset(symbol) in SYNTHETIC_BASES,
        "strategy": spec.name,
        "family": spec.family,
        "side": spec.side,
        "params": spec.params,
        "trades": len(trades),
        "net": round(sum(pnls), 6),
        "stress40_net": round(sum(stress_pnls), 6),
        "win_rate": round(wins / len(pnls), 4) if pnls else 0.0,
        "pf": round(profit_factor(pnls), 4),
        "mdd": round(max_drawdown(pnls), 6),
        "avg": round(statistics.mean(pnls), 6) if pnls else 0.0,
        "median": round(statistics.median(pnls), 6) if pnls else 0.0,
        "splits": {k: round(v, 6) for k, v in splits.items()},
        "months": {k: round(v, 6) for k, v in sorted(months.items())},
    }


def evaluate_candidate(row: dict[str, Any], min_trades: int, strict: bool = True) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if row["trades"] < min_trades:
        reasons.append("trade_count")
    if row["net"] <= 0:
        reasons.append("net")
    if row["stress40_net"] <= 0:
        reasons.append("cost40")
    if row["pf"] < 1.5:
        reasons.append("pf")
    if not all(v > 0 for v in row["splits"].values()):
        reasons.append("split")
    if strict and (not row["months"] or not all(v > 0 for v in row["months"].values())):
        reasons.append("month")
    return not reasons, reasons


def fetch_depth(ex: ccxt.Exchange, symbol: str) -> dict[str, Any]:
    try:
        ob = ex.fetch_order_book(symbol, limit=10)
        bids = ob.get("bids") or []
        asks = ob.get("asks") or []
        bid_depth = sum(float(p) * float(a) for p, a in bids[:5])
        ask_depth = sum(float(p) * float(a) for p, a in asks[:5])
        best_bid = float(bids[0][0]) if bids else 0.0
        best_ask = float(asks[0][0]) if asks else 0.0
        mid = (best_bid + best_ask) / 2 if best_bid and best_ask else 0.0
        spread_bps = (best_ask - best_bid) / mid * 10000 if mid else None
        return {
            "depth_top5_bid_usd": round(bid_depth, 2),
            "depth_top5_ask_usd": round(ask_depth, 2),
            "depth_top5_min_usd": round(min(bid_depth, ask_depth), 2),
            "orderbook_spread_bps": round(spread_bps, 4) if spread_bps is not None else None,
        }
    except Exception as exc:
        return {"depth_error": repr(exc)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-n", type=int, default=120)
    ap.add_argument("--bars", type=int, default=1400)
    ap.add_argument("--timeframe", default="1h")
    ap.add_argument("--min-trades", type=int, default=28)
    ap.add_argument("--cost-bps", type=float, default=12.0)
    ap.add_argument("--stress-bps", type=float, default=40.0)
    ap.add_argument("--depth-min", type=float, default=30000.0)
    ap.add_argument("--spread-max-bps", type=float, default=2.5)
    ap.add_argument("--tag", default="all_market", help="Output tag for report filenames.")
    args = ap.parse_args()
    json_out = OUT_DIR / f"g1167_broad_{args.tag}_search_20260516.json"
    md_out = OUT_DIR / f"g1167_broad_{args.tag}_search_20260516.md"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ex = ccxt.bitget({"enableRateLimit": True, "options": {"defaultType": "swap"}})
    selected, universe_meta = list_universe(ex, args.top_n)

    all_rows: list[dict[str, Any]] = []
    fetch_meta: dict[str, Any] = {}
    rejects: dict[str, int] = {}
    for idx, sym in enumerate(selected, 1):
        print(f"[{idx}/{len(selected)}] {sym}", flush=True)
        try:
            bars = fetch_ohlcv_cached(ex, sym, args.timeframe, args.bars)
            meta = validate_bars(bars, args.timeframe)
            fetch_meta[symbol_id(sym)] = meta
            if meta["bars"] < 1000 or meta["gaps"]:
                rejects["data_gap_or_short"] = rejects.get("data_gap_or_short", 0) + 1
                continue
            df = to_frame(bars)
            best_for_symbol: list[dict[str, Any]] = []
            for spec, signal in strategy_grid(df):
                trades = simulate(
                    df,
                    signal,
                    spec.side,
                    tp_roe=float(spec.params["tp"]),
                    sl_roe=float(spec.params["sl"]),
                    hold=int(spec.params["hold"]),
                    leverage=10.0,
                    cost_bps=args.cost_bps,
                )
                if len(trades) < 5:
                    continue
                row = summarize(sym, spec, trades, args.cost_bps, args.stress_bps)
                ok, why = evaluate_candidate(row, args.min_trades, strict=True)
                row["strict_pass_pre_liquidity"] = ok
                row["reject_reasons"] = why
                best_for_symbol.append(row)
            best_for_symbol.sort(key=lambda r: (r["strict_pass_pre_liquidity"], r["stress40_net"], r["net"], r["trades"]), reverse=True)
            all_rows.extend(best_for_symbol[:12])
            for r in best_for_symbol[:12]:
                if r["reject_reasons"]:
                    for reason in r["reject_reasons"]:
                        rejects[reason] = rejects.get(reason, 0) + 1
        except Exception as exc:
            fetch_meta[symbol_id(sym)] = {"error": repr(exc)}
            rejects["fetch_or_eval_error"] = rejects.get("fetch_or_eval_error", 0) + 1

    all_rows.sort(key=lambda r: (r["strict_pass_pre_liquidity"], r["stress40_net"], r["net"], r["trades"]), reverse=True)
    depth_symbols = sorted({r["ccxt_symbol"] for r in all_rows[:100] if r["trades"] >= 10})
    depth = {}
    for sym in depth_symbols:
        depth[symbol_id(sym)] = fetch_depth(ex, sym)
        time.sleep(ex.rateLimit / 1000 if getattr(ex, "rateLimit", 0) else 0.05)

    ticker_by_id = {r["id"]: r for r in universe_meta["selected"]}
    liquid_rows: list[dict[str, Any]] = []
    for row in all_rows:
        tid = row["symbol"]
        row["liquidity"] = {
            **{k: ticker_by_id.get(tid, {}).get(k) for k in ["quote_volume", "spread_bps"]},
            **depth.get(tid, {}),
        }
        spread = row["liquidity"].get("orderbook_spread_bps")
        if spread is None:
            spread = row["liquidity"].get("spread_bps")
        depth_min = safe_float(row["liquidity"].get("depth_top5_min_usd"), -1)
        liquid = (
            row["strict_pass_pre_liquidity"]
            and spread is not None
            and spread <= args.spread_max_bps
            and depth_min >= args.depth_min
            and not row["synthetic_flag"]
        )
        row["strict_liquid_crypto_pass"] = bool(liquid)
        if liquid:
            liquid_rows.append(row)

    liquid_rows.sort(key=lambda r: (r["stress40_net"], r["net"], r["trades"]), reverse=True)
    pre_liq = [r for r in all_rows if r["strict_pass_pre_liquidity"]]
    pre_liq_crypto = [r for r in pre_liq if not r["synthetic_flag"]]
    result = {
        "generated_at": now_iso(),
        "request": "Stop live and search broader for a high-profit, high-entry-frequency, all-around superior replacement for G1167.",
        "safety": {
            "orders_sent": False,
            "paper_services_started": False,
            "data_source": "public Bitget USDT-FUTURES via ccxt",
        },
        "settings": vars(args),
        "universe": universe_meta,
        "fetch_meta": fetch_meta,
        "reject_counts_top_rows": rejects,
        "summary": {
            "evaluated_symbols": len(selected),
            "result_rows_kept": len(all_rows),
            "strict_pass_pre_liquidity": len(pre_liq),
            "strict_pass_pre_liquidity_crypto_only": len(pre_liq_crypto),
            "strict_liquid_crypto_pass": len(liquid_rows),
        },
        "strict_liquid_crypto_passers": liquid_rows,
        "strict_pass_pre_liquidity_top": pre_liq[:30],
        "top_candidates_overall": all_rows[:50],
    }
    json_out.write_text(json.dumps(result, ensure_ascii=False, indent=2))

    lines = [
        "# G1167 Broad All-Market Search - 2026-05-16",
        "",
        "## Safety",
        "",
        "- Live orders: not sent.",
        "- Oracle paper services: not started.",
        "- Data: public Bitget USDT-FUTURES through ccxt.",
        "",
        "## Search Scope",
        "",
        f"- Active Bitget USDT swaps: {universe_meta['total_active_usdt_swaps']}",
        f"- Evaluated top quote-volume symbols: {len(selected)}",
        f"- Timeframe/window: {args.timeframe}, {args.bars} bars",
        f"- Strategy rows kept after sweep: {len(all_rows)}",
        "",
        "## Fixed Gates",
        "",
        f"- Trades >= {args.min_trades}",
        "- Net > 0",
        "- Train/validation/test all > 0",
        "- Every active month > 0",
        "- Profit factor >= 1.5",
        f"- 40bps cost-stress net > 0",
        f"- Spread <= {args.spread_max_bps}bps",
        f"- Top-5 book depth >= {args.depth_min:,.0f} USDT",
        "- Synthetic stock/commodity-like perps excluded from final live-eligible pass.",
        "",
        "## Result",
        "",
        f"- Strict pre-liquidity passers: {len(pre_liq)}",
        f"- Strict pre-liquidity crypto-only passers: {len(pre_liq_crypto)}",
        f"- Strict liquid crypto passers: {len(liquid_rows)}",
        "",
    ]
    if liquid_rows:
        lines += [
            "| Rank | Symbol | Strategy | Trades | Net | Stress40 | WR | PF | MDD | Depth | Spread |",
            "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for i, r in enumerate(liquid_rows[:20], 1):
            liq = r.get("liquidity") or {}
            lines.append(
                f"| {i} | {r['symbol']} | `{r['strategy']}` | {r['trades']} | {r['net']:+.2f} | "
                f"{r['stress40_net']:+.2f} | {r['win_rate']:.1%} | {r['pf']:.2f} | {r['mdd']:+.2f} | "
                f"{safe_float(liq.get('depth_top5_min_usd')):,.0f} | {safe_float(liq.get('orderbook_spread_bps'), safe_float(liq.get('spread_bps'))):.2f} |"
            )
    else:
        lines += [
            "No strategy passed the full high-profit/high-frequency/live-suitability gate.",
            "",
            "Top rows below are diagnostic only; they failed at least one fixed gate.",
        ]

    lines += [
        "",
        "## Diagnostic Top Rows",
        "",
        "| Rank | Symbol | Strategy | Trades | Net | Stress40 | WR | PF | MDD | Rejects |",
        "|---:|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for i, r in enumerate(all_rows[:25], 1):
        lines.append(
            f"| {i} | {r['symbol']} | `{r['strategy']}` | {r['trades']} | {r['net']:+.2f} | "
            f"{r['stress40_net']:+.2f} | {r['win_rate']:.1%} | {r['pf']:.2f} | {r['mdd']:+.2f} | "
            f"{','.join(r['reject_reasons']) or '-'} |"
        )
    lines += [
        "",
        "## Output",
        "",
        f"- JSON: `{json_out}`",
        f"- Markdown: `{md_out}`",
        "",
    ]
    md_out.write_text("\n".join(lines) + "\n")
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print(md_out)
    print(json_out)


if __name__ == "__main__":
    main()
