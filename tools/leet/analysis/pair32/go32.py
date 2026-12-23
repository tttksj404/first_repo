"""pair32: 진짜 같음 84점을 넘은 초고 중 결함이 적은 것부터 쓰고, 두 번 검토한 평균으로 거른다. go32.py [new] : 새 논문 22편."""
import sys; ARG=sys.argv[1:]; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent/'pair31')]
import go31 as z, json, re, random, shutil, statistics as st, time
from concurrent.futures import ThreadPoolExecutor
w,v,y,MD=z.w,z.v,z.y,z.MD; z.H=H; v.FIXABLE=('undefined','order','attribution'); v.POLISH=z.PL; w.H=H; CAP=10
def two(W,tag,t):
    with ThreadPoolExecutor(2) as e: R=list(e.map(lambda i:v.review(W/f'{tag}_{i}.json',t,MD),range(2)))
    return st.mean(sum(len(x[k]) for k in v.DEFECTS) for x in R),st.mean(sum(float(x[k]) for k in v.ITEMS) for x in R)
def settle(D,pre,sh,W,last):
    with ThreadPoolExecutor(6) as e: a=[e.submit(v.v10.score,f'{pre}draft{i}',D[i],MD,W) for i in range(3)]; b=[e.submit(two,W,f'{pre}pre{i}',D[i]) for i in range(3)]; S=[x.result() for x in a]; B=[x.result() for x in b]
    L='초고 '+' '.join(f'{s:.0f}점/{d:.1f}개' for s,(d,_) in zip(S,B)); O=sorted((i for i in range(3) if S[i]>=v.GATE),key=lambda i:B[i][0])
    if not O or (B[O[0]][0]>CAP and not last): return None,'',L
    for i in O[:2]:
        t,ok=v.check(f'{pre}d{i}',v.polish(f'{pre}d{i}',D[i],sh,MD,W),sh,MD,W)
        if ok:
            d,m=two(W,f'{pre}d{i}_fin',t); L+=f' | {i+1}번 {d:.1f}개 {m:.0f}점'
            if d<=v.MAX_DEFECTS and m>=v.MIN_ITEMS: return i,t,L
    return None,'',L
def make(k):
    W=H/'js'/k; old=H.parent/'pair30/js'/k
    if old.exists() and not W.exists():
        W.mkdir(parents=True); [shutil.copy(f,W/f.name) for f in old.iterdir() if re.fullmatch(r'match2?\.json|(b_)?draft\d\.txt|(b_)?draft\d_v\d\.json',f.name)]
    W.mkdir(parents=True,exist_ok=True); sh='[원문]\n'+y.src(k)[:90000]; c=[a for a in w.POOL if w.POOL[a]['sub'] in w.G[y.fld(k)]]; random.Random(f'30{k}').shuffle(c); L=''
    ok=lambda r:len({a['id'] for a in r['picks']})>=3 and all(a['id'] in w.POOL for a in r['picks']); P=v.json_call(W/'match.json',w.MATCH+'\n'.join(map(w.line,c)),MD,ok,shared=sh,effort='medium')['picks'][:3]
    for pre in('','b_'):
        Q=P if not pre else v.json_call(W/'match2.json',w.MATCH+'\n'.join(map(w.line,c))+'\n\n[이미 쓴 쟁점. 이것과 다른 쟁점을 고른다]\n'+'\n'.join(a['issue'] for a in P),MD,ok,shared=sh,effort='medium')['picks'][:3]
        D=[None]*3; one=lambda i:v.text_call(W/f'{pre}draft{i}.txt','passage',1100,w.ask(k,Q[i]),MD,shared=sh,effort='medium'); D[0]=one(0)
        with ThreadPoolExecutor(2) as e: D[1:]=list(e.map(one,(1,2)))
        i,t,l=settle(D,pre,sh,W,bool(pre)); L+=(' || ' if L else '')+l
        if i is not None: break
    if i is None: return 3,'',L,''
    for j,e in enumerate([Q[i]['id']]+[Q[x]['id'] for x in range(3) if x!=i][:1]):
        m=w.prof(w.POOL[e]['text']); r=w.n(t)/sum(m['paragraphs']); a=v.RESTYLE%(len(m['paragraphs']),', '.join(str(round(x*r)) for x in m['paragraphs']),round(m['sentences']*r),m['mean'],m['longest'],m['shortest'],round(m['ida']*r),round(m['paren']*r),', '.join(f"'{x}' {b}번" for x,b in m['words'].items()),t)
        x,ok2=v.check(f'style{j}',v.text_call(W/f'style{j}.txt','passage',1100,a,MD,effort='medium'),sh,MD,W)
        if ok2:
            d,s=two(W,f'style{j}_fin',x); L+=f' | 형식 뒤 {d:.1f}개 {s:.0f}점'
            if d<=v.MAX_DEFECTS and s>=v.MIN_ITEMS: return 0,x,L+f' | 본보기 {e}',e
    return 4,'',L+' | 형식 뒤 탈락',''
w.make=make
if __name__=='__main__':
    t0=time.time(); new='new' in ARG
    if new: import re as _r; S=sorted(random.Random(29).sample([k for k in y.KEEP if k not in y.S],22))
    else: S=w.S1
    if 'dry' in ARG: print(len(S),S); sys.exit()
    T={}
    with ThreadPoolExecutor(9) as e:
        for x in e.map(w.safe,S):
            print(x[0],y.fld(x[0]),x[1],x[3][:260],flush=True)
            if x[1]==0: T[x[0]]=w.norm(x[2]); (H/'psg'/f'{x[0]}.txt').write_text(T[x[0]])
    print('완성',len(T),'/',len(S),round((time.time()-t0)/60,1),'분',flush=True); z.judge(T,'320n' if new else '300','p32n' if new else 'p32'); print('DONE',round((time.time()-t0)/60,1),'분')
