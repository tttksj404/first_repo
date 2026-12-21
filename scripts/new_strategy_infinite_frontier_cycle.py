#!/usr/bin/env python3
from __future__ import annotations
import json, math, statistics
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HIST = ROOT / "quant_runtime" / "historical"
OUT = ROOT / "quant_runtime" / "output"
CONT = OUT / "new_strategy_continuous"

COSTS = [40,60,80,100,120]
VARIANT_SHORTLIST = []
AUTO_REPAIR_VARIANTS_PER_FAMILY = 3


def load_bars(symbol: str, interval: str):
    p = HIST / symbol / f"{interval}.json"
    rows = json.loads(p.read_text())
    out=[]
    for r in rows:
        o=float(r.get("open_price") or 0); h=float(r.get("high_price") or 0); l=float(r.get("low_price") or 0); c=float(r.get("close_price") or 0)
        if min(o,h,l,c)<=0: continue
        out.append({"ts":int(r["open_time"]),"open":o,"high":h,"low":l,"close":c,"qv":float(r.get("quote_volume") or 0)})
    return out


def stats(vals):
    if not vals: return {"n":0}
    s=sorted(vals); n=len(s)
    return {
        "n":n,
        "mean_bps":round(sum(s)/n,3),
        "median_bps":round(statistics.median(s),3),
        "winrate":round(sum(v>0 for v in s)/n,3),
        "pf": round((sum(v for v in s if v>0)/abs(sum(v for v in s if v<0))) if any(v<0 for v in s) and any(v>0 for v in s) else (9.999 if any(v>0 for v in s) else 0.0),3),
        "max_loss_bps":round(s[0],3),
        "max_win_bps":round(s[-1],3),
    }


def mdd(vals):
    eq=0; peak=0; dd=0
    for v in vals:
        eq += v; peak=max(peak,eq); dd=min(dd,eq-peak)
    return round(dd,3)


def month_week_robust(trades):
    by_m={}; by_w={}
    for t in trades:
        dt=datetime.fromtimestamp(t["ts"]/1000, tz=timezone.utc)
        mk=f"{dt.year}-{dt.month:02d}"; wk=f"{dt.isocalendar().year}-W{dt.isocalendar().week:02d}"
        by_m.setdefault(mk,[]).append(t["net"])
        by_w.setdefault(wk,[]).append(t["net"])
    m_pos=sum(sum(v)>0 for v in by_m.values()); w_pos=sum(sum(v)>0 for v in by_w.values())
    return {
        "months":len(by_m),"weeks":len(by_w),
        "month_positive_ratio": round(m_pos/max(1,len(by_m)),3),
        "week_positive_ratio": round(w_pos/max(1,len(by_w)),3),
    }


def make_trade(entry, exitp, side, cost):
    g=(exitp/entry-1)*10000 if side>0 else (1-exitp/entry)*10000
    return g-cost


def split_eval(raw):
    raw=sorted(raw,key=lambda x:x["ts"])
    if len(raw)<20: return None
    split=int(len(raw)*0.7)
    train_raw=raw[:split]; test_raw=raw[split:]
    out={}
    for c in COSTS:
        tr=[{**t,"net":t["gross"]-c} for t in train_raw]
        te=[{**t,"net":t["gross"]-c} for t in test_raw]
        vals=[x["net"] for x in te]
        out[str(c)]={
            "train":stats([x["net"] for x in tr]),
            "test":stats(vals),
            "test_mdd_bps":mdd(vals),
            "robustness":month_week_robust(te),
        }
    return out, len(train_raw), len(test_raw)


def family_session_breakout(symbol="BTCUSDT"):
    b=load_bars(symbol,"1h")
    trades=[]
    for i in range(30,len(b)-9):
        dt=datetime.fromtimestamp(b[i]["ts"]/1000, tz=timezone.utc)
        if dt.hour!=8: continue
        hi=max(x["high"] for x in b[i-8:i]); lo=min(x["low"] for x in b[i-8:i]); c=b[i]["close"]
        side=1 if c>hi else (-1 if c<lo else 0)
        if side==0: continue
        entry=b[i+1]["open"]; exitp=b[i+8]["close"]
        g=(exitp/entry-1)*10000 if side>0 else (1-exitp/entry)*10000
        trades.append({"ts":b[i+1]["ts"],"gross":g})
    return "session_opening_range_breakout", symbol, {"session_utc":8,"range_hours":8,"hold_hours":7}, trades


def family_vwap_reclaim(symbol="ETHUSDT"):
    b=load_bars(symbol,"1h")
    trades=[]
    for i in range(72,len(b)-13):
        pv=sum(x["close"]*max(x["qv"],1.0) for x in b[i-24:i]); vv=sum(max(x["qv"],1.0) for x in b[i-24:i])
        vwap=pv/vv
        c=b[i]["close"]; p=b[i-1]["close"]
        side=1 if (p<vwap and c>vwap) else (-1 if (p>vwap and c<vwap) else 0)
        if side==0: continue
        entry=b[i+1]["open"]; exitp=b[i+12]["close"]
        g=(exitp/entry-1)*10000 if side>0 else (1-exitp/entry)*10000
        trades.append({"ts":b[i+1]["ts"],"gross":g})
    return "rolling_vwap_reclaim_reject", symbol, {"vwap_window_h":24,"hold_h":11}, trades


def family_regime_switch(symbol="SOLUSDT"):
    b=load_bars(symbol,"1h")
    c=[x["close"] for x in b]
    trades=[]
    for i in range(120,len(b)-19):
        r1=[(c[j]/c[j-1]-1)*10000 for j in range(i-48,i)]
        rv=statistics.pstdev(r1) if len(r1)>10 else 0
        mom=(c[i]/c[i-24]-1)
        side=0
        if rv>120 and abs(mom)>0.02:
            side=1 if mom>0 else -1
        elif rv<70 and abs(mom)>0.01:
            side=-1 if mom>0 else 1
        if side==0: continue
        entry=b[i+1]["open"]; exitp=b[i+18]["close"]
        g=(exitp/entry-1)*10000 if side>0 else (1-exitp/entry)*10000
        trades.append({"ts":b[i+1]["ts"],"gross":g})
    return "vol_regime_switch_momentum_reversion", symbol, {"rv_hi":120,"rv_lo":70,"mom_lookback_h":24,"hold_h":17}, trades


def family_cross_sectional_rotation(symbols=("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT")):
    bars={s:load_bars(s,"1h") for s in symbols}
    m=min(len(v) for v in bars.values())
    trades=[]
    for i in range(50,m-7):
        rets=[]
        for s in symbols:
            c=bars[s][i]["close"]; p=bars[s][i-12]["close"]
            rets.append((s,c/p-1))
        rets=sorted(rets,key=lambda x:x[1])
        long_s=rets[-1][0]; short_s=rets[0][0]
        le=bars[long_s][i+1]["open"]; lx=bars[long_s][i+6]["close"]
        se=bars[short_s][i+1]["open"]; sx=bars[short_s][i+6]["close"]
        g=((lx/le-1)*10000 + (1-sx/se)*10000)/2.0
        trades.append({"ts":bars[long_s][i+1]["ts"],"gross":g})
    return "cross_sectional_rotation_ls", "BASKET", {"lookback_h":12,"hold_h":5,"universe":list(symbols)}, trades


