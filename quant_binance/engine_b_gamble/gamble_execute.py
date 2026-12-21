#!/usr/bin/env python3
"""Engine B — 도박 거버너 한탕을 실 Bitget에 배선(gamble_execute).

엣지 없음(PEPE 2000/2000 파산 실증). 목적 = 알파가 아니라 파산 스파이럴 구조적 차단.
이 모듈은 GambleGovernor(불변식 I1~I5)를 **실주문 경로에 강제**한다:
  - 링펜스(I1): disposable 초과 위험 불가 → notional = disposable*leverage 고정.
  - 단일/잠금(I3/I5): open 중·정산 후 재진입은 governor가 raise.
  - 강제 익손절(I4): 진입 직후 거래소측 TP/SL(place-pos-tpsl) 의무 — 버티기 금지.
  - banked 보호(I2): win이면 stake*target_mult 전액 banked, 재위험 불가.

라이브 가드(디폴트 차단): ENGINE_B_LIVE='I_UNDERSTAND_GAMBLE_RISK' 없으면 RuntimeError.

fail-safe 원칙: 조회 실패/모호/포지션 미확정 시 **조용한 settle 금지** → RuntimeError로 멈춤.
틀린 사이즈·방향·잘못된 정산보다 멈추는 것이 안전(실머니 고레버리지).

TPSL 가격식 (진입가 P, 레버 L):
  포지션 PnL분율 = 가격이동분율 × L.
  TP: 목표 target_mult(=stake 배수)이면 PnL분율=(target_mult-1) → 가격이동=(target_mult-1)/L.
      long  TP = P*(1 + (target_mult-1)/L);  short TP = P*(1 - (target_mult-1)/L).
  SL: stop_mult=잔존 stake분율(0=전손). 손실분율=(1-stop_mult) → 가격이동=(1-stop_mult)/L.
      stop_mult>0 ⇒ (1-stop_mult)/L < 1/L(청산) 항상 → 청산 전 손절 보장.
      long  SL = P*(1 - (1-stop_mult)/L);  short SL = P*(1 + (1-stop_mult)/L).
"""
from __future__ import annotations

import os
import re
import sys
import time
import uuid


def _now() -> float:
    return time.time()

# g185(oracle) 경로 우선, 로컬(mac) fallback (live_broker 방식 동일).
for _p in ("/home/opc/quant_oracle", "/Users/tttksj/first_repo"):
    try:
        if os.path.isdir(_p) and _p not in sys.path:
            sys.path.insert(0, _p)
    except Exception:
        pass

from quant_binance.execution.client_factory import build_exchange_rest_client  # noqa: E402
from quant_binance.engine_b_gamble.gamble_governor import GambleGovernor  # noqa: E402

try:  # 마진모드 해석(버그1: 링펜스는 ISOLATED서만 성립).
    from quant_binance.execution.bitget_margin import resolve_bitget_margin_mode  # noqa: E402
except Exception:  # pragma: no cover - import fallback
    def resolve_bitget_margin_mode() -> str:  # type: ignore
        return "crossed"

LIVE_TOKEN = "I_UNDERSTAND_GAMBLE_RISK"
LIVE_ENV = "ENGINE_B_LIVE"
PRODUCT_TYPE = "USDT-FUTURES"
MARGIN_COIN = "USDT"
MARGIN_MODE = "isolated"  # 버그1: 도박 포지션은 ISOLATED 강제(한 포지션이 전 계좌 청산 불가).
TRIGGER_TYPE = "mark_price"


# ----------------------------------------------------------------------------
# 순수 헬퍼 (테스트 가능, 부수효과 없음)
# ----------------------------------------------------------------------------
def _symbol(symbol: str) -> str:
    """BTC / BTC/USDT / btc-usdt -> BTCUSDT (Bitget USDT-FUTURES execution symbol)."""
    s = symbol.upper().replace("/", "").replace("-", "").replace("_", "")
    if not s.endswith("USDT"):
        s = f"{s}USDT"
    return s


def _direction(direction: str) -> str:
    d = direction.strip().lower()
    if d not in ("long", "short"):
        raise ValueError(f"direction must be 'long'/'short', got {direction!r}")
    return d


def _entry_side(direction: str) -> str:
    """long→BUY, short→SELL (open 진입)."""
    return "BUY" if direction == "long" else "SELL"


