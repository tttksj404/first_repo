#!/usr/bin/env python3
"""Engine B gamble_execute 단위테스트 — fake Bitget client(네트워크 무).

검증: 가드차단 / 정상배치 / TPSL 가격·방향 / 레버검증 / settle후 잠금 / 재진입차단 /
      still_open / fail-safe(조회실패·모호).
"""
from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, "/Users/tttksj/first_repo")

# 버그1: 도박 진입은 ISOLATED 마진을 강제한다. 테스트는 환경설정 의존을 없애기 위해
# import 전에 명시적으로 isolated를 설정(resolve_bitget_margin_mode가 이 값을 읽음).
os.environ["BITGET_MARGIN_MODE"] = "isolated"

from quant_binance.engine_b_gamble import gamble_execute as ge  # noqa: E402

TOKEN = ge.LIVE_TOKEN


class FakeClient:
    """place_order/tpsl/leverage/positions/mark_price를 시나리오로 흉내."""

    def __init__(self, *, price=100.0, lev_actual=None, order_ok=True,
                 tpsl_ok=True, positions=None, lev_raises=False,
                 margin_mode_ok=True, postfill_positions=None,
                 realized_pnl=None, pos_history=None):
        self.credentials = object()
        self.price = price
        self.lev_actual = lev_actual
        self.order_ok = order_ok
        self.tpsl_ok = tpsl_ok
        self._positions = positions if positions is not None else []
        self.lev_raises = lev_raises
        self.margin_mode_ok = margin_mode_ok
        # 정산 판정용 거래소 실현손익(현재가 휴리스틱 제거). realized_pnl 지정 시
        # 청산 포지션 1건을 큰 utime(매칭 통과)으로 합성. pos_history 직접 지정도 지원.
        self._realized_pnl = realized_pnl
        self._pos_history = pos_history
        # 체결 후 post-filter용 포지션(set 안 하면 진입 주문에서 isolated로 자동 합성).
        self._postfill_positions = postfill_positions
        self._entered = False
        self.calls = []

    def get_mark_price(self, *, symbol):
        return {"markPrice": str(self.price)}

    def set_margin_mode(self, *, symbol, mode="isolated"):
        self.calls.append(("margin_mode", symbol, mode))
        code = "00000" if self.margin_mode_ok else "40000"
        return {"raw": {"code": code}}

    def set_futures_leverage(self, *, symbol, leverage, hold_side=None):
        self.calls.append(("lev", symbol, leverage, hold_side))
        if self.lev_raises:
            raise RuntimeError("net fail")
        out = {"raw": {"code": "00000"}}
        actual = self.lev_actual if self.lev_actual is not None else leverage
        out["longLeverage" if hold_side == "long" else "shortLeverage"] = str(actual)
        return out

    def build_order_params(self, **kw):
        return {"symbol": kw["symbol"], "side": kw["side"].lower(), "size": f'{kw["quantity"]:.8f}'}

    def place_order(self, *, market, order_params):
        self.calls.append(("order", order_params))
        if order_params.get("reduceOnly") != "YES":
            self._entered = True
        code = "00000" if self.order_ok else "40000"
        return {"status": "SUCCESS" if self.order_ok else "ERR", "raw": {"code": code},
                "priceAvg": str(self.price)}

    def place_futures_position_tpsl(self, *, order_params):
        self.calls.append(("tpsl", order_params))
        code = "00000" if self.tpsl_ok else "40001"
        return {"status": "SUCCESS" if self.tpsl_ok else "ERR", "raw": {"code": code}}

    def _synth_entry_position(self):
        """기록된 주문 호출(self.calls)에서 살아있는 진입 포지션을 합성한다.

        진입(reduceOnly!=YES) 후 청산(reduceOnly==YES)이 없었으면, 진입 심볼/holdSide/
        수량 포지션을 반환. place_order를 오버라이드한 서브클래스도 calls만 append하면
        자동으로 happy-path postfill(isolated)을 통과한다.
        """
        entry = None
        for call in self.calls:
            # calls는 가변길이 튜플: ("order", params) / ("margin_mode", sym, mode) /
            # ("lev", sym, lev, side) / ("tpsl", params). order만 2-튜플로 처리.
            if len(call) != 2 or call[0] != "order":
                continue
            params = call[1]
            if params.get("reduceOnly") == "YES":
                entry = None  # 청산 발생 → 포지션 0.
                continue
            side = str(params.get("side", "")).strip().lower()
            entry = {
                "symbol": params.get("symbol"),
                "holdSide": "long" if side == "buy" else "short",
                "total": params.get("size", "0"),
            }
        return entry

    def get_positions(self):
        # 체결 후 post-filter 조회 우선순위:
        #   1) postfill_positions 명시 → 그대로(명시 crossed/특수 케이스 유지).
        #   2) 명시 안 했고 진입 주문이 기록됨 → 진입 심볼/holdSide/qty를 isolated로 자동
        #      합성(happy-path fail-closed 통과). 청산 주문 후엔 빈 리스트(포지션 0).
        #      place_order를 오버라이드한 서브클래스도 calls만 append하면 자동 통과.
        #   3) 진입 주문 없음 → 생성자 positions(_positions).
        synth = self._synth_entry_position()
        entered = synth is not None or any(
            len(call) == 2 and call[0] == "order"
            and call[1].get("reduceOnly") != "YES"
            for call in self.calls
        )
        if entered and self._postfill_positions is not None:
            src = self._postfill_positions
        elif entered:
            src = [synth] if synth is not None else []
        else:
            src = self._positions
        out = []
        for p in (src or []):
            q = dict(p)
            q.setdefault("marginMode", "isolated")  # 기본 isolated(명시 crossed 테스트는 유지)
            out.append(q)
        return {"positions": out}

    def get_futures_position_history(self, *, symbol=None, **_kw):
        # pos_history 직접 지정 우선. 아니면 realized_pnl로 청산 1건 합성(utime 큼→매칭통과).
        if self._pos_history is not None:
            return {"positions": list(self._pos_history)}
        if self._realized_pnl is None:
            return {"positions": []}
        psym = (symbol or "BTCUSDT").upper().replace("/", "").replace("-", "").replace("_", "")
        return {"positions": [{
            "symbol": psym, "holdSide": "long",
            "netProfit": str(self._realized_pnl), "utime": "99999999999999",
        }]}


