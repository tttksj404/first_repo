"""compare84: 같은 논문 세 편을 예전 방식(pair32)과 최근 방식(pick77)으로 세 벌씩 써서 한 편씩 매기는 점수로 견준다.
  compare84.py old|new   지문을 쓴다(서로 다른 프로세스로 함께 돌려도 된다)
  compare84.py judge     손질 → 채점 → 판정
기준과 실행 조건은 docs/leet/experiments/solo83_PREREG.md"""
import sys, os, re, json, time, threading, subprocess, statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
c = sys.argv[1] if len(sys.argv) > 1 else ''; sys.argv = sys.argv[:1]
HM = Path.home(); C = HM/'.cache/leet_work'; W = C/'compare84'; (W/'psg').mkdir(parents=True, exist_ok=True); os.chdir(C)
PAPERS = {'def': ('FI001992173', 'law', 'R2017_33-35'), 'gov': ('FI002282365', 'humanities', 'R2026_28-30'), 'lef': ('FI002088647', 'humanities', 'R2021_13-15')}
MD = 'claude-opus-5-5'; full = lambda p: (C/f'orig52/full/{PAPERS[p][0]}.txt').read_text(errors='ignore'); JOBS = [(p, i) for p in PAPERS for i in (1, 2, 3)]
def limit(n):  # 동시에 뜨는 claude 프로세스 수를 묶는다
    s = threading.Semaphore(n); f = subprocess.run
    def g(*a, **k):
        with s: return f(*a, **k)
    subprocess.run = g
def old():
    limit(12); sys.path[:0] = [str(HM/'first_repo/scripts'), str(C/'pair32')]
    import leet_passage_make as pm; pm.SKILL = HM/'first_repo/tools/leet/claude_commands/generate-leet.md'  # 실행 때는 같은 내용의 비공개 레포 사본(_ext)을 썼다
    import go32 as g
    g.H = W/'old'; (g.H/'js').mkdir(parents=True, exist_ok=True); key = lambda k: k.split('_')[0]
    g.y.src = lambda k: full(key(k)); g.y.fld = lambda k: PAPERS[key(k)][1]
    for *_, r in PAPERS.values(): g.w.POOL.pop(r)
    assert g.MD == MD and not {r for *_, r in PAPERS.values()} & set(g.w.POOL)
    def one(j):
        p, i = j; L = []
        for a in 'abc':
            k = f'{p}_{i}{a}'; m = g.H/'js'/f'{k}.json'
            for _ in range(3):
                if m.exists(): break
                try: m.write_text(json.dumps(g.make(k), ensure_ascii=False))
                except Exception as e: L.append(f'다시 {type(e).__name__} {str(e)[:80]}'); time.sleep(10)
            if not m.exists(): L.append('호출 실패'); continue
            x = json.loads(m.read_text()); L.append(f'{a}: {x[0]} {x[2]}')
            if x[0] == 0: (W/f'psg/old_{p}_{i}.txt').write_text(g.w.norm(x[1])); break
        print('old', p, i, (W/f'psg/old_{p}_{i}.txt').exists(), ' / '.join(L), flush=True)
    with ThreadPoolExecutor(9) as e: list(e.map(one, JOBS))