def tpsl_prices(
    *, entry: float, direction: str, leverage: int, target_mult: float, stop_mult: float
) -> tuple[float, float]:
    """진입가/방향/레버에서 (TP, SL) 가격 산출. governor와 동일한 mult 의미.

    target_mult>1, 0<stop_mult<1 전제(governor I4가 강제). leverage>=1, entry>0.
    long: TP 위/SL 아래, short: 반대. 청산 전 손절 수학적 보장(stop_mult>0).
    """
    if entry <= 0:
        raise ValueError("entry price must be > 0")
    if leverage < 1:
        raise ValueError("leverage must be >= 1")
    if target_mult <= 1.0:
        raise ValueError("target_mult must be > 1")
    if not (0.0 < stop_mult < 1.0):
        raise ValueError("stop_mult must be in (0,1)")
    tp_move = (target_mult - 1.0) / leverage   # 가격 이동 분율(이익)
    sl_move = (1.0 - stop_mult) / leverage     # 가격 이동 분율(손실, < 1/L 청산)
    if direction == "long":
        tp = entry * (1.0 + tp_move)
        sl = entry * (1.0 - sl_move)
    else:  # short
        tp = entry * (1.0 - tp_move)
        sl = entry * (1.0 + sl_move)
    return tp, sl


def _response_raw_code(response: dict) -> str:
    raw = response.get("raw")
    if isinstance(raw, dict):
        return str(raw.get("code", "") or "")
    return str(response.get("code", "") or "")


def _response_ok(response: dict) -> bool:
    """code 00000(또는 status SUCCESS/FILLED) → True. live_broker 검증 차용."""
    code = _response_raw_code(response)
    if code and code != "00000":
        return False
    status = str(response.get("status", "") or "").strip().upper()
    return status in {"", "SUCCESS", "FILLED", "PARTIALLY_FILLED"}


def _response_leverage(response: dict, *, hold_side: str) -> float | None:
    keys = (
        "longLeverage" if hold_side == "long" else "shortLeverage",
        "crossMarginLeverage",
        "crossedMarginLeverage",
        "isolatedMarginLeverage",
        "leverage",
    )
    for key in keys:
        value = response.get(key)
        if value in (None, ""):
            raw = response.get("raw")
            data = raw.get("data") if isinstance(raw, dict) else None
            if isinstance(data, dict):
                value = data.get(key)
        if value in (None, ""):
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


# ----------------------------------------------------------------------------
# 라이브 가드 + 클라이언트
# ----------------------------------------------------------------------------
def _require_live() -> None:
    if os.environ.get(LIVE_ENV) != LIVE_TOKEN:
        raise RuntimeError(
            f"LIVE guard: {LIVE_ENV} != {LIVE_TOKEN!r} — 실 도박 주문 차단(디폴트 안전)"
        )


def _require_isolated_margin() -> None:
    """버그1: 도박 링펜스(I1)는 ISOLATED 마진에서만 성립한다.

    CROSSED면 한 포지션 손실이 전 계좌 잔고를 끌어다 청산 → disposable 초과 손실 가능.
    거래소 계좌/심볼 마진모드를 API로 확정 조회 불가하므로, 설정(BITGET_MARGIN_MODE=isolated
    또는 .env)이 명시적으로 isolated가 아니면 진입 전 차단(fail-safe). 진입 주문 payload에도
    marginMode='isolated'를 강제(build_order_params는 내부 resolve값을 쓰므로 override 필요).
    """
    mode = str(resolve_bitget_margin_mode() or "").strip().lower()
    if mode != MARGIN_MODE:
        raise RuntimeError(
            f"MARGIN_MODE_NOT_ISOLATED: resolved={mode!r} != {MARGIN_MODE!r} — "
            "ISOLATED 아닌 마진은 링펜스(I1) 불성립(전 계좌 청산 위험). "
            "BITGET_MARGIN_MODE=isolated 설정 후 재시도(도박 진입 차단)"
        )


def _force_isolated(params: dict) -> dict:
    """주문 payload에 marginMode=isolated 강제(override). 버그1."""
    if isinstance(params, dict):
        params["marginMode"] = MARGIN_MODE
    return params


def _build_client():
    client = build_exchange_rest_client(
        exchange="bitget",
        allow_insecure_ssl=True,
        allow_missing_credentials=True,
    )
    if client is None or getattr(client, "credentials", None) is None:
        raise RuntimeError("LIVE guard: Bitget 자격증명 없음 — 실주문 불가")
    return client


