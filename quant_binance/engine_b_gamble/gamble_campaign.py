#!/usr/bin/env python3
"""Engine B — 목표지향 bold-play 캠페인 (gamble_campaign).

검증된 단발 한탕 실행기(gamble_execute.place_gamble/check_gamble) 위에 올린
**목표지향 double-or-bust 캠페인**. 엣지 없음(파산 실증) → 알파 X.
목적 = "disposable로 target_usd까지 수익을 태워 올린 뒤 전액 출금+영구정지".
구조적 안전장치(정지강제·링펜스·max_bets cap)가 본 모듈의 유일한 가치.

개념:
  - 시작자본 started_capital(=disposable)에서 target_usd까지 bold play.
  - 각 단계 double-or-bust(target_mult=2.0). 단 current*2 > target 이면 마지막
    베팅은 target/current 배수로 '정확히' 착지(과욕 방지 — 초과수익 안 노림).
  - stop_mult≈0.0(풀손실 bold) — 단 governor I4가 0<stop_mult<1 강제하므로
    수학적 풀손실에 가장 가까운 BOLD_STOP_MULT(=EPS)을 쓴다.
  - 목표도달 = 거버너 win 정산(banked+lock) + status='TARGET_REACHED' + 영구정지.
  - 파산 = status='BUSTED' + lock + 정지.
  - max_bets 초과 = status='MAX_BETS_STOP' + 정지(무한루프 불가).

캠페인 상태는 **별도 campaign_state.json**(state_path)에 저장한다. governor 상태는
gamble_execute가 쓰는 별도 파일(governor_state_path, 디폴트 = <state_path>.gov.json).

정지강제 불변식(start/step이 새 베팅을 절대 못 하게):
  - status in {TARGET_REACHED, BUSTED, MAX_BETS_STOP} 이면 start/step → RuntimeError
    (CAMPAIGN_ENDED). 종료 후 어떤 호출도 새 place_gamble 안 함.
  - bets 길이 >= max_bets 면 더 진입 안 함(cap, 무한루프 불가).
  - 링펜스: 각 베팅은 isolated(gamble_execute가 강제)이므로 단일 베팅 손실은 그
    베팅의 stake 한정. 캠페인은 외부 자금을 절대 추가 투입하지 않고(prior winnings만
    roll), 따라서 캠페인 총손실은 started_capital(disposable) 한정.

라이브 가드: ENGINE_B_LIVE 가드는 place_gamble에서 상속(여기서 직접 강제하지 않아도
첫 베팅 place_gamble이 _require_live로 차단). 본 모듈은 거버너/실행기를 그대로 호출.
"""
from __future__ import annotations

import json
import os
import time

from quant_binance.engine_b_gamble import gamble_execute

# double-or-bust 기본 배수.
DEFAULT_TARGET_MULT = 2.0
# bold = 풀손실. governor I4가 0<stop_mult<1 강제하므로 수학적 0에 최대한 근접.
BOLD_STOP_MULT = 1e-6
DEFAULT_MAX_BETS = 8

# 종료 상태 — 이 중 하나면 캠페인은 영구정지(재시작 금지).
TERMINAL_STATUSES = {"TARGET_REACHED", "BUSTED", "MAX_BETS_STOP"}
RUNNING = "running"


def _now() -> float:
    return time.time()


def _governor_path(state_path: str) -> str:
    """캠페인 상태파일과 짝이 되는 governor 상태파일 경로(별도 파일)."""
    return f"{state_path}.gov.json"


def _load(state_path: str) -> dict:
    if not os.path.exists(state_path):
        raise RuntimeError(f"CAMPAIGN_NOT_FOUND:{state_path} — start_campaign 먼저")
    with open(state_path) as fh:
        return json.load(fh)


def _save(state_path: str, st: dict) -> None:
    with open(state_path, "w") as fh:
        json.dump(st, fh, indent=2)


def _assert_running(st: dict) -> None:
    """정지강제 불변식의 핵심: 종료 상태면 어떤 새 베팅도 금지."""
    status = st.get("status")
    if status in TERMINAL_STATUSES:
        raise RuntimeError(
            f"CAMPAIGN_ENDED:status={status} — 종료된 캠페인은 새 베팅 불가(영구정지)"
        )
    if status != RUNNING:
        raise RuntimeError(f"CAMPAIGN_ENDED:status={status!r} — 비정상 상태(running 아님)")


