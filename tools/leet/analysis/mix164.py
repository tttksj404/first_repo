"""하이쿠는 잰 때에 따라 정답률이 크게 흔들린다(같은 세트가 여섯 번에 .33, 다음 여섯 번에 1.0). 우리 세트와 기출을 한 줄로 섞어 같은 때에 새로 재고, 한 번에 몇 문항을 맞혔는지까지 본다.
python mix164.py 시작 끝 폴더:세트id,세트id ...
맨 앞에 MAX_THINKING_TOKENS=0을 두면 생각을 끈 하이쿠로 재고 답을 따로 둔다."""
import os, random, sys, statistics as st; from concurrent.futures import ThreadPoolExecutor; import hard152 as H, gate156 as G
a, b = int(sys.argv[1]), int(sys.argv[2]); N = [s for x in sys.argv[3:] for s in G.sets(x.split(':')[0]) if any(k in s['id'] for k in x.split(':')[1].split(','))]; E = H.recent(14)
NT = 'N' if os.environ.get('MAX_THINKING_TOKENS') == '0' else ''
J = [(t, s, r) for t, S in (('우리', N), ('기출', E)) for s in S for r in range(a, b)]; random.Random(164).shuffle(J)
def one(j):
    s = dict(j[1], id='S'+NT+j[1]['id']); z = H.solve(s, j[2], H.WEAK, 'low'); return z and [int(x == i['ans']) for x, i in zip(z, s['items'])]
with ThreadPoolExecutor(10) as e: R = list(zip(J, e.map(one, J)))
m = lambda L: round(st.mean(x for z in L for x in z), 2) if L else None
e0 = [z for (t, s, r), z in R if t == '기출' and z]; print('기출', m(e0), '풀이마다 모두 맞힘', round(st.mean(all(z) for z in e0), 2), '세트별', sorted(m([z for (t, s, r), z in R if s is q and z]) for q in E))
for q in N: L = [z for (t, s, r), z in R if s is q and z]; print(q['id'], m(L), '풀이', len(L), '문항별', [round(st.mean(z[n] for z in L), 2) for n in range(len(L[0]))], '한 번에 맞힌 수', [sum(z) for z in L], flush=True)