def family_donchian_pullback_breakout():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","LINKUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for ch_win in (24,48):
            for pb_win in (3,8):
                for hold in (6,12):
                    trades=[]
                    for i in range(ch_win+pb_win+20, len(b)-hold-2):
                        ch_hi=max(x["high"] for x in b[i-ch_win:i])
                        ch_lo=min(x["low"] for x in b[i-ch_win:i])
                        width=max((ch_hi/ch_lo-1), 1e-12)
                        if width < 0.018:
                            continue
                        pullback=c[i]/c[i-pb_win]-1
                        side=0
                        if c[i] > ch_hi*0.998 and pullback < -0.004:
                            side=1
                        elif c[i] < ch_lo*1.002 and pullback > 0.004:
                            side=-1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"channel_win_h":ch_win,"pullback_win_h":pb_win,"hold_h":hold},trades))
    return pick_best_variant("donchian_pullback_breakout", variants)


def family_bbw_squeeze_expansion():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","DOGEUSDT","XRPUSDT","SUIUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for win in (20,40):
            for pct_q in (0.2,):
                for hold in (6,12):
                    trades=[]
                    for i in range(win+120, len(b)-hold-2):
                        hist=c[i-win:i]
                        mu=sum(hist)/len(hist)
                        sd=statistics.pstdev(hist)
                        if sd<=0 or mu<=0:
                            continue
                        bbw=(4*sd)/mu
                        prev_bbw=[]
                        for j in range(i-100, i):
                            h2=c[j-win:j]
                            mu2=sum(h2)/len(h2)
                            sd2=statistics.pstdev(h2)
                            if mu2>0:
                                prev_bbw.append((4*sd2)/mu2)
                        if len(prev_bbw)<40:
                            continue
                        cutoff=sorted(prev_bbw)[max(0, int(len(prev_bbw)*pct_q)-1)]
                        if bbw > cutoff:
                            continue
                        upper=mu+2*sd
                        lower=mu-2*sd
                        side=1 if c[i]>upper else (-1 if c[i]<lower else 0)
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"bbw_win_h":win,"squeeze_quantile":pct_q,"hold_h":hold},trades))
    return pick_best_variant("bbw_squeeze_expansion_breakout", variants)


def family_relative_volume_impulse():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","AVAXUSDT"):
        b=load_bars(symbol,"1h")
        for vol_win in (24,48):
            for rvol_th in (1.8,2.8):
                for hold in (3,9):
                    trades=[]
                    for i in range(vol_win+30, len(b)-hold-2):
                        base=sum(max(x["qv"],1.0) for x in b[i-vol_win:i])/vol_win
                        rvol=max(b[i]["qv"],1.0)/max(base,1e-12)
                        if rvol < rvol_th:
                            continue
                        bar_ret=b[i]["close"]/b[i]["open"]-1
                        side=1 if bar_ret>0.004 else (-1 if bar_ret<-0.004 else 0)
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"vol_win_h":vol_win,"rvol_th":rvol_th,"hold_h":hold},trades))
    return pick_best_variant("relative_volume_impulse_continuation", variants)


def family_skew_regime_reversal():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for win in (48,96):
            for skew_th in (0.9,1.5):
                for hold in (6,18):
                    trades=[]
                    for i in range(win+20, len(b)-hold-2):
                        rs=[(c[j]/c[j-1]-1)*10000 for j in range(i-win+1, i+1)]
                        up=[x for x in rs if x>0]
                        dn=[-x for x in rs if x<0]
                        if len(up)<8 or len(dn)<8:
                            continue
                        up_v=statistics.mean(up)
                        dn_v=statistics.mean(dn)
                        skew=(up_v-dn_v)/max((up_v+dn_v)/2.0, 1e-12)
                        side=0
                        if skew > skew_th:
                            side=-1
                        elif skew < -skew_th:
                            side=1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"regime_win_h":win,"skew_th":skew_th,"hold_h":hold},trades))
    return pick_best_variant("updown_skew_regime_reversal", variants)


def pick_best_variant(family, variants):
    scored=[]
    for sym, params, trades in variants:
        ev=split_eval(trades)
        if ev is None:
            continue
        costs, ntr, nte = ev
        train=costs["80"]["train"]
        test=costs["80"]["test"]
        train_score=train.get("mean_bps",-999) + train.get("median_bps",-999)*0.25
        # Use train for selection, then report untouched chronological test.
        scored.append((train_score, test.get("mean_bps",-999), sym, params, trades))
    if not scored:
        return None
    scored.sort(reverse=True, key=lambda x:(x[0], x[1]))
    for rank, (train_score, test_score, sym, params, trades) in enumerate(scored[: max(1, AUTO_REPAIR_VARIANTS_PER_FAMILY + 1)], start=1):
        VARIANT_SHORTLIST.append({
            "family": family,
            "symbol": sym,
            "params": params,
            "trades": trades,
            "rank": rank,
            "train_score": round(train_score, 3),
            "test_score": round(test_score, 3),
        })
    _, _, sym, params, trades = scored[0]
    return family, sym, params, trades


def family_liquidation_wick_reversal():
    variants=[]
    for symbol in ("ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","WIFUSDT","SUIUSDT"):
        b=load_bars(symbol,"1h")
        for wick_mult in (1.6,2.0,2.6):
            for qv_mult in (1.4,2.0):
                for hold in (4,8,12):
                    trades=[]
                    for i in range(60,len(b)-hold-2):
                        prev=b[i-48:i]
                        body=abs(b[i]["close"]-b[i]["open"])
                        upper=b[i]["high"]-max(b[i]["close"],b[i]["open"])
                        lower=min(b[i]["close"],b[i]["open"])-b[i]["low"]
                        rng=max(b[i]["high"]-b[i]["low"], 1e-12)
                        avg_qv=sum(x["qv"] for x in prev)/len(prev)
                        if b[i]["qv"] < avg_qv*qv_mult:
                            continue
                        side=0
                        if upper/max(body, rng*0.15) > wick_mult and b[i]["close"] < b[i]["open"]:
                            side=-1
                        elif lower/max(body, rng*0.15) > wick_mult and b[i]["close"] > b[i]["open"]:
                            side=1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"wick_mult":wick_mult,"qv_mult":qv_mult,"hold_h":hold},trades))
    return pick_best_variant("liquidation_wick_reversal_proxy", variants)


def family_vwap_deviation_reversion():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","LINKUSDT","AVAXUSDT","SUIUSDT"):
        b=load_bars(symbol,"1h")
        for win in (24,48,72):
            for z in (1.5,2.0,2.5):
                for hold in (6,12,18):
                    trades=[]
                    for i in range(win+30,len(b)-hold-2):
                        hist=b[i-win:i]
                        vv=sum(max(x["qv"],1.0) for x in hist)
                        vwap=sum(x["close"]*max(x["qv"],1.0) for x in hist)/vv
                        devs=[(x["close"]/vwap-1)*10000 for x in hist]
                        sd=statistics.pstdev(devs) if len(devs)>5 else 0
                        if sd<=0:
                            continue
                        dev=(b[i]["close"]/vwap-1)*10000
                        side=-1 if dev>z*sd else (1 if dev < -z*sd else 0)
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"vwap_win_h":win,"z":z,"hold_h":hold},trades))
    return pick_best_variant("vwap_deviation_mean_reversion", variants)