def _last_price(client, sym: str) -> float:
    """진입가 추정용 현재가(mark). 산출 불가 시 fail-safe RuntimeError."""
    try:
        mp = client.get_mark_price(symbol=sym)
        price = float(mp.get("markPrice") or 0.0)
    except Exception as exc:
        raise RuntimeError(f"PRICE_FETCH_FAILED:{sym}:{exc!r}") from exc
    if not (price > 0.0):
        raise RuntimeError(f"PRICE_FETCH_FAILED:{sym}:non-positive markPrice={price!r}")
    return price


def _assert_leverage_set(client, *, sym: str, leverage: int, hold_side: str) -> None:
    """set_futures_leverage 반환 검증(live_broker 동등). 거부/불일치 시 주문 전 raise."""
    try:
        resp = client.set_futures_leverage(symbol=sym, leverage=int(leverage), hold_side=hold_side)
    except Exception as exc:
        raise RuntimeError(f"FUTURES_LEVERAGE_SET_FAILED:{sym}:{hold_side}:{leverage}:{exc!r}") from exc
    if not _response_ok(resp or {}):
        raise RuntimeError(f"FUTURES_LEVERAGE_SET_REJECTED:{sym}:{hold_side}:{leverage}:{resp}")
    actual = _response_leverage(resp or {}, hold_side=hold_side)
    if actual is not None and int(actual) != int(leverage):
        raise RuntimeError(
            f"FUTURES_LEVERAGE_MISMATCH:{sym}:{hold_side}:requested={leverage}:actual={actual}"
        )


def _assert_margin_mode_isolated(client, *, sym: str) -> None:
    """버그(링펜스): env가 isolated여도 거래소 심볼이 cross면 진입 전 강제 전환.

    set-margin-mode를 *진입 주문 전*에 호출해 code 00000 확인. 변경거부(기존 포지션/
    미체결 주문 등)면 MARGIN_MODE_SET_FAILED raise로 진입 차단(cross 단일 역행이 전
    계좌를 마진으로 끌어쓰는 사태 방지).
    """
    try:
        resp = client.set_margin_mode(symbol=sym, mode=MARGIN_MODE)
    except Exception as exc:
        raise RuntimeError(f"MARGIN_MODE_SET_FAILED:{sym}:{exc!r}") from exc
    if not _response_ok(resp or {}):
        raise RuntimeError(f"MARGIN_MODE_SET_FAILED:{sym}:{resp}")


def _position_margin_mode(positions: list, *, sym: str, hold_side: str) -> str | None:
    """체결 포지션의 marginMode 추출(없으면 None). symbol + (가능시) holdSide 매칭."""
    for pos in positions or []:
        if not isinstance(pos, dict):
            continue
        if _symbol(str(pos.get("symbol", ""))) != sym:
            continue
        side = str(pos.get("holdSide", "") or "").strip().lower()
        if side and side != hold_side:
            continue
        mode = pos.get("marginMode")
        if mode not in (None, ""):
            return str(mode).strip().lower()
    return None


def _format_price(value: float) -> str:
    """trigger price 문자열화. 과도한 반올림 없이 8자리 floor 표기."""
    return f"{value:.8f}"


