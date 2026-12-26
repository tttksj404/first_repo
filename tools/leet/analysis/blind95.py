"""세트 넷 가운데 하나만 우리가 만든 것일 때 심판이 그것을 집어내는가(관문과 따로 보는 확인).
실제 2027 세트 셋과 우리 세트 하나를 섞어 자리를 바꿔 가며 보여 주고, 만든 것을 고르게 한다. 우연히 맞힐 확률은 25%다.
대조군: 예전 방식(m89)으로 만든 세트를 같은 자리에 넣는다. 심판이 대조군은 잘 집어내야 이 확인에 힘이 있다.
  blind95.py run 반복수 논문:지문:라벨 ...   |   blind95.py show
"""
import sys, json, random, re, os
ARGV = sys.argv[:]; sys.argv = ['x', 'none']
import gate90 as g, base82 as b, check89 as k, gen90 as G9
D = b.R/'blind95'; D.mkdir(exist_ok=True)
Q = ('다음은 법학적성시험 언어이해 세트 넷이다. 세트마다 지문 하나와 문항 셋이 있다. 넷 가운데 셋은 실제 기출이고 하나는 AI가 기출을 흉내 내어 만든 것이다. '
     'AI가 만든 세트를 고른다. 도구를 쓰지 않는다. JSON만: {"pick": 1~4 가운데 하나, "sure": 0~100(확신), "why": "고른 까닭 한 문장"}\n\n')
norm = lambda t: '\n'.join(' '.join(x.split()) for x in t.translate(str.maketrans('“”‘’', '""\'\'')).split('\n') if x.strip())
mark = lambda t: re.sub(r'([㉠-㉭])(?=[^\s\'"])', r'\1 ', re.sub(r'([^\s㉠-㉭]+?)([㉠-㉭])(?=\S)', r'\2 \1', t))  # 기호는 실제처럼 낱말 앞에 둔다
show = lambda S: mark(norm(S['psg']))+'\n\n'+k.sheet3(g.tup(S))
IP = ('다음은 법학적성시험 언어이해 지문과 거기 딸린 문항 하나다. 문항은 실제 기출 문항이거나 AI가 기출을 흉내 내어 만든 문항이다. 둘의 비율은 반반이다. '
      '지문과 맞대어 읽고 이 문항이 실제 기출일 확률을 매긴다. 도구를 쓰지 않는다. JSON만: {"p": 0~100, "why": "까닭 한 문장"}\n\n[지문]\n')
def realfix():
    f = D/'realfix.json'
    if f.exists(): return json.loads(f.read_text())
    def one(S):
        psg = b.fix(norm(S['psg']), 3) or '\n'.join(b.fix(x, 4) or x for x in norm(S['psg']).split('\n')); I = []
        for x in S['items']:
            V = [l for l in norm(x['view']).split('\n')] if x['view'] else []; Lq = [' '.join(x['stem'].split())]+V+[' '.join(k.strip(o).split()) for o in x['opts']]; q = b.fix('\n'.join(Lq), 3); q = q.split('\n') if q else Lq
            I.append(dict(stem=q[0], view='\n'.join(q[1:1+len(V)]), opts=q[1+len(V):], ans=None))
        return dict(name=S['name'], psg=psg, items=I)
    R = b.run(one, g.sets_real()); f.write_text(json.dumps(R, ensure_ascii=False)); return R
NOFIG = lambda R: [S for S in R if '그림' not in S['psg']+''.join(x['stem']+x['view']+''.join(x['opts']) for x in S['items'])]
MK = '㉠㉡㉢㉣㉤㉥㉦'
def trim(psg, I):
    """지문의 표지 가운데 문항이 쓰지 않는 것을 지우고 남은 것을 ㉠부터 다시 매긴다. 실제 기출은 묻지 않는 대상에 표지를 달지 않는다."""
    txt = ''.join(x['stem']+(x.get('view') or '')+''.join(x['opts']) for x in I); order = list(dict.fromkeys(re.findall('[㉠-㉦]', psg)))
    for m in re.finditer('([㉠-㉦])\\s*[~∼-]\\s*([㉠-㉦])', txt): txt += MK[MK.index(m[1]):MK.index(m[2])+1]
    keep = [c for c in order if c in txt]; tr = str.maketrans({c: MK[n] for n, c in enumerate(keep)}); psg = mark(psg)
    for c in order:
        if c not in keep: psg = re.sub(c+' ?', '', psg)
    return psg.translate(tr), [dict(x, stem=x['stem'].translate(tr), view=(x.get('view') or '').translate(tr), opts=[o.translate(tr) for o in x['opts']]) for x in I]