def family_pair_stat_arb():
    variants=[]
    pairs=(("ETHUSDT","BTCUSDT"),("SOLUSDT","ETHUSDT"),("LINKUSDT","ETHUSDT"),("AVAXUSDT","SOLUSDT"))
    for a,b_sym in pairs:
        ba=load_bars(a,"1h"); bb=load_bars(b_sym,"1h")
        by_ts_b={x["ts"]:x for x in bb}
        rows=[(x,by_ts_b[x["ts"]]) for x in ba if x["ts"] in by_ts_b]
        ratios=[math.log(x["close"]/y["close"]) for x,y in rows]
        for win in (72,120,168):
            for z in (1.5,2.0,2.5):
                for hold in (8,16,24):
                    trades=[]
                    for i in range(win,len(rows)-hold-2):
                        hist=ratios[i-win:i]
                        mu=sum(hist)/len(hist); sd=statistics.pstdev(hist)
                        if sd<=0:
                            continue
                        cur=(ratios[i]-mu)/sd
                        side=-1 if cur>z else (1 if cur < -z else 0)  # side is long A/short B when +1.
                        if side==0:
                            continue
                        ae=rows[i+1][0]["open"]; ax=rows[i+hold][0]["close"]
                        be=rows[i+1][1]["open"]; bx=rows[i+hold][1]["close"]
                        gross=((ax/ae-1)*10000 - (bx/be-1)*10000)*side/2.0
                        trades.append({"ts":rows[i+1][0]["ts"],"gross":gross})
                    variants.append((f"{a}-{b_sym}",{"z_win_h":win,"z":z,"hold_h":hold},trades))
    return pick_best_variant("pair_stat_arb_zscore_reversion", variants)


def family_time_of_day_momentum():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","DOGEUSDT","XRPUSDT","BNBUSDT"):
        b=load_bars(symbol,"1h")
        for hour in (0,4,8,12,16,20):
            for lookback in (6,12,24):
                for threshold in (0.006,0.012,0.02):
                    for hold in (4,8,12):
                        trades=[]
                        for i in range(lookback+30,len(b)-hold-2):
                            dt=datetime.fromtimestamp(b[i]["ts"]/1000, tz=timezone.utc)
                            if dt.hour!=hour:
                                continue
                            mom=b[i]["close"]/b[i-lookback]["close"]-1
                            side=1 if mom>threshold else (-1 if mom < -threshold else 0)
                            if side==0:
                                continue
                            entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                            trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                        variants.append((symbol,{"hour_utc":hour,"lookback_h":lookback,"threshold":threshold,"hold_h":hold},trades))
    return pick_best_variant("time_of_day_momentum_continuation", variants)


def family_mtf_trend_pullback():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for trend_lb in (48,72,96):
            for pullback_lb in (4,6,8):
                for hold in (6,10,14):
                    trades=[]
                    for i in range(trend_lb+pullback_lb+20, len(b)-hold-2):
                        trend=c[i]/c[i-trend_lb]-1
                        pb=c[i]/c[i-pullback_lb]-1
                        side=0
                        if trend>0.02 and pb<-0.006:
                            side=1
                        elif trend<-0.02 and pb>0.006:
                            side=-1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"trend_lb_h":trend_lb,"pullback_lb_h":pullback_lb,"hold_h":hold},trades))
    return pick_best_variant("mtf_trend_pullback_continuation", variants)


def family_atr_expansion_breakout():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","DOGEUSDT","XRPUSDT","LINKUSDT"):
        b=load_bars(symbol,"1h")
        for atr_win in (24,36,48):
            for brk_win in (12,18,24):
                for hold in (4,8,12):
                    trades=[]
                    for i in range(max(atr_win, brk_win)+30, len(b)-hold-2):
                        tr_hist=[(x["high"]-x["low"])/max(x["close"],1e-12) for x in b[i-atr_win:i]]
                        atr=sum(tr_hist)/len(tr_hist)
                        prev_hi=max(x["high"] for x in b[i-brk_win:i])
                        prev_lo=min(x["low"] for x in b[i-brk_win:i])
                        side=0
                        if atr>0.018 and b[i]["close"]>prev_hi:
                            side=1
                        elif atr>0.018 and b[i]["close"]<prev_lo:
                            side=-1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"atr_win_h":atr_win,"breakout_win_h":brk_win,"hold_h":hold},trades))
    return pick_best_variant("atr_expansion_breakout", variants)


def family_weekday_hour_reversal():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","BNBUSDT"):
        b=load_bars(symbol,"1h")
        for weekday in (0,1,2,3,4,5,6):
            for hour in (0,4,8,12,16,20):
                for lookback in (3,6,9):
                    for hold in (3,6,9):
                        trades=[]
                        for i in range(lookback+30, len(b)-hold-2):
                            dt=datetime.fromtimestamp(b[i]["ts"]/1000, tz=timezone.utc)
                            if dt.weekday()!=weekday or dt.hour!=hour:
                                continue
                            shock=b[i]["close"]/b[i-lookback]["close"]-1
                            side=-1 if shock>0.015 else (1 if shock<-0.015 else 0)
                            if side==0:
                                continue
                            entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                            trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                        variants.append((symbol,{"weekday":weekday,"hour_utc":hour,"lookback_h":lookback,"hold_h":hold},trades))
    return pick_best_variant("weekday_hour_shock_reversal", variants)


def family_dispersion_mean_revert_rotation():
    variants=[]
    universe=("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","BNBUSDT")
    bars={s:load_bars(s,"1h") for s in universe}
    m=min(len(v) for v in bars.values())
    for lookback in (8,12,16):
        for hold in (4,6,8):
            trades=[]
            for i in range(lookback+30,m-hold-2):
                rets=[]
                for s in universe:
                    c=bars[s][i]["close"]; p=bars[s][i-lookback]["close"]
                    rets.append((s,c/p-1))
                mean_r=sum(x[1] for x in rets)/len(rets)
                disp=statistics.pstdev([x[1] for x in rets])
                if disp<0.01:
                    continue
                rets=sorted(rets,key=lambda x:x[1])
                long_s=rets[0][0]; short_s=rets[-1][0]
                le=bars[long_s][i+1]["open"]; lx=bars[long_s][i+hold]["close"]
                se=bars[short_s][i+1]["open"]; sx=bars[short_s][i+hold]["close"]
                gross=((lx/le-1)*10000 + (1-sx/se)*10000)/2.0
                if mean_r>0.015:
                    gross*=0.8
                trades.append({"ts":bars[long_s][i+1]["ts"],"gross":gross})
            variants.append(("BASKET",{"lookback_h":lookback,"hold_h":hold},trades))
    return pick_best_variant("cross_sectional_dispersion_reversion", variants)


def family_breakout_retest_continuation():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","LINKUSDT","AVAXUSDT"):
        b=load_bars(symbol,"1h")
        for brk_win in (24,36,48):
            for retest_tol in (0.0015,0.003):
                for hold in (6,10,14):
                    trades=[]
                    for i in range(brk_win+40, len(b)-hold-2):
                        prev_hi=max(x["high"] for x in b[i-brk_win:i])
                        prev_lo=min(x["low"] for x in b[i-brk_win:i])
                        side=0
                        if b[i]["close"]>prev_hi and abs(b[i+1]["low"]-prev_hi)/max(prev_hi,1e-12) <= retest_tol:
                            side=1
                        elif b[i]["close"]<prev_lo and abs(b[i+1]["high"]-prev_lo)/max(prev_lo,1e-12) <= retest_tol:
                            side=-1
                        if side==0:
                            continue
                        entry=b[i+2]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+2]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"breakout_win_h":brk_win,"retest_tol":retest_tol,"hold_h":hold},trades))
    return pick_best_variant("breakout_retest_continuation", variants)


