"""추리논증 하루 세 문항을 분야와 유형이 섞이게 다시 짜고, 분야·유형을 적고, 유형별 목록을 만든다. python plan128.py [write]
오늘까지의 노트와 무엇이라도 적은 노트는 건드리지 않는다. 문항 앞에는 유형을 보이지 않고 접힌 답 칸에 적는다."""
import sys, json, re, random, datetime, collections as C, unicodedata as U
WR = sys.argv[1:] == ['write']; sys.argv = ['x']; import reaspub117 as P
R, W = json.loads((P.H/'.cache/leet_work/audit124/reas.json').read_text()), P.W.parent; nf = lambda s: U.normalize('NFC', s); Q = {}
old = [[tuple(map(str, a)) for a in d] for d in json.loads(P.PL.read_text())]
for y, d in P.D.items():
    for i, x in d.items():
        if (y, i) in {a for e in old for a in e}: e = R[f'{y}_{i}']['opus-5-5']; Q[y, i] = (e['dom'], e['typ'])
for y in P.YRS:
    p = W/f'r126_{y}.json'
    for i, x in (json.loads(p.read_text()) if p.exists() else {}).items():
        if (y, i) not in Q and x['mut'] and x['dom'] and x['typ']: P.D[y][i] = x; Q[y, i] = (x['dom'], x['typ'])
days = sorted(nf(f.stem)[3:13] for f in (P.B/'일별').glob('읽기*.md') if '## 지문\n' in f.read_text()); today = str(datetime.date.today()); F = {nf(f.stem)[3:]: f for f in P.O.glob('*.md')}
keep = [d for k, d in enumerate(old) if days[k] <= today or re.search(r'완료: true|맞은판정: \d|놓친 조건: \S', F[days[k]].read_text())]; assert keep == old[:len(keep)]
rest = [a for a in Q if a not in {b for d in keep for b in d}]; rn = random.Random(128); rn.shuffle(rest); n = len(rest)//3; days = days[:len(keep)+n]
puz = [a for a in rest if Q[a][1] == '모형 추리']; oth = [a for a in rest if a not in puz]; D = [[] for _ in range(n)]
for k, a in enumerate(puz): D[int((k+.5)*n/len(puz))].append(a)  # 퍼즐은 고르게 흩는다
it = iter(oth)
for d in D:
    while len(d) < 3: d.append(next(it))
left = list(it); cost = lambda d: (4-len({Q[a][1] for a in d}))**2+(4-len({Q[a][0] for a in d}))**2; tot = sum(map(cost, D))
for _ in range(200000):
    a, b = rn.sample(range(n), 2); i, j = rn.randrange(3), rn.randrange(3)
    if '모형 추리' in (Q[D[a][i]][1], Q[D[b][j]][1]): continue
    c0 = cost(D[a])+cost(D[b]); D[a][i], D[b][j] = D[b][j], D[a][i]
    if cost(D[a])+cost(D[b]) > c0: D[a][i], D[b][j] = D[b][j], D[a][i]
for d in D: rn.shuffle(d)
plan = keep+D; T = {}; js = lambda L: '['+', '.join(f'"{x}"' for x in L)+']'
def block(n, a):
    y, i = a; t = P.item(n, y, i, P.D[y][i]); s = f'> {y}학년도 {i}번. '; assert t.count(s) == 1; return t.replace(s, f'{s}{Q[a][0]}, {Q[a][1]}. ')+P.extra(y, i)
HEAD = re.search(r'한 문항에 5분을 쓴다\..*', next(iter(sorted(F.items())))[1].read_text())[0]
for k, (d, q) in enumerate(zip(days, plan), 1):
    if k <= len(keep): continue
    T[P.O/f'추리 {d}.md'] = f'---\ntype: summary\ncreated: 2026-12-28\nsources: {js(["LEET 추리논증 기출 "+", ".join(sorted({a[0] for a in q}))+"학년도"])}\ntags: [wiki, leet/추리논증]\n날짜: {d}\n제목: "추리논증 {k:02d}"\n분야: {js(dict.fromkeys(Q[a][0] for a in q))}\n유형: {js(dict.fromkeys(Q[a][1] for a in q))}\n완료: false\n맞은판정: \n모두: {sum(len(P.D[a[0]][a[1]]["key"]) for a in q)}\n---\n\n# 추리논증 {k:02d}\n\n{HEAD}\n\n'+'\n'.join(block(n, a) for n, a in enumerate(q, 1))+'\n## 기록\n\n- 틀린 진술과 놓친 조건: \n'
HOW = {'언어 추리': '글이나 규정에서 따라 나오는 것을 이끌어 내고 사례에 적용한다. 연습은 조건 하나를 바꿔 다시 판정하기다.', '모형 추리': '배치, 순서, 참거짓, 수량을 따지는 퍼즐이다. 연습은 조건 하나를 바꿔 다시 판정하기다.', '논증 분석': '전제, 원리, 논증 구조를 찾는다. 연습은 입장이 새 진술을 받아들이는지 판정하기다.', '논쟁·반론': '여러 입장이 어디서 갈리는지 본다. 연습은 입장이 새 진술을 받아들이는지 판정하기다.', '평가·문제 해결': '증거가 주장을 강화하는지 약화하는지 본다. 연습은 새 증거의 강화, 약화, 무관을 판정하기다.'}
L = C.defaultdict(list)
for d, q in zip(days, plan):
    for n, a in enumerate(q, 1): L[Q[a][1]].append((Q[a][0], d, n, a))
pg = f'---\ntype: synthesis\ncreated: 2026-12-28\nsources: []\ntags: [wiki, leet/추리논증]\n---\n\n# 추리논증 유형별\n\n실제 기출 {sum(map(len, L.values()))}문항을 유형과 분야로 나눈 목록이다. 평일 노트에는 섞어서 넣었고, 약한 유형만 몰아서 풀 때 이 목록을 쓴다. 유형을 먼저 알고 풀면 쉬워지므로 평일 노트에서는 답 칸에만 적었다.\n'
for t in HOW: pg += f'\n## {t} ({len(L[t])}문항)\n\n{HOW[t]}\n\n| 분야 | 문항 |\n|---|---|\n'+'\n'.join(f'| {g} | '+' · '.join(f'[[03. Knowledge/LEET 200일 읽기/추리논증/추리 {d}#{n}번째 문항\\|{d[2:]} {n}번째]]' for h, d, n, _ in sorted(L[t], key=lambda e: e[1]) if h == g)+' |' for g in ('논리·수리', '인문', '사회', '과학·기술', '법·규범') if any(e[0] == g for e in L[t]))+'\n'
if __name__ == '__main__':
    print('문항', len(Q), '날', len(plan), '끝', days[-1], '남은 문항', len(left)); print('유형', dict(C.Counter(v[1] for v in Q.values())), '분야', dict(C.Counter(v[0] for v in Q.values())))
    print('하루 유형 수', C.Counter(len({Q[a][1] for a in d}) for d in D), '하루 분야 수', C.Counter(len({Q[a][0] for a in d}) for d in D), '유형 칸 없는 논증 문항', [a for a, v in Q.items() if '추리' not in v[1] and not P.extra(*a)])
    assert len({a for d in plan for a in d}) == 3*len(plan)
    if WR:
        for f, t in T.items(): (F.get(nf(f.stem)[3:]) or f).write_text(t)
        for y in P.YRS: (P.W/f'{y}.json').write_text(json.dumps(P.D[y], ensure_ascii=False))
        P.PL.write_text(json.dumps(plan)); (P.B/'04. 추리논증 유형별.md').write_text(pg); print('씀', len(T))
