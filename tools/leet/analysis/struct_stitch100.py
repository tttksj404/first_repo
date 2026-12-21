import sys,json,glob,statistics as st
from pathlib import Path
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_stitch_gate import metrics,evaluate,MAX_MISSES,THRESHOLDS
H=Path(__file__).parent
def load(pred): return {Path(f).stem:metrics(json.load(open(f))) for f in glob.glob(str(H/'align'/'*.json')) if pred(Path(f).stem)}
R=load(lambda k:k.startswith('R')); G=load(lambda k:k.startswith('G') and 143<=int(k[1:])<=151); O=load(lambda k:k.startswith('G') and 107<=int(k[1:])<=115)
out={'U1_pass':sum(len(evaluate(m))<=MAX_MISSES for m in G.values()),'n':len(G),'med':{}}
ok=True
for k in THRESHOLDS:
    rv=[m[k] for m in R.values()]; gv=[m[k] for m in G.values()]; ov=[m[k] for m in O.values()]
    med=round(st.median(gv),2) if gv else None
    inr= gv and min(rv)<=st.median(gv)<=max(rv); ok=ok and bool(inr)
    out['med'][k]={'real_med':round(st.median(rv),2),'real_range':[round(min(rv),2),round(max(rv),2)],'gen100_med':med,'gen96_med':round(st.median(ov),2),'in_range':bool(inr)}
out['U1']=out['U1_pass']>=7; out['U2']=ok
(H/'stitch100.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)); print(json.dumps(out,ensure_ascii=False))
out['U3']=all((THRESHOLDS[k][0]=='min' and out['med'][k]['gen100_med']>=THRESHOLDS[k][1]) or (THRESHOLDS[k][0]=='max' and out['med'][k]['gen100_med']<=THRESHOLDS[k][1]) for k in THRESHOLDS) if G else None
(H/'stitch100.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)); print('U3',out['U3'])
