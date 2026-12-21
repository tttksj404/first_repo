#!/usr/bin/env python3
"""Engine A — Bitget 실주문 배선(LiveBroker). BTC/ETH 롱전용 일봉 추세.

매핑은 검증된 Bitget API(bitget_rest.py)와 degen 봇 실거래 경로 그대로:
  - 선물 size = base coin 수량(USDT notional 아님). quantity = notional/price.
  - 롱 진입 side="buy"(BUY→buy), tradeSide="open"(reduce_only면 "close").
  - productType="USDT-FUTURES", marginCoin="USDT", marginMode=env(기본 crossed).
  - 진입은 reduceOnly 키 미사용(tradeSide=open이 방향 보강).
  - 레버리지는 진입 전 별도 set_futures_leverage POST.
  - SUCCESS判定 = place_order 반환 status == "SUCCESS"(code "00000").
라이브 가드: place()는 ENGINE_A_LIVE 토큰 환경변수 없으면 RuntimeError.
"""
from __future__ import annotations

import os
import re
import sys
import uuid

# g185(oracle) 경로 우선, 로컬(mac) fallback. 둘 다 시도(try/except).
for _p in ("/home/opc/quant_oracle", "/Users/tttksj/first_repo"):
    try:
        if os.path.isdir(_p) and _p not in sys.path:
            sys.path.insert(0, _p)
    except Exception:
        pass

from quant_binance.execution.client_factory import build_exchange_rest_client  # noqa: E402

LIVE_TOKEN = "I_UNDERSTAND_LIVE_RISK"
PRODUCT_TYPE = "USDT-FUTURES"
MARGIN_COIN = "USDT"


def _symbol(symbol: str) -> str:
    """BTC/BTCUSDT/BTC/USDT -> BTCUSDT (Bitget USDT-FUTURES execution symbol)."""
    s = symbol.upper().replace("/", "").replace("-", "")
    if not s.endswith("USDT"):
        s = f"{s}USDT"
    return s


def _side(side: str) -> str:
    s = side.upper()
    if s not in ("BUY", "SELL"):
        raise ValueError(f"side must be BUY/SELL, got {side!r}")
    return s


