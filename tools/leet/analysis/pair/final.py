import json,re,random,statistics as st
from pathlib import Path
from collections import defaultdict
C=Path(__file__).parent; r=random.Random(0)
def load(*ps):
    S=defaultdict(list)
    for p in ps:
        for f in (C/p/'jdg').glob('*.json'): S[f.stem.rsplit('_',1)[0]].append(json.load(open(f))['p_real'])
    return {k:st.mean(v) for k,v in S.items()}
b=lambda f,n=4000:(lambda B:(round(B[int(n*.025)],1),round(B[int(n*.975)],1)))(sorted(f() for _ in range(n)))
auc=lambda R,G: sum((x>y)+.5*(x==y) for x in R for y in G)/len(R)/len(G)
for ps in (('pair2',),('pair1','pair2')):
    m=load(*ps); mr=load('pair1','pair2'); R=[v for k,v in mr.items() if k.startswith('real')]
    print('==',ps,'기출',len(R),round(st.mean(R),1),'>=50',round(sum(x>=50 for x in R)/len(R),2))
    for v in 'ACEFLNS':
        G=[x for k,x in m.items() if k.endswith('_'+v)]
        if not G: continue
        print(v,len(G),'평균',round(st.mean(G),1),'>=50',round(sum(x>=50 for x in G)/len(G),2),'AUC',round(auc(R,G),3),b(lambda: auc(r.choices(R,k=len(R)),r.choices(G,k=len(G)))),'기출차',round(st.mean(G)-st.mean(R),1))
    for p,q in ('AC','AE','AF','AL','AN'):
        z=[m[k[:-1]+q]-x for k,x in m.items() if k.endswith('_'+p) and k[:-1]+q in m]
        if z: print(f'{q}-{p}',len(z),round(st.mean(z),1),b(lambda: st.mean(r.choices(z,k=len(z)))))
m=load('pair2'); print({k[:3]:{v:round(m[k[:4]+v]) for v in 'ACEFLNS' if k[:4]+v in m} for k in sorted(m) if k.endswith('_C')})
