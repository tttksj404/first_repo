"""평일 145편을 전체 글에서 기출의 소재, 틀 비율대로 고른다. python pick108.py 새논문폴더 평일재료폴더 [편수]  → ~/.cache/leet_work/daily108.json"""
import sys, json, random, collections as C
A = sys.argv[:]; sys.argv = ['x', A[1], A[2]]; import gate106 as G6; sys.argv = A; from concurrent.futures import ThreadPoolExecutor
R, k, b, v = G6.N4.R3, G6.k, G6.b, G6.v; K = int(A[3]) if len(A) > 3 else 145; T = json.loads((G6.N/'topic.json').read_text())
real = lambda r: (r, k.ask(G6.W/f'real_{r}.json', G6.Q+v.cl(v.RT[r]), lambda q: q['topic'] in G6.TP, 'low', G6.N4.q1.SO))
with ThreadPoolExecutor(10) as e: RT = {r: z['topic'] for r, z in e.map(real, R.RF) if z}
BAD = set(json.loads((G6.N/'drop.json').read_text())) if (G6.N/'drop.json').exists() else set()
num = lambda L, i: (L.index(i) if i in L else -1) if isinstance(i, str) else i
def feat(g, topic): return [('소재', topic), ('시작', num(R.OP, g['open'])), ('전개', num(R.DV, g['dev'])), ('맺음', num(R.ED, g['end'])), ('말투', g['voice'])]+[('관계', num(R.RE, i)) for i in g['rel']]
N = len(RT); want = C.Counter(x for r in RT for x in feat(R.RF[r], RT[r])); want = {x: c*K/N for x, c in want.items()}
F = {y['id']: (feat(y['form'], T[y['id']]['topic']), y['doc'], y['h']) for y in G6.Y if y['id'] not in BAD}
wt = lambda x: 2 if x[0] in ('소재', '전개', '관계') else 1
def cost(c): return sum(wt(x)*(c[x]-want.get(x, 0))**2/(want.get(x, 0)+2) for x in set(want) | set(c))
r = random.Random(108); I = sorted(F); S = set(r.sample(I, K)); c = C.Counter(x for i in S for x in F[i][0]); d = C.Counter(F[i][1] for i in S); full = lambda c, d: cost(c)+.3*sum(n-1 for n in d.values() if n > 1); cur = full(c, d)
import math
for s in range(60000):
    a = r.choice(tuple(S)) if s % 50 == 0 else a_list[s % 50]; o = r.choice(I)
    if s % 50 == 0: a_list = r.sample(sorted(S), 50)
    if o in S or a not in S: continue
    c2 = c.copy(); c2.subtract(F[a][0]); c2.update(F[o][0]); d2 = d.copy(); d2[F[a][1]] -= 1; d2[F[o][1]] += 1; n = full(c2, d2)
    if n < cur or r.random() < math.exp((cur-n)/max(.001, .5*(1-s/50000))): S.remove(a); S.add(o); c, d, cur = c2, d2, n
for g, L in (('소재', G6.TP), ('시작', range(4)), ('전개', range(6)), ('맺음', range(4)), ('말투', ('주장', '전달')), ('관계', range(8))): print(g, '기출', [round(100*want.get((g, x), 0)/K) for x in L], '고른 글', [round(100*c[(g, x)]/K) for x in L])
print(len(S), '논문', len([1 for n in d.values() if n]), '남은 비용', round(cur, 2)); (b.R/'daily108.json').write_text(json.dumps(sorted(S)))
