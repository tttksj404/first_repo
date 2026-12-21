#!/usr/bin/env python3
from __future__ import annotations
import json, statistics, subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
HIST=ROOT/"quant_runtime"/"historical"
OUT=ROOT/"quant_runtime"/"output"
CONT=OUT/"new_strategy_continuous"
COSTS=[40,60,80,100,120]


def load_bars(symbol, interval="1h"):
    p=HIST/symbol/f"{interval}.json"
    rows=json.loads(p.read_text())
    out=[]
    for r in rows:
        o=float(r.get("open_price") or 0); h=float(r.get("high_price") or 0); l=float(r.get("low_price") or 0); c=float(r.get("close_price") or 0)
        if min(o,h,l,c)<=0: continue
        out.append({"ts":int(r["open_time"]),"open":o,"high":h,"low":l,"close":c,"qv":float(r.get("quote_volume") or 0)})
    return out

def make_trade(e,x,s):
    return ((x/e-1)*10000 if s>0 else (1-x/e)*10000)

def st(vals):
    if not vals: return {"n":0,"mean_bps":None,"median_bps":None,"winrate":None,"pf":None}
    pos=sum(v for v in vals if v>0); neg=abs(sum(v for v in vals if v<0))
    return {"n":len(vals),"mean_bps":round(sum(vals)/len(vals),3),"median_bps":round(statistics.median(vals),3),"winrate":round(sum(v>0 for v in vals)/len(vals),3),"pf":round((pos/neg) if neg>0 else (9.999 if pos>0 else 0),3)}

def mdd(vals):
    eq=peak=0; dd=0
    for v in vals:
        eq+=v; peak=max(peak,eq); dd=min(dd,eq-peak)
    return round(dd,3)

def robust(trades):
    bym={}; byw={}
    for t in trades:
        dt=datetime.fromtimestamp(t["ts"]/1000, tz=timezone.utc)
        bym.setdefault(f"{dt.year}-{dt.month:02d}",[]).append(t["net"])
        iw=dt.isocalendar(); byw.setdefault(f"{iw.year}-W{iw.week:02d}",[]).append(t["net"])
    mp=sum(sum(v)>0 for v in bym.values()); wp=sum(sum(v)>0 for v in byw.values())
    return {"months":len(bym),"weeks":len(byw),"month_positive_ratio":round(mp/max(1,len(bym)),3),"week_positive_ratio":round(wp/max(1,len(byw)),3)}

def split_eval(trades):
    raw=sorted(trades,key=lambda x:x["ts"])
    if len(raw)<24: return None
    sp=int(len(raw)*0.7)
    tr=raw[:sp]; te=raw[sp:]
    out={}
    for c in COSTS:
        trn=[{**x,"net":x["gross"]-c} for x in tr]; ten=[{**x,"net":x["gross"]-c} for x in te]
        out[str(c)]={"train":st([x["net"] for x in trn]),"test":st([x["net"] for x in ten]),"test_mdd_bps":mdd([x["net"] for x in ten]),"robustness":robust(ten)}
    return out,len(tr),len(te)

def funding_proxy():
    b=load_bars("BTCUSDT"); c=[x["close"] for x in b]; trades=[]
    for i in range(60,len(b)-14):
        ret=c[i]/c[i-24]-1
        qn=sum(x["qv"] for x in b[i-12:i]); qp=sum(x["qv"] for x in b[i-24:i-12])
        if qp<=0: continue
        qr=qn/qp; side=0
        if ret>0.03 and qr<0.92: side=-1
        elif ret<-0.03 and qr<0.92: side=1
        if side==0: continue
        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(b[i+1]["open"],b[i+12]["close"],side)})
    return "funding_carry_proxy_momentum_contrarian","BTCUSDT",{"carry_win_h":24,"qv_ratio":0.92,"hold_h":11},trades

def oi_div_proxy():
    b=load_bars("ETHUSDT"); c=[x["close"] for x in b]; trades=[]
    for i in range(80,len(b)-10):
        px=(c[i]/c[i-24]-1)*100
        qn=sum(x["qv"] for x in b[i-12:i]); qp=sum(x["qv"] for x in b[i-24:i-12])
        if qp<=0: continue
        vz=(qn/qp-1)*100; side=0
        if px>2.0 and vz<-10: side=-1
        elif px<-2.0 and vz<-10: side=1
        if side==0: continue
        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(b[i+1]["open"],b[i+9]["close"],side)})
    return "oi_price_divergence_proxy_reversal","ETHUSDT",{"lookback_h":24,"div_th_pct":2.0,"hold_h":8},trades

