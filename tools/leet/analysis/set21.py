"""set21: 우리가 만든 지문에 K4 방식 문항을 붙여, 세트 전체를 2027 기출 세트와 비교한다. set21.py <지문 폴더> <이름표> [열쇠 …]"""
import sys; ARG_=sys.argv[1:]; sys.argv=['x']
import lab20 as F; from lab20 import *
import ann
from pathlib import Path
DIR=Path(ARG_[0]).expanduser(); TAG=ARG_[1]; only=ARG_[2:]
def prep(k):
    t=k and TXT[k]; n=f'{TAG}_{k}'; lab.PSG[n]=t; L.LIB[n]=dict(sub=SUB[k],year=0,text=t,clean=True,items=[]); ann.LIB[n]=L.LIB[n]; return n,ann.one(n)
def subj(k):
    f=H/'sub'/f'{TAG}_{k}.json'; f.parent.mkdir(exist_ok=True)
    if not f.exists():
        x=lab.extract_obj(lab.run_coder('아래 글의 제재를 하나 고른다. JSON만 낸다: {"sub":"L 법 | P 철학·윤리 | H 역사 | S 정치·사회 | E 경제 | N 과학 | T 기술 | A 예술·비평 가운데 글자 하나"}\n\n'+TXT[k],'claude-sonnet-5-6',lite=True,effort='low')); f.write_text(json.dumps(dict(sub=x['sub'].strip()[0])))
    return json.load(open(f))['sub']
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); TXT={p.stem:re.sub('[㉠-㉭ⓐ-ⓔ]','',p.read_text()).strip() for p in sorted(DIR.glob('*.txt')) if not only or p.stem in only}
    with ThreadPoolExecutor(10) as e: SUB=dict(zip(TXT,e.map(subj,TXT))); K=[n for n,a in e.map(prep,TXT) if a]
    print('지문',len(K),SUB,flush=True)
    with ThreadPoolExecutor(9) as e: R={a:x for a,x in zip([(k,c) for k in K for c in range(8)],e.map(cand,[(k,c) for k in K for c in range(8)])) if x}
    print('후보',len(R),'/',8*len(K),'답 일치',sum(x['ok'] for x in R.values()),round((time.time()-t0)/60,1),'분',flush=True)
    with ThreadPoolExecutor(20) as e: list(e.map(ij,[(k,f'K3c{c}',R[k,c]['text'],j) for k,c in R for j in range(3)]))
    T={}; ds=[]
    for k in K:
        x,s=best(k,hard=False)
        if not x: print(k,'묶지 못함'); continue
        T[(k,'K4')]=sq(lab.I.merge(k,x)); (H/'q'/f'{k}_K41.json').write_text(json.dumps(x,ensure_ascii=False)); ds+=[t['d'] for t in s]; print(k,[(t['c'],round(t['p']),round(t['d']),typ(t['q'])) for t in s],flush=True)
    print('세트',len(T),'Haiku 정답 확률',round(st.mean(ds)),flush=True)
    W=[(f'{k}_{v}',t,y,RT[y],1+i%2,'') for (k,v),t in T.items() for i,y in enumerate(random.Random(f'S{k}').sample(Y7,6))]
    with ThreadPoolExecutor(20) as e: Z=[(w[0],r) for w,(n,r) in zip(W,e.map(g.duel,W)) if r]
    h={k:st.mean(r['hit'] for n,r in Z if n==f'{k}_K4') for k,_ in T}; b=[]; rr=random.Random(1); v=list(h.values())
    for _ in range(4000): b.append(st.mean(rr.choices(v,k=len(v))))
    b.sort(); print('세트 전체 들킨 비율',round(st.mean(v),3),(round(b[100],2),round(b[-100],2)),{k:round(x,2) for k,x in h.items()},collections.Counter(x['aspect'] for n,r in Z if r['hit'] for x in r['reasons']).most_common(6),'누락',len(W)-len(Z)); print('DONE',round((time.time()-t0)/60,1),'분')
