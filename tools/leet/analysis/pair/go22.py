import sys,json,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair21')]
import go21 as g
v,q,h,FL=g.v,g.q,g.h,g.FL; D=sorted(random.Random(22).sample(sorted(FL,key=int),10),key=int)
def src(k): return next((C/'sources').glob(f'Day{k}_*.md')).read_text(errors='ignore')
def work(k):
    f=H/'psg'/f'{k}_M.txt'
    if f.exists(): return k,0,'있음'
    try: c,t,l=v.make(src(k),FL[k],g.MD,Path.home()/'.cache/leet_make11'/f'p22_{k}')
    except Exception as x: return k,'오류',f'{type(x).__name__} {x}'[:200]
    if c==0: f.write_text(t)
    return k,c,l
def main():
    t0=time.time(); print('논문',D,'한국어로 판정된 것',[k for k in D if v.is_korean(src(k))],flush=True); r=random.Random(220)
    with ThreadPoolExecutor(6) as e:
        for z in e.map(work,D): print(*z,flush=True)
    TE=sorted(k for k in q.y.N if '2027' not in k); R7=sorted(k for k in q.y.N if '2027' in k); J=[]
    for k in D:
        o=r.sample(TE,6)+r.sample(R7,2)
        if (H/'psg'/f'{k}_M.txt').exists(): J+=[(k,x,1+i%2) for i,x in enumerate(o)]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(h.norm((H/'psg'/f'{a[0]}_M.txt').read_text()),a[1],a[2],H/'duel'/f'{a[0]}_M__{a[1]}.json')),J))
    m={}
    for k in D:
        z=[x['hit'] for a,x in Z if a[0]==k and x]
        if z: m[k]=st.mean(z)
    w=list(m.values())
    if not w: print('완성된 지문 없음'); return
    B=sorted(st.mean(r.choices(w,k=len(w))) for _ in range(4000)); print('비교',len(J),'누락',sum(x is None for _,x in Z),'완성',len(w),'/ 10'); print('들킨 비율',round(st.mean(w),3),(round(B[100],2),round(B[3900],2)),{k:round(x,2) for k,x in m.items()}); print('DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
