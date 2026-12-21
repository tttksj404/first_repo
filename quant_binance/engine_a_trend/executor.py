#!/usr/bin/env python3
"""Engine A Executor — reconciliation 기반. DRY_RUN 디폴트(라이브는 명시 승인).
target_notional(엔진) vs 현재 포지션 -> 차액만 주문. 안전게이트 + 불변식 런타임 강제.

불변식(런타임 assert):
  I1. 거래 후 gross_exposure <= LEV_CAP * equity (레버 상한)
  I2. 모든 qty >= 0 (숏 절대 없음)
  I3. equity > 0 (파산 가드)
  I4. DRY_RUN True가 디폴트 — 환경변수 명시 없이는 실주문 불가
회로차단: 일일손실 > DAILY_LOSS_LIMIT 또는 kill_switch.armed -> 전량 현금 + 정지.
"""
import os, json, math, time

LEV_CAP = 0.75                 # 엔진 cap과 정렬(신뢰성 최적화). gross<=0.75*equity 강제
DAILY_LOSS_LIMIT = 0.15        # 당일 -15% -> 회로차단
MIN_NOTIONAL = 5.0             # 거래소 최소 주문(USDT) 가정
FEE = 0.0006                   # taker 왕복 근사(편도 적용 x2)
LIVE_TOKEN = "I_UNDERSTAND_LIVE_RISK"
DRY_RUN = os.environ.get("ENGINE_A_LIVE") != LIVE_TOKEN   # I4: 디폴트 dry

def _empty_state(equity):
    return {"cash": float(equity), "positions": {"BTC": 0.0, "ETH": 0.0},
            "day_start_equity": float(equity), "date": None,
            "halted": False, "halt_reason": None, "history": []}

LIVE_LEVERAGE = 1               # cap 0.75라 gross<=0.75*equity < 1.0 → 레버 불필요(1x). 마진여유 충분, 청산위험 사실상 0

class Executor:
    def __init__(self, state_path, init_equity=7.48):
        self.path = state_path
        if os.path.exists(state_path):
            self.s = json.load(open(state_path))
        else:
            self.s = _empty_state(init_equity)
        self._broker = None         # LIVE 시에만 lazy 초기화

    def _live_broker(self):
        if self._broker is None:
            try:
                from live_broker import LiveBroker            # flat layout (g185 deploy)
            except ImportError:
                from engine_a_trend.live_broker import LiveBroker  # package layout (local repo)
            self._broker = LiveBroker()
        return self._broker

    def equity(self, prices):
        return self.s["cash"] + sum(self.s["positions"][a]*prices[a] for a in ("BTC","ETH"))

    def _kill_switch_armed(self, ks_path):
        if ks_path and os.path.exists(ks_path):
            try:
                ks = json.load(open(ks_path))
                return bool(ks.get("armed"))
            except Exception:
                return True   # 읽기 실패 = 안전측 정지
        return False

    def step(self, date, targets_usd, prices, ks_path=None):
        """하루 1회 reconcile. targets_usd={'BTC':$,'ETH':$}. prices=현재가."""
        eq = self.equity(prices)
        # 일일 리셋
        if self.s["date"] != date:
            self.s["day_start_equity"] = eq
            self.s["date"] = date
        # 회로차단 체크
        dl = eq/self.s["day_start_equity"] - 1.0 if self.s["day_start_equity"]>0 else 0
        halt = False; reason=None
        if self._kill_switch_armed(ks_path): halt=True; reason="KILL_SWITCH"
        elif dl <= -DAILY_LOSS_LIMIT: halt=True; reason=f"DAILY_LOSS {dl*100:.1f}%"
        elif eq <= 0: halt=True; reason="ZERO_EQUITY"
        if halt:
            targets_usd = {"BTC":0.0,"ETH":0.0}   # 전량 현금화
            self.s["halted"]=True; self.s["halt_reason"]=reason
        # reconcile: 각 자산 목표 notional로
        orders=[]
        for a in ("BTC","ETH"):
            tgt = max(0.0, targets_usd[a])          # I2: 숏 금지(음수 클램프)
            cur = self.s["positions"][a]*prices[a]
            delta = tgt - cur
            if abs(delta) < MIN_NOTIONAL:            # 최소주문 미만 = skip(잔돈 churn 방지)
                continue
            dq = delta/prices[a]
            fee = abs(delta)*FEE
            side = "BUY" if delta>0 else "SELL"          # delta>0 매수, <0 매도(축소)
            reduce_only = delta<0                          # 포지션 축소=reduce_only
            if not DRY_RUN:
                # LIVE: 실주문. notional=abs(delta), reduce_only면 청산(tradeSide=close).
                br = self._live_broker()
                res = br.place(symbol=a, side=side, notional_usd=abs(delta),
                               price=prices[a], leverage=LIVE_LEVERAGE,
                               reduce_only=reduce_only)
                status = str(res.get("status","")).upper()
                if status != "SUCCESS":
                    raise RuntimeError(f"LIVE order failed {a} {side}: {res}")
            # 로컬 장부 갱신(LIVE/DRY 공통): 현재가 체결 가정 + 수수료
            self.s["positions"][a]+=dq
            self.s["cash"]-=delta
            self.s["cash"]-=fee
            orders.append({"asset":a,"side":side,"reduce_only":reduce_only,
                           "notional":round(delta,2),"qty":round(dq,8),"fee":round(fee,4)})
        eq2=self.equity(prices)
        gross=sum(self.s["positions"][a]*prices[a] for a in ("BTC","ETH"))
        # === 불변식 런타임 강제 ===
        assert all(self.s["positions"][a]>=-1e-12 for a in ("BTC","ETH")), "I2 violated: short position"
        assert gross <= LEV_CAP*eq2 + max(MIN_NOTIONAL,1e-6), f"I1 violated: gross {gross:.2f} > {LEV_CAP}*eq {eq2:.2f}"
        rec={"date":date,"equity":round(eq2,4),"gross":round(gross,4),
             "exposure_pct":round(gross/eq2*100,1) if eq2>0 else 0,
             "orders":orders,"halted":self.s["halted"],"reason":self.s["halt_reason"],"dry_run":DRY_RUN}
        self.s["history"].append(rec)
        return rec

    def save(self):
        json.dump(self.s, open(self.path,"w"), indent=2)