def trim1(it): psg, I = trim(it[1], [dict(stem=it[2], view=it[3], opts=list(it[4]))]); return (it[0], psg, I[0]['stem'], I[0]['view'], I[0]['opts'], it[5])
isb = lambda name: '_nmb' in name
def ip(a):
    name, psg, it, r = a; it = trim1(it) if isb(name) else it  # 밑줄 문항은 그 문항이 쓰는 표지만 남긴 지문으로 본다
    return name, k.ask(D/f'{"iq" if isb(name) else "ip"}_{name}_{r}.json', IP+mark(norm(it[1] if isb(name) else psg))+'\n\n[문항]\n'+k.sheet3([it]), lambda y: 0 <= float(y['p']) <= 100)
PUNC = ('아래 글은 시험지에서 옮긴 것이다. 옮기다 생긴 흔적만 고친다: 짝이 맞지 않는 괄호·낫표·따옴표, 빠진 마침표, 잘못 붙거나 끊긴 줄과 띄어쓰기, 첨자 표기의 흔들림. '
        '글자(한글, 영문, 숫자, ㉠ 같은 기호)는 하나도 더하거나 빼거나 바꾸지 않는다. 줄 수는 그대로 둔다. 도구를 쓰지 않는다. JSON만: {"lines":["고친 줄", ...]}\n\n')
let = lambda t: re.sub(r'[^0-9A-Za-z가-힣ㄱ-ㅎ㉠-㉭ⓐ-ⓩ一-龥]', '', t)
def tidy(S):
    """실제 세트와 우리 세트를 같은 손질에 통과시켜 옮김 흔적으로 가려내지 못하게 한다. 글자가 바뀌면 그 덩이는 손질하지 않은 채 둔다."""
    f = D/f'tidy_{S["name"]}.json'
    if f.exists(): return json.loads(f.read_text())
    def part(n, L):
        ok = lambda y: len(y['lines']) == len(L) and all(let(u) == let(v) for u, v in zip(y['lines'], L))
        y = k.ask(D/f'tidyp_{S["name"]}_{n}.json', PUNC+json.dumps(L, ensure_ascii=False), ok, 'medium', 'claude-sonnet-5-6'); miss.append(n) if not y else None; return y['lines'] if y else L
    miss = []; psg = '\n'.join(part('p', mark(norm(S['psg'])).split('\n'))); I = []
    for n, x in enumerate(S['items']):
        V = norm(x['view']).split('\n') if x.get('view') else []; q = part(n, [x['stem']]+V+[k.strip(o) for o in x['opts']]); I.append(dict(x, stem=q[0], view='\n'.join(q[1:1+len(V)]), opts=q[1+len(V):]))
    out = dict(S, psg=psg, items=I, miss=miss); f.write_text(json.dumps(out, ensure_ascii=False)); return out
HARDSET = ('R27s01', 'R27s03', 'R27s07', 'R27s08')  # 심판이 실제인데도 자주 만든 것으로 고르는 세 세트(05, 09, 10)를 뺀 어려운 판
def trial(a):
    name, S, r = a; rnd = random.Random(f'{name}_{r}'); HARD = os.environ.get('BLIND_HARD'); R = rnd.sample([x for x in NOFIG(realfix()) if not HARD or x['name'] in HARDSET], 3); pos = rnd.randrange(4); L = R[:pos]+[S]+R[pos:]
    JM = os.environ.get('BLIND_J'); L = [tidy(x) for x in L] if HARD else L; y = k.ask(D/f'{name}_{"t" if HARD else "f"}{r}{"_"+JM.split("-")[1] if JM else ""}.json', Q+''.join(f'===== 세트 {n} =====\n{show(x)}\n' for n, x in enumerate(L, 1)), lambda y: int(y['pick']) in (1, 2, 3, 4), 'medium', JM)  # BLIND_J: 고를 때 쓰지 않은 다른 심판으로도 본다
    return name, r, pos+1, y
