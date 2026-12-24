"""edit87·edit88: 논문 문장에서 출발해 지우고 합치기만 하는 쓰기가 문장 층의 손실을 되찾는지 잰다. edit87.py run|report|cut, EDIT=88 edit87.py run|report(다섯 세트), edit87.py all(일곱 세트 판정)
기준은 docs/leet/experiments/edit87_PREREG.md, edit88_PREREG.md"""
import sys, os, re, json, statistics as st
from pathlib import Path
c = sys.argv[1] if len(sys.argv) > 1 else 'report'; sys.argv = [sys.argv[0], 'x', '10']; sys.path.insert(0, str(Path(__file__).resolve().parent))
import base82 as b
os.chdir(b.R); sys.path.insert(0, 'orig52')
from pick77 import SETS, chunks, paper, used, lab
E = os.environ.get('EDIT', '87'); W = b.R/f'edit{E}'; [(W/d).mkdir(parents=True, exist_ok=True) for d in ('w', 'psg', 'score')]; MD = 'claude-opus-5-5'; K = 4
PAIRS = {'def': 'R2017_33-35', 'gov': 'R2026_28-30'} if E == '87' else {'rom': 'R2019_4-6', 'gram': 'R2020_1-3', 'eq': 'R2021_7-9', 'lef': 'R2021_13-15', 'ken': 'R2027_7-9'}; JOBS = [(p, m, i) for p in PAIRS for m in ('새로', '옮겨') for i in (1, 2, 3)]; z = lambda t: len(b.sq(t))
P = eval(re.search(r"^P = ('.*')$", (Path(__file__).resolve().parent/'solo83.py').read_text(), re.M)[1])
HEAD = '너는 LEET 언어이해 출제위원이다. 아래 메모의 내용으로 지문을 쓴다. [논문 조각]은 메모의 내용이 나온 원문이다. 메모의 내용을 모두 담고 더하지 않는다. 메모의 차례와 문단을 지킨다. 공백 빼고 %d자 안팎. 도구를 쓰지 않는다. 기억하는 글이 있어도 가져오지 않는다.\n'
EDIT = ('- 문장을 새로 짓지 않는다. 메모마다 그 내용이 나온 논문 문장을 찾아 그 문장에서 출발한다.\n- 할 수 있는 일은 넷뿐이다: 필요 없는 말 지우기, 이웃한 문장 합치기, 용어를 하나로 맞추기, 문장 끝과 이음말을 글에 맞게 고치기. 논문의 낱말과 말차례는 되도록 그대로 둔다.\n'
        '- 매끄럽게 다듬거나 문장 길이와 꼴을 고르게 맞추지 않는다. 논문 문장이 투박하면 투박한 대로 둔다.\n- 논문에 해당하는 문장이 없는 메모만 새로 쓴다.\n- 각주 번호와 인용 표시, 뜻을 아는 데 필요 없는 한자·원어 병기는 지운다.\n')
def ask(f, q, ok, eff='high'):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        try: y = lab.extract_obj(lab.run_coder(q, MD, lite=True, effort=eff, once=True)); assert ok(y); f.write_text(json.dumps(y, ensure_ascii=False)); return y
        except Exception as e: print('다시', f.name, type(e).__name__, flush=True)
def glue(t):  # 60자에 못 미치는 문단은 앞 문단에 붙인다(edit87의 끝 문단 결함). edit87은 붙이지 않고 썼다
    G = []
    for x in (x for x in t.split('\n') if x.strip()):
        if G and E != '87' and len(b.sq(x)) < 60: G[-1] += ' '+x
        else: G.append(x)
    return '\n\n'.join(G)
def realscore(p):
    f = b.R/f'swap86/{p}.json'
    return json.load(open(f))['실제'] if f.exists() else st.mean(float(json.loads(g.read_text())['p']) for g in (W/'score').glob(f'real_{p}_*.json'))
def memo(p): return p, ask(W/f'w/{p}_memo.json', '아래 글을 명제 목록으로 푼다. 도구를 쓰지 않는다. 글의 문장을 옮기지 않고 뜻만 짧은 메모로 적는다. 빠뜨리지 않고 차례와 문단 번호를 지킨다. JSON만: {"paras":[["메모","메모"]]}\n\n'+glue(b.T(PAIRS[p])), lambda y: len(y['paras']) >= 4)
def src(p): k = PAIRS[p]; C = chunks(paper(SETS[k])); return '\n…\n'.join(C[i] for i in used(k))
def write(a):
    p, m, i = a; M = json.loads((W/f'w/{p}_memo.json').read_text())['paras']
    q = HEAD % z(b.T(PAIRS[p]))+(EDIT if m == '옮겨' else '')+'JSON만: {"passage":"문단은 \\n\\n"}\n\n[메모]\n'+json.dumps(M, ensure_ascii=False)+'\n\n[논문 조각]\n'+src(p)
    y = ask(W/f'w/{p}_{m}_{i}.json', q, lambda y: z(y['passage']) >= 900)
    if y: (W/f'psg/{p}_{m}_{i}.txt').write_text(y['passage'].strip())
    return p, m, i, bool(y)
