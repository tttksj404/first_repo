"""conf34 1단계: 새 논문 11편으로 pair32 방식 지문을 쓴다."""
import sys; ARG=sys.argv[1:]; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent/'pair32')]
import go32 as g, random, time
from concurrent.futures import ThreadPoolExecutor
w,y,z=g.w,g.y,g.z; g.H=w.H=z.H=H; P22=sorted(random.Random(29).sample([k for k in y.KEEP if k not in y.S],22)); S=sorted(random.Random(34).sample(P22,11))
if 'dry' in ARG: print(S,set(S)&set(y.S)); sys.exit()
t0=time.time(); T={}
with ThreadPoolExecutor(8) as e:
    for x in e.map(w.safe,S):
        print(x[0],y.fld(x[0]),x[1],x[3][-200:],flush=True)
        if x[1]==0: T[x[0]]=w.norm(x[2]); (H/'psg'/f'{x[0]}.txt').write_text(T[x[0]])
print('완성',len(T),'/',len(S),round((time.time()-t0)/60,1),'분',flush=True); z.judge(T,'340','p34'); print('DONE',round((time.time()-t0)/60,1),'분')