def family_range_compression_fakeout_reversal():
    variants=[]
    for symbol in ("ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","SUIUSDT","WIFUSDT"):
        b=load_bars(symbol,"1h")
        for comp_win in (18,24,36):
            for fakeout_mult in (1.2,1.5):
                for hold in (4,8,12):
                    trades=[]
                    for i in range(comp_win+80, len(b)-hold-2):
                        hist=b[i-comp_win:i]
                        r=max(x["high"] for x in hist)/min(x["low"] for x in hist)-1
                        if r > 0.02:
                            continue
                        tr_hist=[(x["high"]-x["low"])/max(x["close"],1e-12) for x in b[i-48:i]]
                        atr=sum(tr_hist)/len(tr_hist)
                        up_wick=b[i]["high"]-max(b[i]["open"],b[i]["close"])
                        dn_wick=min(b[i]["open"],b[i]["close"])-b[i]["low"]
                        body=max(abs(b[i]["close"]-b[i]["open"]), 1e-12)
                        side=0
                        if up_wick/body > fakeout_mult and (b[i]["high"]/max(x["high"] for x in hist)-1) > atr*0.4:
                            side=-1
                        elif dn_wick/body > fakeout_mult and (min(x["low"] for x in hist)/max(b[i]["low"],1e-12)-1) > -atr*0.4:
                            side=1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"compression_win_h":comp_win,"fakeout_mult":fakeout_mult,"hold_h":hold},trades))
    return pick_best_variant("range_compression_fakeout_reversal", variants)


def family_residual_beta_reversion():
    variants=[]
    alt_syms=("SOLUSDT","XRPUSDT","DOGEUSDT","AVAXUSDT","LINKUSDT")
    base=load_bars("BTCUSDT","1h")
    base_by_ts={x["ts"]:x for x in base}
    for symbol in alt_syms:
        a=load_bars(symbol,"1h")
        rows=[(x,base_by_ts[x["ts"]]) for x in a if x["ts"] in base_by_ts]
        if len(rows)<500:
            continue
        for win in (72,120,168):
            for z in (1.8,2.3):
                for hold in (6,12,18):
                    trades=[]
                    for i in range(win+4, len(rows)-hold-2):
                        ra=[rows[k][0]["close"]/rows[k-1][0]["close"]-1 for k in range(i-win+1, i+1)]
                        rb=[rows[k][1]["close"]/rows[k-1][1]["close"]-1 for k in range(i-win+1, i+1)]
                        vb=sum(x*x for x in rb)
                        if vb<=1e-12:
                            continue
                        beta=sum(x*y for x,y in zip(ra,rb))/vb
                        res=[x-beta*y for x,y in zip(ra,rb)]
                        mu=sum(res)/len(res); sd=statistics.pstdev(res)
                        if sd<=0:
                            continue
                        zcur=(res[-1]-mu)/sd
                        side=-1 if zcur>z else (1 if zcur<-z else 0)
                        if side==0:
                            continue
                        entry=rows[i+1][0]["open"]; exitp=rows[i+hold][0]["close"]
                        trades.append({"ts":rows[i+1][0]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"beta_win_h":win,"z":z,"hold_h":hold},trades))
    return pick_best_variant("beta_residual_reversion", variants)


def family_trend_intensity_acceleration():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","DOGEUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for fast in (6,12):
            for slow in (24,36):
                for hold in (5,9,13):
                    trades=[]
                    for i in range(slow+30, len(b)-hold-2):
                        fast_mom=c[i]/c[i-fast]-1
                        slow_mom=c[i]/c[i-slow]-1
                        acc=fast_mom-slow_mom
                        side=1 if (fast_mom>0.004 and acc>0.003) else (-1 if (fast_mom<-0.004 and acc<-0.003) else 0)
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"fast_h":fast,"slow_h":slow,"hold_h":hold},trades))
    return pick_best_variant("trend_intensity_acceleration", variants)


def family_funding_carry_proxy_momentum():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for carry_win in (24,48):
            for qv_win in (24,48):
                for hold in (6,12):
                    trades=[]
                    for i in range(max(carry_win,qv_win)+30, len(b)-hold-2):
                        ret=(c[i]/c[i-carry_win]-1)
                        qv_now=sum(x["qv"] for x in b[i-qv_win//2:i])
                        qv_prev=sum(x["qv"] for x in b[i-qv_win:i-qv_win//2])
                        if qv_prev <= 0:
                            continue
                        qv_ratio=qv_now/qv_prev
                        side=0
                        if ret>0.03 and qv_ratio<0.9:
                            side=-1
                        elif ret<-0.03 and qv_ratio<0.9:
                            side=1
                        elif abs(ret)<0.01 and qv_ratio>1.3:
                            side=1 if b[i]["close"]>b[i]["open"] else -1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"carry_win_h":carry_win,"qv_win_h":qv_win,"hold_h":hold},trades))
    return pick_best_variant("funding_carry_proxy_momentum_contrarian", variants)


def family_oi_price_divergence_proxy():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","AVAXUSDT","LINKUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for lb in (18,36):
            for div_th in (1.8,2.4):
                for hold in (4,10):
                    trades=[]
                    for i in range(lb+30, len(b)-hold-2):
                        px=(c[i]/c[i-lb]-1)*100
                        vol_now=sum(x["qv"] for x in b[i-lb//2:i])
                        vol_prev=sum(x["qv"] for x in b[i-lb:i-lb//2])
                        if vol_prev<=0:
                            continue
                        vol_z=(vol_now/vol_prev-1)*100
                        side=0
                        if px>div_th and vol_z<-8:
                            side=-1
                        elif px<-div_th and vol_z<-8:
                            side=1
                        elif abs(px)<0.8 and vol_z>15:
                            side=1 if b[i]["close"]>b[i]["open"] else -1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"lookback_h":lb,"div_th_pct":div_th,"hold_h":hold},trades))
    return pick_best_variant("oi_price_divergence_proxy_reversal", variants)


def family_micro_spread_imbalance_proxy():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","BNBUSDT"):
        b=load_bars(symbol,"1h")
        for win in (12,24):
            for imb_th in (0.22,0.30):
                for hold in (3,7):
                    trades=[]
                    for i in range(win+20, len(b)-hold-2):
                        hist=b[i-win:i]
                        rng=[(x["high"]-x["low"])/max(x["close"],1e-12) for x in hist]
                        avg_rng=sum(rng)/len(rng)
                        cur_rng=(b[i]["high"]-b[i]["low"])/max(b[i]["close"],1e-12)
                        if cur_rng < avg_rng*0.7:
                            continue
                        up_w=(b[i]["high"]-max(b[i]["open"],b[i]["close"]))
                        dn_w=(min(b[i]["open"],b[i]["close"])-b[i]["low"])
                        imb=(up_w-dn_w)/max(b[i]["high"]-b[i]["low"],1e-12)
                        side=-1 if imb>imb_th else (1 if imb<-imb_th else 0)
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"window_h":win,"imb_th":imb_th,"hold_h":hold},trades))
    return pick_best_variant("micro_spread_depth_imbalance_proxy", variants)


def family_ensemble_meta_gate():
    variants=[]
    syms=("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT")
    for symbol in syms:
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for hold in (5,9):
            trades=[]
            for i in range(96, len(b)-hold-2):
                r6=c[i]/c[i-6]-1
                r24=c[i]/c[i-24]-1
                vol24=statistics.pstdev([(c[j]/c[j-1]-1)*10000 for j in range(i-24+1, i+1)])
                vwap_hist=b[i-24:i]
                vv=sum(max(x["qv"],1.0) for x in vwap_hist)
                vwap=sum(x["close"]*max(x["qv"],1.0) for x in vwap_hist)/max(vv,1e-12)
                dv=(c[i]/vwap-1)*10000
                score=0
                score += 1 if r6>0.004 else (-1 if r6<-0.004 else 0)
                score += 1 if r24>0.01 else (-1 if r24<-0.01 else 0)
                score += -1 if dv>120 else (1 if dv<-120 else 0)
                if vol24>140:
                    score = score if abs(score)>=2 else 0
                side=1 if score>=2 else (-1 if score<=-2 else 0)
                if side==0:
                    continue
                entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
            variants.append((symbol,{"meta":"mom+vwap+vol gate","hold_h":hold},trades))
    return pick_best_variant("ml_lite_meta_gated_ensemble", variants)


