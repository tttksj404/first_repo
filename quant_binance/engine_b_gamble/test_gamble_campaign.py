#!/usr/bin/env python3
"""gamble_campaign 단위테스트 (fake place/check — 라이브/거래소 없이).

검증 시나리오:
  1. 목표도달 → status TARGET_REACHED + 종료 후 step 차단(CAMPAIGN_ENDED).
  2. 파산(loss) → status BUSTED + 종료 후 차단.
  3. max_bets 초과 → status MAX_BETS_STOP + 종료 후 차단.
  4. 종료 후 start/step이 새 베팅 절대 안 함(RuntimeError).
  5. WAITING(still_open) — 미체결 시 새 베팅 안 함.
  6. 정확 착지(current*2 > target) → 마지막 배수 = target/current.
"""
import os
import tempfile

from quant_binance.engine_b_gamble import gamble_campaign as gc


# ---- fake gamble_execute: 거래소/거버너 부수효과를 흉내내는 in-memory governor ----
class FakeEngine:
    """place_gamble/check_gamble의 결정론적 대역.

    governor 상태파일 대신 in-memory dict로 open/locked/settled를 흉내낸다.
    outcomes: place 후 다음 check가 돌려줄 결과 큐('win'/'loss'/'still_open').
    """
    def __init__(self):
        self.govs = {}          # gov_path -> {"open":bool, "settled":int, "locked":bool}
        self.script = []        # 각 check가 반환할 outcome 시퀀스
        self.places = []        # 기록된 place 호출 (검증용)

    def _direction(self, d):
        d = d.strip().lower()
        assert d in ("long", "short")
        return d

    def _symbol(self, s):
        s = s.upper().replace("/", "").replace("-", "").replace("_", "")
        return s if s.endswith("USDT") else f"{s}USDT"

    def place_gamble(self, *, symbol, direction, leverage, target_mult,
                     stop_mult, disposable_usd, state_path, client=None,
                     allow_refund=False):
        g = self.govs.setdefault(state_path, {"open": False, "settled": 0, "locked": True})
        if g["open"]:
            raise RuntimeError("REENTRY_BLOCKED: open exists")
        if g["locked"] and g["settled"] > 0 and not allow_refund:
            raise RuntimeError("REENTRY_BLOCKED: locked after settle")
        g["open"] = True
        g["locked"] = False
        self.places.append({"symbol": symbol, "target_mult": round(target_mult, 6),
                            "disposable": disposable_usd, "allow_refund": allow_refund})
        return {"entry": 100.0, "tp": 110.0, "sl": 1.0, "qty": disposable_usd * leverage / 100.0,
                "governor_status": {"locked": False}}

    def check_gamble(self, symbol, state_path, *, client=None):
        g = self.govs.get(state_path)
        if g is None or not g["open"]:
            return {"state": "no_open", "governor_status": {}}
        outcome = self.script.pop(0) if self.script else "still_open"
        if outcome == "still_open":
            return {"state": "still_open", "qty": 1.0, "governor_status": {}}
        # settle
        g["open"] = False
        g["locked"] = True
        g["settled"] += 1
        return {"state": "settled", "outcome": outcome, "last": 110.0 if outcome == "win" else 1.0,
                "governor_status": {"locked": True}}


def _patch(monkeypatch_fns):
    """gc.gamble_execute 의 함수들을 fake로 치환. 반환=원복 콜백."""
    fake = FakeEngine()
    orig = {}
    for name in ("place_gamble", "check_gamble", "_direction", "_symbol"):
        orig[name] = getattr(gc.gamble_execute, name)
        setattr(gc.gamble_execute, name, getattr(fake, name))
    def restore():
        for name, fn in orig.items():
            setattr(gc.gamble_execute, name, fn)
    return fake, restore


def _tmp():
    fd, path = tempfile.mkstemp(suffix="_campaign.json")
    os.close(fd)
    os.unlink(path)  # start_campaign이 없는 파일 가정
    return path


def _expect_raise(fn, marker):
    try:
        fn()
    except RuntimeError as e:
        assert marker in str(e), f"expected {marker} in {e!r}"
        return
    raise AssertionError(f"expected RuntimeError({marker}) but none raised")


