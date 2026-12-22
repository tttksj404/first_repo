"""진짜 기출끼리 비교해 기준 분포를 만든다. 36편, 편당 6회(108쌍)."""
import sys,json,random,collections,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair11'),str(C/'pair10')]
import go11 as y, duel
A=dict(y.N); A.update({'R2027_'+duel.key[i]['origin'][5:]:t for i,t in duel.REAL.items()})
for x in json.load(open(Path.home()/'.claude/skills/leet-verbal-generate/references/official_2027/verbal_2027.json'))['sets']:
    if x['range']!='22-24': A.setdefault('R2027_'+x['range'],duel.norm('\n\n'.join(x['paragraphs'])))
K=sorted(A); r=random.Random(36); r.shuffle(K); n=len(K); P=[(K[i],K[(i+s)%n],1+(i+s)%2) for s in(1,5,11) for i in range(n)]   # 편마다 정확히 6회
y.N.update(A)
with ThreadPoolExecutor(12) as e: Z=list(e.map(lambda a:(a,y.vs(A[a[0]],a[1],a[2],Path('duel')/f'{a[0]}__{a[1]}.json')),P))
w=collections.defaultdict(list)
for (a,b,_),q in Z:
    if q: w[a].append(q['hit']); w[b].append(1-q['hit'])   # 1 = 상대가 기출로 뽑힘
m={k:st.mean(v) for k,v in w.items()}; print('편',n,'누락',sum(q is None for _,q in Z),'평균',round(st.mean(m.values()),3))
print('편별 분포',collections.Counter(round(x,2) for x in m.values())); print('연도별',{t:round(st.mean(x for k,x in m.items() if k[1:5]==t),2) for t in('2022','2023','2025','2026','2027')})