def _tmp():
    fd, path = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    os.remove(path)  # governor가 신규 생성하도록
    return path


def t_guard_blocks():
    os.environ.pop(ge.LIVE_ENV, None)
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.0001, 50.0, _tmp(), client=FakeClient())
        return "FAIL: guard did not block"
    except RuntimeError as e:
        return "OK" if "LIVE guard" in str(e) else f"FAIL: wrong err {e}"


def t_normal_place_and_tpsl_dir():
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    c = FakeClient(price=100.0)
    r = ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=c)
    # long, lev10, target2.0 → tp move=(2-1)/10=0.10 → tp=110; sl move=(1-0.5)/10=0.05 → sl=95
    if abs(r["tp"] - 110.0) > 1e-6 or abs(r["sl"] - 95.0) > 1e-6:
        return f"FAIL: long tp/sl {r['tp']}/{r['sl']} != 110/95"
    if not (r["tp"] > r["entry"] > r["sl"]):
        return "FAIL: long ordering tp>entry>sl violated"
    # qty = notional/price = 50*10/100 = 5
    if abs(r["qty"] - 5.0) > 1e-6:
        return f"FAIL: qty {r['qty']} != 5"
    # short 방향 검증
    sp2 = _tmp()
    c2 = FakeClient(price=100.0)
    r2 = ge.place_gamble("ETH", "short", 10, 2.0, 0.5, 50.0, sp2, client=c2)
    if not (r2["sl"] > r2["entry"] > r2["tp"]):
        return f"FAIL: short ordering sl>entry>tp violated {r2['sl']}/{r2['entry']}/{r2['tp']}"
    if abs(r2["tp"] - 90.0) > 1e-6 or abs(r2["sl"] - 105.0) > 1e-6:
        return f"FAIL: short tp/sl {r2['tp']}/{r2['sl']} != 90/105"
    return "OK"


