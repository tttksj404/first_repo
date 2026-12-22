import sys,json,re,random,shutil,collections,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair11'),str(C/'pair10'),str(C/'pair8'),str(C/'item1')]
import go11 as y, go10 as g, go8, items, leet_passage_make as pm
y.H=H; go8.H=H; r=random.Random(13); D=sorted(r.sample(sorted(go8.SRC),16)); GATE=75
src=lambda d: go8.SRC[d][1](d)[:90000]
g.src=src; g.FI=type('F',(),{'__getitem__':lambda s,i:items.G8[i*2+301]})()
class FI:   # go10.prompt는 (d-301)//2로 분야를 찾는다. 원문 번호를 직접 넘기도록 바꾼다
    def __getitem__(s,i): return s.f
g.FI=FI()
def prompts(d): 
    f=FI(); f.f=items.G8[d]; g.FI=f; return {v:g.prompt(d,v) for v in 'WX'}
PR={d:prompts(d) for d in D}
def work(d):
    def run(v):
        P=[H/'psg'/f'{d}_{v}{i}.txt' for i in range(3)]; y.write(PR[d][v],P[0])
        with ThreadPoolExecutor(2) as e: list(e.map(lambda o:y.write(PR[d][v],o),P[1:]))
    with ThreadPoolExecutor(2) as e: list(e.map(run,'WX'))
    K=[f'{v}{i}' for v in 'WX' for i in range(3)]
    with ThreadPoolExecutor(3) as e: s=dict(zip(K,e.map(lambda k:pm.score(f'{d}_{k}',(H/'psg'/f'{d}_{k}.txt').read_text(),'claude-opus-5-5',H/'sel'),K)))
    m=max(s,key=s.get); ok=None; n=[]
    if s[m]>=GATE: t,ok,n=go8.fix(d,(H/'psg'/f'{d}_{m}.txt').read_text()); (H/'psg'/f'{d}_Z.txt').write_text(t)
    return d,m,{k:round(x) for k,x in s.items()},{True:'감사통과',False:'감사미통과',None:'원문교체'}[ok],n
if __name__=='__main__':
    t0=time.time(); err=0; print('원문',D,flush=True)
    if 'dry' in sys.argv: print({d:(items.G8[d],len(PR[d]['W']),len(PR[d]['X'])) for d in D}); sys.exit()
    with ThreadPoolExecutor(6) as e:
        fs=[(d,e.submit(work,d)) for d in D]
        for d,f in fs:
            try: print(*f.result(),flush=True)
            except Exception as x: err+=1; print(d,'오류',type(x).__name__,str(x)[:100],flush=True)
    K=[d for d in D if (H/'psg'/f'{d}_Z.txt').exists()]; q=random.Random(131); pool=[]; pairs={}
    for d in K:
        shutil.copy(C/'pair8/psg'/f'{d}_F.txt',H/'psg'/f'{d}_F.txt') if (C/'pair8/psg'/f'{d}_F.txt').exists() else None; s=[]
        while len(s)<8:
            if not pool: pool=g.TE[:]; q.shuffle(pool)
            k=next((z for z in pool if z not in s),None)
            if k is None: pool=g.TE[:]+pool; continue
            pool.remove(k); s.append(k)
        pairs[d]=s
    h=y.report(K,['Z'],pairs); K2=[d for d in K if (H/'psg'/f'{d}_F.txt').exists()]; f=y.report(K2,['F'],pairs)
    z=[h['Z'][d]-f['F'][d] for d in K2]; B=sorted(st.mean(q.choices(z,k=len(z))) for _ in range(4000)); print('Z-F',round(st.mean(z),3),(round(B[100],2),round(B[3900],2)))
    print('미완성' if err else 'DONE','통과 원문',len(K),'오류',err,round((time.time()-t0)/60,1),'min')
