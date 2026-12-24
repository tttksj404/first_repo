"""edit87: 논문 문장에서 출발해 지우고 합치기만 하는 쓰기가 문장 층의 손실을 되찾는지 잰다. edit87.py run|report  기준은 docs/leet/experiments/edit87_PREREG.md"""
import sys, os, re, json, statistics as st
from pathlib import Path
c = sys.argv[1] if len(sys.argv) > 1 else 'report'; sys.argv = [sys.argv[0], 'x', '10']; sys.path.insert(0, str(Path(__file__).resolve().parent))
import base82 as b
os.chdir(b.R); sys.path.insert(0, 'orig52')
from pick77 import SETS, chunks, paper, used, lab
W = b.R/'edit87'; [(W/d).mkdir(parents=True, exist_ok=True) for d in ('w', 'psg', 'score')]; MD = 'claude-opus-5-5'; K = 4
PAIRS = {'def': 'R2017_33-35', 'gov': 'R2026_28-30'}; JOBS = [(p, m, i) for p in PAIRS for m in ('새로', '옮겨') for i in (1, 2, 3)]; z = lambda t: len(b.sq(t))
P = eval(re.search(r"^P = ('.*')$", (Path(__file__).resolve().parent/'solo83.py').read_text(), re.M)[1])
HEAD = '너는 LEET 언어이해 출제위원이다. 아래 메모의 내용으로 지문을 쓴다. [논문 조각]은 메모의 내용이 나온 원문이다. 메모의 내용을 모두 담고 더하지 않는다. 메모의 차례와 문단을 지킨다. 공백 빼고 %d자 안팎. 도구를 쓰지 않는다. 기억하는 글이 있어도 가져오지 않는다.\n'
EDIT = ('- 문장을 새로 짓지 않는다. 메모마다 그 내용이 나온 논문 문장을 찾아 그 문장에서 출발한다.\n- 할 수 있는 일은 넷뿐이다: 필요 없는 말 지우기, 이웃한 문장 합치기, 용어를 하나로 맞추기, 문장 끝과 이음말을 글에 맞게 고치기. 논문의 낱말과 말차례는 되도록 그대로 둔다.\n'
        '- 매끄럽게 다듬거나 문장 길이와 꼴을 고르게 맞추지 않는다. 논문 문장이 투박하면 투박한 대로 둔다.\n- 논문에 해당하는 문장이 없는 메모만 새로 쓴다.\n- 각주 번호와 인용 표시, 뜻을 아는 데 필요 없는 한자·원어 병기는 지운다.\n')
def ask(f, q, ok, eff='high'):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        try: y = lab.extract_obj(lab.run_coder(q, MD, lite=True, effort=eff, once=True)); assert ok(y); f.write_text(json.dumps(y, ensure_ascii=False)); return y
        except Exception as e: print('다시', f.name, type(e).__name__, flush=True)
def memo(p): return p, ask(W/f'w/{p}_memo.json', '아래 글을 명제 목록으로 푼다. 도구를 쓰지 않는다. 글의 문장을 옮기지 않고 뜻만 짧은 메모로 적는다. 빠뜨리지 않고 차례와 문단 번호를 지킨다. JSON만: {"paras":[["메모","메모"]]}\n\n'+b.T(PAIRS[p]).replace('\n', '\n\n'), lambda y: len(y['paras']) >= 4)
def src(p): k = PAIRS[p]; C = chunks(paper(SETS[k])); return '\n…\n'.join(C[i] for i in used(k))
def write(a):
    p, m, i = a; M = json.loads((W/f'w/{p}_memo.json').read_text())['paras']
    q = HEAD % z(b.T(PAIRS[p]))+(EDIT if m == '옮겨' else '')+'JSON만: {"passage":"문단은 \\n\\n"}\n\n[메모]\n'+json.dumps(M, ensure_ascii=False)+'\n\n[논문 조각]\n'+src(p)
    y = ask(W/f'w/{p}_{m}_{i}.json', q, lambda y: z(y['passage']) >= 900)
    if y: (W/f'psg/{p}_{m}_{i}.txt').write_text(y['passage'].strip())
    return p, m, i, bool(y)