# ----------------------------------------------------------------------------
# 1) place_gamble
# ----------------------------------------------------------------------------
def place_gamble(
    symbol: str,
    direction: str,
    leverage: int,
    target_mult: float,
    stop_mult: float,
    disposable_usd: float,
    state_path: str,
    *,
    client=None,
    allow_refund: bool = False,
) -> dict:
    """도박 한탕 진입. governor가 링펜스·단일·강제exit·정산후잠금을 강제.

    순서:
      0. 라이브 가드(ENGINE_B_LIVE).
      1. governor.fund(disposable) → open_gamble(target,stop) (잠금/단일/I4 강제).
      2. set_futures_leverage + 반환 검증(불일치 raise).
      3. 시장가 진입(notional=disposable*leverage, qty=notional/price).
      4. 진입 직후 거래소측 TP/SL(place-pos-tpsl) — 실패 시 RuntimeError.
      5. governor 상태 저장(open 유지).
    반환 {entry, tp, sl, qty, governor_status}.
    """
    _require_live()
    _require_isolated_margin()  # 버그1: ISOLATED 아니면 진입 전 차단(링펜스 I1 보장).
    d = _direction(direction)
    sym = _symbol(symbol)
    leverage = int(leverage)
    disposable = float(disposable_usd)
    if leverage < 1:
        raise ValueError("leverage must be >= 1")
    if disposable <= 0:
        raise ValueError("disposable_usd must be > 0")

    if client is None:
        client = _build_client()

    # 1) 거버너: fund → open_gamble (여기서 잠금/단일/I4 모두 강제됨)
    #    주의: fund()는 locked를 해제한다(I5 refund = 명시적 새 자금). place_gamble이
    #    무조건 fund하면 정산후잠금(I5)을 우회하므로, 이미 한 번이라도 정산된 상태에서
    #    locked면 allow_refund=True 명시 없이는 거부(스파이럴 차단 강제).
    gov = GambleGovernor(state_path)
    # 버그2: 중간 크래시로 남은 pending_entry/open이 있으면 거래소 대조(reconcile) 전엔
    #         새 fund/open 금지. 디스크 open=None 이어도 pending이 남아있으면 차단.
    _reconcile_pending(gov, client, sym=sym)
    if gov.s.get("open") is not None:
        raise RuntimeError("REENTRY_BLOCKED: open gamble 존재 (I3) — check_gamble로 정산 먼저")
    if gov.s.get("locked") and gov.s.get("settled_count", 0) > 0 and not allow_refund:
        raise RuntimeError(
            "REENTRY_BLOCKED: governor locked after settle (I5) — "
            "재진입은 allow_refund=True로 명시적 새 자금 투입 시에만 허용(스파이럴 차단)"
        )
    gov.fund(disposable)
    opened = gov.open_gamble(target_mult, stop_mult)  # raises if locked/open/invalid mult
    stake = float(opened["stake"])  # bold full-stake = remaining = disposable

    # 2) 마진모드 isolated 강제(진입 주문 전) → 그 다음 레버리지. 거래소단 isolated를
    #    보장해 cross 단일 역행이 전 계좌를 끌어쓰는 사태를 차단(링펜스 거래소측 강제).
    hold_side = d
    _assert_margin_mode_isolated(client, sym=sym)
    _assert_leverage_set(client, sym=sym, leverage=leverage, hold_side=hold_side)

    # 3) 진입가/수량 — notional은 stake(링펜스)*leverage. qty = notional/price.
    entry = _last_price(client, sym)
    notional = stake * leverage
    qty = notional / entry
    side = _entry_side(d)

    # 버그2: 진입 주문 직전 'pending_entry' 마커를 디스크에 영속화한다. 진입체결 후
    #         크래시해도 디스크에 pending이 남아 다음 place/check가 reconcile 전 재진입 차단.
    gov.s["pending_entry"] = {
        "symbol": sym, "direction": d, "leverage": leverage,
        "target_mult": float(target_mult), "stop_mult": float(stop_mult),
        "qty": float(qty), "ts": _now(),
    }
    gov.save()

    params = client.build_order_params(
        market="futures",
        symbol=sym,
        side=side,
        order_type="market",
        quantity=qty,
        notional_usd=notional,
        reduce_only=False,
        client_oid=f"engineB-{uuid.uuid4().hex[:12]}",
    )
    _force_isolated(params)  # 버그1: build_order_params 내부 resolve값을 isolated로 override.
    order_resp = client.place_order(market="futures", order_params=params)
    if not _response_ok(order_resp):
        # 진입 실패 → governor를 loss로 정산해 잠금(at_risk 0, 재진입 차단). 자금 미소진.
        # 주문 거부 = 포지션 미체결이 확정이므로 pending 해제 안전.
        gov.s.pop("pending_entry", None)
        gov.settle("loss")
        gov.save()
        raise RuntimeError(f"GAMBLE_ENTRY_FAILED:{sym}:{order_resp}")

    # 정확한 체결가가 있으면 사용(없으면 mark 진입가 유지) — TPSL 기준 보강.
    fill_price = order_resp.get("priceAvg") or order_resp.get("fillPrice") or order_resp.get("price")
    try:
        if fill_price not in (None, ""):
            fp = float(fill_price)
            if fp > 0:
                entry = fp
    except (TypeError, ValueError):
        pass

    # 3.5) 체결 후 거래소 포지션 marginMode 재확인(post-filter, FAIL-CLOSED).
    #      set-margin-mode가 통과했어도 실제 체결 포지션이 cross거나, marginMode를
    #      확인 못 하면(None/빈응답/조회실패) 위험으로 간주 → 청산+raise.
    #      체결 직후 eventual consistency 대비 짧게 재시도.
    actual_mode = None
    for _attempt in range(3):
        try:
            pos_resp = client.get_positions()
            positions = pos_resp.get("positions") if isinstance(pos_resp, dict) else None
        except Exception:
            positions = None
        actual_mode = _position_margin_mode(positions or [], sym=sym, hold_side=hold_side)
        if actual_mode is not None:
            break
        time.sleep(0.6)
    if actual_mode != MARGIN_MODE:   # cross OR 미확인(None) 모두 fail-closed(위험 간주)
        closed = _emergency_close(client, sym=sym, hold_side=hold_side, qty=qty)
        if not closed:
            gov.save()  # open/pending 유지(재진입 차단 + 운영자 개입).
            raise RuntimeError(
                f"MARGIN_MODE_NOT_ISOLATED_POSTFILL:CLOSE_UNCONFIRMED:{sym}:mode={actual_mode} — "
                "cross 체결 포지션 청산 미확인. 즉시 수동 청산 요망."
            )
        gov.s.pop("pending_entry", None)
        gov.settle("loss")
        gov.save()
        raise RuntimeError(
            f"MARGIN_MODE_NOT_ISOLATED_POSTFILL:{sym}:mode={actual_mode}:closed_position"
        )

    # 4) 진입 직후 거래소측 강제 TP/SL (I4: 버티기 금지). 둘 다 한 payload로.
    tp, sl = tpsl_prices(
        entry=entry, direction=d, leverage=leverage,
        target_mult=target_mult, stop_mult=stop_mult,
    )
    tpsl_payload = {
        "marginCoin": MARGIN_COIN,
        "productType": PRODUCT_TYPE,
        "symbol": sym,
        "holdSide": hold_side,
        "stopSurplusTriggerPrice": _format_price(tp),
        "stopSurplusTriggerType": TRIGGER_TYPE,
        "stopLossTriggerPrice": _format_price(sl),
        "stopLossTriggerType": TRIGGER_TYPE,
        "clientOid": f"engineB-tpsl-{uuid.uuid4().hex[:12]}",
    }
    tpsl_resp = client.place_futures_position_tpsl(order_params=tpsl_payload)
    if not _response_ok(tpsl_resp):
        # 강제 익손절 설치 실패 = 무방비 포지션 → fail-safe: 진입 청산 시도.
        # 버그3: 청산 응답을 검증한다. SUCCESS 확인 시에만 settle('loss'). 확인 불가면
        #        governor open을 유지(pending도 유지)한 채 RuntimeError로 운영자 경보 —
        #        무방비 포지션을 '정산 완료+잠금'으로 오인해 방치하지 않는다.
        closed = _emergency_close(client, sym=sym, hold_side=hold_side, qty=qty)
        if not closed:
            gov.save()  # open/pending 유지 영속화(재진입 차단 + 운영자 개입 유도).
            raise RuntimeError(
                f"GAMBLE_TPSL_FAILED:CLOSE_UNCONFIRMED:{sym}:tpsl={tpsl_resp} — "
                "무방비 포지션 청산 미확인. governor open 유지(settle 금지). 즉시 수동 청산 요망."
            )
        gov.s.pop("pending_entry", None)
        gov.settle("loss")
        gov.save()
        raise RuntimeError(f"GAMBLE_TPSL_FAILED:{sym}:closed_position:{tpsl_resp}")

    # 5) check_gamble가 정산 판정에 쓸 메타를 open dict에 부착(거버너 불변식 무관 필드).
    #    governor.open_gamble은 stake/target_mult/stop_mult만 저장 → entry/dir/lev 보강.
    gov.s["open"]["direction"] = d
    gov.s["open"]["entry"] = entry
    gov.s["open"]["leverage"] = leverage
    gov.s["open"]["symbol"] = sym
    # 정산은 거래소 실현손익으로만 판정한다(현재가 휴리스틱 금지). 진입시각(ms)을
    # 저장해 check_gamble가 이 시각 이후 청산된 포지션만 매칭(오래된 포지션 오인 차단).
    gov.s["open"]["open_ms"] = int(_now() * 1000)
    gov.s["log"][-1]["direction"] = d  # log open 이벤트에도 방향 기록(보강 탐색용)
    # 버그2: TPSL까지 설치 완료 → open이 정식 진실원. pending 마커 해제.
    gov.s.pop("pending_entry", None)
    # governor 상태 저장(open 유지 — check_gamble가 나중에 정산)
    gov.save()
    return {
        "entry": entry,
        "tp": tp,
        "sl": sl,
        "qty": qty,
        "governor_status": gov.status(),
    }