def test_target_reached_and_stop():
    fake, restore = _patch(None)
    try:
        p = _tmp()
        # disposable 25 → target 100. 25→50→100, 두 번 win이면 도달.
        gc.start_campaign("BTC", "long", 5, 100.0, 25.0, p)
        fake.script = ["win"]          # 첫 베팅 win → current 50 → 다음 베팅
        r1 = gc.step_campaign(p)
        assert r1["action"] == "NEXT_BET", r1["action"]
        assert abs(r1["current"] - 50.0) < 1e-6
        fake.script = ["win"]          # 둘째 win → current 100 → TARGET
        r2 = gc.step_campaign(p)
        assert r2["action"] == "TARGET_REACHED", r2["action"]
        assert gc.campaign_status(p)["status"] == "TARGET_REACHED"
        # 종료 후 step 차단
        _expect_raise(lambda: gc.step_campaign(p), "CAMPAIGN_ENDED")
        # 종료 후 start(같은 경로) 차단
        _expect_raise(lambda: gc.start_campaign("BTC", "long", 5, 100.0, 25.0, p),
                      "CAMPAIGN_ENDED")
        # 마지막 베팅은 정확히 2.0 (50*2=100)
        assert fake.places[-1]["target_mult"] == 2.0
    finally:
        restore()


def test_busted_and_stop():
    fake, restore = _patch(None)
    try:
        p = _tmp()
        gc.start_campaign("ETH", "short", 5, 80.0, 20.0, p)
        fake.script = ["win"]          # 20→40
        gc.step_campaign(p)
        fake.script = ["loss"]         # 40 베팅 loss → BUSTED
        r = gc.step_campaign(p)
        assert r["action"] == "BUSTED", r["action"]
        assert gc.campaign_status(p)["status"] == "BUSTED"
        _expect_raise(lambda: gc.step_campaign(p), "CAMPAIGN_ENDED")
    finally:
        restore()


def test_max_bets_stop():
    fake, restore = _patch(None)
    try:
        p = _tmp()
        # target 매우 큼 → 절대 도달 못함. max_bets=3 → 3 베팅 후 정지.
        gc.start_campaign("BTC", "long", 5, 1_000_000.0, 10.0, p, max_bets=3)
        fake.script = ["win"]; a1 = gc.step_campaign(p)  # bet2
        assert a1["action"] == "NEXT_BET"
        fake.script = ["win"]; a2 = gc.step_campaign(p)  # 3번째 베팅 후 — bets==3==max
        assert a2["action"] == "NEXT_BET"
        fake.script = ["win"]; a3 = gc.step_campaign(p)  # win인데 cap 도달 → MAX_BETS_STOP
        assert a3["action"] == "MAX_BETS_STOP", a3["action"]
        assert gc.campaign_status(p)["status"] == "MAX_BETS_STOP"
        _expect_raise(lambda: gc.step_campaign(p), "CAMPAIGN_ENDED")
    finally:
        restore()


def test_waiting_no_new_bet():
    fake, restore = _patch(None)
    try:
        p = _tmp()
        gc.start_campaign("BTC", "long", 5, 100.0, 25.0, p)
        before = len(fake.places)
        fake.script = ["still_open"]
        r = gc.step_campaign(p)
        assert r["action"] == "WAITING", r["action"]
        assert len(fake.places) == before, "WAITING이 새 베팅을 만들면 안 됨"
        assert gc.campaign_status(p)["status"] == "running"
    finally:
        restore()


def test_exact_landing_mult():
    fake, restore = _patch(None)
    try:
        p = _tmp()
        # disposable 30 → target 50. 30*2=60>50 → 첫 배수 = 50/30 ≈ 1.6667 (정확착지).
        gc.start_campaign("BTC", "long", 5, 50.0, 30.0, p)
        assert abs(fake.places[-1]["target_mult"] - (50.0 / 30.0)) < 1e-5, fake.places[-1]
        fake.script = ["win"]
        r = gc.step_campaign(p)
        assert r["action"] == "TARGET_REACHED", r["action"]  # 한 방에 도달
        assert abs(r["current"] - 50.0) < 1e-6
    finally:
        restore()


def test_ringfence_disposable_only():
    """링펜스 검증: 모든 베팅의 disposable(stake)은 prior winnings roll이며,
    외부 자금 추가 없음(첫 베팅 제외 allow_refund=True). 첫 베팅 disposable=started_capital."""
    fake, restore = _patch(None)
    try:
        p = _tmp()
        gc.start_campaign("BTC", "long", 5, 100.0, 25.0, p)
        assert fake.places[0]["disposable"] == 25.0
        assert fake.places[0]["allow_refund"] is False
        fake.script = ["win"]
        gc.step_campaign(p)
        assert fake.places[1]["disposable"] == 50.0   # 25*2 roll, 외부자금 아님
        assert fake.places[1]["allow_refund"] is True
    finally:
        restore()


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
        passed += 1
    print(f"\n{passed}/{len(fns)} PASS")
