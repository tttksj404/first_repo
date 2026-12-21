#!/usr/bin/env python3
"""Keep broad NEW_STRATEGY discovery running locally.

Research-only supervisor. It never starts live trading, never starts paper
services, never places orders, and never allocates Oracle paper slots.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "quant_runtime" / "output"
STATE_DIR = OUT / "new_strategy_broad_live_parity"
STATUS_PATH = STATE_DIR / "local_supervisor_status.json"
LOG_PATH = STATE_DIR / "local_supervisor.log"

SUPERVISOR_MARKER = "new_strategy_local_supervisor.py"
MAX_CYCLE_MARKER = "new_strategy_max_discovery_cycle.py"
SOURCE_MARKERS = (
    "new_strategy_infinite_frontier_cycle.py",
    "new_strategy_cpu_max_search.py",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _processes(marker: str) -> list[dict[str, str]]:
    proc = subprocess.run(
        ["ps", "-axo", "pid=,ppid=,etime=,command="],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    rows: list[dict[str, str]] = []
    current = str(os.getpid())
    parent = str(os.getppid())
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        pid, ppid, etime, command = parts
        if pid in {current, parent} or ppid == current:
            continue
        if marker not in command:
            continue
        exe = command.split(None, 1)[0].lower()
        if "python" not in Path(exe).name.lower():
            continue
        rows.append({"pid": pid, "ppid": ppid, "etime": etime, "command": command})
    return rows


def _active_discovery_processes() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for marker in (MAX_CYCLE_MARKER, *SOURCE_MARKERS):
        rows.extend(_processes(marker))
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for row in rows:
        pid = row["pid"]
        if pid in seen:
            continue
        seen.add(pid)
        unique.append(row)
    return unique


def _append_log(message: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {message}\n")


def _write_status(**updates: Any) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {}
    if STATUS_PATH.exists():
        try:
            payload = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = {}
    payload.update(updates)
    if updates.get("active") is True:
        payload.pop("stopped_at_utc", None)
    payload.update(
        {
            "pid": os.getpid(),
            "heartbeat_at_utc": _now(),
            "safety": {
                "no_live_trading_started": True,
                "no_paper_service_started": True,
                "no_orders_placed": True,
                "oracle_slot_decision": "NO_NEW_PAPER_SLOT",
            },
        }
    )
    STATUS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _terminate_process_group(pid: int, *, grace_seconds: int = 10) -> None:
    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    except PermissionError as exc:
        _append_log(f"WARN terminate_process_group permission pid={pid}: {exc}")
        return
    deadline = time.time() + grace_seconds
    while time.time() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.5)
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        return
    except PermissionError as exc:
        _append_log(f"WARN kill_process_group permission pid={pid}: {exc}")


def _run(cmd: list[str], *, phase: str, timeout_seconds: int) -> subprocess.CompletedProcess[str]:
    _append_log(f"START {phase}: {' '.join(cmd)}")
    _write_status(current_phase=phase, active_command=cmd, active_command_started_at_utc=_now())
    proc = subprocess.Popen(
        cmd,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    started = time.time()
    timed_out = False
    while proc.poll() is None:
        elapsed = time.time() - started
        if timeout_seconds > 0 and elapsed > timeout_seconds:
            timed_out = True
            _append_log(f"TIMEOUT {phase}: pid={proc.pid} elapsed={int(elapsed)}s timeout={timeout_seconds}s")
            _write_status(
                current_phase=f"recovering_timeout_{phase}",
                active_command=cmd,
                active_child_pid=proc.pid,
                active_command_elapsed_seconds=int(elapsed),
                timeout_seconds=timeout_seconds,
                active_discovery_processes=_active_discovery_processes(),
                **_status_snapshot(),
            )
            _terminate_process_group(proc.pid)
            break
        _write_status(
            current_phase=phase,
            active_command=cmd,
            active_child_pid=proc.pid,
            active_command_elapsed_seconds=int(elapsed),
            timeout_seconds=timeout_seconds,
            active_discovery_processes=_active_discovery_processes(),
            **_status_snapshot(),
        )
        time.sleep(30)
    stdout, stderr = proc.communicate()
    returncode = 124 if timed_out else proc.returncode
    if timed_out:
        stderr = (stderr or "") + f"\nTIMEOUT: {phase} exceeded {timeout_seconds}s and was terminated.\n"
    if stdout:
        _append_log(f"STDOUT {phase}: {stdout[-4000:]}")
    if stderr:
        _append_log(f"STDERR {phase}: {stderr[-4000:]}")
    _append_log(f"END {phase}: returncode={returncode}")
    _write_status(active_command=None, active_child_pid=None)
    return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)


def _latest_json_meta(name: str) -> dict[str, Any] | None:
    path = STATE_DIR / name
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _status_snapshot() -> dict[str, Any]:
    catalog = _latest_json_meta("family_candidate_catalog_latest.json") or {}
    proxy = _latest_json_meta("proxy_pass_consolidated_latest.json") or {}
    collection = _latest_json_meta("suitable_candidate_collection_latest.json") or {}
    contracts = _latest_json_meta("execution_contracts_latest.json") or {}
    stage2 = _latest_json_meta("stage2_live_parity_latest.json") or {}
    pre_live = _latest_json_meta("pre_live_certification_latest.json") or {}
    root_audit = _latest_json_meta("root_cause_audit_latest.json") or {}
    latest = _latest_json_meta("latest.json") or {}
    return {
        "latest_catalog": catalog,
        "latest_proxy": proxy,
        "latest_suitable_collection": collection,
        "latest_execution_contracts": contracts,
        "latest_stage2_live_parity": stage2,
        "latest_pre_live_certification": pre_live,
        "latest_root_cause_audit": root_audit,
        "latest_pipeline": latest,
    }


def _handle_stop(signum: int, _frame: object) -> None:
    _append_log(f"STOP signal={signum}")
    _write_status(current_phase="stopped", active=False, stopped_at_utc=_now())
    raise SystemExit(0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sleep-seconds", type=int, default=30)
    parser.add_argument("--poll-seconds", type=int, default=20)
    parser.add_argument("--max-cycle-timeout-seconds", type=int, default=4 * 60 * 60)
    parser.add_argument("--gate-timeout-seconds", type=int, default=20 * 60)
    parser.add_argument("--error-backoff-seconds", type=int, default=60)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()

    other_supervisors = _processes(SUPERVISOR_MARKER)
    if other_supervisors:
        print("SKIP: another local supervisor already active")
        print(json.dumps(other_supervisors, ensure_ascii=False, indent=2))
        return 0

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)

    cycles_started = 0
    cycles_completed = 0
    consecutive_failures = 0
    _append_log("SUPERVISOR_START research_only=true")
    _write_status(
        active=True,
        started_at_utc=_now(),
        current_phase="started",
        cycles_started=cycles_started,
        cycles_completed=cycles_completed,
        note="Codex automation independent local supervisor for broad non-overlay NEW_STRATEGY discovery.",
    )

    while True:
        try:
            active = _active_discovery_processes()
            if active:
                _write_status(
                    active=True,
                    current_phase="waiting_for_active_discovery_cycle",
                    active_discovery_processes=active,
                    cycles_started=cycles_started,
                    cycles_completed=cycles_completed,
                    consecutive_failures=consecutive_failures,
                    **_status_snapshot(),
                )
                _append_log(f"WAIT active_discovery_processes={len(active)}")
                if args.once:
                    return 0
                time.sleep(max(5, args.poll_seconds))
                continue

            cycles_started += 1
            _write_status(
                current_phase="starting_max_discovery_cycle",
                cycles_started=cycles_started,
                cycles_completed=cycles_completed,
                consecutive_failures=consecutive_failures,
                active_discovery_processes=[],
                **_status_snapshot(),
            )
            max_proc = _run(
                [sys.executable, "scripts/new_strategy_max_discovery_cycle.py"],
                phase="max_discovery_cycle",
                timeout_seconds=max(60, args.max_cycle_timeout_seconds),
            )
            audit_proc = _run(
                [sys.executable, "scripts/new_strategy_discovery_audit.py"],
                phase="discovery_audit",
                timeout_seconds=max(60, args.gate_timeout_seconds),
            )
            collection_proc = _run(
                [
                    sys.executable,
                    "scripts/new_strategy_suitable_candidate_collector.py",
                    "--top",
                    "120",
                    "--per-family",
                    "10",
                    "--per-symbol",
                    "20",
                ],
                phase="suitable_candidate_collection",
                timeout_seconds=max(60, args.gate_timeout_seconds),
            )
            contracts_proc = _run(
                [sys.executable, "scripts/new_strategy_execution_contract_builder.py", "--limit", "120"],
                phase="execution_contracts",
                timeout_seconds=max(60, args.gate_timeout_seconds),
            )
            stage2_proc = _run(
                [sys.executable, "scripts/new_strategy_stage2_live_parity_gate.py", "--limit", "120"],
                phase="stage2_live_parity",
                timeout_seconds=max(60, args.gate_timeout_seconds),
            )
            pre_live_proc = _run(
                [sys.executable, "scripts/new_strategy_pre_live_certifier.py", "--limit", "120"],
                phase="pre_live_certification",
                timeout_seconds=max(60, args.gate_timeout_seconds),
            )
            root_audit_proc = _run(
                [sys.executable, "scripts/new_strategy_root_cause_audit.py"],
                phase="root_cause_audit",
                timeout_seconds=max(60, args.gate_timeout_seconds),
            )
            cycles_completed += 1
            returncodes = {
                "max_discovery_cycle": max_proc.returncode,
                "discovery_audit": audit_proc.returncode,
                "suitable_candidate_collection": collection_proc.returncode,
                "execution_contracts": contracts_proc.returncode,
                "stage2_live_parity": stage2_proc.returncode,
                "pre_live_certification": pre_live_proc.returncode,
                "root_cause_audit": root_audit_proc.returncode,
            }
            failed_phases = [name for name, code in returncodes.items() if code]
            if failed_phases:
                consecutive_failures += 1
                _append_log(f"RECOVERY cycle_failed phases={failed_phases} consecutive_failures={consecutive_failures}")
            else:
                consecutive_failures = 0
            _write_status(
                active=True,
                current_phase="sleeping_before_next_cycle" if not failed_phases else "recovering_after_failed_cycle",
                cycles_started=cycles_started,
                cycles_completed=cycles_completed,
                consecutive_failures=consecutive_failures,
                failed_phases=failed_phases,
                last_returncodes=returncodes,
                last_cycle_returncode=max_proc.returncode,
                last_audit_returncode=audit_proc.returncode,
                last_collection_returncode=collection_proc.returncode,
                last_execution_contract_returncode=contracts_proc.returncode,
                last_stage2_returncode=stage2_proc.returncode,
                last_pre_live_certification_returncode=pre_live_proc.returncode,
                last_root_cause_audit_returncode=root_audit_proc.returncode,
                **_status_snapshot(),
            )
            if args.once:
                return 1 if failed_phases else 0
            time.sleep(max(5, args.error_backoff_seconds if failed_phases else args.sleep_seconds))
        except Exception as exc:
            consecutive_failures += 1
            _append_log(f"RECOVERY supervisor_exception type={type(exc).__name__} message={exc!r} consecutive_failures={consecutive_failures}")
            _write_status(
                active=True,
                current_phase="recovering_after_supervisor_exception",
                cycles_started=cycles_started,
                cycles_completed=cycles_completed,
                consecutive_failures=consecutive_failures,
                last_exception_type=type(exc).__name__,
                last_exception=repr(exc),
                **_status_snapshot(),
            )
            if args.once:
                return 1
            time.sleep(max(5, args.error_backoff_seconds))


if __name__ == "__main__":
    raise SystemExit(main())