def new():
    limit(6); sys.path.insert(0, 'orig52')
    from pick77 import PR, SETS, EXS, Lb, lab, chunks, paper, used
    s = (C/'orig52/para70.py').read_text(); a = s.index("R='''")+5; R = s[a:s.index("'''\n", a)]; h, t = R[:R.index('- 물음:')], R[R.index('쓴다 (공백'):]
    P1 = '너는 LEET 언어이해 출제위원이다. 논문에서 지문 재료로 쓸 조각을 고른다. 도구를 쓰지 않는다. 이 논문으로 만든 시험 지문을 기억해도 고려하지 않는다.\n'+PR+'\n조각 15~20개. 같은 물음에 이어지는 조각끼리 고른다. JSON만: {"line":"지문의 줄기 한 문장","c":[조각번호]}\n\n'
    exp = lambda k: '[원문 조각]\n'+'\n…\n'.join(chunks(paper(SETS[k]))[i] for i in used(k))[:11000]+'\n\n[실제 지문]\n'+Lb.LIB[k]['text']
    def ask(f, q, ok):
        if f.exists(): return json.loads(f.read_text())
        for _ in range(3):
            try: y = lab.extract_obj(lab.run_coder(q, MD, lite=True, effort='medium', once=True)); assert ok(y); f.write_text(json.dumps(y, ensure_ascii=False)); return y
            except Exception as e: print('다시', f.name, type(e).__name__, flush=True)
    (W/'new').mkdir(exist_ok=True)
    def one(j):
        p, i = j; K = PAPERS[p][2]; X = chunks(paper([f'orig52/full/{PAPERS[p][0]}.txt'])); assert K not in EXS[K]
        y = ask(W/f'new/{p}_{i}_pick.json', P1+'\n\n'.join(f'[{n}] {x}' for n, x in enumerate(X)), lambda y: y['line'] and len(y['c']) >= 10); ids = sorted({int(n) for n in y['c'] if 0 <= int(n) < len(X)})
        q = h+PR+f"\n- 줄기: {y['line']}\n- 문장의 절반 남짓은 원문 한 곳을 자기 말로 옮기거나 줄여 만들고, 첫 문단은 떨어진 내용을 묶고 전제를 풀어 연다.\n"+t+''.join(f'\n\n<짝 {n}>\n{exp(x)}\n</짝 {n}>' for n, x in enumerate(EXS[K], 1))+'\n\n<새 원문 조각>\n'+'\n…\n'.join(X[n] for n in ids)+'\n</새 원문 조각>'
        z = ask(W/f'new/{p}_{i}.json', q, lambda y: len(re.sub(r'\s', '', y['passage'])) >= 1100)
        if z: (W/f'psg/new_{p}_{i}.txt').write_text(z['passage'].strip())
        print('new', p, i, bool(z), '조각', len(ids), y['line'][:60], flush=True)
    with ThreadPoolExecutor(9) as e: list(e.map(one, JOBS))
def judge():
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import base82 as b
    D = {'c84_'+f.stem: f for f in sorted((W/'psg').glob('*.txt'))}; o = b.raw; (W/'score').mkdir(exist_ok=True)
    def raw(n):  # solo83과 같은 정리
        if n not in D: return o(n)
        x = re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', D[n].read_text()).translate(str.maketrans('“”‘’', '""\'\'')); return '\n'.join(' '.join(p.split()) for p in x.split('\n') if p.strip())
    b.raw = raw; print('손질 실패', [n for n, i in b.run(b.norm, list(D)) if i is None])
    src = (Path(__file__).resolve().parent/'solo83.py').read_text(); P = eval(re.search(r"^P = ('.*')$", src, re.M)[1]); S = [n for n in D if (b.W/f'norm/{n}.txt').exists()]
    G = {n: [] for n in S}; [G[n].append(float(y['p'])) for n, y in b.run(lambda a: (a[0], b.call(W/f'score/{a[0]}_{a[1]}.json', P+b.T(a[0]), b.J, lambda y: 0 <= float(y['p']) <= 100)), [(n, i) for n in S for i in range(4)]) if y]
    print('4회 미만', {n: len(v) for n, v in G.items() if len(v) < 4}); m = {n: st.mean(v) for n, v in G.items() if v}; d = []; A = {'old': [], 'new': []}
    for p, (_, _, k) in PAPERS.items():
        g = {a: [m[n] for n in m if n.startswith(f'c84_{a}_{p}_')] for a in A}; [A[a].extend(v) for a, v in g.items()]
        lap = {a: [b.lcs(b.T(n), b.L[k]['text']) for n in m if n.startswith(f'c84_{a}_{p}_')] for a in A}
        if all(g.values()): d.append(st.mean(g['old'])-st.mean(g['new']))
        print(p, {a: [round(x) for x in v] for a, v in g.items()}, '예전-최근', round(d[-1], 1) if all(g.values()) else None, '기출과 최장 겹침', lap)
    print({a: (len(v), round(st.mean(v), 1)) for a, v in A.items() if v}, '논문별 차이 평균', round(st.mean(d), 1) if d else None)
    print('판정', '판정 못 함(빠진 칸)' if len(d) < 3 else ('예전 방식' if d[0] > 0 else '최근 방식') if (all(x > 0 for x in d) or all(x < 0 for x in d)) and abs(st.mean(d)) >= 10 else '우열 없음')
    json.dump(m, open(W/'compare84.json', 'w'))
{'old': old, 'new': new, 'judge': judge}.get(c, lambda: print(__doc__))()