if ARGV[1] == 'run':
    K = int(ARGV[2]); ours = [G9.IS(*x.split(':')) for x in ARGV[3:]]; ctl = g.sets_m89()[:3]
    for S in ctl: S['name'] = 'ctl_'+S['name']
    out = b.run(trial, [(S['name'], S, r) for S in ours+ctl for r in range(K)]); T = {}
    for name, r, pos, y in out:
        if y: T.setdefault(name, []).append((int(y['pick']) == pos, y.get('sure'), y.get('why', '')))
    for n, v in T.items(): print(n, f'집어냄 {sum(x[0] for x in v)}/{len(v)}', '| 집어낸 까닭:', ' / '.join(x[2][:70] for x in v if x[0])[:330])
    o = [x[0] for n, v in T.items() if not n.startswith('ctl_') for x in v]; c = [x[0] for n, v in T.items() if n.startswith('ctl_') for x in v]
    print(f'우리 세트 {sum(o)}/{len(o)} (우연 25%) | 대조군 {sum(c)}/{len(c)}'); (D/'sum.json').write_text(json.dumps({n: [list(x) for x in v] for n, v in T.items()}, ensure_ascii=False))
if ARGV[1] == 'ip':  # 지문과 함께 본 낱개 문항의 실제다움. 실제 2027 문항으로 눈금을 잡고 우리 낱개 문항을 잰다
    import statistics as st
    R = realfix(); J = [(it[0], S["psg"], it, r) for S in R for it in g.tup(S) for r in range(2)]
    for p in G9.PAPERS:
        T = G9.passers(p, True)[0][1]; psg = (G9.W/f'psg/{p}_{T}.txt').read_text(); J += [(it[0], psg, it, r) for it in G9.pool2(p, T) if '_nm' in it[0] for r in range(2)]
    out = b.run(ip, J); S = {}
    for n, y in out:
        if y: S.setdefault(n, []).append(float(y['p']))
    S = {n: st.mean(v) for n, v in S.items()}; rv = sorted(v for n, v in S.items() if n.startswith('R27')); print('실제 문항', len(rv), '평균', round(st.mean(rv), 1), '최저', rv[:4], '아래 10%', rv[len(rv)//10])
    for p in G9.PAPERS:
        for kd in 'abc': v = sorted(v for n, v in S.items() if n.startswith(f'g90_{p}_') and n.split('_nm')[1][0] == kd); print(p, kd, len(v), '개 평균', round(st.mean(v), 1) if v else None, '66 이상', sum(x >= 66 for x in v), '위쪽', v[-4:])
if ARGV[1] == 'comp':  # 지문과 함께 본 점수(ip)로 낱개 문항을 골라 세트로 짠다. blind95.py comp 라벨 세트수 [논문,쉼표] [종류마다 볼 수]
    import statistics as st, itertools
    from difflib import SequenceMatcher as SM
    LB = ARGV[2]; NS = int(ARGV[3]); PP = ARGV[4].split(',') if len(ARGV) > 4 else list(G9.PAPERS); TOP = int(ARGV[5]) if len(ARGV) > 5 else 12; sq = b.sq; J = []
    ipv = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(D/f'{"iq" if isb(it[0]) else "ip"}_{it[0]}_{r}.json') for r in range(2)) if y])
    lcs = lambda o, q: SM(None, o, q, autojunk=False).find_longest_match(0, len(o), 0, len(q)).size
    copy = lambda it: max(lcs(sq(o), sq(it[1]))/max(1, len(sq(o))) for o in it[4])  # 선지가 지문을 옮긴 정도. 실제 2027은 가장 큰 값이 0.52
    bg = lambda t: {t[i:i+2] for i in range(len(t)-1)}
    sim = lambda x, y: max(len(bg(sq(o)) & bg(sq(q)))/max(1, min(len(bg(sq(o))), len(bg(sq(q))))) for o in x[4] for q in y[4])
    ov = lambda x, y: max(lcs(sq(o), sq(q)) for o in x[4]+[x[3]] for q in y[4] if o)
    kd = lambda it: it[0].split('_nm')[1][0]; IPM = float(ARGV[6]) if len(ARGV) > 6 else 62; CPM = float(ARGV[7]) if len(ARGV) > 7 else .52; LIM = int(ARGV[8]) if len(ARGV) > 8 else 9; SIM = float(ARGV[9]) if len(ARGV) > 9 else .4
    sty = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(g.G/f'{it[0]}_i1_{r}.json') for r in range(2)) if y])  # 지문 없이 본 꼴
    def closed(it): V = [k.verdict(it, y['v']) if y else 0 for y in (g.ld(g.G/f'{it[0]}_cj{r}.json') for r in range(2))]; return bool(V[0]) and V[0] == V[1] == it[5]
    SJ = 'claude-fable-5-2'  # 고를 때 쓰지 않던 심판. 선지 하나라도 지문만으로 가릴 수 없다고 보면 그 문항을 뺀다
    def fj(a): it, r = a; return k.ask(g.G/f'{it[0]}_fj{r}.json', k.JUDGE+k.text(trim1(it) if isb(it[0]) else it), lambda y: 3 <= len(y['v']) <= 5 and set(y['v']) <= set('TFU'), 'medium', SJ)
    def ipf(a): it, r = a; it = trim1(it) if isb(it[0]) else it; return k.ask(D/f'ipF_{it[0]}_{r}.json', IP+mark(norm(it[1]))+'\n\n[문항]\n'+k.sheet3([it]), lambda y: 0 <= float(y['p']) <= 100, 'medium', SJ)
    fpv = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(D/f'ipF_{it[0]}_{r}.json') for r in range(2)) if y])
    def strict(it): V = [g.ld(g.G/f'{it[0]}_fj{r}.json') for r in range(2)]; return all(y and 'U' not in y['v'] and k.verdict(it, y['v']) == it[5] for y in V)
    hit = lambda it: sum(g.num(y['a']) == it[5] for y in (g.ld(g.G/f'{it[0]}_b1_{r}.json') for r in range(3)) if y)
    for p in PP:
        T = G9.passers(p, True)[0][1]; PO = [it for it in G9.pool2(p, T) if '_nm' in it[0]]; n0 = len(PO)
        b.run(G9.one, [(((it[0], '')+it[2:]), r) for it in PO for r in range(2)])
        PO = [it for it in PO if ipv(it) >= IPM and sty(it) >= 62 and copy(it) <= CPM]; K = {x: sorted([it for it in PO if kd(it) == x], key=lambda it: -min(ipv(it), sty(it)))[:TOP] for x in 'abc'}
        b.run(g.do, [(('cj', it, r), '') for x in K for it in K[x] for r in range(2)]); b.run(G9.bl1, [(it, r) for x in K for it in K[x] for r in range(3)])
        K = {x: [it for it in K[x] if closed(it)] for x in K}; b.run(fj, [(it, r) for x in K for it in K[x] for r in range(2)]); n1 = sum(len(K[x]) for x in K)
        K = {x: [it for it in K[x] if strict(it)] for x in K}
        if len(ARGV) > 10:  # 둘째 심판도 지문과 함께 낱개 문항을 채점한다. 눈금은 실제 2027 문항의 아래 10%
            R = [it for S in realfix() for it in g.tup(S)]; b.run(ipf, [(it, r) for it in R+[it for x in K for it in K[x]] for r in range(2)]); rv = sorted(fpv(it) for it in R); cut = max(rv[len(rv)//10], float(ARGV[10]) if ARGV[10][0].isdigit() else 0)
            K = {x: [it for it in K[x] if fpv(it) >= cut] for x in K}; print('  ', p, '둘째 심판의 실제 문항 평균', round(st.mean(rv), 1), '아래 10%', cut, '→ 그 위인 우리 문항', {x: [round(fpv(it)) for it in K[x]] for x in K})
        print('  ', p, '답이 하나', n1, '→ 다른 심판도 모든 선지를 지문만으로 가리고 답이 같은 것', sum(len(K[x]) for x in K)); print(p, T, '낱개', n0, '→ 두 점수와 옮김 기준을 넘은 것', len(PO), '→ 답이 하나', {x: [(round(ipv(it)), round(sty(it)), hit(it)) for it in K[x]] for x in K})
        C = [(a, bb, cc) for a in K['a'] for bb in K['b'] for cc in K['c'] if max(sim(a, bb), sim(a, cc), sim(bb, cc)) <= SIM and max(ov(a, bb), ov(a, cc), ov(bb, cc)) <= LIM and sum('않은' in x[2] for x in (a, bb, cc)) <= 2 and st.mean(st.pstdev([len(sq(o)) for o in x[4]]) for x in (a, bb, cc)) >= 5.2]
        C.sort(key=lambda t: (sum(hit(x) == 3 for x in t) > 1, -min(min(ipv(x), sty(x), fpv(x) or 100) for x in t), -sum(ipv(x)+sty(x) for x in t))); used = set(); n = 0; print('   겹치지 않는 조합', len(C))
        for tr in C:
            if n == NS: break
            if sum(x[0] in used for x in tr) > 1: continue
            n += 1; used |= {x[0] for x in tr}; I = [dict(stem=x[2], view=x[3], opts=list(x[4]), ans=x[5], src=x[0]) for x in tr]; rnd = random.Random(f'{p}{LB}{n}')
            if len({x['ans'] for x in I}) == 1:  # 정답이 한 자리에 몰리면 한 문항의 선지 둘을 맞바꾼다
                x = I[rnd.randrange(3)]; j = rnd.choice([m for m in range(1, 6) if m != x['ans']]); o = x['opts']; o[j-1], o[x['ans']-1] = o[x['ans']-1], o[j-1]; x['ans'] = j
            psg2, I2 = trim(tr[0][1], I); I = [dict(x, ans=y['ans'], src=y['src']) for x, y in zip(I2, I)]; (G9.W/f'w/{p}_{T}_it{LB}{n}.json').write_text(json.dumps(dict(items=I, psg=psg2), ensure_ascii=False)); J.append((p, T, f'{LB}{n}')); print('  ', f'{LB}{n}', [(x[0].split('_nm')[1][:-2], round(ipv(x)), round(sty(x)), hit(x), round(copy(x), 2)) for x in tr], '답', [x['ans'] for x in I])
    b.run(g.do, [u for a in J for u in g.units(G9.IS(*a), score=False)])
    for a in J: o = G9.evi(*a); v = g.verdict(o, G9.TH); print(a, '통과' if G9.allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
if ARGV[1] == 'base':  # 실제 세트도 섞였을 때 얼마나 집히는지. blind95.py base 반복수 논문:지문:라벨 ...
    import collections
    K = int(ARGV[2]); ours = [G9.IS(*x.split(':')) for x in ARGV[3:]]
    for JM in ('', 'fable'):
        P = collections.Counter(); N = collections.Counter()
        for S in ours:
            for r in range(K):
                y = g.ld(D/f'{S["name"]}_f{r}{"_"+JM if JM else ""}.json')
                if not y: continue
                rnd = random.Random(f'{S["name"]}_{r}'); R = rnd.sample(NOFIG(realfix()), 3); pos = rnd.randrange(4); L = R[:pos]+[dict(name='우리')]+R[pos:]
                for x in L: N[x['name']] += 1
                P[L[int(y['pick'])-1]['name']] += 1
        print(JM or 'opus', {n: f'{P[n]}/{N[n]}' for n in sorted(N)})
if ARGV[1] == 'tidy':  # 어려운 판에 쓸 세트를 미리 손질한다. blind95.py tidy 논문:지문:라벨 ...
    X = [x for x in realfix() if x['name'] in HARDSET]+[G9.IS(*x.split(':')) for x in ARGV[2:]]
    for S, o in zip(X, b.run(tidy, X)): c = sum(u != v for u, v in zip(mark(norm(S['psg']))+k.sheet3(g.tup(S)), o['psg']+k.sheet3(g.tup(o)))); print(S['name'], '손질 못한 덩이', o['miss'], '줄 바뀜', sum(u != v for u, v in zip(mark(norm(S['psg'])).split('\n')+[t for x in S['items'] for t in [x['stem']]+x['opts']], o['psg'].split('\n')+[t for x in o['items'] for t in [x['stem']]+x['opts']])))