def t_leverage_mismatch_raises():
    os.environ[ge.LIVE_ENV] = TOKEN
    c = FakeClient(price=100.0, lev_actual=5)  # 요청 10, 실제 5
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, _tmp(), client=c)
        return "FAIL: mismatch not caught"
    except RuntimeError as e:
        return "OK" if "LEVERAGE_MISMATCH" in str(e) else f"FAIL: {e}"


def t_tpsl_fail_closes_and_raises():
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    c = FakeClient(price=100.0, tpsl_ok=False)
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=c)
        return "FAIL: tpsl fail not raised"
    except RuntimeError as e:
        if "TPSL_FAILED" not in str(e):
            return f"FAIL: wrong err {e}"
    # emergency close 주문이 호출됐는지
    has_close = any(k == "order" and p.get("reduceOnly") == "YES" for k, p in
                    [(c[0], c[1]) for c in c.calls if c[0] == "order"])
    # governor 잠금 확인
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    if not g.s["locked"]:
        return "FAIL: governor not locked after tpsl fail"
    return "OK" if has_close else "FAIL: emergency close not issued"


def t_settle_then_locked_and_reentry_blocked():
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    c = FakeClient(price=100.0)
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=c)
    # 포지션 0(청산됨) + 거래소 실현손익 +12.3 → win (현재가 휴리스틱 아님)
    c2 = FakeClient(price=115.0, positions=[], realized_pnl=12.3)
    res = ge.check_gamble("BTC", sp, client=c2)
    if res["state"] != "settled" or res["outcome"] != "win":
        return f"FAIL: settle {res}"
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    if not g.s["locked"]:
        return "FAIL: not locked after settle"
    if g.status()["banked"] <= 0:
        return "FAIL: win did not bank"
    # 재진입 시도 → locked raise
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=FakeClient())
        return "FAIL: reentry not blocked"
    except RuntimeError as e:
        return "OK" if "REENTRY_BLOCKED" in str(e) else f"FAIL: reentry err {e}"


def t_still_open():
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=FakeClient(price=100.0))
    c2 = FakeClient(price=103.0, positions=[{"symbol": "BTCUSDT", "total": "5", "holdSide": "long"}])
    res = ge.check_gamble("BTC", sp, client=c2)
    return "OK" if res["state"] == "still_open" else f"FAIL: {res}"


def t_failsafe_position_query_fail():
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=FakeClient(price=100.0))

    class Boom(FakeClient):
        def get_positions(self):
            raise RuntimeError("net down")
    try:
        ge.check_gamble("BTC", sp, client=Boom(price=100.0))
        return "FAIL: query fail not raised"
    except RuntimeError as e:
        return "OK" if "CHECK_POSITIONS_FAILED" in str(e) else f"FAIL: {e}"


def t_settle_loss_by_realized_pnl():
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=FakeClient(price=100.0))
    # 포지션 0 + 거래소 실현손익 음수 → loss (현재가 무관).
    c2 = FakeClient(price=97.0, positions=[], realized_pnl=-25.0)
    res = ge.check_gamble("BTC", sp, client=c2)
    return "OK" if res.get("outcome") == "loss" else f"FAIL: expected loss {res}"


def t_critical_sl_loss_with_price_recovered_must_be_loss():
    """CRITICAL 회귀: SL로 실손실(realized<0) 후 mark price가 entry 위로 회복돼도
    절대 win 오판하지 않고 loss로 정산해야 한다(유령 banked → 링펜스 붕괴 차단)."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=FakeClient(price=100.0))
    # 가격은 entry(100) 위 130으로 회복됐지만 실현손익은 음수(SL 손실).
    c2 = FakeClient(price=130.0, positions=[], realized_pnl=-30.0)
    res = ge.check_gamble("BTC", sp, client=c2)
    if res.get("outcome") != "loss":
        return f"FAIL: SL loss misjudged as {res.get('outcome')} despite price recovery {res}"
    # settle 결과가 loss 구조(lost 필드)여야 하며 win banked_add(유령 수익) 아님.
    settle = res.get("settle") or {}
    if "banked_add" in settle or settle.get("outcome") == "win":
        return f"FAIL: ghost win banked despite realized loss {settle}"
    return "OK" if settle.get("outcome") == "loss" else f"FAIL: not loss-settled {settle}"


def t_failsafe_outcome_unconfirmed_empty_history():
    """fail-safe: 청산됐는데 실현손익 양성 확인 불가(빈 히스토리) → win 가정 금지, raise."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=FakeClient(price=100.0))
    # positions=[] (청산됨), realized_pnl=None → position_history 빈 응답.
    c2 = FakeClient(price=115.0, positions=[], realized_pnl=None)
    try:
        ge.check_gamble("BTC", sp, client=c2)
        return "FAIL: settled without confirmed realized pnl"
    except RuntimeError as e:
        if "OUTCOME_UNCONFIRMED" not in str(e):
            return f"FAIL: wrong error {e}"
    # 정산 안 됐으니 open 유지(재진입 차단) 확인.
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    return "OK" if g.s.get("open") is not None else "FAIL: open cleared without settle"


