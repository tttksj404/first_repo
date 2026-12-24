"""check89: 문항이 '닫혀 있는가'를 선지 하나씩 따로 판정해 본다. make89 등록 기준 밖의 추가 검사다. check89.py real|ours|blind|weak|fact|report
근거: docs/leet/STUDY89.md 2절 마 7(출제 쪽 첫 목표는 닫힌 문항), 사(정답표 없이 선지별 판정, 사실 대조).
기준선: 2027 실제 기출 30문항에 같은 판정을 돌려 이 검사가 진짜를 얼마나 '닫혔다'고 보는지부터 잰다."""
import sys, re, json
from pathlib import Path
c = sys.argv[1] if len(sys.argv) > 1 else 'report'; sys.argv = [sys.argv[0], 'x', '8']; sys.path.insert(0, str(Path(__file__).resolve().parent))
import base82 as b
from base82 import lab
M = b.R/'make89'; C = b.R/'check89'; C.mkdir(exist_ok=True); K = 2
PAPERS = {'def': 'FI001992173', 'gov': 'FI002282365', 'lef': 'FI002088647'}
JUDGE = ('다음은 법학적성시험 언어이해 지문과 문항 하나다. 정답을 고르지 않는다. 진술을 하나씩 따로 판정한다.\n'
         '- 선지가 다섯 문장이면 ①~⑤를 차례로 판정한다. 선지가 ㄱ, ㄴ, ㄷ의 조합이면 <보기>의 ㄱ, ㄴ, ㄷ(ㄹ) 진술을 차례로 판정한다.\n'
         '- 지문과 <보기>만 근거로, 발문이 정한 대상과 관점에서 그 진술이 성립하면 T, 지문과 어긋나면 F, 지문만으로는 가릴 수 없으면 U.\n'
         '- 진술마다 판정의 근거가 된 지문 문장의 첫 12자를 적는다. 근거 문장을 댈 수 없으면 빈 문자열.\n'
         '도구를 쓰지 않는다. JSON만: {"v":["T","F","U" 가운데 하나씩],"src":["..."]}\n\n')
FACT = ('아래 [논문]을 줄여 쓴 [지문]이 있다. 지문에서 사실을 말하는 대목(연도, 이름, 기관, 수치, 누가 무엇을 했다, 무엇 때문에 무엇이 일어났다)을 하나씩 논문과 대조한다.\n'
        '논문과 어긋나는 것은 "어긋남", 논문에 없는데 지문이 사실로 적은 것은 "논문에 없음"으로 적는다. 표현만 바꾼 것, 논문 내용에서 바로 따라 나오는 것은 적지 않는다.\n'
        '도구를 쓰지 않는다. JSON만: {"bad":[{"s":"지문의 해당 대목","kind":"어긋남 또는 논문에 없음","why":"한 줄"}]}\n\n')
NEG = re.compile(r'않은|않는|없는 것|틀린|거리가 먼'); COMBO = re.compile(r'^[①-⑤]?\s*[ㄱㄴㄷㄹ,\s]+$'); strip = lambda o: re.sub(r'^[①-⑤]\s*', '', o).strip(); num = lambda v: '①②③④⑤'.index(v)+1 if v in list('①②③④⑤') else int(v)
def ask(f, q, ok, eff='medium', m=None):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        try: y = lab.extract_obj(lab.run_coder(q, m or b.J, lite=True, effort=eff, once=True)); assert ok(y); f.write_text(json.dumps(y, ensure_ascii=False)); return y
        except Exception as e: print('다시', f.name, type(e).__name__, flush=True)
def real():
    out = []
    for s in json.loads((b.R/'study89'/'verbal_2027.json').read_text())['sets']:
        for q in s['questions']: out.append((f'R27_{q["num"]:02d}', '\n'.join(s['paragraphs']), q['stem'], q.get('bogi') or '', q['choices'], None))
    return out
