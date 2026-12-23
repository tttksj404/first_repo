"""새 논문 26편 되풀이: v11 + 살리기 + 글 통계 맞추기."""
import go27 as y, sys, json, random, time, re, statistics as st
sys.path[:0]=[str(y.C/'pair28')]
import go28 as p
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=y.H; v,q,X,norm=y.v,y.q,y.X,y.norm; MD='claude-opus-5-5'; N=p.sty.N; OLD=sorted(k for k in N if '2027' not in k); R7=sorted(k for k in N if '2027' in k)
def style(k,t,j):
    f=H/'psg'/f'{k}_S.txt'; W=H/'js'/f'{k}_s{j}'; W.mkdir(parents=True,exist_ok=True)
    P,ml,n,w=p.prof(N[random.Random(f'27{k}').sample(OLD,2)[j]]); r=p.size(t)/sum(P)
    x=v.text_call(W/'sty.txt','passage',1100,p.PR%(len(P),', '.join(str(round(a*r)) for a in P),round(n*r),ml,', '.join(f"'{a}' {b}번" for a,b in w.items()),t),MD,effort='medium')
    z,ok=v.check('s',x,'[원문]\n'+y.src(k)[:90000],MD,W)
    if ok and v.passes(v.review(W/'final.json',z,MD)): f.write_text(z); return True
    return False
def one(k):
    try:
        f=H/'psg'/f'{k}_S.txt'
        if f.exists(): return k,'완성',''
        r=y.make(k,True); g=[H/'psg'/f'{k}_{s}.txt' for s in('1','P')]; g=[a for a in g if a.exists()]
        if not g: return k,'탈락',str(r[2])[:150]
        t=g[0].read_text(); ok=style(k,t,0) or style(k,t,1); return k,'완성' if ok else '통계 뒤 탈락',str(r[2])[:150]
    except Exception as e: return k,'오류',f'{type(e).__name__} {e}'[:150]
def main():
    t0=time.time()
    with ThreadPoolExecutor(9) as e:
        for x in e.map(one,y.S): print(*x,flush=True)
    T={k:norm((H/'psg'/f'{k}_S.txt').read_text()) for k in y.S if (H/'psg'/f'{k}_S.txt').exists()}; q.y.H=H; J=[]
    for k in T: r=random.Random(f'271{k}'); J+=[(k,x,1+i%2) for i,x in enumerate(r.sample(R7,6)+r.sample(OLD,2))]
    with ThreadPoolExecutor(18) as e:
        a=[e.submit(lambda j=j:(j,q.y.vs(T[j[0]],j[1],j[2],H/'duel'/f'{j[0]}S__{j[1]}.json'))) for j in J]; b={k:e.submit(X.look,f'p27s_{k}',T[k]) for k in T}; Z=[x.result() for x in a]; E={k:x.result() for k,x in b.items()}
    for nm,G in(('2027 상대',R7),('옛 기출 상대',OLD)):
        h={k:st.mean([z['hit'] for j,z in Z if z and j[0]==k and j[1] in G]) for k in T}; print(nm,'들킨 비율',y.a.ci(list(h.values()),random.Random(1)),{k:round(x,2) for k,x in h.items()})
    print('완성',len(T),'/ 26 출제위원',sum(bool(E[k] and v.passes(E[k])) for k in T),'/',len(T),'표면 AUC',round(p.sty.auc(list(T.values()),list(N.values())),3),'분야',{f:sum(y.fld(k)==f for k in T) for f in('law','society','humanities','art')},'글자',sorted(p.size(t) for t in T.values()),'누락',sum(z is None for _,z in Z),'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