D = lambda: {f'e{E}_'+f.stem: f for f in sorted((W/'psg').glob('*.txt'))}
def cover(t, s, n=12):  # t의 글자 가운데 s와 n자 이상 이어 겹치는 비율, 가장 긴 겹침
    t, s = b.sq(t), b.sq(s); hit = [0]*len(t); best = 0; i = 0
    while i < len(t):
        L = 0
        while i+L < len(t) and t[i:i+L+1] in s: L += 1
        best = max(best, L)
        if L >= n: hit[i:i+L] = [1]*L; i += L
        else: i += 1
    return sum(hit)/max(1, len(t)), best
def report():
    dd = D(); S = {}
    for n in dd:
        v = [float(json.loads(f.read_text())['p']) for f in (W/f'score/{n}_{i}.json' for i in range(K)) if f.exists()]
        if v: S[n] = st.mean(v)
    R = []
    for p, k in PAIRS.items():
        real = {'실제': realscore(p)}; paperT = paper(SETS[k]); rt = b.T(k); g = {m: [S[n] for n in S if n.startswith(f'e{E}_{p}_{m}_')] for m in ('새로', '옮겨')}
        print(f'## {p}: 실제 {real["실제"]:.1f}'); print('  실제 기출이 논문과 겹치는 비율 %.0f%% (최장 %d자)' % (100*cover(rt, paperT)[0], cover(rt, paperT)[1]))
        for m in ('새로', '옮겨'):
            N = [n for n in S if n.startswith(f'e{E}_{p}_{m}_')]; T = [b.T(n) if (b.W/f'norm/{n}.txt').exists() else dd[n].read_text() for n in N]
            print(f'  {m}: 점수 {[round(S[n]) for n in N]} 평균 {st.mean(g[m]):.1f} | 길이 {[z(t) for t in T]} | 논문과 겹침 {[round(100*cover(t, paperT)[0]) for t in T]}% | 실제와 겹침 {[round(100*cover(t, rt)[0]) for t in T]}% 최장 {[cover(t, rt)[1] for t in T]}자')
        if all(g.values()):
            a, e = st.mean(g['새로']), st.mean(g['옮겨']); r = (e-a)/(real['실제']-a); R.append((e-a, r)); print(f'  옮겨 − 새로 {e-a:+.1f}, 회복 {r:.0%}, 옮겨 평균이 69 이상: {e >= 69}')
    if len(R) == 2:
        m = st.mean(r for _, r in R); print('판정:', '채택' if all(d > 0 for d, _ in R) and m >= 1/3 else '채택하지 않음' if not all(d > 0 for d, _ in R) or m < 1/6 else '일부 효과', f'(회복 평균 {m:.0%})')
    json.dump(S, open(W/f'edit{E}.json', 'w'), ensure_ascii=False)
if c == 'cut':  # 임시정부 여섯 벌의 끝 문단(재료 결함)만 지우고 다시 매긴다
    (W/'cut').mkdir(exist_ok=True); N = [n for n in D() if '_gov_' in n]; T = {n: '\n'.join([x for x in b.T(n).split('\n') if x.strip()][:-1]) for n in N}
    Z = b.run(lambda a: (a[0], b.call(W/f'cut/{a[0]}_{a[1]}.json', P+T[a[0]], b.J, lambda y: 0 <= float(y['p']) <= 100)), [(n, i) for n in N for i in range(K)]); G = {}
    for n, y in Z: G.setdefault(n, []).append(float(y['p']))
    S0 = json.load(open(W/'edit87.json')); real = realscore('gov'); m = {k: [st.mean(G[n]) for n in N if f'_{k}_' in n] for k in ('새로', '옮겨')}
    for k in m: print('끝 문단 지움', k, [round(x) for x in m[k]], '평균', round(st.mean(m[k]), 1), '| 지우기 전', [round(S0[n]) for n in N if f'_{k}_' in n])
    a, e = st.mean(m['새로']), st.mean(m['옮겨']); print(f'옮겨 − 새로 {e-a:+.1f}, 회복 {(e-a)/(real-a):.0%}'); json.dump({n: st.mean(v) for n, v in G.items()}, open(W/'cut.json', 'w'), ensure_ascii=False)
    for n in N[-3:]: print('  ', n, json.loads((W/f'cut/{n}_0.json').read_text())['why'][:170])
    sys.exit()