def family_keltner_channel_transition():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","AVAXUSDT","LINKUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for win in (20,36,54):
            for mult in (1.2,1.8,2.4):
                for hold in (5,10,15):
                    trades=[]
                    for i in range(win+40, len(b)-hold-2):
                        hist=c[i-win:i]
                        mid=sum(hist)/len(hist)
                        atr=sum((x["high"]-x["low"])/max(x["close"],1e-12) for x in b[i-win:i])/win
                        upper=mid*(1+atr*mult)
                        lower=mid*(1-atr*mult)
                        prev_inside=lower <= c[i-1] <= upper
                        slope=mid/(sum(c[i-win-6:i-6])/win)-1 if i >= win+6 else 0
                        side=0
                        if prev_inside and c[i] > upper and slope > 0:
                            side=1
                        elif prev_inside and c[i] < lower and slope < 0:
                            side=-1
                        elif c[i] > upper*(1+atr*0.8) and slope <= 0:
                            side=-1
                        elif c[i] < lower*(1-atr*0.8) and slope >= 0:
                            side=1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"keltner_win_h":win,"atr_mult":mult,"hold_h":hold},trades))
    return pick_best_variant("keltner_channel_transition_breakout_reversion", variants)


def family_clv_volume_accumulation():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","SUIUSDT","WIFUSDT"):
        b=load_bars(symbol,"1h")
        for win in (12,24,36):
            for clv_th in (0.22,0.36):
                for hold in (4,8,12):
                    trades=[]
                    for i in range(win+30, len(b)-hold-2):
                        hist=b[i-win:i]
                        clvs=[]
                        vol_sum=0.0
                        for x in hist:
                            rng=max(x["high"]-x["low"],1e-12)
                            clv=((x["close"]-x["low"])-(x["high"]-x["close"]))/rng
                            clvs.append(clv*max(x["qv"],1.0))
                            vol_sum += max(x["qv"],1.0)
                        acc=sum(clvs)/max(vol_sum,1e-12)
                        vol_now=sum(max(x["qv"],1.0) for x in b[i-win//2:i])
                        vol_prev=sum(max(x["qv"],1.0) for x in b[i-win:i-win//2])
                        if vol_prev <= 0 or vol_now/vol_prev < 1.1:
                            continue
                        side=1 if acc>clv_th else (-1 if acc < -clv_th else 0)
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"clv_win_h":win,"clv_th":clv_th,"hold_h":hold},trades))
    return pick_best_variant("clv_volume_accumulation_distribution", variants)


def family_gap_dislocation_reversion():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","DOGEUSDT","LINKUSDT"):
        b=load_bars(symbol,"1h")
        for rv_win in (24,48):
            for gap_z in (1.2,1.8,2.4):
                for hold in (3,6,12):
                    trades=[]
                    for i in range(rv_win+30, len(b)-hold-2):
                        rets=[(b[j]["open"]/b[j-1]["close"]-1)*10000 for j in range(i-rv_win+1,i+1)]
                        sd=statistics.pstdev(rets)
                        if sd<=0:
                            continue
                        gap=(b[i]["open"]/b[i-1]["close"]-1)*10000
                        body=(b[i]["close"]/b[i]["open"]-1)*10000
                        side=0
                        if gap > gap_z*sd and body < 0:
                            side=-1
                        elif gap < -gap_z*sd and body > 0:
                            side=1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"rv_win_h":rv_win,"gap_z":gap_z,"hold_h":hold},trades))
    return pick_best_variant("gap_dislocation_reversion", variants)


def family_parabolic_run_exhaustion():
    variants=[]
    for symbol in ("ETHUSDT","SOLUSDT","XRPUSDT","DOGEUSDT","SUIUSDT","WIFUSDT","AVAXUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for streak_min in (3,4,5):
            for accel_th in (0.006,0.012):
                for hold in (4,8,12):
                    trades=[]
                    for i in range(12, len(b)-hold-2):
                        recent=[c[j]/c[j-1]-1 for j in range(i-streak_min+1,i+1)]
                        if all(x>0 for x in recent) and recent[-1]-recent[0] > accel_th:
                            side=-1
                        elif all(x<0 for x in recent) and recent[0]-recent[-1] > accel_th:
                            side=1
                        else:
                            continue
                        vol_now=sum(x["qv"] for x in b[i-streak_min+1:i+1])
                        vol_base=sum(x["qv"] for x in b[i-12:i-streak_min+1])
                        if vol_base <= 0 or vol_now/(vol_base/max(1,12-streak_min))*streak_min < 1.2:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"streak_min":streak_min,"accel_th":accel_th,"hold_h":hold},trades))
    return pick_best_variant("parabolic_run_exhaustion_reversal", variants)


def family_volatility_term_structure_proxy():
    variants=[]
    for symbol in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","LINKUSDT"):
        b=load_bars(symbol,"1h")
        c=[x["close"] for x in b]
        for short_win in (8,12,18):
            for long_win in (48,72,96):
                for hold in (5,10,15):
                    if short_win >= long_win:
                        continue
                    trades=[]
                    for i in range(long_win+30, len(b)-hold-2):
                        r_short=[(c[j]/c[j-1]-1)*10000 for j in range(i-short_win+1,i+1)]
                        r_long=[(c[j]/c[j-1]-1)*10000 for j in range(i-long_win+1,i+1)]
                        sv=statistics.pstdev(r_short); lv=statistics.pstdev(r_long)
                        if lv<=0:
                            continue
                        term=sv/lv
                        mom=c[i]/c[i-short_win]-1
                        side=0
                        if term>1.6 and abs(mom)>0.008:
                            side=1 if mom>0 else -1
                        elif term<0.7 and abs(mom)>0.012:
                            side=-1 if mom>0 else 1
                        if side==0:
                            continue
                        entry=b[i+1]["open"]; exitp=b[i+hold]["close"]
                        trades.append({"ts":b[i+1]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"short_vol_h":short_win,"long_vol_h":long_win,"hold_h":hold},trades))
    return pick_best_variant("volatility_term_structure_proxy_switch", variants)


def family_correlation_breakdown_reversion():
    variants=[]
    base=load_bars("BTCUSDT","1h")
    base_by_ts={x["ts"]:x for x in base}
    for symbol in ("ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","DOGEUSDT","AVAXUSDT","LINKUSDT"):
        a=load_bars(symbol,"1h")
        rows=[(x,base_by_ts[x["ts"]]) for x in a if x["ts"] in base_by_ts]
        for win in (48,96,144):
            for corr_th in (0.15,0.30):
                for hold in (6,12,18):
                    trades=[]
                    for i in range(win+3, len(rows)-hold-2):
                        ra=[rows[j][0]["close"]/rows[j-1][0]["close"]-1 for j in range(i-win+1,i+1)]
                        rb=[rows[j][1]["close"]/rows[j-1][1]["close"]-1 for j in range(i-win+1,i+1)]
                        ma=sum(ra)/len(ra); mb=sum(rb)/len(rb)
                        va=sum((x-ma)**2 for x in ra); vb=sum((x-mb)**2 for x in rb)
                        if va<=1e-12 or vb<=1e-12:
                            continue
                        corr=sum((x-ma)*(y-mb) for x,y in zip(ra,rb))/math.sqrt(va*vb)
                        rel=(rows[i][0]["close"]/rows[i-12][0]["close"])-(rows[i][1]["close"]/rows[i-12][1]["close"]) if i>=12 else 0
                        side=0
                        if corr<corr_th and rel>0.018:
                            side=-1
                        elif corr<corr_th and rel<-0.018:
                            side=1
                        if side==0:
                            continue
                        entry=rows[i+1][0]["open"]; exitp=rows[i+hold][0]["close"]
                        trades.append({"ts":rows[i+1][0]["ts"],"gross":make_trade(entry, exitp, side, 0)})
                    variants.append((symbol,{"corr_win_h":win,"corr_th":corr_th,"hold_h":hold},trades))
    return pick_best_variant("correlation_breakdown_relative_reversion", variants)


