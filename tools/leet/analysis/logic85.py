"""logic85: 기출과 생성 지문의 논리를 문장 단위로 잰다. logic85.py code|report  기준은 docs/leet/experiments/logic85_PREREG.md"""
import sys, re, json, random, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); c = sys.argv[1]; sys.argv = [sys.argv[0], 'x', sys.argv[2] if len(sys.argv) > 2 else '10']
import base82 as b
W = b.R/'logic85'; W.mkdir(exist_ok=True); m83 = json.load(open(b.W/'solo83.json'))
REAL = b.REAL+b.OPP; G83 = [n for n in m83 if n not in b.OPP]; C84 = {f'c84_{f.stem}': f for f in sorted((b.R/'compare84/psg').glob('*.txt'))}
T = lambda n: re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', C84[n].read_text()) if n in C84 else b.T(n) if (b.W/f'norm/{n}.txt').exists() else b.raw(n)
PAIR = ['R2017_33-35', 'R2026_28-30', 'R2021_13-15']  # compare84 논문의 실제 기출. 2026은 30편 밖이라 짝 비교에만 쓴다
KIND = ['배경', '사실', '규정', '구분', '입장', '까닭', '귀결', '반론', '응답', '예시', '필자판단', '전환']; REL = ['까닭', '귀결', '반론', '양보', '응답', '풀이', '예시', '나열', '시간순', '전환', '없음']
def sents(t): return [(i, s.strip()) for i, p in enumerate([p for p in t.split('\n') if p.strip()], 1) for s in re.split(r'(?<=[.?!])["\'”’]?\s+', p) if s.strip()]
def code(a):
    n, i = a; S = sents(T(n)); N = len(S)
    P = ('다음 글의 논리 구조를 문장마다 적는다. 글의 질을 평가하지 않는다. 도구를 쓰지 않는다.\n- issues: 이 글이 차례로 다루는 물음들. 같은 물음을 이어 다루면 하나로 묶고, 물음이 달라질 때만 새로 적는다.\n- 문장마다 [문장번호, 쟁점번호(1부터), "구실", "말하는 이", 기대는 앞 문장번호(없으면 0), "관계"]\n'
         f'  구실: {", ".join(KIND)} 가운데 하나\n  말하는 이: 그 내용을 주장하거나 행한 사람·기관·판결·학파의 이름. 필자의 서술이면 "필자"\n  기대는 앞 문장: 이 문장이 논리로 직접 이어지는 앞 문장 하나(바로 앞이 아니어도 된다)\n  관계: 기대는 문장에 대해 {", ".join(REL)} 가운데 하나\nJSON만: {{"issues":["물음"],"s":[[1,1,"배경","필자",0,"없음"]]}} 문장 {N}개를 모두 적는다.\n\n'+'\n'.join(f'({k}) {"[새 문단] " if k == 1 or S[k-2][0] != p else ""}{s}' for k, (p, s) in enumerate(S, 1)))
    return n, i, b.call(W/f'{n}_{i}.json', P, b.J, lambda y: len(y['s']) == N and y['issues'] and all(0 <= int(r[4]) < int(r[0]) for r in y['s']))
def feat(y):
    s = y['s']; N = len(s); r = collections.Counter(x[5] for x in s); k = collections.Counter(x[2] for x in s); q = collections.Counter(x[1] for x in s); w = collections.Counter(re.sub(r'\s', '', x[3]) for x in s if '필자' not in x[3]); d = {}
    for x in s: d[int(x[0])] = d.get(int(x[4]), 0)+(x[5] in ('까닭', '귀결', '반론', '양보', '응답'))
    return {'쟁점 수': len(q), '가장 큰 쟁점 비중': max(q.values())/N, '말하는 이 수': len(w), '한 명당 문장': sum(w.values())/max(1, len(w)), '까닭·귀결': (r['까닭']+r['귀결'])/N, '반론·양보·응답': (r['반론']+r['양보']+r['응답'])/N,
            '나열': r['나열']/N, '규정·구분': (k['규정']+k['구분'])/N, '필자 판단': k['필자판단']/N, '먼 연결': sum(int(x[4]) > 0 and int(x[0])-int(x[4]) >= 3 for x in s)/N, '추론 사슬': max(d.values())}