def micro_imbalance():
    b=load_bars("SOLUSDT"); trades=[]
    for i in range(36,len(b)-8):
        up=b[i]["high"]-max(b[i]["open"],b[i]["close"])
        dn=min(b[i]["open"],b[i]["close"])-b[i]["low"]
        rng=max(b[i]["high"]-b[i]["low"],1e-12)
        imb=(up-dn)/rng
        avg_rng=sum((x["high"]-x["low"])/max(x["close"],1e-12) for x in b[i-24:i])/24
        cur=(b[i]["high"]-b[i]["low"])/max(b[i]["close"],1e-12)
        if cur<avg_rng*0.75: continue
        side=-1 if imb>0.28 else (1 if imb<-0.28 else 0)
        if side==0: continue
        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(b[i+1]["open"],b[i+7]["close"],side)})
    return "micro_spread_depth_imbalance_proxy","SOLUSDT",{"imb_th":0.28,"hold_h":6},trades

def ml_lite():
    b=load_bars("XRPUSDT"); c=[x["close"] for x in b]; trades=[]
    for i in range(72,len(b)-8):
        r6=c[i]/c[i-6]-1; r24=c[i]/c[i-24]-1
        vv=sum(max(x["qv"],1.0) for x in b[i-24:i]); vwap=sum(x["close"]*max(x["qv"],1.0) for x in b[i-24:i])/max(vv,1e-12)
        dv=(c[i]/vwap-1)*10000
        vol=statistics.pstdev([(c[j]/c[j-1]-1)*10000 for j in range(i-23,i+1)])
        score=(1 if r6>0.004 else -1 if r6<-0.004 else 0)+(1 if r24>0.01 else -1 if r24<-0.01 else 0)+(-1 if dv>120 else 1 if dv<-120 else 0)
        if vol>150 and abs(score)<2: score=0
        side=1 if score>=2 else (-1 if score<=-2 else 0)
        if side==0: continue
        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(b[i+1]["open"],b[i+7]["close"],side)})
    return "ml_lite_meta_gated_ensemble","XRPUSDT",{"score_gate":2,"hold_h":6},trades

def note(f):
    d={
      "funding_carry_proxy_momentum_contrarian":"펀딩 직접값 대신 가격·거래대금 조합 프록시를 사용한 군중 포지셔닝 반대매매 구조.",
      "oi_price_divergence_proxy_reversal":"OI 직접값 대신 가격 대비 거래대금 발산으로 혼잡 포지션을 추정하는 반전 구조.",
      "micro_spread_depth_imbalance_proxy":"호가 데이터 없이 윅/레인지 비대칭으로 스프레드·깊이 불균형을 근사한 미시구조 구조.",
      "ml_lite_meta_gated_ensemble":"단일 시그널이 아닌 다중 약신호 점수+변동성 게이트를 쓰는 ML-lite 메타 앙상블."
    }
    return d[f]

def inspect_slots():
    oracle=0; local=0; notes=[]
    try:
        p=subprocess.run(["launchctl","list"],capture_output=True,text=True,check=False)
        if p.returncode==0:
            lines=[ln for ln in p.stdout.splitlines() if ("paper" in ln.lower() or "oracle" in ln.lower())]
            oracle=len(lines)
        else:
            notes.append(f"launchctl_rc={p.returncode}")
    except Exception as e:
        notes.append(f"launchctl_error={e.__class__.__name__}")
    for arm in "ABCDEFGH":
        if (ROOT/f"quant_runtime_arm{arm}"/"run"/"paper.pid").exists(): local+=1
    dec="NO_NEW_START_BUDGET_RESERVED_UNTIL_PROMOTION_APPROVAL" if oracle<=0 and local<=0 else "NO_NEW_START_REPLACE_WEAKEST_STALE_SLOT_FIRST"
    return {"oracle_services_detected":oracle,"local_paper_pid_files_detected":local,"budget":1,"decision":dec,"inspection_notes":notes}