def ours():
    out = []
    for f in sorted((M/'w').glob('*_items.json')):
        t = f.name[:-11]; psg = (M/'psg'/f'{t}.txt').read_text()
        for n, x in enumerate(json.loads(f.read_text())['items'], 1): out.append((f'{t}_{n}', psg, x['stem'], x.get('view') or '', x['opts'], int(x['ans'])))
    return out
def text(it): return '[지문]\n'+it[1]+'\n\n[문항]\n'+it[2]+'\n'+(f'<보기>\n{it[3]}\n' if it[3] else '')+'\n'.join(f'{"①②③④⑤"[k]} {strip(o)}' for k, o in enumerate(it[4]))
def judge(a): it, r = a; return a, ask(C/f'{it[0]}_j{r}.json', JUDGE+text(it), lambda y: 3 <= len(y['v']) <= 5 and set(y['v']) <= set('TFU'))
def verdict(it, v):
    """판정 한 번에서 '하나로 정해지는 답'을 돌려준다. 정해지지 않으면 0."""
    if all(COMBO.match(o.strip()) for o in it[4]):
        if 'U' in v: return 0
        T = {'ㄱㄴㄷㄹ'[k] for k, x in enumerate(v) if x == 'T'}; hit = [k+1 for k, o in enumerate(it[4]) if set(re.findall('[ㄱㄴㄷㄹ]', o)) == T]
        return hit[0] if len(hit) == 1 else 0
    if len(v) != 5: return 0
    odd = [k+1 for k, x in enumerate(v) if (x != 'T' if NEG.search(it[2]) else x == 'T')]
    return odd[0] if len(odd) == 1 else 0
def table(I, name):
    rows = []
    for it in I:
        V = [json.loads(p.read_text())['v'] for p in sorted(C.glob(f'{it[0]}_j*.json'))]
        if len(V) < K: continue
        g = [verdict(it, v) for v in V]; closed = g[0] > 0 and len(set(g)) == 1
        rows.append(dict(id=it[0], closed=closed, pick=g, key=it[5], match=(closed and g[0] == it[5]) if it[5] else None, src=sum(1 for p in sorted(C.glob(f'{it[0]}_j*.json')) for s in json.loads(p.read_text()).get('src', []) if not s)))
    n = len(rows); cl = sum(r['closed'] for r in rows)
    print(f'{name}: 판정 {n}문항, 두 번 모두 답이 하나로 정해짐 {cl}/{n}' + (f', 그 답이 정답표와 같음 {sum(bool(r["match"]) for r in rows)}/{n}' if n and rows[0]['key'] else ''))
    print('  정해지지 않은 문항:', [(r['id'], r['pick']) for r in rows if not r['closed']][:30])
    if n and rows[0]['key']: print('  정해졌지만 정답표와 다른 문항:', [(r['id'], r['pick'], r['key']) for r in rows if r['closed'] and not r['match']])
    return rows
def fact(t):
    p = t.split('_')[0]; q = FACT+'[논문]\n'+(b.R/'orig52'/'full'/f'{PAPERS[p]}.txt').read_text()+'\n\n[지문]\n'+(M/'psg'/f'{t}.txt').read_text()
    return t, ask(C/f'{t}_fact.json', q, lambda y: isinstance(y['bad'], list), 'high')
if c in ('real', 'ours'):
    I = real() if c == 'real' else ours(); print('빠짐', [a[0][0] for a, y in b.run(judge, [(it, r) for it in I for r in range(K)]) if not y])
BLIND = '다음은 법학적성시험 언어이해 문항이다. 지문은 주지 않는다. 문항과 선지만 보고 가장 그럴듯한 답을 고른다. 도구를 쓰지 않는다. JSON만: {"a":[답 셋]}\n\n'
def rsets():
    I = real(); return [I[k:k+3] for k in range(0, 30, 3)]
def blind(a):
    S, r = a; t = ''.join(f'{n}. {it[2]}\n'+(f'<보기>\n{it[3]}\n' if it[3] else '')+'\n'.join(f'{"①②③④⑤"[k]} {strip(o)}' for k, o in enumerate(it[4]))+'\n\n' for n, it in enumerate(S, 1))
    return a, ask(C/f'{S[0][0]}_b{r}.json', BLIND+t, lambda y: len(y['a']) == 3)