def family_basket_vol_target_momentum():
    variants=[]
    universe=("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT","DOGEUSDT","LINKUSDT","AVAXUSDT")
    bars={s:load_bars(s,"1h") for s in universe}
    m=min(len(v) for v in bars.values())
    for lookback in (12,24,36):
        for hold in (4,8,12):
            trades=[]
            for i in range(lookback+40, m-hold-2):
                scored=[]
                for s in universe:
                    c=bars[s][i]["close"]; p=bars[s][i-lookback]["close"]
                    rv=statistics.pstdev([(bars[s][j]["close"]/bars[s][j-1]["close"]-1)*10000 for j in range(i-lookback+1,i+1)])
                    scored.append((s,(c/p-1)/max(rv,1e-9)))
                scored=sorted(scored,key=lambda x:x[1])
                longs=[x[0] for x in scored[-2:]]
                shorts=[x[0] for x in scored[:2]]
                gross=0.0
                for s in longs:
                    gross += (bars[s][i+hold]["close"]/bars[s][i+1]["open"]-1)*10000/4
                for s in shorts:
                    gross += (1-bars[s][i+hold]["close"]/bars[s][i+1]["open"])*10000/4
                trades.append({"ts":bars[longs[0]][i+1]["ts"],"gross":gross})
            variants.append(("BASKET",{"lookback_h":lookback,"hold_h":hold,"long_short":"top2_bottom2_vol_scaled"},trades))
    return pick_best_variant("basket_vol_target_cross_sectional_momentum", variants)


def liquidity_note(symbol):
    if symbol=="BASKET":
        return "BTC/ETH/SOL/XRP 메이저 위주, Bitget 선물 유동성/스프레드 우호적"
    return f"{symbol}는 Bitget 메이저/준메이저로 1h 신호 빈도 대비 체결 가능성 양호(오프라인 추정)"


def material_difference_note(family: str) -> str:
    notes = {
        "mtf_trend_pullback_continuation": "다중 시간대 추세+단기 되돌림 재진입 구조로 G1167 신호군과 독립.",
        "atr_expansion_breakout": "ATR 변동성 팽창+가격 돌파 결합 구조로 G1167 파라미터 튜닝과 무관.",
        "weekday_hour_shock_reversal": "요일/시간 세션 쇼크 반전 효과를 사용해 G1167과 다른 시간효과 패밀리.",
        "cross_sectional_dispersion_reversion": "단일자산 방향이 아닌 크로스섹셔널 분산 축소 회귀 기반 상대가치 구조.",
        "liquidation_wick_reversal_proxy": "롱/숏 청산 프록시(긴 꼬리+거래량 급증) 기반 반전 구조.",
        "vwap_deviation_mean_reversion": "VWAP 괴리의 통계적 복귀를 이용하는 평균회귀 구조.",
        "pair_stat_arb_zscore_reversion": "2자산 스프레드 Z-score 회귀의 페어/스탯아브 구조.",
        "time_of_day_momentum_continuation": "특정 시간대 모멘텀 지속성 가설 기반 세션 모멘텀 구조.",
        "session_opening_range_breakout": "세션 ORB(오프닝 레인지) 돌파 기반 추세추종.",
        "rolling_vwap_reclaim_reject": "롤링 VWAP 상/하향 재탈환(reclaim/reject) 기반 레짐 전환 구조.",
        "vol_regime_switch_momentum_reversion": "변동성 레짐에 따라 모멘텀/역추세를 스위칭하는 레짐 모델.",
        "cross_sectional_rotation_ls": "유니버스 내 상대강약 롱/숏 로테이션 구조.",
        "donchian_pullback_breakout": "돈치안 채널 돌파-되돌림 재진입 기반 추세추종 구조.",
        "bbw_squeeze_expansion_breakout": "볼린저 밴드폭 수축 후 확장 돌파를 노리는 변동성 전이 구조.",
        "relative_volume_impulse_continuation": "상대거래량 급증 시 임펄스 지속성에 베팅하는 거래량 주도 구조.",
        "updown_skew_regime_reversal": "상/하방 변동 비대칭(skew) 레짐에서 역추세 진입하는 레짐 반전 구조.",
        "breakout_retest_continuation": "돌파 후 재테스트 성공 구간만 추종하는 구조로 기존 단순 돌파 계열과 분리.",
        "range_compression_fakeout_reversal": "레인지 압축 후 페이크아웃 꼬리 반전을 노리는 구조로 모멘텀 계열과 반대 가설.",
        "beta_residual_reversion": "BTC 베타 제거 후 잔차 회귀를 거래하는 상대가치 구조로 절대방향 신호군과 독립.",
        "trend_intensity_acceleration": "단기/중기 모멘텀 가속도 기반 추세 지속 구조로 G1167 신호계와 독립.",
        "funding_carry_proxy_momentum_contrarian": "펀딩/캐리 직접값 대신 가격-거래대금 구조의 대체 프록시를 사용한 군중 포지셔닝 역추세/추세 혼합 구조.",
        "oi_price_divergence_proxy_reversal": "OI 대체 프록시(가격 대비 거래대금 발산) 기반 반전 구조로 기존 방향 신호군과 독립.",
        "micro_spread_depth_imbalance_proxy": "고빈도 호가 대신 캔들 미시구조(윅 비대칭+레인지)로 스프레드/깊이 불균형을 근사한 구조.",
        "ml_lite_meta_gated_ensemble": "단일 룰이 아닌 다중 약신호 점수 합산+레짐 게이트의 ML-lite 메타 구조.",
        "keltner_channel_transition_breakout_reversion": "켈트너 채널 내부/외부 전이를 이용해 돌파 지속과 과확장 회귀를 구분하는 변동성 채널 구조.",
        "clv_volume_accumulation_distribution": "종가 위치값(CLV)과 거래대금 가중 누적/분산을 결합한 수급 구조.",
        "gap_dislocation_reversion": "연속 선물의 시간봉 시가 괴리와 당봉 확인을 이용한 단기 가격 불균형 회귀 구조.",
        "parabolic_run_exhaustion_reversal": "연속 상승/하락 가속과 거래대금 확장을 이용해 포물선형 과열 후 반전을 노리는 구조.",
        "volatility_term_structure_proxy_switch": "단기/장기 실현변동성 비율에 따라 모멘텀과 회귀를 전환하는 변동성 기간구조 프록시.",
        "correlation_breakdown_relative_reversion": "BTC와의 상관 붕괴 구간에서 상대 과열/과매도를 회귀시키는 구조.",
        "basket_vol_target_cross_sectional_momentum": "단일 코인이 아니라 변동성 조정 상대강도 상위/하위 바스켓을 거래하는 크로스섹셔널 구조.",
    }
    return notes.get(family, "G1167과 독립된 신규 패밀리 구조.")


