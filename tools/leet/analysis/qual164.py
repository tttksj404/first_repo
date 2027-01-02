"""고른 세트만 gate156의 질 채점으로 본다. 글을 보고 푼 정답률이 천장(기출 .97)이라 난도를 못 가리므로, 출처를 숨긴 일곱 축 채점을 기출 아래 4분의 1 선과 견준다. python qual164.py 폴더:세트id,세트id ..."""
import sys, statistics as st; import gate156 as G
R = G.quality('기출'); cut = {a: st.quantiles([q[a] for q in R.values()], n=4)[0] for a in G.AX}; G.line('기출', R); S0 = G.sets
for x in sys.argv[1:]:
    d, ks = x.split(':'); G.sets = lambda y, ks=ks: [s for s in S0(y) if any(k in s['id'] for k in ks.split(','))]
    for k, q in G.quality(d).items(): print(k, '통과' if all(q[a] >= cut[a] for a in G.AX) else '못 미침 '+str([a for a in G.AX if q[a] < cut[a]]), {a: round(q[a], 1) for a in G.AX}, q['weak'], flush=True)