def _next_target_mult(current: float, target: float) -> float:
    """다음 bold 베팅 배수. double-or-bust지만 current*2 가 target을 넘으면
    target/current 로 '정확히 착지'(과욕 방지). 항상 >1 (governor I4 만족)."""
    if current >= target:  # 이미 도달 — 호출 측에서 걸러야 함(방어).
        raise RuntimeError(f"NEXT_MULT_INVALID:current {current} >= target {target}")
    return min(DEFAULT_TARGET_MULT, target / current)


def start_campaign(
    symbol: str,
    direction: str,
    leverage: int,
    target_usd: float,
    disposable_usd: float,
    state_path: str,
    *,
    max_bets: int = DEFAULT_MAX_BETS,
    client=None,
) -> dict:
    """캠페인 시작 + 첫 bold 베팅 진입.

    상태 {target, started_capital, current, bets:[], status:'running', max_bets} 저장.
    place_gamble(stake=disposable, target_mult=정해진 로직, stop_mult≈0 bold)로 첫 베팅.
    ENGINE_B_LIVE 가드는 place_gamble에서 상속(차단).
    """
    direction = gamble_execute._direction(direction)
    leverage = int(leverage)
    target = float(target_usd)
    disposable = float(disposable_usd)
    max_bets = int(max_bets)
    if disposable <= 0:
        raise ValueError("disposable_usd must be > 0")
    if target <= disposable:
        raise ValueError(
            f"target_usd({target}) must be > disposable_usd({disposable}) "
            "(이미 목표 이상이면 캠페인 불필요)"
        )
    if max_bets < 1:
        raise ValueError("max_bets must be >= 1")

    # 기존 진행중 캠페인 재시작 금지(종료된 것도 재시작 금지 — 영구정지).
    if os.path.exists(state_path):
        existing = _load(state_path)
        status = existing.get("status")
        if status in TERMINAL_STATUSES:
            raise RuntimeError(
                f"CAMPAIGN_ENDED:status={status} — 종료된 캠페인 재시작 금지(영구정지). "
                "새 캠페인은 새 state_path로."
            )
        raise RuntimeError(
            f"CAMPAIGN_ALREADY_RUNNING:{state_path}:status={status} — "
            "진행중 캠페인 존재. step_campaign으로 진행."
        )

    gov_path = _governor_path(state_path)
    first_mult = _next_target_mult(disposable, target)

    st = {
        "symbol": gamble_execute._symbol(symbol),
        "direction": direction,
        "leverage": leverage,
        "target": target,
        "started_capital": disposable,
        "current": disposable,
        "bets": [],
        "status": RUNNING,
        "max_bets": max_bets,
        "governor_path": gov_path,
        "started_ts": _now(),
    }
    _save(state_path, st)

    placed = gamble_execute.place_gamble(
        symbol=st["symbol"],
        direction=direction,
        leverage=leverage,
        target_mult=first_mult,
        stop_mult=BOLD_STOP_MULT,
        disposable_usd=disposable,
        state_path=gov_path,
        client=client,
    )

    st["bets"].append({
        "n": 1,
        "stake": disposable,
        "target_mult": first_mult,
        "stop_mult": BOLD_STOP_MULT,
        "entry": placed.get("entry"),
        "tp": placed.get("tp"),
        "sl": placed.get("sl"),
        "qty": placed.get("qty"),
        "ts": _now(),
    })
    _save(state_path, st)
    return campaign_status(state_path)


