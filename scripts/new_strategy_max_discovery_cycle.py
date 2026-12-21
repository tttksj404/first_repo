#!/usr/bin/env python3
"""Run one maximum local NEW_STRATEGY discovery cycle.

Research-only. Uses local CPU for offline source generation and then refreshes
the live-parity pipeline, broad family catalog, and strict proxy consolidator.
Never starts paper/live services and never places orders.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
LOCK_PATH = STATE_DIR / "max_discovery_cycle.lock"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _is_process_running(marker: str) -> bool:
    proc = subprocess.run(
        ["ps", "-axo", "pid=,ppid=,command="],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    pids = []
    current = str(os.getpid())
    parent = str(os.getppid())
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        pid, ppid, cmd = parts
        if pid in {current, parent}:
            continue
        if ppid == current:
            continue
        exe = cmd.split(None, 1)[0].lower()
        if "python" not in Path(exe).name.lower():
            continue
        if marker not in cmd:
            continue
        pids.append(pid)
    return bool(pids)


def _lock_active(stale_seconds: int) -> bool:
    if not LOCK_PATH.exists():
        return False
    try:
        payload = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
        pid = int(payload.get("pid") or 0)
        started = float(payload.get("started_epoch") or 0)
    except (OSError, json.JSONDecodeError, ValueError):
        return False
    if started and time.time() - started > stale_seconds:
        return False
    if pid > 0:
        proc = subprocess.run(["kill", "-0", str(pid)], capture_output=True, text=True, check=False)
        return proc.returncode == 0
    return True


def _write_lock() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOCK_PATH.write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "started_at_utc": _now(),
                "started_epoch": time.time(),
                "mode": "max_local_cpu_new_strategy_discovery",
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )


def _run(cmd: list[str], *, skip_on_running: str | None = None) -> dict[str, object]:
    if skip_on_running and _is_process_running(skip_on_running):
        return {
            "cmd": cmd,
            "status": "SKIPPED_ALREADY_RUNNING",
            "started_at_utc": _now(),
            "finished_at_utc": _now(),
        }
    started = _now()
    proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=False)
    return {
        "cmd": cmd,
        "status": "OK" if proc.returncode == 0 else "FAILED",
        "returncode": proc.returncode,
        "started_at_utc": started,
        "finished_at_utc": _now(),
        "stdout_tail": proc.stdout[-4000:],
        "stderr_tail": proc.stderr[-4000:],
    }


def _latest_fresh_full_cpu_run(min_tasks: int, min_age_minutes: int) -> dict[str, object] | None:
    paths = [p for p in OUT.glob("new_strategy_cpu_max_search_*.json") if "smoketest" not in p.name and p.name != "new_strategy_cpu_max_search_latest.json"]
    paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    now = time.time()
    for path in paths:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        tasks = int(payload.get("tasks_total") or 0)
        if tasks < min_tasks:
            continue
        age_minutes = (now - path.stat().st_mtime) / 60.0
        if age_minutes <= min_age_minutes:
            return {
                "path": str(path.relative_to(ROOT)),
                "tasks_total": tasks,
                "age_minutes": round(age_minutes, 2),
                "strict_pass_count": payload.get("strict_pass_count"),
                "reason": "fresh_full_cpu_search_exists",
            }
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--lock-stale-seconds", type=int, default=6 * 60 * 60)
    parser.add_argument("--skip-source-if-running", action="store_true", default=True)
    parser.add_argument("--frontier-cycles", type=int, default=10)
    parser.add_argument("--cpu-max-min-age-minutes", type=int, default=24 * 60)
    parser.add_argument("--min-full-cpu-tasks", type=int, default=10_000)
    args = parser.parse_args()

    if _is_process_running("new_strategy_max_discovery_cycle.py"):
        print("SKIP: another max discovery cycle process already active")
        return 0

    if _lock_active(args.lock_stale_seconds):
        print(f"SKIP: max discovery cycle already active: {LOCK_PATH}")
        return 0

    _write_lock()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    summary_path = OUT / f"new_strategy_max_discovery_cycle_{run_id}.json"
    steps: list[dict[str, object]] = []
    try:
        workers = max(1, int(args.workers))
        fresh_cpu = _latest_fresh_full_cpu_run(args.min_full_cpu_tasks, args.cpu_max_min_age_minutes)
        if fresh_cpu:
            steps.append(
                {
                    "cmd": [sys.executable, "scripts/new_strategy_cpu_max_search.py", "--max-tasks", "0"],
                    "status": "SKIPPED_FRESH_FULL_CPU_SEARCH",
                    "started_at_utc": _now(),
                    "finished_at_utc": _now(),
                    "detail": fresh_cpu,
                }
            )
        else:
            steps.append(
                _run(
                    [
                        sys.executable,
                        "scripts/new_strategy_cpu_max_search.py",
                        "--workers",
                        str(workers),
                        "--max-tasks",
                        "0",
                        "--max-pending",
                        str(max(2, workers * 2)),
                    ],
                    skip_on_running="new_strategy_cpu_max_search.py" if args.skip_source_if_running else None,
                )
            )

        for idx in range(max(1, int(args.frontier_cycles))):
            steps.append(
                _run(
                    [sys.executable, "scripts/new_strategy_infinite_frontier_cycle.py"],
                    skip_on_running="new_strategy_infinite_frontier_cycle.py" if args.skip_source_if_running else None,
                )
            )
            if steps[-1].get("status") == "SKIPPED_ALREADY_RUNNING":
                break
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_broad_live_parity_pipeline.py",
                    "--limit-files",
                    "200",
                    "--top",
                    "150",
                    "--frontier-width",
                    "48",
                ]
            )
        )
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_family_candidate_catalog.py",
                    "--limit-files",
                    "200",
                    "--per-family",
                    "3",
                    "--top",
                    "200",
                ]
            )
        )
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_proxy_pass_consolidator.py",
                    "--limit-files",
                    "200",
                    "--top",
                    "100",
                ]
            )
        )
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_suitable_candidate_collector.py",
                    "--top",
                    "120",
                    "--per-family",
                    "10",
                    "--per-symbol",
                    "20",
                ]
            )
        )
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_execution_contract_builder.py",
                    "--limit",
                    "120",
                ]
            )
        )
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_stage2_live_parity_gate.py",
                    "--limit",
                    "120",
                ]
            )
        )
        steps.append(
            _run(
                [
                    sys.executable,
                    "scripts/new_strategy_pre_live_certifier.py",
                    "--limit",
                    "120",
                ]
            )
        )
        steps.append(_run([sys.executable, "scripts/new_strategy_root_cause_audit.py"]))
        payload = {
            "run_id": run_id,
            "generated_at_utc": _now(),
            "workers": workers,
            "steps": steps,
            "safety": {
                "no_live_trading_started": True,
                "no_paper_service_started": True,
                "no_orders_placed": True,
                "oracle_slot_decision": "NO_NEW_PAPER_SLOT: max local discovery only.",
            },
        }
        summary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(summary_path)
        for step in steps:
            print(f"{step['status']}: {' '.join(str(x) for x in step['cmd'])}")
        return 1 if any(step.get("status") == "FAILED" for step in steps) else 0
    finally:
        try:
            LOCK_PATH.unlink()
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
