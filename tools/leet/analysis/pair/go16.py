import sys,json,re,random,shutil,time,glob,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'exam'),str(C/'pair15'),str(C/'pair14')]
import go15 as m, exam as X, go14 as q
from duel import norm
import leet_option_profile as lop
BAD=['undefined','order']; n=m.n; FAKE=None
def call(p,shared='',effort='medium'): return FAKE(p,shared) if FAKE else lop.run_coder(p,q.M,lite=True,shared=shared,effort=effort)
FIX='''위 원문으로 만든 LEET 지문에서, 배경지식 없는 수험생이 걸리는 곳만 고친다.

[고칠 곳]
%s

방법:
- undefined: 그 개념이 처음 나오는 문장에 원문에 있는 뜻을 짧은 절로 풀어 넣거나, 바로 뒤에 한 문장을 더한다. 논의에 꼭 필요하지 않은 용어라면 쉬운 명사로 바꾸거나 그 구절을 뺀다.
- order: 나중에야 설명되는 내용을 앞으로 옮기거나, 앞에서 언급한 말을 그 자리에서 뜻이 통하게 고친다.
- 걸린다고 한 곳이 실제로는 지문 안에서 이미 풀려 있으면 고치지 않는다.
- 고치는 문장도 저자의 학술 문체를 지킨다. 쉬운 말투로 늘어놓거나 '즉', '다시 말해'를 거듭하지 않는다. 다른 문장은 건드리지 않는다. 전체 길이는 150자 넘게 늘리지 않는다.
JSON만 낸다: {"edits":[{"old":"지문의 문장 그대로(한 문장 이상)","new":"바꾼 글. 지울 때는 빈 문자열"}]}

[지문]
%s'''
def js(name,p,ok,shared=''):
    f=H/'js'/name
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        x=q.pm.extract_obj(call(p,shared))
        try:
            if x and ok(x): f.write_text(json.dumps(x,ensure_ascii=False)); return x
        except Exception: pass
    raise RuntimeError('호출 실패 '+name)
def review(name,t): return js(name+'.json',X.P+t,lambda x:all(isinstance(x[k],list) for k in X.D) and all(0<=float(x[k])<=10 for k in X.A))
def apply(t,E):
    k=0
    for e in E:
        o,w=str(e.get('old','')).strip(),str(e.get('new','')).strip()
        if len(o)>8 and t.count(o)==1 and o!=w: t=t.replace(o,w); k+=1
    return re.sub(r'[ \t]+\n','\n',re.sub(r'  +',' ',re.sub(r'\n{3,}','\n\n',t))).strip(),k
def work(d,src,first):
    S='[원문]\n'+src; t0=t=first; log=[]
    for r in range(2):
        x=review(f'{d}_rev{r}',t); B=[(k,v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)) for k in BAD for v in x[k]]; log.append(len(B))
        if not B: break
        E=js(f'{d}_fix{r}.json',FIX%('\n'.join(f'- {k}: {v}' for k,v in B),t),lambda x:isinstance(x['edits'],list),S)['edits']; u,k=apply(t,E); log.append(f'{k}/{len(E)}곳')
        if k and n(u)<=n(t0)+260: t=u
        else: break
    for r in range(3):
        P=js(f'{d}_audit{r}.json',q.AUD+t,lambda x:isinstance(x['problems'],list),S)['problems']; log.append([p.get('type') for p in P])
        if not P or r==2: break
        t,_=apply(t,[{'old':p.get('sentence',''),'new':p.get('fixed') or p.get('sentence','')} for p in P])
    (H/'psg'/f'{d}_G.txt').write_text(t); return d,n(t0),'→',n(t),'통과' if not log[-1] else '남은 문제',log
def main():
    t0=time.time(); D=sorted(int(p.stem[:3]) for p in (C/'pair15/psg').glob('*_E.txt') if len(glob.glob(str(C/f'pair15/duel/{p.stem[:3]}_E__*.json')))>=8); err=0; T={d:(C/f'pair15/psg/{d}_E.txt').read_text() for d in D}
    with ThreadPoolExecutor(8) as e:
        for d,f in [(d,e.submit(work,d,q.SRC(d),T[d])) for d in D]:
            try: print(*f.result(),flush=True)
            except Exception as x: err+=1; print(d,'오류',type(x).__name__,str(x)[:120],flush=True)
    K=[d for d in D if (H/'psg'/f'{d}_G.txt').exists()]; pairs={}
    for d in K:
        for v in 'EF':
            for f in glob.glob(str(C/f'pair15/duel/{d}_{v}__*.json')): shutil.copy(f,H/'duel')
            shutil.copy(C/f'pair15/psg/{d}_{v}.txt',H/'psg')
        pairs[d]=sorted(Path(f).stem.split('__')[1] for f in glob.glob(str(C/f'pair15/duel/{d}_E__*.json')))
    q.y.H=H; q.y.report(K,['G','E','F'],pairs); w=9/36; Q={}; r=random.Random(16)
    ci=lambda z:(lambda B:(round(st.mean(z),3),round(B[100],2),round(B[3900],2)))(sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)))
    for v in 'GEF':
        Q[v]={}
        for d in K:
            z={k:json.load(open(H/f'duel/{d}_{v}__{k}.json'))['hit'] for k in pairs[d] if (H/f'duel/{d}_{v}__{k}.json').exists()}; Q[v][d]=w*st.mean(x for k,x in z.items() if '2027' in k)+(1-w)*st.mean(x for k,x in z.items() if '2027' not in k)
        print(v,'들킨 비율(가중)',ci(list(Q[v].values())),{d:round(x,2) for d,x in Q[v].items()})
    for a,b in('GE','GF','EF'): print(f'{a}-{b}',ci([Q[a][d]-Q[b][d] for d in K]))
    if not FAKE:
        R,ok,ft=X.main(['pair16:G','pair16:E','pair16:F']); Z={(s,k):ft(x) for s,k,x in R if x}; z=[sum(Z['pair16:G',f'pair16_{d}_G'][k]-Z['pair16:E',f'pair16_{d}_E'][k] for k in BAD) for d in K if ('pair16:G',f'pair16_{d}_G') in Z and ('pair16:E',f'pair16_{d}_E') in Z]; print('두 결함 합 G-E',ci(z))
    print('미완성' if err else 'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
