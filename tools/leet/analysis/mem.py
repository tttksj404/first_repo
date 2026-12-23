"""2027 기출을 '우리 것' 자리에 놓고 옛 기출(2022~26)과 비교. 판정자가 옛 기출을 외워 고르는지 본다."""
from labA import *
Y7=[k for k in REALT if '2027' in k and '[그림' not in REALT[k]]; O6=[k for k in OPP if '2027' not in k]
W=[(f'{k}_M7',REALT[k],y,REALT[y],1+i%2,'') for k in Y7 for i,y in enumerate(random.Random(f'm{k}').sample(sorted(O6),4))]
with ThreadPoolExecutor(18) as e: R=[(n,r) for n,r in e.map(g.duel,W) if r]
h={k:st.mean(r['hit'] for n,r in R if n==f'{k}_M7') for k in Y7}; print('2027 기출이 가짜로 몰린 비율',round(st.mean(h.values()),3),len(R),{k[1:]:v for k,v in h.items()}); print(collections.Counter(x['aspect'] for n,r in R if r['hit'] for x in r['reasons']).most_common(5))