D = lambda: {'e87_'+f.stem: f for f in sorted((W/'psg').glob('*.txt'))}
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
        real = json.load(open(b.R/f'swap86/{p}.json')); paperT = paper(SETS[k]); rt = b.T(k); g = {m: [S[n] for n in S if n.startswith(f'e87_{p}_{m}_')] for m in ('새로', '옮겨')}
        print(f'## {p}: 실제 {real["실제"]:.1f}, 앞선 모델 글(C) {real["모델"]:.1f}'); print('  실제 기출이 논문과 겹치는 비율 %.0f%% (최장 %d자)' % (100*cover(rt, paperT)[0], cover(rt, paperT)[1]))
        for m in ('새로', '옮겨'):
            N = [n for n in S if n.startswith(f'e87_{p}_{m}_')]; T = [b.T(n) if (b.W/f'norm/{n}.txt').exists() else dd[n].read_text() for n in N]
            print(f'  {m}: 점수 {[round(S[n]) for n in N]} 평균 {st.mean(g[m]):.1f} | 길이 {[z(t) for t in T]} | 논문과 겹침 {[round(100*cover(t, paperT)[0]) for t in T]}% | 실제와 겹침 {[round(100*cover(t, rt)[0]) for t in T]}% 최장 {[cover(t, rt)[1] for t in T]}자')
        if all(g.values()):
            a, e = st.mean(g['새로']), st.mean(g['옮겨']); r = (e-a)/(real['실제']-a); R.append((e-a, r)); print(f'  옮겨 − 새로 {e-a:+.1f}, 회복 {r:.0%}, 옮겨 평균이 69 이상: {e >= 69}')
    if len(R) == 2:
        m = st.mean(r for _, r in R); print('판정:', '채택' if all(d > 0 for d, _ in R) and m >= 1/3 else '채택하지 않음' if not all(d > 0 for d, _ in R) or m < 1/6 else '일부 효과', f'(회복 평균 {m:.0%})')
    json.dump(S, open(W/'edit87.json', 'w'), ensure_ascii=False)
if c == 'cut':  # 임시정부 여섯 벌의 끝 문단(재료 결함)만 지우고 다시 매긴다
    (W/'cut').mkdir(exist_ok=True); N = [n for n in D() if '_gov_' in n]; T = {n: '\n'.join([x for x in b.T(n).split('\n') if x.strip()][:-1]) for n in N}
    Z = b.run(lambda a: (a[0], b.call(W/f'cut/{a[0]}_{a[1]}.json', P+T[a[0]], b.J, lambda y: 0 <= float(y['p']) <= 100)), [(n, i) for n in N for i in range(K)]); G = {}
    for n, y in Z: G.setdefault(n, []).append(float(y['p']))
    S0 = json.load(open(W/'edit87.json')); real = json.load(open(b.R/'swap86/gov.json'))['실제']; m = {k: [st.mean(G[n]) for n in N if f'_{k}_' in n] for k in ('새로', '옮겨')}
    for k in m: print('끝 문단 지움', k, [round(x) for x in m[k]], '평균', round(st.mean(m[k]), 1), '| 지우기 전', [round(S0[n]) for n in N if f'_{k}_' in n])
    a, e = st.mean(m['새로']), st.mean(m['옮겨']); print(f'옮겨 − 새로 {e-a:+.1f}, 회복 {(e-a)/(real-a):.0%}'); json.dump({n: st.mean(v) for n, v in G.items()}, open(W/'cut.json', 'w'), ensure_ascii=False)
    for n in N[-3:]: print('  ', n, json.loads((W/f'cut/{n}_0.json').read_text())['why'][:170])
    sys.exit()
if c == 'run':
    print('메모', [(p, [len(x) for x in y['paras']]) for p, y in b.run(memo, list(PAIRS))]); print('논문 조각 글자', {p: len(src(p)) for p in PAIRS})
    print('쓰기 실패', [a[:3] for a in b.run(write, JOBS) if not a[3]]); dd = D(); o = b.raw
    b.raw = lambda n: o(n) if n not in dd else '\n'.join(' '.join(x.split()) for x in re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', dd[n].read_text()).translate(str.maketrans('“”‘’', '""\'\'')).split('\n') if x.strip())
    print('손질 실패', [n for n, i in b.run(b.norm, list(dd)) if i is None]); S = [n for n in dd if (b.W/f'norm/{n}.txt').exists()]
    Z = b.run(lambda a: (a, b.call(W/f'score/{a[0]}_{a[1]}.json', P+b.T(a[0]), b.J, lambda y: 0 <= float(y['p']) <= 100)), [(n, i) for n in S for i in range(K)]); print('채점 빠짐', [a for a, y in Z if not y])
report()