def _is_bitget_unilateral(text: str) -> bool:
    """40774 / one-way(unilateral) 마커 검출(live_broker._is_bitget_unilateral 동등)."""
    match = re.search(r'"code":"?([0-9A-Za-z_-]+)"?', text)
    code = match.group(1) if match else ""
    normalized = text.lower()
    return (
        code == "40774"
        or "40774" in normalized
        or "unilateral position type" in normalized
        or "one-way position" in normalized
        or "one way position" in normalized
    )


def _emergency_close_payload(*, sym: str, hold_side: str, qty: float) -> dict:
    """ONE-WAY 청산 1순위(live_broker._close_payload 동등): reduceOnly=YES, tradeSide 키 없음."""
    return {
        "symbol": sym,
        "productType": PRODUCT_TYPE,
        "marginCoin": MARGIN_COIN,
        "marginMode": MARGIN_MODE,  # 버그1: 청산도 isolated 일관.
        "side": "sell" if hold_side == "long" else "buy",
        "orderType": "market",
        "reduceOnly": "YES",
        "size": f"{qty:.8f}",
        "clientOid": f"engineB-emclose-{uuid.uuid4().hex[:12]}",
    }


def _emergency_close_alternate(base: dict, *, hold_side: str) -> dict:
    """HEDGE 대체변형(live_broker._close_alternate 동등): tradeSide=close + 반대 side."""
    alt = dict(base)
    # close용 반대 방향(long 청산=sell→hedge buy 변형은 live_broker가 buy 고정;
    # 일반화: long이면 buy, short이면 sell로 tradeSide=close 청산).
    alt["side"] = "buy" if hold_side == "long" else "sell"
    alt["tradeSide"] = "close"
    alt["reduceOnly"] = "YES"
    alt["clientOid"] = f"engineB-emclose-alt-{uuid.uuid4().hex[:12]}"
    return alt


