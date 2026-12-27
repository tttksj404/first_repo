"""새 논문에서 바로 기출 틀의 지문을 쓴다. python new104.py run|score 새논문폴더 평일재료폴더 [편수]
기출 가운데 인과, 사례 적용, 수량, 시간 변화가 핵심인 지문의 틀만 물려받아 앞선 글에서 모자란 틀을 채운다."""
import sys, json, re, random, collections as C, pathlib
A = sys.argv[:]; sys.argv = ['x', 'none', A[2], A[3]]; import remake103 as R3; sys.argv = A
from concurrent.futures import ThreadPoolExecutor
k, b, v, f, q1, lg = R3.k, R3.b, R3.v, R3.f, R3.q1, R3.lg; N = pathlib.Path(A[2]); X = {x['id']: x for x in sum((json.loads(g.read_text()) for g in (N/'run6.json', N/'run7.json') if g.exists()), [])}; M = {x['id']: x for x in sum((json.loads(g.read_text()) for g in (N/'good5.json', N/'hist.json') if g.exists()), [])}
W = b.R/'new104'; [(W/d).mkdir(parents=True, exist_ok=True) for d in ('w', 'out', 'fit')]; f.SRC.update(X); v.SRC.update(X)
body = lambda x, n: (lambda s: s if len(s) <= n else s[:int(n*.75)]+'\n(가운데 줄임)\n'+s[-int(n*.25):])(lg.src(x))
R3.W = W; R3.base = lambda n: '(없음. 논문에서 바로 쓴다)'; R3.m1.pexc = lambda x, t, n=5: body(x, 32000)
POOL = [r for r, z in R3.RF.items() if len(R3.ix(z) & {2, 4, 6, 7}) >= 2]
def fit(n): z = k.ask(W/f'fit/{n}.json', R3.FQ+body(X[n], 14000), lambda z: len(z['fit']) == 6 and all(0 <= int(i) <= 3 for i in z['fit']), 'low', q1.O6); return n, z and z['fit']
HIST = [r for r in R3.RF if (g := b.R/f'gate106/real_{r}.json').exists() and json.loads(g.read_text())['topic'] == '역사']  # 역사 논문은 기출 역사 지문의 틀
def assign(only=None, POOL=POOL):
    import numpy as np; from scipy.optimize import linear_sum_assignment as lsa
    with ThreadPoolExecutor(8) as e: F = dict(x for x in e.map(fit, sorted(only or X)) if x[1])
    ids = sorted(F); sl = [POOL[i % len(POOL)] for i in range(-(-len(ids)*5//(4*len(POOL)))*len(POOL))]; Q = np.array([[-[0, 1, 4, 5][int(F[i][R3.RF[s]['dev']])] for s in sl] for i in ids]); a, s = lsa(Q); T = {ids[i]: sl[j] for i, j in zip(a, s)}
    print('쓸 수 있는 기출 틀', len(POOL), '맞음', C.Counter(int(F[n][R3.RF[T[n]]['dev']]) for n in ids), flush=True); return T
if __name__ == '__main__' and A[1] == 'run':
    T = assign([i for i in X if M[i]['topic'] == '역사'], HIST) if A[4:] == ['hist'] else assign([i for i in X if M[i]['topic'] != '역사']); A[4:] = [a for a in A[4:] if a != 'hist']; ids = sorted(T); random.Random(4).shuffle(ids); ids = ids[:int(A[4])] if len(A) > 4 else ids; Y = [dict(id=n, doc=n, psg='', ok=True, topic=M[n]['topic'], sub=M[n]['sub']) for n in ids]
    with ThreadPoolExecutor(10) as e: R = [x for x in e.map(R3.one, [(y, T[y['id']]) for y in Y]) if x]
    H = sorted(x['h'] for x in R); print('끝', len(R), '/', len(Y), '검수 흠 0', sum(not x['left'] for x in R), '사실 어긋남 남음', sum(x['bad'] > 0 for x in R), '난도', [H[int(len(H)*i)] for i in (0, .1, .5, .9, .999)], '막힘', C.Counter(x['cl'] for x in R).most_common(4), '틀 맞음', sum(R3.fit_ok(x['form'], R3.RF[x['target']]) for x in R))
if __name__ == '__main__' and A[1] == 'score':
    R = [json.loads(g.read_text()) for g in sorted((W/'out').glob('*.json'))]; rr = random.Random(12); q1.table({'새 과학·경제': [(x['id']+'_n4'+__import__('hashlib').md5(x['psg'].encode()).hexdigest()[:6], x['psg'], rr.choice([o for o in q1.REAL if o != x['target']])) for x in R]}, (q1.O5, q1.SO), (q1.O5,), 14)
