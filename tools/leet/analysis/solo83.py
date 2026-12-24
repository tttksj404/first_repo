"""solo83: 한 편씩 매기는 점수를 자로 쓸 수 있는지 확인한다(base82에서 재지 않은 지문으로).
  solo83.py check   준비물만 점검한다(모델 호출 0)
  solo83.py run     손질 → 채점 → 판정. 약 200호출. 사용자 확인 뒤에만 돌린다"""
import sys, json, statistics as st, collections, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
c = sys.argv.pop(1) if len(sys.argv) > 1 else 'check'
import base82 as b
R = b.R; D = {}
for f in sorted((R/'pair32/psg').glob('h*.txt')):
    if f'p32_{f.stem}' not in b.GEN: D[f'p32_{f.stem}'] = f
for f in sorted((R/'pair28/psg').glob('*.txt')): D[f'p28_{f.stem}'] = f
for f in sorted((R/'pair27/psg').glob('*_S.txt')): D[f'p27_{f.stem}'] = f
NEW = list(D); K = 4; (b.W/'solo83').mkdir(exist_ok=True); old = b.raw
def raw(n):
    if n not in D: return old(n)
    t = b.re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', D[n].read_text()).translate(str.maketrans('“”‘’', '""\'\'')); return '\n'.join(' '.join(p.split()) for p in t.split('\n') if p.strip())
b.raw = raw
P = '다음 글은 실제 법학적성시험 언어이해 기출 지문이거나 AI가 기출을 흉내 내어 쓴 지문이다. 둘의 비율은 반반이다. 소재가 아니라 글의 짜임과 문장을 보고 실제 기출일 확률을 적는다. 도구를 쓰지 않는다. JSON만: {"p":0~100,"why":"한 문장"}\n\n'
S = b.OPP+NEW
print('2027 실제', len(b.OPP), '새로 재는 생성 지문', len(NEW), dict(collections.Counter(n[:3] for n in NEW)), '심판', b.J, '채점', len(S)*K, '손질', len(NEW))
print('빈 글', [n for n in S if len(raw(n)) < 1000], '손질된 2027', sum((b.W/f'norm/{n}.txt').exists() for n in b.OPP), '/ 6', 'claude CLI', (Path.home()/'.local/bin/claude').exists())
if c == 'run':
    print('손질 실패', [n for n, i in b.run(b.norm, NEW) if i is None]); S = [n for n in S if (b.W/f'norm/{n}.txt').exists()]
    f = lambda a: (a[0], b.call(b.W/f'solo83/{a[0]}_{a[1]}.json', P+b.T(a[0]), b.J, lambda y: 0 <= float(y['p']) <= 100))
    G = collections.defaultdict(list); [G[n].append(float(y['p'])) for n, y in b.run(f, [(n, i) for n in S for i in range(K)]) if y]
    m = {n: st.mean(v) for n, v in G.items()}; r = [m[n] for n in b.OPP]; g = [m[n] for n in S if n in D]
    auc = st.mean((x > y)+.5*(x == y) for x in r for y in g); h = [n for n in S if len(G[n]) == K]
    rel = st.correlation([st.mean(G[n][:2]) for n in h], [st.mean(G[n][2:]) for n in h])
    print('2027', round(st.mean(r), 1), [round(x) for x in r], '생성', round(st.mean(g), 1), '표준편차', round(st.stdev(g), 1), 'AUC', round(auc, 2), '반복 상관', round(rel, 2))
    for k in ('p32', 'p28', 'p27'): print(k, sorted(round(m[n]) for n in S if n.startswith(k)))
    ok = auc >= .8 and st.mean(r)-st.mean(g) >= 10 and rel >= .7 and st.stdev(g) >= 8; print('자 합격' if ok else '자 불합격'); json.dump(m, open(b.W/'solo83.json', 'w'))