if c == 'all':  # 일곱 세트 판정(edit88_PREREG)
    G = {'def': '논증', 'gram': '논증', 'eq': '논증', 'lef': '논증', 'gov': '서술', 'ken': '서술', 'rom': '서술'}; A = json.load(open(b.R/'edit87/edit87.json')); C = json.load(open(b.R/'edit87/cut.json')); B = json.load(open(b.R/'edit88/edit88.json')); rows = []
    for p in G:
        S = {**A, **C} if p == 'gov' else A if p == 'def' else B; e = 'e87' if p in ('def', 'gov') else 'e88'; v = {m: [S[n] for n in sorted(S) if n.startswith(f'{e}_{p}_{m}_')] for m in ('새로', '옮겨')}
        R = json.load(open(b.R/f'swap86/{p}.json'))['실제'] if p in ('def', 'gov') else st.mean(float(json.loads(g.read_text())['p']) for g in (b.R/'edit88/score').glob(f'real_{p}_*.json'))
        a, z = st.mean(v['새로']), st.mean(v['옮겨']); d = z-a; rows.append((p, G[p], R, a, z, d, v)); print(f'{p:5} {G[p]} 실제 {R:.1f} | 새로 {[round(x) for x in v["새로"]]} {a:.1f} | 옮겨 {[round(x) for x in v["옮겨"]]} {z:.1f} | d {d:+.1f} 회복 {d/(R-a):.0%} |', '듣는다' if d >= 10 else '해친다' if d <= -10 else '안 듣는다' if d < 5 else '애매')
    ds = [r[5] for r in rows]; rk = {i: k+1 for k, i in enumerate(sorted(range(7), key=lambda i: abs(ds[i])))}; w = sum(rk[i] for i in range(7) if ds[i] > 0); import itertools
    pv = st.mean(abs(sum(r*s for r, s in zip(range(1, 8), sg))) >= abs(2*w-28) for sg in itertools.product((1, -1), repeat=7)); hear = lambda g: sum(r[5] >= 10 for r in rows if r[1] == g)
    print(f'd 평균 {st.mean(ds):+.1f}, 양수 {sum(x > 0 for x in ds)}/7, 부호 순위 검정 p {pv:.3f} | 듣는 세트: 논증 {hear("논증")}/4, 서술 {hear("서술")}/3 | 옮겨 쓴 21편 가운데 69 이상 {sum(x >= 69 for r in rows for x in r[6]["옮겨"])}, 새로 쓴 21편 가운데 {sum(x >= 69 for r in rows for x in r[6]["새로"])}')
    print('판정:', '모든 글에 채택' if hear('논증')+hear('서술') >= 5 and min(ds) > -10 else '갈래에 따라 채택(논증 글에만)' if hear('논증') == 4 and hear('서술') <= 1 else '채택하지 않음'); sys.exit()
if c == 'run':
    print('메모', [(p, [len(x) for x in y['paras']]) for p, y in b.run(memo, list(PAIRS))]); print('논문 조각 글자', {p: len(src(p)) for p in PAIRS})
    print('쓰기 실패', [a[:3] for a in b.run(write, JOBS) if not a[3]]); dd = D(); o = b.raw
    b.raw = lambda n: o(n) if n not in dd else '\n'.join(' '.join(x.split()) for x in re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', dd[n].read_text()).translate(str.maketrans('“”‘’', '""\'\'')).split('\n') if x.strip())
    print('손질 실패', [n for n, i in b.run(b.norm, list(dd)) if i is None]); S = [n for n in dd if (b.W/f'norm/{n}.txt').exists()]
    Z = b.run(lambda a: (a, b.call(W/f'score/{a[0]}_{a[1]}.json', P+b.T(a[0]), b.J, lambda y: 0 <= float(y['p']) <= 100)), [(n, i) for n in S for i in range(K)]); print('채점 빠짐', [a for a, y in Z if not y])
    if E != '87':
        Z = b.run(lambda a: (a, b.call(W/f'score/real_{a[0]}_{a[1]}.json', P+b.T(PAIRS[a[0]]), b.J, lambda y: 0 <= float(y['p']) <= 100)), [(p, i) for p in PAIRS for i in range(5)]); print('실제 채점 빠짐', [a for a, y in Z if not y])
        print('외웠는지(겹침 글자, 답한 학년도)', [(n, l, y) for n, _, l, y in b.run(b.mem, [(k, b.J) for k in PAIRS.values()])])
report()