def _emergency_close(client, *, sym: str, hold_side: str, qty: float) -> bool:
    """무방비 포지션 강제 청산. ONE-WAY 1순위 + 40774/unilateral 시 대체변형 1회 재시도.

    버그3: 청산 응답을 _response_ok로 검증해 SUCCESS 확인 여부를 bool로 반환한다.
    버그4: 헤지계좌서 단발 reduceOnly가 40774로 거부되면 tradeSide=close + 반대 side로
           재시도(live_broker._close_payload/_close_alternate 로직 재사용).
    반환: True=청산 SUCCESS 확인, False=미확인(호출자가 settle 금지 + 경보).
    """
    primary = _emergency_close_payload(sym=sym, hold_side=hold_side, qty=qty)
    try:
        resp = client.place_order(market="futures", order_params=primary)
    except Exception as exc:  # transport 등이 예외화한 경우
        if not _is_bitget_unilateral(str(exc)):
            return False
        resp = None
    if resp is not None and _response_ok(resp):
        return True
    # 40774/unilateral 또는 비-SUCCESS → 대체변형 1회.
    if resp is not None and not _is_bitget_unilateral(str(resp)):
        # unilateral이 아닌 다른 거부(잔고/심볼 등)면 대체변형이 도움 안 됨 → 미확인.
        return False
    alt = _emergency_close_alternate(primary, hold_side=hold_side)
    try:
        alt_resp = client.place_order(market="futures", order_params=alt)
    except Exception:
        return False
    return _response_ok(alt_resp)


def _reconcile_pending(gov: GambleGovernor, client, *, sym: str) -> None:
    """버그2: 크래시로 남은 pending_entry/open을 거래소 포지션과 대조(reconcile).

    디스크에 pending_entry 또는 open이 있으면, 거래소에 실제 살아있는 포지션이 있는지
    get_positions로 확인하기 전엔 새 fund/open을 막아야 한다. 살아있으면 무방비 포지션
    경보(RuntimeError), 없으면(미체결/이미청산) pending 마커만 정리한다.
    """
    pending = gov.s.get("pending_entry")
    if pending is None and gov.s.get("open") is None:
        return  # reconcile 필요 없음.
    # 거래소 포지션 조회 — 실패 시 fail-safe(조용히 진행 금지).
    try:
        pos_resp = client.get_positions()
    except Exception as exc:
        raise RuntimeError(f"RECONCILE_POSITIONS_FAILED:{sym}:{exc!r}") from exc
    rows = pos_resp.get("positions") if isinstance(pos_resp, dict) else None
    if not isinstance(rows, list):
        raise RuntimeError(f"RECONCILE_POSITIONS_FAILED:{sym}:positions list missing")
    live_qty = 0.0
    for p in rows:
        if not isinstance(p, dict):
            continue
        psym = str(p.get("symbol", "")).upper().replace("/", "").replace("-", "").replace("_", "")
        if not psym.startswith(sym):
            continue
        raw_total = p.get("total")
        try:
            live_qty += abs(float(raw_total)) if raw_total not in (None, "") else 0.0
        except (TypeError, ValueError):
            raise RuntimeError(f"RECONCILE_AMBIGUOUS:{sym}:total unparsable {raw_total!r}")
    if live_qty > 1e-12:
        # 거래소에 살아있는 포지션 존재 → 무방비/미정산. 새 진입 절대 금지.
        raise RuntimeError(
            f"RECONCILE_OPEN_POSITION:{sym}:live_qty={live_qty} — "
            "크래시 후 미정산 포지션 잔존. check_gamble로 정산/청산 먼저(재진입 차단)."
        )
    # 포지션 없음 = 미체결 또는 이미 청산.
    if pending is not None:
        # 진입 주문이 디스크 영속화된 후 크래시했으나 거래소엔 포지션이 없다 →
        # 미체결 또는 이미 TP/SL 청산. 거래소가 진실원이므로 governor를 loss로 정산해
        # 잠그고(at_risk 0, 재진입은 명시적 fund 필요), pending 마커를 정리한다.
        gov.s.pop("pending_entry", None)
        if gov.s.get("open") is not None:
            gov.settle("loss")  # I5 lock — fund() 후에만 재진입(스파이럴 차단 유지).
        gov.save()