WK = 'claude-haiku-5-5'  # 심판 모델은 실제 기출도 지문 없이 90%를 맞혀 가르지 못한다. 약한 풀이자로 다시 잰다(풀이만, 심판 아님).
def osets():
    I = ours(); return [I[k:k+3] for k in range(0, len(I), 3)]
def sheet3(S): return ''.join(f'{n}. {it[2]}\n'+(f'<보기>\n{it[3]}\n' if it[3] else '')+'\n'.join(f'{"①②③④⑤"[k]} {strip(o)}' for k, o in enumerate(it[4]))+'\n\n' for n, it in enumerate(S, 1))
def weak(a): S, r, psg = a; return a, ask(C/f'{S[0][0]}_w{"p" if psg else "b"}{r}.json', (BLIND if not psg else '다음은 법학적성시험 언어이해 지문과 문항이다. 지문만을 근거로 푼다. 도구를 쓰지 않는다. JSON만: {"a":[답 셋]}\n\n[지문]\n'+S[0][1]+'\n\n')+sheet3(S), lambda y: len(y['a']) == 3, 'low', WK)
if c == 'weak': print('빠짐', [a[0][0][0] for a, y in b.run(weak, [(S, r, g) for S in rsets()+osets() for r in range(3) for g in (0, 1)]) if not y])
if c == 'blind': print('빠짐', [a[0][0][0] for a, y in b.run(blind, [(S, r) for S in rsets() for r in range(3)]) if not y])
if c == 'fact': print('빠짐', [t for t, y in b.run(fact, [f.stem for f in sorted((M/'psg').glob('*.txt'))]) if not y])
if c == 'report':
    R = table(real(), '2027 실제 기출'); O = table(ours(), 'make89')
    for f in sorted(C.glob('*_fact.json')):
        B = json.loads(f.read_text())['bad']; print(f.name[:-10], '어긋남', sum(x['kind'].startswith('어긋') for x in B), '논문에 없음', sum(not x['kind'].startswith('어긋') for x in B), [x['s'][:28] for x in B if x['kind'].startswith('어긋')][:3])
    key = {r['id']: r['pick'][0] for r in R if r['closed']}; hit = tot = 0; per = []
    for S in rsets():
        A = [json.loads(p.read_text())['a'] for p in sorted(C.glob(f'{S[0][0]}_b*.json'))]; h = sum(num(a[n]) == key.get(it[0]) for a in A for n, it in enumerate(S)); hit += h; tot += 3*len(A); per.append(h)
    if tot: print(f'2027 실제 기출을 지문 없이 풀기: {hit}/{tot} = {hit/tot:.0%} (정답은 위 판정으로 정해진 답을 씀) 세트별 {per}')
    okey = {r['id']: r['key'] for r in O}
    for nm, SS, kk in (('2027 실제', rsets(), key), ('make89', osets(), okey)):
        for g, lab_ in (('b', '지문 없이'), ('p', '지문 주고')):
            A = [(S, json.loads(p.read_text())['a']) for S in SS for p in sorted(C.glob(f'{S[0][0]}_w{g}*.json'))]; h = sum(num(a[n]) == kk.get(it[0]) for S, a in A for n, it in enumerate(S))
            if A: print(f'약한 풀이자 {nm} {lab_}: {h}/{3*len(A)} = {h/(3*len(A)):.0%}')
    I = ours(); L = [max(range(5), key=lambda k: len(strip(it[4][k])))+1 == it[5] for it in I if not COMBO.match(it[4][0].strip())]
    if L: print(f'make89 정답이 가장 긴 선지인 문항 {sum(L)}/{len(L)} (고르게 나오면 5분의 1)')
    (C/'check89.json').write_text(json.dumps(dict(real=R, ours=O), ensure_ascii=False, indent=1))
