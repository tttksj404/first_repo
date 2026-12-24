"""swap86: 실제 지문과 '기출 명제 + 모델 문장' 지문의 문단을 바꿔 끼워 한 편씩 매긴다. swap86.py run|report  기준은 docs/leet/experiments/swap86_PREREG.md"""
import sys, re, json, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); c = sys.argv[1]; sys.argv = [sys.argv[0], 'x', sys.argv[2] if len(sys.argv) > 2 else '12']
import base82 as b
W = b.R/'swap86'; (W/'score').mkdir(parents=True, exist_ok=True); (W/'txt').mkdir(exist_ok=True); K = 5
PAIRS = {'def': ('R2017_33-35', 'iso_C17'), 'gov': ('R2026_28-30', 'iso_C26')}
P = eval(re.search(r"^P = ('.*')$", (Path(__file__).resolve().parent/'solo83.py').read_text(), re.M)[1])
def paras(n, k=6):
    p = b.T(n).split('\n'); return p[:k-1]+['\n'.join(p[k-1:])]
COND = {'실제': set(), '모델': set(range(6)), **{f'실제에 모델 {i+1}': {i} for i in range(6)}, '홀수 모델': {0, 2, 4}, '짝수 모델': {1, 3, 5}, '앞 셋 모델': {0, 1, 2}, '뒤 셋 모델': {3, 4, 5}, **{f'모델에 실제 {i+1}': set(range(6))-{i} for i in range(6)}}
def text(p, s): R, C = (paras(n) for n in PAIRS[p]); return '\n'.join(C[i] if i in s else R[i] for i in range(6))
def one(a):
    p, k, i = a; return p, k, b.call(W/f'score/{p}_{k}_{i}.json', P+text(p, COND[k]), b.J, lambda y: 0 <= float(y['p']) <= 100)
def report():
    for p in PAIRS:
        m = {}
        for k in COND:
            v = [float(json.loads(f.read_text())['p']) for f in (W/f'score/{p}_{k}_{i}.json' for i in range(K)) if f.exists()]
            if v: m[k] = (st.mean(v), v)
        if len(m) < len(COND): print(p, '빠진 조건', [k for k in COND if k not in m]); continue
        R, C = m['실제'][0], m['모델'][0]; G = R-C; s = [R-m[f'실제에 모델 {i+1}'][0] for i in range(6)]; h = {k: R-m[k][0] for k in ('홀수 모델', '짝수 모델', '앞 셋 모델', '뒤 셋 모델')}; u = [m[f'모델에 실제 {i+1}'][0]-C for i in range(6)]
        print(f'## {p}: 실제 {R:.1f} 모델 {C:.1f} G {G:.1f}'); print(' 한 문단만 모델로 → 하락', [round(x, 1) for x in s], '평균', round(st.mean(s), 1), f'(G의 {st.mean(s)/G:.0%}, 최대 {max(s)/G:.0%})' if G else '')
        print(' 절반을 모델로 → 하락', {k: round(x, 1) for k, x in h.items()}, '평균', round(st.mean(h.values()), 1), f'(G의 {st.mean(h.values())/G:.0%})' if G else ''); print(' 모델 글에 실제 한 문단 → 상승', [round(x, 1) for x in u], '평균', round(st.mean(u), 1))
        print(' 채점 흩어짐(조건 안 표준편차 평균)', round(st.mean(st.pstdev(v) for _, v in m.values()), 1))
        if G < 10: print(' 판정: 문장 층의 몫이 작다(G < 10)'); continue
        a, hh = st.mean(s)/G, st.mean(h.values())/G
        print(' 판정:', '국소' if a >= 1/3 or max(s) >= G/2 else '누적' if a >= 1/12 and .3 <= hh <= .7 else '문턱' if a < 1/12 and hh < .3 else '어느 틀에도 안 맞음')
        json.dump({k: v[0] for k, v in m.items()}, open(W/f'{p}.json', 'w'), ensure_ascii=False)
FIX = {k: (v[0], [tuple(e) for e in v[1]]) for k, v in json.load(open(W/'fix_edits.json')).items()} if (W/'fix_edits.json').exists() else {}  # 고친 구절은 지문 문장이라 비공개 레포에만 둔다
def fixed(k):
    p, E = FIX[k]; t = text(p, COND['모델'])
    for a, z in E: assert t.count(a) == 1, a; t = t.replace(a, z)
    return t
if c == 'fix':
    for k in FIX: (W/f'txt/fix_{k}.txt').write_text(fixed(k))
    Z = b.run(lambda a: (a[0], b.call(W/f'score/fix_{a[0]}_{a[1]}.json', P+fixed(a[0]), b.J, lambda y: 0 <= float(y['p']) <= 100)), [(k, i) for k in FIX for i in range(K)]); H = {}
    for k, y in Z: H.setdefault(k, []).append(y and float(y['p']))
    for k, v in H.items():
        m = json.load(open(W/f'{FIX[k][0]}.json')); R, C = m['실제'], m['모델']; x = st.mean(v); print('고침', k, round(x, 1), v, f'모델 {C:.1f} 실제 {R:.1f} 회복 {(x-C)/(R-C):.0%}')
        for i in range(2): print('   -', json.loads((W/f'score/fix_{k}_{i}.json').read_text())['why'][:200])
    sys.exit()
if c == 'run':
    print('손질', b.run(b.norm, [n for v in PAIRS.values() for n in v]))
    for p in PAIRS:
        print(p, '문단 글자', [[len(b.sq(x)) for x in paras(n)] for n in PAIRS[p]])
        for k, s in COND.items(): (W/f'txt/{p}_{k}.txt').write_text(text(p, s))
    print('외웠는지', [(n, l, y) for n, _, l, y in b.run(b.mem, [(v[0], b.J) for v in PAIRS.values()])])
    Z = b.run(one, [(p, k, i) for p in PAIRS for k in COND for i in range(K)]); print('빠진 것', [(p, k) for p, k, y in Z if not y])
report()
