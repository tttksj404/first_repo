"""새 글을 실제 기출과 나란히 놓고 어느 쪽이 실제인지 맞히게 한다(우연 50%). python duel109.py 새논문폴더 평일재료폴더 [편수]"""
import sys, json, random
A = sys.argv[:]; sys.argv = ['x', A[1], A[2]]; import gate106 as G6; sys.argv = A; from concurrent.futures import ThreadPoolExecutor
v, b, q1 = G6.v, G6.b, G6.N4.q1; v.W = b.R/'duel109'; (v.W/'duel').mkdir(parents=True, exist_ok=True); D = set(json.loads((b.R/'daily108.json').read_text())); r = random.Random(109); P = r.sample([y for y in G6.Y if y['id'] in D], int(A[3]) if len(A) > 3 else 48)
v.J2 = {'opus56': q1.O6, 'fable': q1.FA, 'opus55': q1.O5}; X = [(y, r.choice([o for o in q1.REAL if o != y['target']])) for y in P]
with ThreadPoolExecutor(18) as e: R = [x for x in e.map(v.duel, [(y, o, j) for y, o in X for j in v.J2]) if x]
for j in v.J2: q = [x for x in R if x[1] == j]; print(j, f'실제를 맞힘 {sum(x[2] for x in q)}/{len(q)}')
[print('-', x[1], x[2], x[4][:230]) for x in r.sample(R, 10)]