def main():
    OUT.mkdir(parents=True,exist_ok=True); CONT.mkdir(parents=True,exist_ok=True)
    rid=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    state=CONT/"frontier_state.json"
    prev={"visited_families":[],"runs":0}
    if state.exists(): prev=json.loads(state.read_text())
    res=[]
    for fn in (funding_proxy,oi_div_proxy,micro_imbalance,ml_lite):
        fam,sym,params,tr=fn()
        ev=split_eval(tr)
        if ev is None: continue
        costs,ntr,nte=ev
        strict=(ntr>=20 and nte>=10 and costs["60"]["test"].get("mean_bps",-999)>0 and costs["100"]["test"].get("mean_bps",-999)>0 and costs["120"]["test"].get("mean_bps",-999)>0 and costs["60"]["test_mdd_bps"]>-900)
        res.append({"family":fam,"symbol":sym,"params":params,"material_difference_vs_g1167":note(fam),"train_count":ntr,"test_count":nte,"trade_count":len(tr),"cost_stress":costs,"strict_pass":strict,"liquidity_suitability":f"{sym} Bitget 메이저(1h) 가정, 체결 가능성 양호(오프라인)","paper_live_parity_blockers":[] if strict else ["cost100/120 또는 MDD/평균수익 게이트 미통과"]})
    passed=[r for r in res if r["strict_pass"]]
    near=sorted([r for r in res if not r["strict_pass"]], key=lambda r:r["cost_stress"]["60"]["test"].get("mean_bps") or -999, reverse=True)[:3]
    slot=inspect_slots()
    payload={"run_id":rid,"generated_at_utc":datetime.now(timezone.utc).isoformat(),"new_strategy_families_explored_this_run":[r["family"] for r in res],"material_differences_vs_g1167":"G1167 튜닝/포트폴리오 셔플 미실시, 독립 패밀리만 탐색","validation_protocol":"시간순 70/30 split + test month/week robustness","candidates":res,"best_near_misses":[{"family":r["family"],"symbol":r["symbol"],"rejection_reason":("cost120 미통과" if (r["cost_stress"]["120"]["test"].get("mean_bps") or -999)<=0 else "MDD/일관성 게이트 미통과")} for r in near],"paper_validation_queue":[{"strategy_id":f"NEW_STRATEGY_{r['family']}_{r['symbol']}","definition":{"family":r["family"],"symbol":r["symbol"],"params":r["params"]},"expected_metrics":{"cost60_test_mean_bps":r["cost_stress"]["60"]["test"].get("mean_bps"),"cost120_test_mean_bps":r["cost_stress"]["120"]["test"].get("mean_bps"),"mdd60":r["cost_stress"]["60"].get("test_mdd_bps")},"risk_gates":{"max_mdd_bps":-900,"min_cost100_mean_bps":0,"min_cost120_mean_bps":0},"demotion_stop":{"two_weeks_mean_bps_below":0,"rolling_mdd_breach":-1100},"no_order_live_parity_checks":["signal parity","latency drift","spread/depth fill simulation"]} for r in passed],"slot_budget_and_decision":slot,"next_frontier_cells":["cross-exchange basis + funding spread state model","5m pseudo-orderbook imbalance from intrabar proxy","regime-switch HMM-lite with risk-parity allocator","event-time volatility burst fade (news/session overlap)"]}
    j=OUT/f"new_strategy_continuous_expansion_run_{rid}.json"; m=OUT/f"new_strategy_continuous_expansion_run_{rid}.md"
    latest=CONT/"continuous_expansion_latest.json"
    j.write_text(json.dumps(payload,indent=2,ensure_ascii=False))
    lines=[f"# NEW_STRATEGY continuous expansion run {rid}","","## 1) New strategy families explored this run",*([f"- {x}" for x in payload["new_strategy_families_explored_this_run"]] or ["- none"]),"","## 2) Why materially different from G1167","- G1167 신호군 파라미터/심볼 셔플 미수행. 독립 패밀리 구조만 평가.","","## 3) Train/validation/test protocol + metrics",f"- protocol: {payload['validation_protocol']}","","## 4) Cost stress (40/60/80/100/120bps)","## 5) Trade count / PF / MDD / month-week robustness","## 6) Bitget spread/depth/liquidity suitability","## 7) Paper/live-parity readiness & blockers"]
    for r in res:
        c60=r["cost_stress"]["60"]; c120=r["cost_stress"]["120"]
        lines += [f"- {r['family']} | {r['symbol']} | pass={r['strict_pass']} | trades={r['trade_count']}",f"  cost60(test mean={c60['test'].get('mean_bps')}, pf={c60['test'].get('pf')}, mdd={r['cost_stress']['60'].get('test_mdd_bps')})",f"  cost120(test mean={c120['test'].get('mean_bps')}, pf={c120['test'].get('pf')}, mdd={r['cost_stress']['120'].get('test_mdd_bps')})",f"  robustness(month={c60['robustness'].get('month_positive_ratio')}, week={c60['robustness'].get('week_positive_ratio')})",f"  liquidity={r['liquidity_suitability']}",f"  blockers={'; '.join(r['paper_live_parity_blockers']) if r['paper_live_parity_blockers'] else 'none'}"]
    lines += ["","## 8) Best near-misses with rejection reasons",*([f"- {x['family']} {x['symbol']}: {x['rejection_reason']}" for x in payload['best_near_misses']] or ["- none"]),"","## 9) Next frontier cells",*[f"- {x}" for x in payload["next_frontier_cells"]],"",f"- strict_pass: {len(passed)}/{len(res)}",f"- slot decision: {slot['decision']}"]
    m.write_text("\n".join(lines))
    latest.write_text(json.dumps({"run_id":rid,"json":str(j.relative_to(ROOT)),"md":str(m.relative_to(ROOT)),"strict_pass_count":len(passed),"families":payload["new_strategy_families_explored_this_run"]},indent=2,ensure_ascii=False))
    vf=sorted(set(prev.get("visited_families",[])+payload["new_strategy_families_explored_this_run"]))
    state.write_text(json.dumps({"runs":int(prev.get("runs",0))+1,"last_run_id":rid,"visited_families":vf,"last_next_cells":payload["next_frontier_cells"]},indent=2,ensure_ascii=False))
    print(str(j)); print(str(m)); print(str(latest))

if __name__=="__main__":
    main()
