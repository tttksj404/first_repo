"""labZ.py I E D S : 2027 기출만 쓰는 문항 자. R이 기준."""
import lab, random, sys, json, time, statistics as st, collections
_v=sys.argv; sys.argv=['x']; import lab2, labA; sys.argv=_v
from concurrent.futures import ThreadPoolExecutor
g=lab.g; REALT=lab.REALT; H=lab.H; Y7=sorted(k for k in REALT if '2027' in k and '[그림' not in REALT[k])
def ex(k,n,tag=''): return random.Random(f'z{k}{tag}').sample([z for z in sorted(lab.ALL) if '2027' not in z and z not in lab.HOLD and '[그림' not in REALT[z]],n)
lab.ex=lab2.ex=ex; ZD=H/'duelZ'; (ZD/'duel').mkdir(exist_ok=True,parents=True); g.H=ZD
def opz(k,n=4): return random.Random(f'Z{k}').sample([z for z in Y7 if z!=k],n)
def text(k,v,j=1): return REALT[k] if v=='R' else lab.I.merge(k,json.load(open(H/'q'/f'{k}_{v}{j}.json')))
def score(T,V,B=True):
    W=[(f'{k}_{v}',t,y,REALT[y],1+i%2,'') for (k,v),t in T.items() for i,y in enumerate(opz(k))]
    W+=[(f'{k}_{v}',t,k,REALT[k],o,lab.NOTE) for (k,v),t in T.items() if v!='R' and B for o in(1,2)]
    with ThreadPoolExecutor(20) as e: Z=[(w[0],w[2],r) for w,(n,r) in zip(W,e.map(g.duel,W)) if r]
    for v in V:
        z=[(n,y,r) for n,y,r in Z if n.split('_',2)[2]==v]; a={k:st.mean(r['hit'] for n,y,r in z if n==f'{k}_{v}' and y!=k) for k in Y7 if (k,v) in T}; b=[r['hit'] for n,y,r in z if n.rsplit(f'_{v}',1)[0]==y]
        print(v,'Z',round(st.mean(a.values()),3),'같은 지문',round(st.mean(b),3) if b else '-',{k[6:]:x for k,x in a.items()},collections.Counter(x['aspect'] for n,y,r in z if r['hit'] for x in r['reasons']).most_common(4),flush=True)
    return Z
if __name__=='__main__':
    t0=time.time(); V=sys.argv[1:]; print(len(Y7),[k for k in Y7 if k in lab.HOLD],flush=True)
    with ThreadPoolExecutor(18) as e: list(e.map(lab.write,[(k,v,1) for v in V if v!='R' for k in Y7]))
    T={(k,v):text(k,v) for v in V for k in Y7 if v=='R' or (H/'q'/f'{k}_{v}1.json').exists()}; print('작성',len(T),round((time.time()-t0)/60,1),'분',flush=True)
    score(T,V); print('DONE',round((time.time()-t0)/60,1),'분')
