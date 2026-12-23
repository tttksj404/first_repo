"""pair31: 독립 검토 세 번에서 둘 이상이 짚은 결함만 고치고, 새 검토 세 번의 평균으로 거른다."""
import sys; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent/'pair30')]
import go30 as w, json, re, random, statistics as st, time
from concurrent.futures import ThreadPoolExecutor
v,y,p,q,X,MD=w.v,w.y,w.p,w.q,w.X,w.MD; bi=lambda s:{s[i:i+2] for i in range(len(s)-1)}
PL=v.POLISH.replace('- 걸린다고 한 곳이','- attribution: 그 문장이 누구의 판단인지 원문에서 확인해 주어나 "~에 따르면" 같은 말로 밝힌다. 필자의 판단이면 필자의 말로 읽히게 고친다. 없던 사람을 끌어들이지 않는다.\n- 걸린다고 한 곳이',1); assert 'attribution:' in PL
def three(W,tag,t):
    with ThreadPoolExecutor(3) as e: R=list(e.map(lambda i:v.review(W/f'{tag}{i}.json',t,MD),range(3)))
    return R,st.mean(sum(len(x[k]) for k in v.DEFECTS) for x in R),st.mean(sum(float(x[k]) for k in v.ITEMS) for x in R)
def common(R):
    s=lambda d:re.sub(r'\s','',d if isinstance(d,str) else ' '.join(map(str,d.values()))); A=[(i,k,d,bi(s(d))) for i,x in enumerate(R) for k in ("undefined","order","attribution") for d in x[k]]; o=[]; used=[]
    for i,k,d,b in A:
        if any(len(b&u)>.5*min(len(b),len(u)) for u in used): continue
        if any(j!=i and len(b&c)>.5*max(1,min(len(b),len(c))) for j,_,_,c in A): o.append(f"- {k}: {d if isinstance(d,str) else json.dumps(d,ensure_ascii=False)}"); used.append(b)
    return o
def refine(k,t,W,sh):
    W.mkdir(parents=True,exist_ok=True); L=[]; n0=v.size(t)
    for r in range(3):
        R,d,m=three(W,f'r{r}_',t); L.append((round(d,1),round(m,1)))
        if d<=7 and m>=19: return t,L
        B=common(R) if r<2 else []
        if not B: break
        z=v.json_call(W/f'fix{r}.json',PL%('\n'.join(B),t),MD,lambda z:isinstance(z['edits'],list),shared=sh,effort='medium'); a,n=v.apply_edits(t,z['edits'])
        if not n or v.size(a)>n0+200: break
        t,ok=v.check(f'c{r}',a,sh,MD,W)
        if not ok: L.append('원문 모순'); break
    return '',L
def one(k):
    try: return (k,*refine(k,json.load(open(w.H/'js'/f'{k}.json'))[1],H/'js'/k,'[원문]\n'+y.src(k)[:90000]))
    except Exception as e: return k,'',f'{type(e).__name__} {e}'[:150]
def judge(T,seed,tag):
    q.y.H=H; J=[]
    for k in T: r=random.Random(f'{seed}{k}'); J+=[(k,x,1+i%2) for i,x in enumerate(r.sample(w.R7,6)+r.sample(w.OLD,2))]
    with ThreadPoolExecutor(18) as e:
        f=[e.submit(lambda j=j:(j,q.y.vs(T[j[0]],j[1],j[2],H/'duel'/f'{j[0]}__{j[1]}.json'))) for j in J]; b={k:e.submit(X.look,f'{tag}_{k}',T[k]) for k in T}; Z=[x.result() for x in f]; E={k:x.result() for k,x in b.items()}
    for nm,g in(('2027 상대',w.R7),('옛 기출 상대',w.OLD)):
        h={k:st.mean([a['hit'] for j,a in Z if a and j[0]==k and j[1] in g]) for k in T}; print(nm,'들킨 비율',y.a.ci(list(h.values()),random.Random(1)),{k:round(x,2) for k,x in h.items()})
    c=[sum(len(E[k][a]) for a in v.DEFECTS) for k in T if E[k]]; print('출제위원',sum(bool(E[k] and v.passes(E[k])) for k in T),'/',len(T),'결함',c,round(st.mean(c),1),'표면 AUC',round(p.sty.auc(list(T.values()),list(w.N.values())),3),'누락',sum(a is None for _,a in Z))
if __name__=='__main__':
    t0=time.time(); K=[k for k in w.S1 if json.load(open(w.H/'js'/f'{k}.json'))[0]==0]; T={}
    with ThreadPoolExecutor(6) as e:
        for k,t,L in e.map(one,K):
            print(k,'통과' if t else '버림',L,flush=True)
            if t: T[k]=w.norm(t); (H/'psg'/f'{k}.txt').write_text(T[k])
    print('남은 글',len(T),'/',len(K),round((time.time()-t0)/60,1),'분',flush=True); judge(T,'300','p31'); print('DONE',round((time.time()-t0)/60,1),'분')