def inspect_paper_slots():
    oracle_detected=0
    local_detected=0
    notes=[]
    try:
        proc=subprocess.run(["launchctl","list"], capture_output=True, text=True, check=False)
        if proc.returncode==0:
            lines=[ln for ln in proc.stdout.splitlines() if ("paper" in ln.lower() or "oracle" in ln.lower())]
            oracle_detected=len(lines)
            if lines:
                notes.append("launchctl matched: " + " | ".join(lines[:5]))
        else:
            notes.append(f"launchctl_rc={proc.returncode}")
    except Exception as e:
        notes.append(f"launchctl_error={e.__class__.__name__}")
    for arm in ("A","B","C","D","E","F","G","H"):
        pid=ROOT/f"quant_runtime_arm{arm}"/"run"/"paper.pid"
        if pid.exists():
            local_detected += 1
    decision="NO_NEW_START_REPLACE_WEAKEST_STALE_SLOT_FIRST"
    if oracle_detected<=0 and local_detected<=0:
        decision="NO_NEW_START_BUDGET_RESERVED_UNTIL_PROMOTION_APPROVAL"
    return {
        "oracle_services_detected":oracle_detected,
        "local_paper_pid_files_detected":local_detected,
        "budget":1,
        "decision":decision,
        "inspection_notes":notes,
    }


BUILDER_FAMILY_NAMES = {
    "family_funding_carry_proxy_momentum": "funding_carry_proxy_momentum_contrarian",
    "family_oi_price_divergence_proxy": "oi_price_divergence_proxy_reversal",
    "family_micro_spread_imbalance_proxy": "micro_spread_depth_imbalance_proxy",
    "family_ensemble_meta_gate": "ml_lite_meta_gated_ensemble",
    "family_keltner_channel_transition": "keltner_channel_transition_breakout_reversion",
    "family_clv_volume_accumulation": "clv_volume_accumulation_distribution",
    "family_gap_dislocation_reversion": "gap_dislocation_reversion",
    "family_parabolic_run_exhaustion": "parabolic_run_exhaustion_reversal",
    "family_volatility_term_structure_proxy": "volatility_term_structure_proxy_switch",
    "family_correlation_breakdown_reversion": "correlation_breakdown_relative_reversion",
    "family_basket_vol_target_momentum": "basket_vol_target_cross_sectional_momentum",
    "family_breakout_retest_continuation": "breakout_retest_continuation",
    "family_range_compression_fakeout_reversal": "range_compression_fakeout_reversal",
    "family_residual_beta_reversion": "beta_residual_reversion",
    "family_trend_intensity_acceleration": "trend_intensity_acceleration",
    "family_donchian_pullback_breakout": "donchian_pullback_breakout",
    "family_bbw_squeeze_expansion": "bbw_squeeze_expansion_breakout",
    "family_relative_volume_impulse": "relative_volume_impulse_continuation",
    "family_skew_regime_reversal": "updown_skew_regime_reversal",
    "family_mtf_trend_pullback": "mtf_trend_pullback_continuation",
    "family_atr_expansion_breakout": "atr_expansion_breakout",
    "family_weekday_hour_reversal": "weekday_hour_shock_reversal",
    "family_dispersion_mean_revert_rotation": "cross_sectional_dispersion_reversion",
    "family_liquidation_wick_reversal": "liquidation_wick_reversal_proxy",
    "family_vwap_deviation_reversion": "vwap_deviation_mean_reversion",
    "family_pair_stat_arb": "pair_stat_arb_zscore_reversion",
    "family_time_of_day_momentum": "time_of_day_momentum_continuation",
    "family_session_breakout": "session_opening_range_breakout",
    "family_vwap_reclaim": "rolling_vwap_reclaim_reject",
    "family_regime_switch": "vol_regime_switch_momentum_reversion",
    "family_cross_sectional_rotation": "cross_sectional_rotation_ls",
}


def builder_family_name(builder):
    return BUILDER_FAMILY_NAMES.get(builder.__name__, builder.__name__.replace("family_", ""))


