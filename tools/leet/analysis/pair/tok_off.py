"""이미 있는 판정으로: 1표로 추린 뒤 상위만 3표를 주면 같은 초고가 뽑히는가. 초고 2편만 보고 나쁜 원문을 미리 거를 수 있는가."""
import json,glob,re,collections,statistics as st
from pathlib import Path
V=collections.defaultdict(lambda:collections.defaultdict(list))
for p in('pair12','pair13'):
    for f in sorted(glob.glob(f'{p}/sel/*.json')):
        m=re.match(r'(\d+)_([A-Z]\d?)_v?(\d)$',Path(f).stem)
        if not m: continue
        j=json.load(open(f)); x=j.get('p_real',j.get('score')) if isinstance(j,dict) else j
        if x is not None: V[(p,m[1])][m[2]].append(float(x))
V={k:{d:v for d,v in q.items() if len(v)==3} for k,q in V.items()}; V={k:q for k,q in V.items() if len(q)>=6}
print('원문',len(V),'판정',sum(len(q)*3 for q in V.values()))
for top in(2,3,4):
    R=[];same=0;gate=0;c=t=0
    for k,q in V.items():
        full=max(q,key=lambda d:st.mean(q[d])); a=[]
        for s in range(3):
            T=sorted(q,key=lambda d:-q[d][s])[:top]; w=max(T,key=lambda d:st.mean(q[d])); a.append(st.mean(q[full])-st.mean(q[w])); same+=w==full; gate+=(st.mean(q[w])>=75)!=(st.mean(q[full])>=75)
        R+=a; c+=len(q)+2*top; t+=3*len(q)
    print(f'상위{top}: 같은 초고 {same/len(R):.0%}, 점수 손해 평균 {st.mean(R):.1f} 최대 {max(R):.0f}, 75점 관문 판정 바뀜 {gate/len(R):.0%}, 판정 {c}/{t}')
P={k:q for k,q in V.items() if k[0]=='pair13' and 'W0' in q and 'X0' in q}
for T in(60,65,70): 
    r=[(max(st.mean(q['W0']),st.mean(q['X0']))<T,max(map(st.mean,q.values()))>=75) for q in P.values()]; print(f'첫 2편이 {T}점 미만이면 교체: 교체',sum(a for a,_ in r),'그중 통과할 원문이었던 것',sum(a and b for a,b in r),'/ 전체',len(r),'최종 미달',sum(not b for _,b in r))
