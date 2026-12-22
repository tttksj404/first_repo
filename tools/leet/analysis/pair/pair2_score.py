import json,re,random,statistics as st
from pathlib import Path
from collections import defaultdict
H=Path(__file__).parent; S=defaultdict(list)
for f in (H/'jdg').glob('*.json'): S[f.stem.rsplit('_',1)[0]].append(json.load(open(f))['p_real'])
m={k:st.mean(v) for k,v in S.items()}; D=sorted({k.split('_')[0] for k in m if '_' in k}); V=sorted({k.split('_')[1] for k in m if '_' in k}); r=random.Random(0)
R=[x for k,x in m.items() if k.startswith('real')]; print('real',len(R),round(st.mean(R),1) if R else None)
for v in V:
    x=[m[f'{d}_{v}'] for d in D if f'{d}_{v}' in m]; L=[len(re.sub(r'\s','',(H/'psg'/f'{d}_{v}.txt').read_text())) for d in D if f'{d}_{v}' in m]
    print(v,len(x),'mean',round(st.mean(x),1),'sd',round(st.pstdev(x),1),'>=50',sum(a>=50 for a in x),'chars',round(st.mean(L)),{d:round(m.get(f'{d}_{v}',-1)) for d in D})
for a in V:
    for b in V:
        if a<b:
            z=[m[f'{d}_{b}']-m[f'{d}_{a}'] for d in D if f'{d}_{a}' in m and f'{d}_{b}' in m]
            B=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(5000)); print(f'{b}-{a}',round(st.mean(z),1),'95%',round(B[125],1),round(B[4875],1))