def step_campaign(state_path: str, *, client=None) -> dict:
    """현 베팅을 check_gamble로 정산 시도 → 결과에 따라 진행.

    반환 dict의 'action' 키로 무엇을 했는지 보고:
      - 'WAITING'        : 현 베팅 아직 TP/SL 미체결(still_open). 새 베팅 안 함.
      - 'NEXT_BET'       : win → current 갱신 후 다음 bold 베팅 진입.
      - 'TARGET_REACHED' : win 후 current>=target → 정산 win(banked+lock)+영구정지.
      - 'BUSTED'         : loss → lock+정지.
      - 'MAX_BETS_STOP'  : max_bets 초과 → 정지.
    """
    st = _load(state_path)
    _assert_running(st)  # 종료 상태면 여기서 RuntimeError(정지강제).

    gov_path = st["governor_path"]
    target = float(st["target"])
    leverage = int(st["leverage"])
    direction = st["direction"]
    symbol = st["symbol"]

    # 현 베팅 정산 시도.
    chk = check_gamble_result = gamble_execute.check_gamble(symbol, gov_path, client=client)
    state = chk.get("state")

    if state == "still_open":
        # 아직 TP/SL 미체결. 새 베팅 절대 안 함.
        return {"action": "WAITING", "check": chk, "campaign": campaign_status(state_path)}

    if state == "no_open":
        # open이 없다 = 직전 step에서 이미 정산했거나 진입 자체가 없음.
        # 캠페인이 still running인데 governor에 open이 없으면 비정상(방어) —
        # 마지막 베팅의 결과를 알 수 없으므로 fail-safe.
        raise RuntimeError(
            f"CAMPAIGN_NO_OPEN_BET:{state_path} — running인데 정산할 open 베팅 없음. "
            "수동 점검 요망(거짓 진행 금지)."
        )

    if state != "settled":
        raise RuntimeError(f"CAMPAIGN_UNEXPECTED_CHECK_STATE:{state!r}")

    outcome = chk.get("outcome")
    # 직전(현) 베팅 메타.
    last_bet = st["bets"][-1]
    last_stake = float(last_bet["stake"])
    last_mult = float(last_bet["target_mult"])
    last_bet["outcome"] = outcome
    last_bet["settled_ts"] = _now()

    if outcome == "loss":
        # 파산 — governor가 이미 settle('loss')로 lock. 캠페인 영구정지.
        st["status"] = "BUSTED"
        st["ended_ts"] = _now()
        _save(state_path, st)
        return {"action": "BUSTED", "check": chk, "campaign": campaign_status(state_path)}

    if outcome != "win":
        raise RuntimeError(f"CAMPAIGN_UNEXPECTED_OUTCOME:{outcome!r}")

    # win — current = 직전 stake * target_mult (compounding roll).
    new_current = last_stake * last_mult
    st["current"] = new_current

    # 목표 도달 판정(>=, 정확 착지 포함). 부동소수 여유.
    if new_current >= target - 1e-9:
        # 거버너는 이미 settle('win')로 banked+lock 완료(check_gamble 안에서).
        # 캠페인은 추가 베팅 절대 금지 — 영구정지.
        st["status"] = "TARGET_REACHED"
        st["ended_ts"] = _now()
        _save(state_path, st)
        return {"action": "TARGET_REACHED", "check": chk, "current": new_current,
                "campaign": campaign_status(state_path)}

    # 아직 목표 미달 → 다음 bold 베팅. 단 max_bets cap 확인(무한루프 불가).
    if len(st["bets"]) >= int(st["max_bets"]):
        st["status"] = "MAX_BETS_STOP"
        st["ended_ts"] = _now()
        _save(state_path, st)
        return {"action": "MAX_BETS_STOP", "check": chk, "current": new_current,
                "campaign": campaign_status(state_path)}

    # 다음 베팅 진입. stake=current, target_mult=min(2.0, target/current).
    next_mult = _next_target_mult(new_current, target)
    _save(state_path, st)  # current 갱신 영속화(진입 전).

    placed = gamble_execute.place_gamble(
        symbol=symbol,
        direction=direction,
        leverage=leverage,
        target_mult=next_mult,
        stop_mult=BOLD_STOP_MULT,
        disposable_usd=new_current,   # prior winnings roll — 외부 자금 추가 X(링펜스).
        state_path=gov_path,
        client=client,
        allow_refund=True,            # 캠페인 내 의도된 re-fund(roll). 외부자금 아님.
    )

    st["bets"].append({
        "n": len(st["bets"]) + 1,
        "stake": new_current,
        "target_mult": next_mult,
        "stop_mult": BOLD_STOP_MULT,
        "entry": placed.get("entry"),
        "tp": placed.get("tp"),
        "sl": placed.get("sl"),
        "qty": placed.get("qty"),
        "ts": _now(),
    })
    _save(state_path, st)
    return {"action": "NEXT_BET", "check": chk, "current": new_current,
            "placed": placed, "campaign": campaign_status(state_path)}


def campaign_status(state_path: str) -> dict:
    """현 캠페인 상태 요약."""
    st = _load(state_path)
    return {
        "symbol": st.get("symbol"),
        "direction": st.get("direction"),
        "leverage": st.get("leverage"),
        "target": st.get("target"),
        "started_capital": st.get("started_capital"),
        "current": st.get("current"),
        "status": st.get("status"),
        "bets_placed": len(st.get("bets", [])),
        "max_bets": st.get("max_bets"),
        "ended": st.get("status") in TERMINAL_STATUSES,
        "governor_path": st.get("governor_path"),
    }