def main():
    OUT.mkdir(parents=True,exist_ok=True); CONT.mkdir(parents=True,exist_ok=True)
    rid=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    state=CONT/"frontier_state.json"
    prev={"visited_families":[],"runs":0}
    if state.exists():
        prev=json.loads(state.read_text())
    visited=set(prev.get("visited_families",[]))
    run_index=int(prev.get("runs",0))
    last_seen={str(k): int(v) for k,v in dict(prev.get("family_last_seen_run",{})).items()}

    family_builders=[
        family_funding_carry_proxy_momentum,
        family_oi_price_divergence_proxy,
        family_micro_spread_imbalance_proxy,
        family_ensemble_meta_gate,
        family_keltner_channel_transition,
        family_clv_volume_accumulation,
        family_gap_dislocation_reversion,
        family_parabolic_run_exhaustion,
        family_volatility_term_structure_proxy,
        family_correlation_breakdown_reversion,
        family_basket_vol_target_momentum,
        family_breakout_retest_continuation,
        family_range_compression_fakeout_reversal,
        family_residual_beta_reversion,
        family_trend_intensity_acceleration,
        family_donchian_pullback_breakout,
        family_bbw_squeeze_expansion,
        family_relative_volume_impulse,
        family_skew_regime_reversal,
        family_mtf_trend_pullback,
        family_atr_expansion_breakout,
        family_weekday_hour_reversal,
        family_dispersion_mean_revert_rotation,
        family_liquidation_wick_reversal,
        family_vwap_deviation_reversion,
        family_pair_stat_arb,
        family_time_of_day_momentum,
        family_session_breakout,
        family_vwap_reclaim,
        family_regime_switch,
        family_cross_sectional_rotation,
    ]
    target_family_count=10
    ordered_builders=sorted(
        family_builders,
        key=lambda b: (
            builder_family_name(b) in visited,
            last_seen.get(builder_family_name(b), -1),
            (family_builders.index(b) - run_index) % max(1, len(family_builders)),
        ),
    )
    families=[]
    for builder in ordered_builders:
        result=builder()
        if result is None:
            continue
        fam_name=result[0]
        if fam_name in [x[0] for x in families]:
            continue
        families.append(result)
        if len(families)>=target_family_count:
            break
    results=[]
    families=[f for f in families if f is not None]
    selected_keys=set()
    for fam,sym,params,trades in families:
        selected_keys.add((fam, sym, json.dumps(params, sort_keys=True, separators=(",", ":"))))
        ev=split_eval(trades)
        if ev is None:
            continue
        costs, ntr, nte = ev
        c60=costs["60"]["test"]
        strict=(ntr>=20 and nte>=10 and c60.get("mean_bps",-999)>0 and costs["100"]["test"].get("mean_bps",-999)>0 and costs["120"]["test"].get("mean_bps",-999)>0 and costs["60"]["test_mdd_bps"]>-900)
        results.append({
            "family":fam,"symbol":sym,"params":params,
            "material_difference_vs_g1167":material_difference_note(fam),
            "train_count":ntr,"test_count":nte,"trade_count":len(trades),
            "cost_stress":costs,
            "strict_pass":strict,
            "liquidity_suitability":liquidity_note(sym),
            "paper_live_parity_blockers":[] if strict else ["cost100/120 또는 MDD/평균수익 게이트 미통과"],
        })

    selected_families={x[0] for x in families}
    repair_seen=set(selected_keys)
    repair_added=0
    per_family_added={}
    for item in sorted(VARIANT_SHORTLIST, key=lambda x:(x["family"], x["rank"])):
        fam=item["family"]
        if fam not in selected_families:
            continue
        sym=item["symbol"]
        params=dict(item["params"])
        key=(fam, sym, json.dumps(params, sort_keys=True, separators=(",", ":")))
        if key in repair_seen:
            continue
        if per_family_added.get(fam, 0) >= AUTO_REPAIR_VARIANTS_PER_FAMILY:
            continue
        ev=split_eval(item["trades"])
        if ev is None:
            continue
        costs, ntr, nte = ev
        c60=costs["60"]["test"]
        strict=(ntr>=20 and nte>=10 and c60.get("mean_bps",-999)>0 and costs["100"]["test"].get("mean_bps",-999)>0 and costs["120"]["test"].get("mean_bps",-999)>0 and costs["60"]["test_mdd_bps"]>-900)
        params={**params, "_auto_repair_variant_rank": item["rank"], "_auto_repair_train_score": item["train_score"]}
        results.append({
            "family":fam,"symbol":sym,"params":params,
            "material_difference_vs_g1167":material_difference_note(fam),
            "train_count":ntr,"test_count":nte,"trade_count":len(item["trades"]),
            "cost_stress":costs,
            "strict_pass":strict,
            "liquidity_suitability":liquidity_note(sym),
            "paper_live_parity_blockers":[] if strict else ["auto-repair variant: cost100/120 또는 MDD/평균수익 게이트 미통과"],
            "auto_repair": {
                "enabled": True,
                "variant_rank": item["rank"],
                "train_score": item["train_score"],
                "test_score_observed_for_reporting_only": item["test_score"],
            },
        })
        repair_seen.add(key)
        per_family_added[fam]=per_family_added.get(fam,0)+1
        repair_added += 1

    passed=[r for r in results if r["strict_pass"]]
    near=sorted([r for r in results if not r["strict_pass"]], key=lambda r:r["cost_stress"]["60"]["test"].get("mean_bps",-999), reverse=True)[:3]

    slot_budget=inspect_paper_slots()

    payload={
        "run_id":rid,
        "generated_at_utc":datetime.now(timezone.utc).isoformat(),
        "new_strategy_families_explored_this_run":[r["family"] for r in results],
        "material_differences_vs_g1167":"G1167 튜닝/포트폴리오 셔플 미실시, 독립 패밀리만 탐색",
        "validation_protocol":"시간순 70/30 split + test month/week robustness",
        "auto_repair_policy":{
            "enabled":True,
            "description":"선택된 신규 family마다 train 기준 상위 변형을 추가 후보로 같이 방출해 PROXY_PASS/diversified shortlist 개선을 자동 시도.",
            "variants_added":repair_added,
            "max_variants_per_family":AUTO_REPAIR_VARIANTS_PER_FAMILY,
        },
        "candidates":results,
        "best_near_misses":[{"family":r["family"],"symbol":r["symbol"],"rejection_reason":("cost120 미통과" if r["cost_stress"]["120"]["test"].get("mean_bps",-999)<=0 else "MDD/일관성 게이트 미통과")} for r in near],
        "paper_validation_queue":[{
            "strategy_id":f"NEW_STRATEGY_{r['family']}_{r['symbol']}",
            "definition":{"family":r["family"],"symbol":r["symbol"],"params":r["params"]},
            "expected_metrics":{"cost60_test_mean_bps":r["cost_stress"]["60"]["test"].get("mean_bps"),"cost120_test_mean_bps":r["cost_stress"]["120"]["test"].get("mean_bps"),"mdd60":r["cost_stress"]["60"].get("test_mdd_bps")},
            "risk_gates":{"max_mdd_bps":-900,"min_cost100_mean_bps":0,"min_cost120_mean_bps":0},
            "demotion_stop":{"two_weeks_mean_bps_below":0,"rolling_mdd_breach":-1100},
            "no_order_live_parity_checks":["signal parity","latency drift","spread/depth fill simulation"]
        } for r in passed],
        "slot_budget_and_decision":slot_budget,
        "next_frontier_cells":[
            "keltner/price-channel transition families across majors and high-beta alts",
            "CLV/volume accumulation-distribution families beyond wick-only microstructure",
            "gap/dislocation and parabolic-exhaustion reversal families",
            "volatility term-structure proxy switching families",
            "correlation breakdown and basket vol-target cross-sectional families",
            "funding/OI/liquidation/VWAP frontier cells continue as separate non-overlay families",
        ]
    }

    j=OUT/f"new_strategy_continuous_expansion_run_{rid}.json"
    m=OUT/f"new_strategy_continuous_expansion_run_{rid}.md"
    latest=CONT/"continuous_expansion_latest.json"
    state=CONT/"frontier_state.json"
    j.write_text(json.dumps(payload,indent=2,ensure_ascii=False))

    lines=[
        f"# NEW_STRATEGY continuous expansion run {rid}",
        "",
        "## 1) New strategy families explored this run",
        *[f"- {f}" for f in payload["new_strategy_families_explored_this_run"]],
        "",
        "## 2) Why materially different from G1167",
        "- G1167 신호군 파라미터/심볼 셔플 미수행. 독립 패밀리 구조만 평가.",
        "",
        "## 3) Train/validation/test protocol + metrics",
        f"- protocol: {payload['validation_protocol']}",
        "",
        "## 4) Cost stress (40/60/80/100/120bps)",
        "## 5) Trade count / PF / MDD / month-week robustness",
        "## 6) Bitget spread/depth/liquidity suitability",
        "## 7) Paper/live-parity readiness & blockers",
    ]
    for r in results:
        c60=r["cost_stress"]["60"]; c120=r["cost_stress"]["120"]
        lines.extend([
            f"- {r['family']} | {r['symbol']} | pass={r['strict_pass']} | trades={r['trade_count']}",
            f"  cost60(test mean={c60['test'].get('mean_bps')}, pf={c60['test'].get('pf')}, mdd={r['cost_stress']['60'].get('test_mdd_bps')})",
            f"  cost120(test mean={c120['test'].get('mean_bps')}, pf={c120['test'].get('pf')}, mdd={r['cost_stress']['120'].get('test_mdd_bps')})",
            f"  robustness(month={c60['robustness'].get('month_positive_ratio')}, week={c60['robustness'].get('week_positive_ratio')})",
            f"  liquidity={r['liquidity_suitability']}",
            f"  blockers={'; '.join(r['paper_live_parity_blockers']) if r['paper_live_parity_blockers'] else 'none'}",
        ])
    lines.extend([
        "",
        "## 8) Best near-misses with rejection reasons",
    ])
    for nm in payload["best_near_misses"]:
        lines.append(f"- {nm['family']} {nm['symbol']}: {nm['rejection_reason']}")
    lines.extend([
        "",
        "## 9) Next frontier cells",
        *[f"- {x}" for x in payload["next_frontier_cells"]],
        "",
        f"- strict_pass: {len(passed)}/{len(results)}",
        f"- slot decision: {slot_budget['decision']}",
    ])
    m.write_text("\n".join(lines))

    latest.write_text(json.dumps({"run_id":rid,"json":str(j.relative_to(ROOT)),"md":str(m.relative_to(ROOT)),"strict_pass_count":len(passed),"families":payload["new_strategy_families_explored_this_run"]},indent=2,ensure_ascii=False))

    vf=sorted(set(prev.get("visited_families",[])+payload["new_strategy_families_explored_this_run"]))
    next_run=run_index+1
    for fam in payload["new_strategy_families_explored_this_run"]:
        last_seen[fam]=next_run
    state.write_text(json.dumps({
        "runs":next_run,
        "last_run_id":rid,
        "visited_families":vf,
        "family_last_seen_run":last_seen,
        "last_next_cells":payload["next_frontier_cells"],
    },indent=2,ensure_ascii=False))

    print(j)
    print(m)
    print(latest)

if __name__=="__main__":
    main()
