import json,re,random,itertools,statistics as st
from pathlib import Path
from collections import defaultdict
H=Path(__file__).parent; C=H.parent; r=random.Random(0); S=defaultdict(list); RR=defaultdict(list)
for f in (H/'jdg').glob('*.json'): (RR if f.stem.startswith('real') else S)[f.stem.rsplit('_',1)[0]].append(json.load(open(f))['p_real'])
m={k:st.mean(v) for k,v in S.items()}; R=[st.mean(v) for v in RR.values()]
auc=lambda R,G: sum((x>y)+.5*(x==y) for x in R for y in G)/len(R)/len(G)
def ci(f,n=4000): B=sorted(f() for _ in range(n)); return round(B[int(n*.025)],2),round(B[int(n*.975)],2)
gr=sum(x>=50 for x in R)/len(R); print('기출',len(R),round(st.mean(R),1),'>=50',round(gr,2),'판정수',sum(map(len,RR.values())),sum(map(len,S.values())))
V=sorted({k.split('_')[1] for k in m})
for v in V:
    G=[x for k,x in m.items() if k.endswith('_'+v)]; g=sum(x>=50 for x in G)/len(G); u=auc(R,G)
    L=[len(re.sub(r'\s','',(H/'psg'/f'{k}.txt').read_text())) for k in m if k.endswith('_'+v)]
    print(v,len(G),'평균',round(st.mean(G),1),'P1',st.mean(G)>=st.mean(R)-5,'AUC',round(u,3),ci(lambda:auc(r.choices(R,k=len(R)),r.choices(G,k=len(G)))),'P2',u<=.65,'>=50',round(g,2),'P3',g>=gr-.15,'글자',round(st.mean(L)))
for a,b in itertools.combinations(V,2):
    z=[m[k[:-1]+b]-x for k,x in m.items() if k.endswith('_'+a) and k[:-1]+b in m]; print(f'{b}-{a}',len(z),round(st.mean(z),1),ci(lambda:st.mean(r.choices(z,k=len(z)))))
q=lambda d: st.mean(m[f'{d}_{v}'] for v in 'AN' if f'{d}_{v}' in m)
if all(f'{d}_A' in m for d in range(201,219)):
    z=[q(201+2*i)-q(202+2*i) for i in range(9)]; o=st.mean(z); p=sum(st.mean(s*x for s,x in zip(sg,z))>=o for sg in itertools.product((1,-1),repeat=9))/512
    print('독자논증-개관',round(o,1),'단측 p',round(p,3),[round(x) for x in z])
print({d:{v:round(m[f'{d}_{v}']) for v in V if f'{d}_{v}' in m} for d in range(201,219)})
