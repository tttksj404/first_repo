import json,glob,random,statistics as st,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair6')]
import duel; from duel import b,norm,key
b.H=C/'tok'; T={i:norm((C/'judge/verify101_psg/items'/f'{i}.txt').read_text()) for i,m in key.items() if m['batch']=='real27'}
with ThreadPoolExecutor(12) as e: list(e.map(lambda a:b.judge('real'+a[0],T[a[0]],a[1]),[(i,j) for i in T for j in range(5)]))
m=lambda k,d:st.mean(float(json.load(open(f))['p_real']) for f in glob.glob(f'{d}/{k}_*.json'))
R=[m('real'+i,C/'tok/jdg') for i in T]; K=[p.stem[:3] for p in sorted(Path('psg').glob('*_F.txt'))]; r=random.Random(0); S={v:[m(f'{d}_{v}','jdg') for d in K] for v in 'AF'}
print('기출',round(st.mean(R),1),'>=50',round(st.mean(x>=50 for x in R),2))
for v,g in S.items():
    a=st.mean((x>y)+.5*(x==y) for x in R for y in g); print(v,len(g),round(st.mean(g),1),'P1',st.mean(g)>=st.mean(R)-5,'AUC',round(a,3),a<=.65,'>=50',round(st.mean(x>=50 for x in g),2),st.mean(x>=50 for x in g)>=st.mean(x>=50 for x in R)-.15)
h=lambda d,v:st.mean(json.load(open(f))['hit'] for f in glob.glob(f'duel/{d}_{v}__*.json'))
for n,z in(('단독 F-A',[x-y for x,y in zip(S['F'],S['A'])]),('정답률 F-A',[h(d,'F')-h(d,'A') for d in K])):
    B=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)); print(n,round(st.mean(z),3),(round(B[100],3),round(B[3900],3)))
