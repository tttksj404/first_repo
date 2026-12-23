"""pair33: pair32에서 형식 단계만 바꾼다(따옴표·물음·대해·예컨대 추가). go33.py [new]"""
import sys; ARG=sys.argv[1:]; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent/'pair32')]
import go32 as g, re, random, shutil, time
from concurrent.futures import ThreadPoolExecutor
w,v,y,z=g.w,g.v,g.y,g.z; g.H=w.H=z.H=H; w.WD+=[a for a in('대해','예컨대') if a not in w.WD]; Q='[\'‘’"“”]'
base=w.prof
def prof(t): p=base(t); p['paren']=Mix(p['paren'],len(re.findall(Q,t))/2,t.count('?')); return p
class Mix(float):
    def __new__(c,a,b,d): x=float.__new__(c,a); x.b,x.d=b,d; return x
    def __mul__(s,r): return Mix(float(s)*r,s.b*r,s.d*r)
    def __round__(s,n=None): return f'{round(float(s))}개, 작은따옴표로 묶은 말은 {round(s.b)}개, 물음으로 끝나는 문장은 {round(s.d)}'
w.prof=prof; v.RESTYLE=v.RESTYLE.replace('괄호는 %d개 안팎이다.','괄호는 %s개 안팎이다. 묶은 말이 모자라면 글이 거듭 쓰는 핵심 용어나 남의 말을 옮긴 구절을 묶고, 물음은 쟁점을 여는 자리에만 둔다.')
def seed(k):
    a=H.parent/'pair32/js'/k; b=H/'js'/k
    if a.exists() and not b.exists(): b.mkdir(parents=True); [shutil.copy(f,b/f.name) for f in a.iterdir() if not f.name.startswith('style')]
if __name__=='__main__':
    t0=time.time(); new='new' in ARG; S=sorted(random.Random(29).sample([k for k in y.KEEP if k not in y.S],22)) if new else w.S1; [seed(k) for k in S]
    if 'dry' in ARG:
        p=prof(w.POOL['R2023_4-6']['text']); print(p['words'],round(p['paren']*1.0)); print(v.RESTYLE%(1,'x',1,1,1,1,1,round(p['paren']*.9),'x','x')); sys.exit()
    T={}
    with ThreadPoolExecutor(9) as e:
        F={e.submit(w.safe,k):k for k in S}
        from concurrent.futures import as_completed
        for f in as_completed(F):
            x=f.result(); print(x[0],y.fld(x[0]),x[1],x[3][-230:],flush=True)
            if x[1]==0: T[x[0]]=w.norm(x[2]); (H/'psg'/f'{x[0]}.txt').write_text(T[x[0]])
    print('완성',len(T),'/',len(S),round((time.time()-t0)/60,1),'분',flush=True); T=dict(sorted(T.items())); z.judge(T,'330n' if new else '300','p33n' if new else 'p33'); print('DONE',round((time.time()-t0)/60,1),'분')