# ----------------------------------------------------------------------------
# 2) check_gamble
# ----------------------------------------------------------------------------
def check_gamble(symbol: str, state_path: str, *, client=None) -> dict:
    """심볼 포지션 조회 → 청산됐으면 win/loss 판정 후 governor.settle → banked+lock.

    포지션이 아직 살아있으면 {'state':'still_open'} (정산 안 함).
    fail-safe: 조회 실패/포지션 모호/방향 불명 시 RuntimeError(조용한 settle 금지).
    """
    sym = _symbol(symbol)
    gov = GambleGovernor(state_path)

    if client is None:
        client = _build_client()

    # 버그2: 크래시로 open=None 이지만 pending_entry가 남은 경우 거래소 대조. 살아있는
    #         포지션이 있으면 RECONCILE_OPEN_POSITION raise(거짓 no_open 금지), 없으면 마커 정리.
    if gov.s.get("pending_entry") is not None and gov.s.get("open") is None:
        _reconcile_pending(gov, client, sym=sym)

    g = gov.s.get("open")
    if g is None:
        # 이미 정산됨(또는 진입 전). 거짓 settle 금지.
        return {"state": "no_open", "governor_status": gov.status()}

    direction = _open_direction(gov)

    # 포지션 조회 — 실패 시 fail-safe raise.
    try:
        pos_resp = client.get_positions()
    except Exception as exc:
        raise RuntimeError(f"CHECK_POSITIONS_FAILED:{sym}:{exc!r}") from exc
    if not isinstance(pos_resp, dict):
        raise RuntimeError(f"CHECK_POSITIONS_FAILED:{sym}:shape={type(pos_resp).__name__}")
    rows = pos_resp.get("positions")
    if rows is None or not isinstance(rows, list):
        raise RuntimeError(f"CHECK_POSITIONS_FAILED:{sym}:positions list missing")

    live_qty = 0.0
    matched = False
    for p in rows:
        if not isinstance(p, dict):
            continue
        psym = str(p.get("symbol", "")).upper().replace("/", "").replace("-", "").replace("_", "")
        if not psym.startswith(sym):
            continue
        raw_total = p.get("total")
        if raw_total in (None, ""):
            raise RuntimeError(f"CHECK_AMBIGUOUS:{sym}:position missing 'total'")
        try:
            q = abs(float(raw_total))
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"CHECK_AMBIGUOUS:{sym}:total unparsable {raw_total!r}") from exc
        live_qty += q
        matched = True

    # 포지션이 여전히 살아있음 → 아직 open.
    if matched and live_qty > 1e-12:
        return {"state": "still_open", "qty": live_qty, "governor_status": gov.status()}

    # 포지션 없음(0) = 청산됨. CRITICAL: 현재가 휴리스틱 절대 금지(SL 손실 후 가격
    # 회복 시 win 오판 → 유령 banked → 링펜스 붕괴). 거래소 실현손익(realized PnL)으로만
    # 판정. 양성 확인 못 하면 win 가정 금지 → OUTCOME_UNCONFIRMED fail-safe(수동확인).
    open_ms = _open_open_ms(gov)
    realized = _realized_pnl_after(client, sym=sym, open_ms=open_ms)  # raises if unconfirmed
    outcome = "win" if realized > 0 else "loss"
    result = gov.settle(outcome)  # banked + lock (I2/I5)
    gov.save()
    return {"state": "settled", "outcome": outcome, "realized_pnl": realized,
            "settle": result, "governor_status": gov.status()}