# ---------------------------------------------------------------------------
# 버그 수정 회귀 테스트 (bug1~bug4)
# ---------------------------------------------------------------------------
def t_bug1_isolated_forced_on_entry():
    """버그1: 진입 주문 payload에 marginMode='isolated'가 강제되는지."""
    os.environ[ge.LIVE_ENV] = TOKEN
    c = FakeClient(price=100.0)
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, _tmp(), client=c)
    entry_order = next((c2[1] for c2 in c.calls if c2[0] == "order"), None)
    if entry_order is None:
        return "FAIL: no entry order issued"
    if entry_order.get("marginMode") != "isolated":
        return f"FAIL: entry marginMode {entry_order.get('marginMode')!r} != isolated"
    return "OK"


def t_bug1_crossed_blocks_entry():
    """버그1: 마진모드가 isolated가 아니면 진입 전 차단(MARGIN_MODE_NOT_ISOLATED)."""
    os.environ[ge.LIVE_ENV] = TOKEN
    prev = os.environ.get("BITGET_MARGIN_MODE")
    os.environ["BITGET_MARGIN_MODE"] = "crossed"
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, _tmp(), client=FakeClient())
        return "FAIL: crossed not blocked"
    except RuntimeError as e:
        ok = "MARGIN_MODE_NOT_ISOLATED" in str(e)
        return "OK" if ok else f"FAIL: wrong err {e}"
    finally:
        if prev is None:
            os.environ.pop("BITGET_MARGIN_MODE", None)
        else:
            os.environ["BITGET_MARGIN_MODE"] = prev


def t_bug2_crash_after_entry_blocks_reentry():
    """버그2: 진입체결 후 TPSL 직전 크래시 → pending_entry 디스크 잔존 → 거래소에
    살아있는 포지션이 있으면 다음 place_gamble가 RECONCILE_OPEN_POSITION으로 차단."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()

    # TPSL 단계에서 예외로 크래시 모사(응답 검사 전에 죽음).
    class CrashAfterEntry(FakeClient):
        def place_futures_position_tpsl(self, *, order_params):
            raise RuntimeError("SIMULATED_CRASH_BEFORE_TPSL_RESP")

    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=CrashAfterEntry(price=100.0))
    except RuntimeError:
        pass  # 크래시
    # 디스크에 pending_entry 잔존 확인.
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    if g.s.get("pending_entry") is None:
        return "FAIL: pending_entry not persisted before entry order"
    # 재진입 시도: 거래소에 살아있는 포지션(체결됨) 존재 → 차단.
    live = FakeClient(price=100.0, positions=[{"symbol": "BTCUSDT", "total": "5", "holdSide": "long"}])
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=live)
        return "FAIL: reentry not blocked after crash"
    except RuntimeError as e:
        return "OK" if "RECONCILE_OPEN_POSITION" in str(e) else f"FAIL: wrong err {e}"


def t_bug2_crash_no_fill_clears_pending():
    """버그2: 크래시했지만 실제 미체결(거래소 포지션 0)이면 pending 정리 후 재진입 허용."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()

    class CrashAfterEntry(FakeClient):
        def place_futures_position_tpsl(self, *, order_params):
            raise RuntimeError("SIMULATED_CRASH")

    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=CrashAfterEntry(price=100.0))
    except RuntimeError:
        pass
    # 거래소 포지션 0 → reconcile이 미체결로 판정해 loss 정산+잠금, pending 정리.
    # 재진입은 스파이럴 차단상 명시적 새 자금(allow_refund=True) 시에만 허용.
    c2 = FakeClient(price=100.0, positions=[])
    r = ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=c2, allow_refund=True)
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    if g.s.get("pending_entry") is not None:
        return "FAIL: pending not cleared on no-fill reconcile"
    return "OK" if r.get("entry") == 100.0 else f"FAIL: reentry did not place {r}"


