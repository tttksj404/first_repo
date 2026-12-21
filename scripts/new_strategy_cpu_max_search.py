#!/usr/bin/env python3
"""CPU-heavy offline NEW_STRATEGY search.

This runner uses local historical candles only. It does not start paper/live
services and does not place orders. It is intentionally broad and CPU-bound:
each task evaluates one genuinely new strategy cell with next-5m-open execution,
latency/cost stress, OOS split, segment robustness, and intrabar MAE.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import concurrent.futures.process as cf_process
import json
import math
import os
import statistics
import time
from bisect import bisect_left
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
HIST = ROOT / "quant_runtime" / "historical"
OUT = ROOT / "quant_runtime" / "output"

try:
    os.sysconf("SC_SEM_NSEMS_MAX")
except (AttributeError, OSError, PermissionError, ValueError):
    cf_process._check_system_limits = lambda: None


@dataclass(frozen=True)
class Task:
    family: str
    symbol: str
    params: dict[str, Any]


def _load_bars(symbol: str, interval: str) -> list[dict[str, float]]:
    p = HIST / symbol / f"{interval}.json"
    rows = json.loads(p.read_text())
    out: list[dict[str, float]] = []
    for r in rows:
        c = float(r.get("close_price") or 0.0)
        h = float(r.get("high_price") or c)
        l = float(r.get("low_price") or c)
        o = float(r.get("open_price") or c)
        if c > 0 and h > 0 and l > 0 and o > 0:
            out.append(
                {
                    "ts": float(int(r["open_time"])),
                    "open": o,
                    "high": h,
                    "low": l,
                    "close": c,
                    "quote_volume": float(r.get("quote_volume") or 0.0),
                }
            )
    return out


def _ema(vals: list[float], n: int) -> list[float]:
    out: list[float] = []
    a = 2.0 / (n + 1.0)
    e: float | None = None
    for v in vals:
        e = v if e is None else a * v + (1.0 - a) * e
        out.append(e)
    return out


def _stats(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0}
    s = sorted(vals)
    trimmed = s[: max(1, int(len(s) * 0.9))] if len(s) >= 10 else s
    return {
        "n": len(vals),
        "mean_bps": round(sum(vals) / len(vals), 3),
        "median_bps": round(statistics.median(vals), 3),
        "trim_top10_mean_bps": round(sum(trimmed) / len(trimmed), 3),
        "winrate": round(sum(v > 0 for v in vals) / len(vals), 3),
        "p10_bps": round(s[max(0, int(len(s) * 0.10) - 1)], 3),
        "p25_bps": round(s[max(0, int(len(s) * 0.25) - 1)], 3),
        "p90_bps": round(s[min(len(s) - 1, int(len(s) * 0.90))], 3),
        "max_loss_bps": round(s[0], 3),
        "max_win_bps": round(s[-1], 3),
    }


def _mdd(vals: list[float]) -> float:
    eq = 0.0
    peak = 0.0
    dd = 0.0
    for v in vals:
        eq += v
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return round(dd, 3)


def _segments(trades: list[dict[str, Any]], cost: float, split_ts: int) -> list[dict[str, Any]]:
    test = sorted([t for t in trades if t["ts"] >= split_ts], key=lambda t: t["ts"])
    out: list[dict[str, Any]] = []
    for k in range(4):
        a = int(len(test) * k / 4)
        b = int(len(test) * (k + 1) / 4)
        vals = [t["gross_bps"] - cost for t in test[a:b]]
        st = _stats(vals)
        st["segment"] = k + 1
        st["mdd_bps"] = _mdd(vals)
        out.append(st)
    return out


def _indicators(h1: list[dict[str, float]]) -> dict[str, list[float]]:
    c = [r["close"] for r in h1]
    h = [r["high"] for r in h1]
    l = [r["low"] for r in h1]
    trs: list[float] = []
    rets: list[float] = [0.0]
    for i, r in enumerate(h1):
        pc = c[i - 1] if i else r["close"]
        trs.append(max(r["high"] - r["low"], abs(r["high"] - pc), abs(r["low"] - pc)) / r["close"] * 10000.0)
        if i:
            rets.append((c[i] / c[i - 1] - 1.0) * 10000.0)
    atr14: list[float] = []
    rv24: list[float] = []
    for i in range(len(h1)):
        w = trs[max(0, i - 13) : i + 1]
        atr14.append(sum(w) / len(w))
        rw = rets[max(0, i - 23) : i + 1]
        rv24.append(statistics.pstdev(rw) if len(rw) >= 6 else 0.0)
    return {
        "close": c,
        "high": h,
        "low": l,
        "ema20": _ema(c, 20),
        "ema50": _ema(c, 50),
        "ema200": _ema(c, 200),
        "atr14": atr14,
        "rv24": rv24,
    }


def _execute_5m(
    m5: list[dict[str, float]],
    m5_ts: list[int],
    *,
    signal_close_ts: int,
    side: int,
    hold_hours: int,
    latency_min: int,
) -> dict[str, Any] | None:
    entry_after = signal_close_ts + latency_min * 60_000
    ei = bisect_left(m5_ts, entry_after)
    if ei >= len(m5):
        return None
    exit_after = int(m5[ei]["ts"]) + hold_hours * 60 * 60_000
    xi = bisect_left(m5_ts, exit_after)
    if xi >= len(m5):
        return None
    entry = m5[ei]["open"]
    exitp = m5[xi]["close"]
    path = m5[ei : xi + 1]
    if side > 0:
        gross = (exitp / entry - 1.0) * 10000.0
        mae = min((b["low"] / entry - 1.0) * 10000.0 for b in path)
        mfe = max((b["high"] / entry - 1.0) * 10000.0 for b in path)
    else:
        gross = (1.0 - exitp / entry) * 10000.0
        mae = min((1.0 - b["high"] / entry) * 10000.0 for b in path)
        mfe = max((1.0 - b["low"] / entry) * 10000.0 for b in path)
    return {
        "ts": int(m5[ei]["ts"]),
        "side": "long" if side > 0 else "short",
        "gross_bps": gross,
        "mae_bps": mae,
        "mfe_bps": mfe,
    }


def _signals(task: Task, h1: list[dict[str, float]], ind: dict[str, list[float]]) -> list[dict[str, Any]]:
    p = task.params
    c = ind["close"]
    h = ind["high"]
    l = ind["low"]
    atr = ind["atr14"]
    ema20 = ind["ema20"]
    ema50 = ind["ema50"]
    ema200 = ind["ema200"]
    rv24 = ind["rv24"]
    look = int(p.get("lookback", 24))
    sigs: list[dict[str, Any]] = []
    cooldown_until = -1
    start = max(260, look + 60)

    for i in range(start, len(h1) - int(p.get("hold", 24)) - 2):
        if i < cooldown_until:
            continue
        side = 0
        if task.family == "vol_contraction_breakout":
            atr_q = float(p["atr_q"])
            hist = atr[max(0, i - 240) : i]
            if len(hist) < 100:
                continue
            if atr[i - 1] > sorted(hist)[int(len(hist) * atr_q)]:
                continue
            hi = max(h[i - look : i])
            lo = min(l[i - look : i])
            if c[i] > hi:
                side = 1
            elif c[i] < lo:
                side = -1
        elif task.family == "range_expansion_continuation":
            mult = float(p["atr_mult"])
            edge = float(p["edge"])
            rng = h[i] - l[i]
            if rng <= 0:
                continue
            if rng / c[i] * 10000.0 < atr[i - 1] * mult:
                continue
            pos = (c[i] - l[i]) / rng
            if pos >= edge:
                side = 1
            elif pos <= 1.0 - edge:
                side = -1
        elif task.family == "ema_pullback_continuation":
            z = float(p["pullback_atr"])
            up = ema20[i] > ema50[i] > ema200[i]
            down = ema20[i] < ema50[i] < ema200[i]
            dist = (c[i] / ema20[i] - 1.0) * 10000.0
            if up and -atr[i] * z <= dist <= 0:
                side = 1
            elif down and 0 <= dist <= atr[i] * z:
                side = -1
        elif task.family == "rsi_range_reversion":
            period = int(p.get("rsi_period", 14))
            if i < period + 5:
                continue
            diffs = [c[j] - c[j - 1] for j in range(i - period + 1, i + 1)]
            gains = sum(max(x, 0.0) for x in diffs) / period
            losses = sum(max(-x, 0.0) for x in diffs) / period
            rsi = 100.0 if losses == 0 else 100.0 - 100.0 / (1.0 + gains / losses)
            if rv24[i] > float(p["max_rv"]):
                continue
            if rsi <= float(p["low"]):
                side = 1
            elif rsi >= float(p["high"]):
                side = -1
        elif task.family == "multi_tf_momentum":
            short = int(p["short"])
            long = int(p["long"])
            if i < long:
                continue
            mom_s = c[i] / c[i - short] - 1.0
            mom_l = c[i] / c[i - long] - 1.0
            if mom_s > float(p["thr"]) and mom_l > 0 and ema50[i] > ema200[i]:
                side = 1
            elif mom_s < -float(p["thr"]) and mom_l < 0 and ema50[i] < ema200[i]:
                side = -1
        if side == 0:
            continue
        if p.get("trend_filter"):
            if side > 0 and ema50[i] <= ema200[i]:
                continue
            if side < 0 and ema50[i] >= ema200[i]:
                continue
        signal_close_ts = int(h1[i]["ts"]) + 60 * 60_000
        sigs.append({"signal_close_ts": signal_close_ts, "side": side})
        cooldown_until = i + int(p.get("cooldown", p.get("hold", 24)))
    return sigs


def _evaluate_task(task: Task) -> dict[str, Any]:
    h1 = _load_bars(task.symbol, "1h")
    m5 = _load_bars(task.symbol, "5m")
    if len(h1) < 1200 or len(m5) < 1200:
        return {"family": task.family, "symbol": task.symbol, "params": task.params, "error": "insufficient_history"}
    ind = _indicators(h1)
    m5_ts = [int(r["ts"]) for r in m5]
    split_ts = int(h1[int(len(h1) * 0.7)]["ts"])
    sigs = _signals(task, h1, ind)
    out: dict[str, Any] = {"family": task.family, "symbol": task.symbol, "params": task.params, "signal_count": len(sigs), "latency": {}}
    for latency in (5, 15, 30):
        trades = [
            t
            for s in sigs
            if (t := _execute_5m(m5, m5_ts, signal_close_ts=s["signal_close_ts"], side=s["side"], hold_hours=int(task.params.get("hold", 24)), latency_min=latency))
        ]
        latency_result: dict[str, Any] = {
            "n_trades": len(trades),
            "mae_test": _stats([t["mae_bps"] for t in trades if t["ts"] >= split_ts]),
            "costs": {},
        }
        for cost in (40, 60, 80, 100, 120):
            train = [t["gross_bps"] - cost for t in trades if t["ts"] < split_ts]
            test = [t["gross_bps"] - cost for t in trades if t["ts"] >= split_ts]
            latency_result["costs"][str(cost)] = {
                "train": _stats(train),
                "test": _stats(test),
                "test_mdd_bps": _mdd(test),
                "test_segments": _segments(trades, cost, split_ts),
            }
        out["latency"][str(latency)] = latency_result

    c5_60 = out["latency"]["5"]["costs"]["60"]
    c15_60 = out["latency"]["15"]["costs"]["60"]
    c5_40 = out["latency"]["5"]["costs"]["40"]
    pos_segments = sum(1 for s in c5_60["test_segments"] if s.get("mean_bps", -999.0) > 0)
    mae_p10 = out["latency"]["5"]["mae_test"].get("p10_bps", -99999.0)
    out["strict_pass"] = (
        c5_60["train"].get("n", 0) >= 30
        and c5_60["test"].get("n", 0) >= 15
        and c5_60["train"].get("mean_bps", -999.0) > 0
        and c5_60["test"].get("mean_bps", -999.0) > 0
        and c5_60["test"].get("median_bps", -999.0) > 0
        and c15_60["test"].get("mean_bps", -999.0) > 0
        and c5_40["test"].get("trim_top10_mean_bps", -999.0) > 0
        and pos_segments >= 3
        and mae_p10 > -1500
    )
    out["score"] = round(
        c5_60["test"].get("trim_top10_mean_bps", -999.0)
        + 0.03 * min(c5_60["test"].get("n", 0), 200)
        + (25.0 if out["strict_pass"] else 0.0),
        3,
    )
    return out


def _build_tasks(symbols: list[str]) -> list[Task]:
    buckets: dict[tuple[str, str], list[Task]] = {}

    def add(task: Task) -> None:
        buckets.setdefault((task.family, task.symbol), []).append(task)

    for symbol in symbols:
        for look in (12, 18, 24, 30, 36, 48, 72):
            for hold in (6, 12, 18, 24, 30, 36):
                for atr_q in (0.15, 0.2, 0.25, 0.3, 0.35, 0.45):
                    for trend in (False, True):
                        add(Task("vol_contraction_breakout", symbol, {"lookback": look, "hold": hold, "atr_q": atr_q, "trend_filter": trend}))
        for hold in (6, 12, 18, 24, 30, 36):
            for atr_mult in (1.1, 1.25, 1.5, 2.0, 2.5):
                for edge in (0.65, 0.75, 0.85, 0.9):
                    for trend in (False, True):
                        add(Task("range_expansion_continuation", symbol, {"hold": hold, "atr_mult": atr_mult, "edge": edge, "trend_filter": trend}))
        for hold in (6, 12, 18, 24, 36):
            for pullback in (0.15, 0.3, 0.5, 0.75, 1.0):
                add(Task("ema_pullback_continuation", symbol, {"hold": hold, "pullback_atr": pullback}))
        for hold in (6, 12, 18, 24):
            for low, high in ((20, 80), (25, 75), (30, 70), (35, 65)):
                for max_rv in (80, 120, 180, 260):
                    add(Task("rsi_range_reversion", symbol, {"hold": hold, "low": low, "high": high, "max_rv": max_rv}))
        for hold in (6, 12, 24, 36):
            for short, long in ((6, 24), (12, 48), (24, 72)):
                for thr in (0.01, 0.02, 0.035, 0.05):
                    add(Task("multi_tf_momentum", symbol, {"hold": hold, "short": short, "long": long, "thr": thr}))

    tasks: list[Task] = []
    ordered_keys = sorted(buckets)
    max_bucket_len = max((len(v) for v in buckets.values()), default=0)
    for idx in range(max_bucket_len):
        for key in ordered_keys:
            bucket = buckets[key]
            if idx < len(bucket):
                tasks.append(bucket[idx])
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--max-tasks", type=int, default=0, help="0 means all tasks")
    parser.add_argument("--max-pending", type=int, default=0, help="0 means workers*2")
    parser.add_argument("--symbols", default="")
    parser.add_argument("--output-prefix", default="new_strategy_cpu_max_search")
    args = parser.parse_args()

    if args.symbols:
        symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]
    else:
        symbols = sorted(p.name for p in HIST.glob("*") if (p / "1h.json").exists() and (p / "5m.json").exists())
    tasks = _build_tasks(symbols)
    if args.max_tasks and args.max_tasks > 0:
        tasks = tasks[: args.max_tasks]

    OUT.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    jsonl_path = OUT / f"{args.output_prefix}_{run_id}.jsonl"
    json_path = OUT / f"{args.output_prefix}_{run_id}.json"
    md_path = OUT / f"{args.output_prefix}_{run_id}.md"
    latest_path = OUT / "new_strategy_cpu_max_search_latest.json"

    started = time.time()
    results: list[dict[str, Any]] = []
    max_workers = max(1, args.workers)
    max_pending = args.max_pending if args.max_pending and args.max_pending > 0 else max_workers * 2
    with jsonl_path.open("w") as jf, cf.ProcessPoolExecutor(max_workers=max_workers) as pool:
        next_task = 0
        pending: set[cf.Future[dict[str, Any]]] = set()

        def submit_until_full() -> None:
            nonlocal next_task
            while next_task < len(tasks) and len(pending) < max_pending:
                pending.add(pool.submit(_evaluate_task, tasks[next_task]))
                next_task += 1

        submit_until_full()
        completed = 0
        while pending:
            done, pending = cf.wait(pending, return_when=cf.FIRST_COMPLETED)
            for fut in done:
                completed += 1
                try:
                    row = fut.result()
                except Exception as exc:  # keep the search alive
                    row = {"error": repr(exc)}
                results.append(row)
                jf.write(json.dumps(row, sort_keys=True) + "\n")
                if completed % 50 == 0:
                    jf.flush()
                    latest_path.write_text(
                        json.dumps(
                            {
                                "run_id": run_id,
                                "completed": completed,
                                "total": len(tasks),
                                "elapsed_sec": round(time.time() - started, 1),
                                "jsonl": str(jsonl_path),
                            },
                            indent=2,
                        )
                    )
            submit_until_full()

    valid = [r for r in results if not r.get("error")]
    strict = [r for r in valid if r.get("strict_pass")]
    valid.sort(key=lambda r: (bool(r.get("strict_pass")), float(r.get("score", -9999))), reverse=True)
    by_family: dict[str, int] = {}
    for r in valid:
        by_family[r["family"]] = by_family.get(r["family"], 0) + 1
    payload = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "NEW_STRATEGY CPU-max local/offline search; excludes G1167 parameter/portfolio variants",
        "workers": args.workers,
        "symbols": symbols,
        "tasks_total": len(tasks),
        "elapsed_sec": round(time.time() - started, 3),
        "families_evaluated": by_family,
        "strict_pass_count": len(strict),
        "paper_candidate_count": len(strict),
        "live_ready_count": 0,
        "top_results": valid[:100],
        "strict_passes": strict[:100],
        "oracle_slot_decision": "NO_NEW_PAPER_SLOT: offline search only; no paper/live/order process started.",
    }
    json_path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    latest_path.write_text(json.dumps({"run_id": run_id, "json": str(json_path), "md": str(md_path), "strict_pass_count": len(strict), "tasks_total": len(tasks)}, indent=2))

    lines = [
        f"# NEW_STRATEGY CPU-max search {run_id}",
        "",
        "- Scope: local/offline only, not G1167 tuning",
        f"- Workers: {args.workers}",
        f"- Symbols: {', '.join(symbols)}",
        f"- Tasks: {len(tasks)}",
        f"- Strict passes: {len(strict)}",
        "- Live-ready: 0",
        "- Oracle: no paper slot started",
        "",
        "## Families",
    ]
    for fam, n in sorted(by_family.items()):
        lines.append(f"- {fam}: {n}")
    lines.append("")
    lines.append("## Top Results")
    for r in valid[:25]:
        c60 = r.get("latency", {}).get("5", {}).get("costs", {}).get("60", {})
        test = c60.get("test", {})
        train = c60.get("train", {})
        mae = r.get("latency", {}).get("5", {}).get("mae_test", {})
        lines.append(
            f"- pass={r.get('strict_pass')} score={r.get('score')} {r.get('family')} {r.get('symbol')} params={r.get('params')} "
            f"| train60={train.get('mean_bps')} test60={test.get('mean_bps')} median={test.get('median_bps')} "
            f"trim={test.get('trim_top10_mean_bps')} n={test.get('n')} mae_p10={mae.get('p10_bps')}"
        )
    md_path.write_text("\n".join(lines))
    print(json_path)
    print(md_path)
    print(jsonl_path)
    print(f"strict_pass={len(strict)} tasks={len(tasks)} elapsed={payload['elapsed_sec']}s")


if __name__ == "__main__":
    main()
