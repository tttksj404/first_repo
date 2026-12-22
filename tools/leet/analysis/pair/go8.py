"""pair8: v9.4b 초고 3편 -> 선별 -> 60점 관문 -> 원문 감사 -> 틀린 문장만 수정. 있는 결과는 건너뛴다."""
import sys,json,re,time,shutil,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair3'),'/Users/tttksj/first_repo/scripts']
import run as p3, leet_source_audit as L
b=p3.R['pair2']; _rc=L.run_coder
SL=['law','law','society','society','humanities','humanities','science','science','art']
SRC={}
for n in p3.R:
    r=p3.R[n]; r.H=H; r.run_coder=lambda q,m,lite=False:_rc(q,m,lite=lite,tools=False)
    for d in r.SRC:
        f=C/'srctype'/f'{d}.json'
        if f.exists() and json.load(open(f))['type']=='독자논증': SRC[d]=(r,r.source,C/n/'psg'/f'{d}_A.txt')
s2=b.source
for d in range(201,219,2):
    b.SRC[d]=SL[(d-201)//2]; SRC[d]=(b,lambda x:(C/'new/src'/f'{x}.md').read_text()[:90000],C/'pair4/psg'/f'{d}_A.txt')
b.source=lambda d: SRC[d][1](d) if d in SRC and d>200 else s2(d)
for d,(r,_,a) in SRC.items():
    o=H/'psg'/f'{d}_A.txt'
    if not o.exists() and a.exists(): shutil.copy(a,o)
def ask(o,prompt,ok):
    if not o.exists():
        for _ in range(2):
            x=L.extract_obj(_rc(prompt,b.M,lite=True))
            if x and ok(x): o.write_text(json.dumps(x,ensure_ascii=False)); break
        else: raise RuntimeError('호출 실패 '+o.name)
    return json.load(open(o))
def sel(k): return st.mean(float(ask(H/'sel'/f'{k}_{j}.json',b.JP+(H/'psg'/f'{k}.txt').read_text(),lambda x:'p_real' in x)['p_real']) for j in range(3))
def draft(a):
    d,k=a; r=SRC[d][0]
    if not (H/'psg'/f'{d}_{k}.txt').exists(): r.write(d,k)
    return k,sel(f'{d}_{k}')
def fix(d,t):
    n=[]
    for i in range(4):
        x=ask(H/'sel'/f'{d}_aud{i}.json',L.AUDIT_PROMPT+'\n[원문]\n'+SRC[d][1](d)[:L.MAX_SOURCE_CHARS]+'\n\n[지문]\n'+t,lambda x:'counts' in x)
        bad=[p for p in x.get('problems') or [] if p.get('type') in('distorted','unsupported')]; n.append(len(bad))
        if not L.evaluate(x) or i==3: return t,not L.evaluate(x),n
        y=ask(H/'sel'/f'{d}_fix{i}.json','아래 지문에서 원문과 어긋난다고 지적된 문장만 고친다. 고친 문장은 원문의 뜻과 맞아야 하고, 문체와 길이는 원래 문장에 맞추며 앞뒤 문장과 자연스럽게 이어져야 한다. 다른 문장은 건드리지 않는다.\n\n[지문]\n'+t+'\n\n[지적]\n'+'\n'.join(f"- {p.get('sentence')} → {p.get('why')}" for p in bad)+'\n\nJSON 하나로만 답한다: {"edits":[{"old":"지문에 있는 문장 전체를 그대로","new":"고친 문장"}]}',lambda x:x.get('edits') and all(e.get('old') in t for e in x['edits']))
        for e in y['edits']: t=t.replace(e['old'],e['new'],1)
def work(d):
    with ThreadPoolExecutor(3) as e: R=dict(e.map(draft,[(d,k) for k in('A','A2','A3')]))
    k=max(R,key=R.get); ok=None; n=[]
    if R[k]>=60:
        t,ok,n=fix(d,(H/'psg'/f'{d}_{k}.txt').read_text()); (H/'psg'/f'{d}_F.txt').write_text(t)
    return d,{a:round(x) for a,x in R.items()},k,'감사통과' if ok else '감사미통과' if ok is False else '원문교체',n
if __name__=='__main__':
    print('원문',len(SRC),sorted(SRC),flush=True)
    if 'dry' in sys.argv: sys.exit()
    t0=time.time(); D=sorted(SRC); err=0
    with ThreadPoolExecutor(12) as e:
        fs={d:e.submit(work,d) for d in D}
        for d,f in fs.items():
            try: print(*f.result(),flush=True)
            except Exception as x: err+=1; print(d,'오류',str(x)[:120],flush=True)
    K=[d for d in D if (H/'psg'/f'{d}_F.txt').exists()]; J=[(f'{d}_{v}',j) for d in K for v,m in(('A',3),('F',5)) for j in range(m)]
    with ThreadPoolExecutor(20) as e: list(e.map(lambda a:b.judge(a[0],(H/'psg'/f'{a[0]}.txt').read_text(),a[1]),J))
    miss=sum(not (H/'jdg'/f'{k}_{j}.json').exists() for k,j in J); print('미완성' if err or miss else 'DONE','통과 원문',len(K),'오류',err,'판정 누락',miss,round((time.time()-t0)/60,1),'min')