def t_bug3_close_unconfirmed_keeps_open_and_raises():
    """버그3: TPSL 실패 + 청산 미확인이면 settle 금지(open 유지) + CLOSE_UNCONFIRMED raise."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()

    class TpslFailCloseReject(FakeClient):
        def __init__(self, **kw):
            super().__init__(tpsl_ok=False, **kw)

        def place_order(self, *, market, order_params):
            self.calls.append(("order", order_params))
            # 진입주문은 성공, 청산(reduceOnly)은 비-SUCCESS(거부) 반환.
            if order_params.get("reduceOnly") == "YES":
                return {"status": "ERR", "raw": {"code": "40000"}}
            return {"status": "SUCCESS", "raw": {"code": "00000"}, "priceAvg": str(self.price)}

    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=TpslFailCloseReject(price=100.0))
        return "FAIL: close-unconfirmed not raised"
    except RuntimeError as e:
        if "CLOSE_UNCONFIRMED" not in str(e):
            return f"FAIL: wrong err {e}"
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    # settle 금지 → open 유지.
    if g.s.get("open") is None:
        return "FAIL: governor open was settled despite unconfirmed close"
    return "OK"


def t_bug4_unilateral_close_retries_alternate():
    """버그4: 헤지계좌 40774로 단발 reduceOnly 거부 → tradeSide=close 대체변형 재시도 후
    SUCCESS면 settle('loss') 정산(close confirmed)."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()

    class UnilateralClose(FakeClient):
        def __init__(self, **kw):
            super().__init__(tpsl_ok=False, **kw)

        def place_order(self, *, market, order_params):
            self.calls.append(("order", order_params))
            if order_params.get("reduceOnly") == "YES":
                # 1순위(one-way, tradeSide 키 없음) → 40774 거부. 대체변형(tradeSide=close) → 성공.
                if order_params.get("tradeSide") == "close":
                    return {"status": "SUCCESS", "raw": {"code": "00000"}}
                return {"status": "ERR", "raw": {"code": "40774", "msg": "unilateral position type"}}
            return {"status": "SUCCESS", "raw": {"code": "00000"}, "priceAvg": str(self.price)}

    c = UnilateralClose(price=100.0)
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=c)
        return "FAIL: tpsl-fail did not raise"
    except RuntimeError as e:
        if "TPSL_FAILED" not in str(e) or "CLOSE_UNCONFIRMED" in str(e):
            return f"FAIL: wrong err {e}"
    # 대체변형(tradeSide=close)이 실제 호출됐는지.
    alt_called = any(
        c2[0] == "order" and c2[1].get("tradeSide") == "close" and c2[1].get("reduceOnly") == "YES"
        for c2 in c.calls
    )
    if not alt_called:
        return "FAIL: alternate close (tradeSide=close) not attempted"
    # 청산 확인됨 → settle('loss') + lock.
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    if g.s.get("open") is not None or not g.s.get("locked"):
        return "FAIL: confirmed close did not settle/lock"
    return "OK"


def t_bug5_margin_mode_set_called_before_entry():
    """링펜스: 진입 주문 전에 set_margin_mode(isolated)가 호출되는지 + 정상 통과."""
    os.environ[ge.LIVE_ENV] = TOKEN
    c = FakeClient(price=100.0)
    ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, _tmp(), client=c)
    mm_idx = next((i for i, k in enumerate(c.calls) if k[0] == "margin_mode"), None)
    order_idx = next((i for i, k in enumerate(c.calls) if k[0] == "order"), None)
    if mm_idx is None:
        return "FAIL: set_margin_mode not called"
    if c.calls[mm_idx][2] != "isolated":
        return f"FAIL: margin_mode arg {c.calls[mm_idx][2]!r} != isolated"
    if order_idx is None or mm_idx > order_idx:
        return "FAIL: set_margin_mode not called before entry order"
    return "OK"


