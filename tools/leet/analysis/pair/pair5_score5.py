import json,random,re,statistics as st
from pathlib import Path
from collections import defaultdict
H=Path(__file__).parent; C=H.parent; r=random.Random(0); S=defaultdict(list)
for p in('pair1','pair2','pair4','pair5'):
    for f in (C/p/'jdg').glob('*.json'): S[f.stem.rsplit('_',1)[0]].append(json.load(open(f))['p_real'])
m={k:st.mean(v) for k,v in S.items()}; R=[v for k,v in m.items() if k.startswith('real')]
b=lambda f:(lambda B:(round(B[100],2),round(B[3899],2)))(sorted(f() for _ in range(4000)))
auc=lambda R,G: sum((x>y)+.5*(x==y) for x in R for y in G)/len(R)/len(G)
gr=sum(x>=50 for x in R)/len(R); print('기출',len(R),round(st.mean(R),1),'>=50',round(gr,2))
V=sorted({k.split('_')[1] for k in m if '_' in k and (H/'psg'/f'{k}.txt').exists()})
for nm,ok in(('탐색',lambda k:int(k[:3])<200),('확인',lambda k:int(k[:3])>200)):
    for v in ['A','N']+V:
        G=[x for k,x in m.items() if k.endswith('_'+v) and ok(k)]
        if not G: continue
        z=[x-m[k[:4]+'A'] for k,x in m.items() if k.endswith('_'+v) and ok(k) and k[:4]+'A' in m]; g=sum(x>=50 for x in G)/len(G); u=auc(R,G)
        print(nm,v,len(G),'평균',round(st.mean(G),1),'P1',st.mean(G)>=st.mean(R)-5,'AUC',round(u,3),b(lambda:auc(r.choices(R,k=len(R)),r.choices(G,k=len(G)))),'P2',u<=.65,'>=50',round(g,2),'P3',g>=gr-.15,'| -A',round(st.mean(z),1) if z else '',b(lambda:st.mean(r.choices(z,k=len(z)))) if z else '')
sq=lambda t:re.sub(r'\s','',t); cs={p['id']:sq(p['text']) for p in json.load(open(C/'passages.json')) if p['src']=='real'}
for f in sorted((H/'psg').glob('*.txt')):
    t=sq(f.read_text()); hit=[t[i:i+14] for i in range(len(t)-13) if any(t[i:i+14] in c for c in cs.values())]
    if hit: print('겹침',f.stem,len(hit),hit[0])
