#!/usr/bin/env python3
"""Engine A Daemon — 일 1회 실행(live-once) + verify(과거 리플레이 end-to-end).
live-once: 마감봉 fetch -> decide -> executor.step -> state 저장. (DRY_RUN 디폴트)
verify:    과거 N일을 데이터→엔진→executor 전체 파이프라인으로 돌려 에러·불변식 확인.
usage: python daemon.py verify [N] [equity] | python daemon.py live-once [equity]
"""
import sys, os, json, time, urllib.request
import numpy as np
from trend_engine import decide
from executor import Executor, DRY_RUN, LEV_CAP

KS_PATH = os.path.join(os.path.dirname(__file__), "kill_switch.json")

def fetch_daily_full(sym, limit=1000):
    out=[]; start=1502928000000
    while True:
        u=f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d&startTime={start}&limit={limit}"
        d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'M'}),timeout=30))
        if not d: break
        out+=d
        if len(d)<limit: break
        start=d[-1][0]+86400000; time.sleep(0.12)
    now=int(time.time()*1000)
    out=[k for k in out if int(k[6])<now]              # 미완성봉 제거
    ts=[int(k[0]) for k in out]; c=[float(k[4]) for k in out]
    return ts, c

def verify(N=500, equity=100.0):
    btc_ts,btc_c=fetch_daily_full("BTCUSDT"); eth_ts,eth_c=fetch_daily_full("ETHUSDT")
    n=min(len(btc_c),len(eth_c)); btc_c=btc_c[-n:]; eth_c=eth_c[-n:]; dts=btc_ts[-n:]
    ex=Executor("/tmp/engine_a_verify_state.json", init_equity=equity)
    if os.path.exists("/tmp/engine_a_verify_state.json"): os.remove("/tmp/engine_a_verify_state.json")
    ex=Executor("/tmp/engine_a_verify_state.json", init_equity=equity)
    buys=sells=cash_days=halts=0; errors=[]
    start_i=max(n-N, 260)
    for i in range(start_i, n):
        date=time.strftime('%Y-%m-%d', time.gmtime(dts[i]/1000))
        prices={"BTC":btc_c[i],"ETH":eth_c[i]}
        eq=ex.equity(prices)
        dec=decide({"BTC":btc_c[:i+1],"ETH":eth_c[:i+1]}, eq)
        targets={"BTC":dec["BTC"]["target_notional_usd"],"ETH":dec["ETH"]["target_notional_usd"]}
        try:
            rec=ex.step(date,targets,prices,ks_path=KS_PATH)
        except AssertionError as e:
            errors.append(f"{date}: INVARIANT {e}"); break
        except Exception as e:
            errors.append(f"{date}: {type(e).__name__} {e}"); break
        for o in rec["orders"]:
            if o["side"]=="BUY": buys+=1
            else: sells+=1
        if rec["exposure_pct"]==0: cash_days+=1
        if rec["halted"]: halts+=1
    ex.save()
    final_eq=ex.equity({"BTC":btc_c[-1],"ETH":eth_c[-1]})
    print(json.dumps({
        "verify_days": n-start_i, "DRY_RUN":DRY_RUN,
        "buys":buys, "sells":sells, "cash_days":cash_days, "circuit_breaker_halts":halts,
        "errors": errors if errors else "NONE",
        "invariants_held": len(errors)==0,
        "init_equity":equity, "final_equity":round(final_eq,2),
        "ret_pct":round((final_eq/equity-1)*100,1),
        "last_3_decisions":[{k:r[k] for k in ("date","exposure_pct","equity","halted")} for r in ex.s["history"][-3:]]
    }, indent=2, ensure_ascii=False))

def live_once(equity=7.48):
    btc_ts,btc_c=fetch_daily_full("BTCUSDT"); eth_ts,eth_c=fetch_daily_full("ETHUSDT")
    prices={"BTC":btc_c[-1],"ETH":eth_c[-1]}
    ex=Executor(os.path.join(os.path.dirname(__file__),"state.json"), init_equity=equity)
    if not DRY_RUN:
        # LIVE: 로컬장부=실계좌. sync 실패 시 RuntimeError 전파(조용한 폴백 금지).
        snap = ex._live_broker().sync_account()
        syncpos = {"BTC": float(snap["positions"]["BTC"]), "ETH": float(snap["positions"]["ETH"])}
        real_eq = float(snap["equity"])
        for a in ("BTC", "ETH"):
            if syncpos[a] < 0:
                print(json.dumps({"warn": "SHORT_POSITION_DETECTED",
                                  "asset": a, "qty": syncpos[a],
                                  "note": "engine A is long-only; reconcile will reduce toward target"},
                                 ensure_ascii=False))
        # cash = equity - Σ(qty×price). 이후 ex.equity(prices)가 real_eq를 재현.
        ex.s["positions"] = syncpos
        ex.s["cash"] = real_eq - sum(syncpos[a] * prices[a] for a in ("BTC", "ETH"))
    eq=ex.equity(prices)
    dec=decide({"BTC":btc_c,"ETH":eth_c}, eq)
    targets={"BTC":dec["BTC"]["target_notional_usd"],"ETH":dec["ETH"]["target_notional_usd"]}
    date=time.strftime('%Y-%m-%d', time.gmtime(btc_ts[-1]/1000))
    rec=ex.step(date,targets,prices,ks_path=KS_PATH); ex.save()
    print(json.dumps({"mode":"live-once","DRY_RUN":DRY_RUN,"decision":rec},indent=2,ensure_ascii=False))

if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "verify"
    if mode=="verify": verify(int(sys.argv[2]) if len(sys.argv)>2 else 500, float(sys.argv[3]) if len(sys.argv)>3 else 100.0)
    else: live_once(float(sys.argv[2]) if len(sys.argv)>2 else 7.48)
