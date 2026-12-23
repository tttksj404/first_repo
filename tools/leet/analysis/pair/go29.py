"""1단계: pair27 글에 넓힌 통계 맞추기 → 표면 AUC. 0.65 이하면 2단계: 새 논문 22편을 v11.make 그대로."""
import sys,json,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair27')]
import go27b as z
y,p,v,q,X,norm=z.y,z.p,z.v,z.q,z.X,z.norm; MD='claude-opus-5-5'; N=p.sty.N; OLD,R7=z.OLD,z.R7
assert 'longest' in json.loads(v.PROFILES.read_text())[0] and hasattr(v,'restyle')
S2=sorted(random.Random(29).sample([k for k in y.KEEP if k not in y.S],22))
def dev(k):
    f=H/'dev'/f'{k}.txt'
    if not f.exists():
        g=[C/'pair27/psg'/f'{k}_{s}.txt' for s in('1','P')]; t=next(a for a in g if a.exists()).read_text(); W=H/'dev'/k; W.mkdir(exist_ok=True)
        try: r=v.restyle(t,'[원문]\n'+y.src(k)[:90000],MD,W,seed=f'29{k}')
        except v.v10.CallError: return k,None
        f.write_text(r)
    return k,f.read_text()
def make(k):
    m=H/'js'/f'{k}.json'
    for _ in range(3):
        if m.exists(): break
        try: m.write_text(json.dumps(v.make(y.src(k),y.fld(k),MD,Path.home()/'.cache/leet_make11'/f'p29_{k}'),ensure_ascii=False))
        except v.v10.CallError as e: print('다시',k,str(e)[:80],flush=True); time.sleep(30)
    return (k,*json.loads(m.read_text())) if m.exists() else (k,2,'','호출 실패')
def main():
    t0=time.time(); K=[k for k in y.S if (C/'pair27/psg'/f'{k}_S.txt').exists()]
    with ThreadPoolExecutor(12) as e: D={k:norm(t) for k,t in e.map(dev,K) if t}
    a=p.sty.auc(list(D.values()),list(N.values())); print('1단계',len(D),'/',len(K),'표면 AUC 0.76 →',round(a,3),round((time.time()-t0)/60,1),'분',flush=True)
    if a>.65 or len(D)<12: print('1단계에서 멈춤 DONE'); return
    with ThreadPoolExecutor(9) as e: R=[]; [(R.append(x),print(x[0],x[1],x[3][:170],flush=True)) for x in e.map(make,S2)]
    T={k:norm(t) for k,c,t,l in R if c==0}; q.y.H=H; J=[]
    for k in T: r=random.Random(f'290{k}'); J+=[(k,x,1+i%2) for i,x in enumerate(r.sample(R7,6)+r.sample(OLD,2))]
    with ThreadPoolExecutor(18) as e:
        f=[e.submit(lambda j=j:(j,q.y.vs(T[j[0]],j[1],j[2],H/'duel'/f'{j[0]}__{j[1]}.json'))) for j in J]; b={k:e.submit(X.look,f'p29_{k}',T[k]) for k in T}; Z=[x.result() for x in f]; E={k:x.result() for k,x in b.items()}
    for nm,G in(('2027 상대',R7),('옛 기출 상대',OLD)):
        h={k:st.mean([a['hit'] for j,a in Z if a and j[0]==k and j[1] in G]) for k in T}; print(nm,'들킨 비율',y.a.ci(list(h.values()),random.Random(1)),{k:round(x,2) for k,x in h.items()})
    print('완성',len(T),'/ 22 출제위원',sum(bool(E[k] and v.passes(E[k])) for k in T),'/',len(T),'표면 AUC',round(p.sty.auc(list(T.values()),list(N.values())),3),'pair27과 다른 논문 확인',not set(S2)&set(y.S),'글자',sorted(p.size(t) for t in T.values()),'누락',sum(a is None for _,a in Z),'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
