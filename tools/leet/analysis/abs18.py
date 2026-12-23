import sys; sys.argv=['x']; import lab17 as a
from lab17 import *
def tx(k,v): return RT[k] if v=='R' else (a.sq(lab.I.merge(k,json.load(open(H/'q'/f'{k}_{v}1.json')))) if (H/'q'/f'{k}_{v}1.json').exists() else None)
def one(x):
    k,v,j=x; p=H/'pr'/f'{k}_{v}_{j}.json'; t=tx(k,v)
    if not t: return x,None
    for _ in range(3):
        if p.exists(): break
        try: y=lab.extract_obj(lab.run_coder(JUDGE+t,M,lite=True,once=True)); y and 'p_real' in y and p.write_text(json.dumps(y,ensure_ascii=False))
        except Exception: pass
    return x,(json.load(open(p)) if p.exists() else None)
with ThreadPoolExecutor(20) as e: Z=[(x,y) for x,y in e.map(one,[(k,v,j) for v in('R','K2f','G1') for k in Y7 for j in range(3)]) if y]
for v in('R','K2f','G1'): m={k[6:]:round(st.mean(float(y['p_real']) for x,y in Z if x[0]==k and x[1]==v)) for k in Y7 if any(x[:2]==(k,v) for x,_ in Z)}; print(v,m,'평균',round(st.mean(m.values())),'중앙',st.median(m.values()))
for x,y in Z:
    if x[1]=='R' and x[2]==0: print(x[0][6:],y['p_real'],y['summary'][:130])