def rank(v): o = sorted(v); return [st.mean(i for i, y in enumerate(o) if y == x) for x in v]
def report():
    F = {}; two = collections.defaultdict(lambda: ([], []))
    for n in dict.fromkeys(REAL+G83+list(C84)+PAIR):
        Y = [feat(json.loads(f.read_text())) for f in (W/f'{n}_{i}.json' for i in (0, 1)) if f.exists()]
        if len(Y) == 2: [two[k][i].append(Y[i][k]) for k in Y[0] for i in (0, 1)]
        if Y: F[n] = {k: st.mean(y[k] for y in Y) for k in Y[0]}
    R = [n for n in REAL if n in F]; A = [n for n in G83 if n in F]; O = [n for n in C84 if n in F and '_old_' in n]; E = [n for n in C84 if n in F and '_new_' in n]; G = A+O+E; print('기출', len(R), 'solo83', len(A), '예전', len(O), '최근', len(E)); P = {}; rnd = random.Random(85)
    for k in F[R[0]]:
        x = [F[n][k] for n in R]; y = [F[n][k] for n in G]; z = x+y; d0 = abs(st.mean(x)-st.mean(y)); h = 0
        for _ in range(4000): rnd.shuffle(z); h += abs(st.mean(z[:len(x)])-st.mean(z[len(x):])) >= d0
        P[k] = (h+1)/4001
    adj = 0; H = {}
    for i, k in enumerate(sorted(P, key=P.get)): adj = max(adj, min(1, P[k]*(len(P)-i))); H[k] = adj
    M = lambda S, k: round(st.mean(F[n][k] for n in S), 2) if S else None
    print('항목 | 기출 | 생성 | (solo83/예전/최근) | 보정 p | 되풀이 상관 | 점수와 상관(생성)')
    for k in sorted(H, key=H.get): print(k, '|', M(R, k), '|', M(G, k), '|', M(A, k), M(O, k), M(E, k), '|', round(H[k], 4), '|', round(st.correlation(*two[k]), 2), '|', round(st.correlation(rank([F[n][k] for n in A]), rank([m83[n] for n in A])), 2))
    for nm, S in (('예전', O), ('최근', E)):  # 탐색: 방식별로 기출 30편과 견준다
        if not S: continue
        Q = {}
        for k in F[R[0]]:
            x = [F[n][k] for n in R]; y = [F[n][k] for n in S]; z = x+y; d0 = abs(st.mean(x)-st.mean(y)); h = 0
            for _ in range(4000): rnd.shuffle(z); h += abs(st.mean(z[:len(x)])-st.mean(z[len(x):])) >= d0
            Q[k] = (h+1)/4001
        adj = 0; o = []
        for i, k in enumerate(sorted(Q, key=Q.get)): adj = max(adj, min(1, Q[k]*(len(Q)-i))); o.append((k, M(R, k), M(S, k), round(adj, 4)))
        print('탐색', nm, '대 기출', o[:5])
    for p, r in (('def', 'R2017_33-35'), ('gov', 'R2026_28-30'), ('lef', 'R2021_13-15')): print(p, {k: (round(F[r][k], 2), M([n for n in O if f'_{p}_' in n], k), M([n for n in E if f'_{p}_' in n], k)) for k in F[r]})
    json.dump(F, open(b.R/'logic85.json', 'w'), ensure_ascii=False)
if c == 'code':
    Z = b.run(code, [(n, i) for n in dict.fromkeys(REAL+G83+list(C84)+PAIR) for i in (0, 1)]); print('빠진 것', [(n, i) for n, i, y in Z if not y])
report()