class LiveBroker:
    """Bitget 선물 실주문 래퍼. 키 없으면 client=None(검증 불가 표시)."""

    def __init__(self) -> None:
        try:
            self.client = build_exchange_rest_client(
                exchange="bitget",
                allow_insecure_ssl=True,
                allow_missing_credentials=True,
            )
        except Exception:
            self.client = None

    @property
    def has_credentials(self) -> bool:
        return self.client is not None and getattr(self.client, "credentials", None) is not None

    @staticmethod
    def _row_equity(row: dict) -> float | None:
        """USDT-denominated equity from a Bitget account row.
        usdtEquity는 마진코인 무관 항상 USDT 환산 → 1순위. 없으면 accountEquity/equity."""
        if not isinstance(row, dict):
            return None
        for key in ("usdtEquity", "accountEquity", "equity"):
            v = row.get(key)
            if v in (None, ""):
                continue
            try:
                return float(v)
            except (TypeError, ValueError):
                continue
        return None

    def sync_account(self) -> dict:
        """실 Bitget 선물 계좌와 동기화. fail-safe: 실패/예외/equity<=0/파싱불가 시 RuntimeError.
        절대 로컬가정으로 조용히 폴백하지 않는다(틀린 사이즈 실주문 방지).

        반환 {"equity": float(총자본 USD), "positions": {"BTC": qty, "ETH": qty}}.
          - equity: 모든 선물 계좌 row의 usdtEquity 합(총자본). 합산 불가 시
            executionAvailableBalance(실가용자본) 폴백. 둘 다 산출 불가 → RuntimeError.
          - positions: BTCUSDT/ETHUSDT 매칭. holdSide long=+total, short=-total(base 수량).
        """
        if self.client is None:
            raise RuntimeError("ACCOUNT_SYNC_FAILED: no exchange client (credentials missing)")
        # --- 1) equity 조회 ---
        try:
            acct = self.client.get_account(market="futures")
        except Exception as exc:
            raise RuntimeError(f"ACCOUNT_SYNC_FAILED: get_account error: {exc!r}") from exc
        if not isinstance(acct, dict):
            raise RuntimeError(f"ACCOUNT_SYNC_FAILED: account shape {type(acct).__name__}")
        # 총자본 = 계좌 row들의 usdtEquity 합(여러 productType 병합 가능).
        rows = acct.get("accounts")
        equity: float | None = None
        if isinstance(rows, list) and rows:
            total = 0.0
            seen = False
            for row in rows:
                e = self._row_equity(row)
                if e is not None:
                    total += e
                    seen = True
            if seen:
                equity = total
        # 폴백: 총자본 산출 불가 시 실가용자본.
        if equity is None or equity <= 0.0:
            try:
                exec_avail = float(acct.get("executionAvailableBalance"))
            except (TypeError, ValueError):
                exec_avail = 0.0
            equity = exec_avail
        if equity is None or not (equity > 0.0):
            raise RuntimeError(
                f"ACCOUNT_SYNC_FAILED: equity<=0 or unparsable (equity={equity!r})"
            )
        # --- 2) 포지션 조회 ---
        try:
            pos_resp = self.client.get_positions()
        except Exception as exc:
            raise RuntimeError(f"ACCOUNT_SYNC_FAILED: get_positions error: {exc!r}") from exc
        if not isinstance(pos_resp, dict):
            raise RuntimeError(f"ACCOUNT_SYNC_FAILED: positions shape {type(pos_resp).__name__}")
        rawpos = pos_resp.get("positions")
        if rawpos is None or not isinstance(rawpos, list):
            raise RuntimeError("ACCOUNT_SYNC_FAILED: positions list missing/unparsable")
        positions = {"BTC": 0.0, "ETH": 0.0}
        for p in rawpos:
            if not isinstance(p, dict):
                continue
            # suffix(_UMCBL 등) 포함해도 매칭되게 startswith. silent-skip로 실포지션 놓쳐 과주문 방지.
            sym = str(p.get("symbol", "")).upper().replace("/", "").replace("-", "").replace("_", "")
            if sym.startswith("BTCUSDT"):
                asset = "BTC"
            elif sym.startswith("ETHUSDT"):
                asset = "ETH"
            else:
                asset = None
            if asset is None:
                continue
            raw_total = p.get("total")
            if raw_total in (None, ""):
                raise RuntimeError(
                    f"ACCOUNT_SYNC_FAILED: position {sym} missing 'total' qty"
                )
            try:
                qty = abs(float(raw_total))
            except (TypeError, ValueError) as exc:
                raise RuntimeError(
                    f"ACCOUNT_SYNC_FAILED: position {sym} total unparsable ({raw_total!r})"
                ) from exc
            hold = str(p.get("holdSide", "")).strip().lower()
            if hold == "long":
                signed = qty
            elif hold == "short":
                signed = -qty
            else:
                raise RuntimeError(
                    f"ACCOUNT_SYNC_FAILED: position {sym} unknown holdSide ({p.get('holdSide')!r})"
                )
            positions[asset] += signed  # 동일 심볼 복수 row(헤지) 누적
        return {"equity": float(equity), "positions": positions}

    def validate_order(self, symbol: str, side: str, notional_usd: float, price: float) -> str:
        """무자금 로컬 검증: build_order_params(futures) -> test_order. status 반환."""
        if self.client is None:
            return "NO_CLIENT"
        if price <= 0:
            raise ValueError("price must be > 0")
        sym = _symbol(symbol)
        qty = float(notional_usd) / float(price)
        params = self.client.build_order_params(
            market="futures",
            symbol=sym,
            side=_side(side),
            order_type="market",
            quantity=qty,
            notional_usd=float(notional_usd),
            reduce_only=False,
            client_oid=f"engineA-val-{uuid.uuid4().hex[:12]}",
        )
        result = self.client.test_order(market="futures", order_params=params)
        return str(result.get("status", "UNKNOWN"))

    # --- degen 검증 로직 차용(live_order_adapter._response_*) ---
    @staticmethod
    def _response_raw_code(response: dict) -> str:
        raw = response.get("raw")
        if isinstance(raw, dict):
            return str(raw.get("code", "") or "")
        return str(response.get("code", "") or "")

    @classmethod
    def _response_status_ok(cls, response: dict) -> bool:
        raw_code = cls._response_raw_code(response)
        if raw_code and raw_code != "00000":
            return False
        status = str(response.get("status", "") or "").strip().upper()
        return status in {"", "SUCCESS", "FILLED", "PARTIALLY_FILLED"}

    @staticmethod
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

    @classmethod
    def _is_bitget_unilateral(cls, text: str) -> bool:
        """40774 / one-way(unilateral) 마커 검출. response dict 또는 예외 메시지 둘 다."""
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

    # --- 청산 페이로드(degen session._bitget_close_order_candidates one_way_close 동등) ---
    def _close_payload(self, *, sym: str, qty: float, precision_size: str) -> dict:
        """ONE-WAY 청산: side=sell + reduceOnly=YES + tradeSide 키 없음."""
        return {
            "symbol": sym,
            "productType": PRODUCT_TYPE,
            "marginCoin": MARGIN_COIN,
            "marginMode": self._margin_mode(),
            "side": "sell",
            "orderType": "market",
            "reduceOnly": "YES",
            "size": precision_size,
            "clientOid": f"engineA-close-{uuid.uuid4().hex[:12]}",
        }

    @staticmethod
    def _close_alternate(base: dict) -> dict:
        """degen _bitget_alternate_futures_params 동등 1회 변형:
        one-way 거부 시 tradeSide=close + side=buy(hedge) reduceOnly 유지."""
        alt = dict(base)
        alt["side"] = "buy"
        alt["tradeSide"] = "close"
        alt["reduceOnly"] = "YES"
        alt["clientOid"] = f"engineA-close-alt-{uuid.uuid4().hex[:12]}"
        return alt

    def _margin_mode(self) -> str:
        try:
            from quant_binance.execution.bitget_rest import resolve_bitget_margin_mode

            return resolve_bitget_margin_mode()
        except Exception:
            return "crossed"

    def _assert_leverage_set(self, *, sym: str, leverage: int, hold_side: str) -> None:
        """set_futures_leverage 반환 검증(degen _set_futures_leverage_if_supported 동등).
        HTTP200+code!=00000 또는 actual!=requested면 주문 전 RuntimeError."""
        try:
            resp = self.client.set_futures_leverage(
                symbol=sym, leverage=int(leverage), hold_side=hold_side
            )
        except Exception as exc:
            raise RuntimeError(
                f"FUTURES_LEVERAGE_SET_FAILED:{sym}:{hold_side}:{leverage}:{exc!r}"
            ) from exc
        if not self._response_status_ok(resp or {}):
            raise RuntimeError(
                f"FUTURES_LEVERAGE_SET_REJECTED:{sym}:{hold_side}:{leverage}:{resp}"
            )
        actual = self._response_leverage(resp or {}, hold_side=hold_side)
        if actual is not None and int(actual) != int(leverage):
            raise RuntimeError(
                f"FUTURES_LEVERAGE_MISMATCH:{sym}:{hold_side}:requested={leverage}:actual={actual}"
            )

    def place(
        self,
        symbol: str,
        side: str,
        notional_usd: float,
        price: float,
        leverage: int,
        reduce_only: bool = False,
    ) -> dict:
        """실주문. ENGINE_A_LIVE 토큰 없으면 RuntimeError(라이브 가드).
        선물: set_futures_leverage(검증) -> build_order_params -> place_order.
        reduce_only=True면 ONE-WAY 청산 payload 1순위 + 40774 시 1회 대체변형 재시도.
        quantity = notional/price (base coin 수량). 반환 = place_order 정규화 dict.
        """
        if os.environ.get("ENGINE_A_LIVE") != LIVE_TOKEN:
            raise RuntimeError(
                "LIVE guard: ENGINE_A_LIVE 환경변수 미설정 — 실주문 차단"
            )
        if self.client is None:
            raise RuntimeError("LIVE guard: no exchange client (credentials missing)")
        if price <= 0:
            raise ValueError("price must be > 0")
        sym = _symbol(symbol)
        s = _side(side)
        qty = float(notional_usd) / float(price)
        # 1) 레버리지 진입 전 별도 호출 + 반환 검증(버그2). 롱전용 → holdSide=long.
        hold_side = "long"
        self._assert_leverage_set(sym=sym, leverage=int(leverage), hold_side=hold_side)
        # 2) build_order_params로 정규화(symbol/precision size 산출).
        params = self.client.build_order_params(
            market="futures",
            symbol=sym,
            side=s,
            order_type="market",
            quantity=qty,
            notional_usd=float(notional_usd),
            reduce_only=bool(reduce_only),
            client_oid=f"engineA-{uuid.uuid4().hex[:12]}",
        )
        if not reduce_only:
            # 진입(open) 경로: 기존대로 tradeSide=open payload 그대로 POST.
            return self.client.place_order(market="futures", order_params=params)
        # 3) 청산(reduce_only) 경로(버그1): ONE-WAY payload 1순위.
        precision_size = str(params.get("size", f"{qty:.8f}"))
        primary = self._close_payload(sym=sym, qty=qty, precision_size=precision_size)
        try:
            resp = self.client.place_order(market="futures", order_params=primary)
        except Exception as exc:  # send()가 예외화한 경우(transport 등)
            if not self._is_bitget_unilateral(str(exc)):
                raise
            resp = None
        # (b) 40774/unilateral 또는 비-SUCCESS면 대체변형 1회 재시도.
        if resp is None or not self._response_status_ok(resp):
            unilateral = resp is None or self._is_bitget_unilateral(str(resp))
            alt = self._close_alternate(primary)
            alt_resp = self.client.place_order(market="futures", order_params=alt)
            if self._response_status_ok(alt_resp):
                return alt_resp
            # (c) 그래도 실패 → RuntimeError.
            raise RuntimeError(
                f"REDUCE_ONLY_CLOSE_FAILED:{sym}:unilateral={unilateral}:"
                f"primary={resp}:alt={alt_resp}"
            )
        return resp
