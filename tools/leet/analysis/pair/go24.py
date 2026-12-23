"""한국어 최종 확인. go24.py make | judge. 있는 결과는 건너뛴다."""
import sys,json,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'hold')]
_a=sys.argv; import hold as o
v,q,X,norm=o.v,o.q,o.X,o.norm
FL=dict(zip([f'g{i:02d}_0' for i in range(26)],'society humanities humanities humanities humanities humanities humanities humanities humanities law law law law humanities law law law society humanities humanities humanities law law law law humanities'.split()))
if (H/'extra.json').exists(): FL.update({k:'law' for k in json.load(open(H/'extra.json'))})
def make(k):
    m=H/'js'/f'{k}.json'
    if not m.exists():
        for _ in range(2):
            try: c,t,l=v.make((C/'gn/src'/f'{k}.md').read_text(),FL[k],'claude-opus-5-5',Path.home()/'.cache/leet_make11'/f'p24_{k}')
            except v.v10.CallError as e: l=str(e)[:160]; continue
            m.write_text(json.dumps([c,l],ensure_ascii=False)); c==0 and (H/'psg'/f'{k}.txt').write_text(t); break
        else: return k,2,l
    return (k,*json.loads(m.read_text()))
def ci(w,r): B=sorted(st.mean(r.choices(w,k=len(w))) for _ in range(4000)); return round(st.mean(w),3),(round(B[100],2),round(B[3900],2))
def judge():
    K=[k for k in FL if (H/'psg'/f'{k}.txt').exists()]; T={k:norm((H/'psg'/f'{k}.txt').read_text()) for k in K}; q.y.H=H
    TE=sorted(k for k in q.y.N if '2027' not in k); R7=sorted(k for k in q.y.N if '2027' in k); J=[]
    for k in K: r=random.Random(f'240{k}'); J+=[(k,x,1+i%2) for i,x in enumerate(r.sample(TE,6)+r.sample(R7,2))]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(T[a[0]],a[1],a[2],H/'duel'/f'{a[0]}__{a[1]}.json')),J))
    with ThreadPoolExecutor(12) as e: E=dict(zip(K,e.map(lambda k:X.look(f'p24_{k}',T[k]),K)))
    h={k:st.mean([z['hit'] for a,z in Z if a[0]==k and z]) for k in K}; r=random.Random(24); print('비교',len(Z),'누락',sum(z is None for _,z in Z)); print('들킨 비율',ci(list(h.values()),r),{k:round(x,2) for k,x in h.items()})
    for f in sorted(set(FL.values())): z=[h[k] for k in K if FL[k]==f]; print(' ',f,len(z),'/',sum(x==f for x in FL.values()),round(st.mean(z),2) if z else '')
    ok=[k for k in K if E[k] and v.passes(E[k])]; print('출제위원 합격',len(ok),'/',sum(x is not None for x in E.values()),'미달',[k for k in K if k not in ok])
if __name__=='__main__':
    t0=time.time()
    if _a[1]=='make':
        with ThreadPoolExecutor(7) as e:
            for z in e.map(make,FL): print(*z,flush=True)
    else: judge()
    print('DONE',round((time.time()-t0)/60,1),'분')