def _realized_pnl_after(client, *, sym: str, open_ms) -> float:
    """청산된 포지션의 거래소 실현손익을 반환. 양성 확인 불가 시 RuntimeError(fail-safe).

    get_futures_position_history로 심볼의 최근 청산 포지션을 읽어, 진입시각(open_ms) 이후
    종료된 행의 realized PnL을 반환한다. 메서드 부재/조회실패/빈히스토리/PnL필드 부재/
    시각 매칭 실패는 전부 OUTCOME_UNCONFIRMED — win 절대 가정 금지(수동확인 요).
    """
    fn = getattr(client, "get_futures_position_history", None)
    if not callable(fn):
        raise RuntimeError(
            f"OUTCOME_UNCONFIRMED:{sym}:client lacks get_futures_position_history — "
            "실현손익 미확인. settle 금지, 수동확인 요망."
        )
    try:
        resp = fn(symbol=f"{sym}{MARGIN_COIN}" if not sym.endswith(MARGIN_COIN) else sym)
    except Exception as exc:  # 조회 실패 → win 가정 금지.
        raise RuntimeError(
            f"OUTCOME_UNCONFIRMED:{sym}:position_history query failed {exc!r} — 수동확인 요망."
        ) from exc
    rows = resp.get("positions") if isinstance(resp, dict) else None
    if not isinstance(rows, list) or not rows:
        raise RuntimeError(
            f"OUTCOME_UNCONFIRMED:{sym}:empty position history — 실현손익 미확인, 수동확인 요망."
        )

    best = None  # (close_ms, pnl) — open_ms 이후 종료된 행 중 가장 최근.
    for p in rows:
        if not isinstance(p, dict):
            continue
        psym = str(p.get("symbol", "")).upper().replace("/", "").replace("-", "").replace("_", "")
        if not psym.startswith(sym):
            continue
        close_ms = _row_close_ms(p)
        if open_ms is not None and close_ms is not None and close_ms + 1 < open_ms:
            continue  # 진입 이전에 종료된 오래된 포지션 → 매칭 제외(오인 차단).
        pnl = _row_pnl(p)
        if pnl is None:
            continue
        key = close_ms if close_ms is not None else -1
        if best is None or key >= best[0]:
            best = (key, pnl)

    if best is None:
        raise RuntimeError(
            f"OUTCOME_UNCONFIRMED:{sym}:no closed position matched (open_ms={open_ms}) — "
            "실현손익 미확인/모호. settle 금지, 수동확인 요망."
        )
    return best[1]


def _row_pnl(p: dict):
    """history-position 행에서 realized PnL 추출(여러 후보 필드). 없으면 None."""
    for k in ("netProfit", "pnl", "realizedPnl", "realizedPL", "profit", "pnlUsd"):
        v = p.get(k)
        if v in (None, ""):
            continue
        try:
            return float(v)
        except (TypeError, ValueError):
            continue
    return None


def _row_close_ms(p: dict):
    """행의 종료시각(ms) 추출. 없으면 None."""
    for k in ("utime", "uTime", "ctime", "cTime", "closeTime"):
        v = p.get(k)
        if v in (None, ""):
            continue
        try:
            return int(float(v))
        except (TypeError, ValueError):
            continue
    return None


def _open_open_ms(gov: GambleGovernor):
    g = gov.s.get("open") or {}
    v = g.get("open_ms")
    try:
        return int(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


# governor open 메타에서 보조 정보 추출(저장된 경우만; 없으면 None → fail-safe).
def _open_direction(gov: GambleGovernor) -> str:
    g = gov.s.get("open") or {}
    d = str(g.get("direction", "")).strip().lower()
    if d in ("long", "short"):
        return d
    # log에서 마지막 open의 direction 보강 탐색.
    for ev in reversed(gov.s.get("log", [])):
        if ev.get("ev") == "open" and str(ev.get("direction", "")).lower() in ("long", "short"):
            return str(ev["direction"]).lower()
    raise RuntimeError("CHECK_AMBIGUOUS:open direction unknown (no stored direction)")


def _open_entry(gov: GambleGovernor):
    g = gov.s.get("open") or {}
    v = g.get("entry")
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _open_leverage(gov: GambleGovernor) -> int:
    g = gov.s.get("open") or {}
    try:
        return int(g.get("leverage") or 1)
    except (TypeError, ValueError):
        return 1
