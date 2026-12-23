import sys; sys.argv=['x']; sys.path.insert(0,'orig52'); import find52 as F; from align51 import *; import statistics as st
P=[('R2023_1-3','FI002584171'),('R2024_13-15','FI002389194'),('R2019_13-15','FI002234599'),('R2026_28-30','FI002282365'),('R2018_13-15','FI001609104')]
if len(sys.argv)>3: pass
for k,f in P:
    s=open(f'orig52/full/{f}.txt').read(); r,L=align(F.TX[k],s); o=[x[2] for x in r]
    ctl=[]
    for k2,f2 in P:
        if f2!=f: q,_=align(F.TX[k],open(f'orig52/full/{f2}.txt').read()); ctl.append(sum(x[2]>=.3 for x in q)/len(q))
    print(k,'논문에서 온 문장 %d%% (무관한 논문 최대 %d%%)'%(100*sum(x>=.3 for x in o)/len(o),100*max(ctl)),'최장 연속',sorted((x[4] for x in r),reverse=True)[:5],'자리',[x[3] for x in r if x[2]>=.3])