def t_bug5_margin_mode_set_fail_blocks_entry():
    """링펜스: set-margin-mode 거부(code!=00000)면 진입 전 MARGIN_MODE_SET_FAILED 차단."""
    os.environ[ge.LIVE_ENV] = TOKEN
    c = FakeClient(price=100.0, margin_mode_ok=False)
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, _tmp(), client=c)
        return "FAIL: margin-mode-set fail not blocked"
    except RuntimeError as e:
        if "MARGIN_MODE_SET_FAILED" not in str(e):
            return f"FAIL: wrong err {e}"
    # 진입 주문이 발사되지 않았어야 함(차단).
    if any(k[0] == "order" for k in c.calls):
        return "FAIL: entry order issued despite margin-mode-set failure"
    return "OK"


def t_bug5_postfill_cross_detected_closes_and_raises():
    """링펜스 post-filter: set 통과했어도 체결 포지션이 cross면 즉시 청산 + raise."""
    os.environ[ge.LIVE_ENV] = TOKEN
    sp = _tmp()
    # 체결 후 조회 시 cross 포지션 반환.
    c = FakeClient(price=100.0, postfill_positions=[
        {"symbol": "BTCUSDT", "total": "5", "holdSide": "long", "marginMode": "crossed"},
    ])
    try:
        ge.place_gamble("BTC", "long", 10, 2.0, 0.5, 50.0, sp, client=c)
        return "FAIL: cross postfill not raised"
    except RuntimeError as e:
        if "MARGIN_MODE_NOT_ISOLATED_POSTFILL" not in str(e) or "CLOSE_UNCONFIRMED" in str(e):
            return f"FAIL: wrong err {e}"
    # 긴급 청산(reduceOnly) 주문이 발사됐는지.
    closed = any(k[0] == "order" and k[1].get("reduceOnly") == "YES" for k in c.calls)
    if not closed:
        return "FAIL: emergency close not issued for cross position"
    # 청산 확인 → settle(loss) + lock.
    from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor
    g = GambleGovernor(sp)
    if g.s.get("open") is not None or not g.s.get("locked"):
        return "FAIL: cross-close did not settle/lock"
    return "OK"


def main():
    tests = [
        ("guard_blocks", t_guard_blocks),
        ("normal_place_tpsl_dir", t_normal_place_and_tpsl_dir),
        ("leverage_mismatch", t_leverage_mismatch_raises),
        ("tpsl_fail_closes", t_tpsl_fail_closes_and_raises),
        ("settle_lock_reentry", t_settle_then_locked_and_reentry_blocked),
        ("still_open", t_still_open),
        ("failsafe_query_fail", t_failsafe_position_query_fail),
        ("settle_loss_realized_pnl", t_settle_loss_by_realized_pnl),
        ("critical_sl_loss_price_recovered", t_critical_sl_loss_with_price_recovered_must_be_loss),
        ("failsafe_outcome_unconfirmed", t_failsafe_outcome_unconfirmed_empty_history),
        ("bug1_isolated_forced", t_bug1_isolated_forced_on_entry),
        ("bug1_crossed_blocks", t_bug1_crossed_blocks_entry),
        ("bug2_crash_blocks_reentry", t_bug2_crash_after_entry_blocks_reentry),
        ("bug2_crash_nofill_clears", t_bug2_crash_no_fill_clears_pending),
        ("bug3_close_unconfirmed_raises", t_bug3_close_unconfirmed_keeps_open_and_raises),
        ("bug4_unilateral_alternate", t_bug4_unilateral_close_retries_alternate),
        ("bug5_margin_mode_set_called", t_bug5_margin_mode_set_called_before_entry),
        ("bug5_margin_mode_set_fail_blocks", t_bug5_margin_mode_set_fail_blocks_entry),
        ("bug5_postfill_cross_closes", t_bug5_postfill_cross_detected_closes_and_raises),
    ]
    fails = 0
    for name, fn in tests:
        try:
            r = fn()
        except Exception as e:  # noqa: BLE001
            r = f"FAIL(exc): {e!r}"
        if not r.startswith("OK"):
            fails += 1
        print(f"{name}: {r}")
    print(f"\n{len(tests)-fails}/{len(tests)} PASS")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
