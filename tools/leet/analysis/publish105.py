"""기출 틀로 다시 쓴 지문(remake103)과 과학·경제 지문(new104)을 옵시디언에 넣는다. python publish105.py 재료폴더 [write]
평일 노트는 쉬운 글부터 어려운 글로 다시 놓는다. 적은 기록이 하나라도 있으면 멈춘다."""
import json, re, sys, pathlib, shutil, collections as C
A = sys.argv[:]; sys.argv = ['x', A[1]]; import long96_topics as L; sys.argv = A; WR = A[2:] == ['write']
B, O, PD, rd, sq, name = L.B, L.O, L.PD, L.rd, L.sq, L.name; Wk = L.W; N = L.N
OUT = {r['id']: r for d in ('remake103', 'new104') for r in map(rd, sorted((Wk/d/'out').glob('*.json')))}; BAD = set(rd(N/'drop.json')) if (N/'drop.json').exists() else set()
P = {x['id']: x for g in range(1, 6) for x in rd(N/f'good{g}.json') if x.get('good')}; META, TOP = rd(N/'meta.json'), rd(N/'topic.json')
if any(re.search(r'^완료: true|^초: *\d', f.read_text(), re.M) for f in list(O.glob('*/*.md'))+list((B/'일별').glob('*.md'))): raise SystemExit('적은 기록이 있다. 멈춘다')
hs = sorted(r['h'] for r in OUT.values() if r['id'] not in BAD); q1, q2 = hs[len(hs)//3], hs[2*len(hs)//3]; lv = lambda h: '★' if h <= q1 else '★★' if h <= q2 else '★★★'
def at(t):
    c = 0
    for j, p in enumerate(t.split('\n\n'), 1):
        c += sq(p)
        if c >= 1515: return j
    return j
def tip(r, line): b = lambda v: ''.join(f'> - {e}\n' for e in v); return f'> [!tip]- 다 읽은 뒤 펼쳐서 맞춰 보기\n> **이 글이 따라가는 물음**: {r["axis"]}\n>\n> **붙들기 어려운 관계**\n{b(r["hard"])}>\n> **지문에 적지 않은, 스스로 내릴 수 있는 판단**\n{b(r["moved"])}>\n{line}\n'
def head(t): n = sq(t); return f'공백 빼고 {n:,}자다. 기출 한 지문은 보통 1,515자이고, 이 글에서는 {at(t)}번째 문단 끝쯤이다.'
# 평일
D = sorted(f for f in (B/'일별').glob('읽기*.md') if '## 지문\n' in f.read_text()); base = {rd(f)['psg'].strip(): rd(f)['id'] for f in (Wk/'long96s/out').glob('*.json')}; S = []; Tx = {}
for f in D:
    t = f.read_text(); p = re.search(r'## 지문\n\n(.*?)\n\n## 기록', t, re.S)[1].strip(); i = base.get(p); assert i, f.name; S.append(dict(id=i, src=re.search(r'^sources: .*$', t, re.M)[0], bun=re.search(r'^분야: "(.*)"$', t, re.M)[1], line=re.search(r'^> \*\*바탕 .*$', t, re.M)[0], rec=re.search(r'## 기록\n.*?(?=\n> \[!tip)', t, re.S)[0].strip()))
no = [s['id'] for s in S if s['id'] not in OUT or s['id'] in BAD]; wk = {s['id'] for s in S}; spare = [r for i, r in OUT.items() if '_' in i and i.rsplit('_', 1)[0] not in P and i not in wk and i not in BAD]; print('평일', len(S), '새 글 없음', no, '예비', len(spare))
S = [s for s in S if s['id'] not in no]
for r in spare[:len(D)-len(S)]:
    d = r['doc']; x = next((s for s in S if s['id'].rsplit('_', 1)[0] == d), None)
    if x: S.append(dict(x, id=r['id']))
S.sort(key=lambda s: (OUT[s['id']]['h'], s['id'])); plan = {}
for n, (f, s) in enumerate(zip(D, S), 1):
    r = OUT[s['id']]; day = f.stem[3:13]; ti = f'지문 {n:02d} ({s["bun"]})'; plan[f.stem] = ti
    Tx[f] = f'---\ntype: summary\ncreated: 2026-12-27\n{s["src"]}\ntags: [wiki, leet/200일읽기]\n날짜: {day}\n출처: "논문으로 만든 지문"\n분야: "{s["bun"]}"\n제목: "{ti}"\n완료: false\n초: \n---\n\n# {ti}\n\n{head(r["psg"])}\n\n타이머 4분 30초를 켜고 읽는다. 다 못 읽어도 멈추고 그 자리를 적는다.\n\n## 지문\n\n{r["psg"]}\n\n{s["rec"]}\n\n{tip(r, s["line"])}'
rest = D[len(S):]; print('빈 날', [f.stem for f in rest])
pl = B/'01. 200일 계획표.md'; t = pl.read_text(); k = 0
def rp(m):
    global k; k += 1; return m[1]+plan.get(m[2], m[3])+m[4]
Tx[pl] = re.sub(r'(\| \[\[[^\]|\\]*/일별/([^\]|\\]+)\\\|[^\]]*\]\] \| )(지문 \d+ \([^)]*\))( \|)', rp, t); print('계획표 줄', k)
# 소재별
Y = [r for i, r in OUT.items() if r['doc'] in P and i not in BAD]; assert not (m := [r['id'] for r in Y if not TOP.get(r['id']) or not META.get(r['doc'])]), m
used = set(); pdf = {}; WEB = ('horizon', 'kps')
for i, x in sorted(P.items()):
    if x['j'] in WEB: continue
    n = name(META[i]['title'], 146); q = n
    while q in used: q = name(n, 138)+' '+i[-4:]
    used.add(q); pdf[i] = q+'.pdf'
rec = S[0]['rec']; rows = C.defaultdict(list); names = set()
for r in sorted(Y, key=lambda r: (r['h'], r['id'])):
    T, m, x = TOP[r['id']], META[r['doc']], P[r['doc']]; n = name(T['title'])
    while n in names: n = name(T['title'], 140)+f' {sum(a.startswith(n[:6]) for a in names)+1}'
    names.add(n); by = ', '.join(e for e in (m['author'], m['journal'] or ('고등과학원 HORIZON' if x['j'] == 'horizon' else '')) if e); w = x['j'] in WEB
    src = f'[웹에서 원문 보기]({x["url"]})' if w else f'[[03. Knowledge/LEET 200일 읽기/소재별/논문 원문/{pdf[r["doc"]]}|원문 PDF]]'; tt = re.sub(r'"', '', m['title'])
    Tx[O/T['topic']/f'{n}.md'] = f'---\ntype: summary\ncreated: 2026-12-27\nsources: ["{tt}"]\ntags: [wiki, leet/소재별]\n소재: "{T["topic"]}"\n난도: "{lv(r["h"])}"\n글자: {sq(r["psg"])}\n완료: false\n초: \n---\n\n# {T["title"]}\n\n{head(r["psg"])}\n\n타이머 4분 30초를 켜고 읽는다. 다 못 읽어도 멈추고 그 자리를 적는다.\n\n## 지문\n\n{r["psg"]}\n\n{rec}\n\n'+tip(r, f'> **바탕 {"글" if w else "논문"}**: {m["title"]} ({by}) · {src}'); rows[T['topic']].append((n, lv(r['h'])))
ix = B/'03. 소재별 지문.md'; h = ix.read_text(); h = re.sub(r'기출형 지문 \d+편', f'기출형 지문 {len(Y)}편', h); h = re.sub(r'별은 이 \d+편 안에서', f'별은 평일 지문까지 {len(hs)}편 안에서', h); h = h[:h.index('\n## ', h.index('```dataview'))]+'\n'
dl = C.defaultdict(list)
for f, s in zip(D, S): dl[TOP[s['id']]['topic']].append((f.stem, TOP[s['id']]['title']))
R = '03. Knowledge/LEET 200일 읽기'
for T in L.TP:
    if rows[T] or dl[T]: h += f'## {T} ({len(rows[T])}편)\n\n| 지문 | 난도 |\n|---|---|\n'+''.join(f'| [[{R}/소재별/{T}/{n}\\|{n}]] | {l} |\n' for n, l in rows[T])+(f'\n> [!note]- 평일 계획에 들어 있는 같은 소재 {len(dl[T])}편\n'+''.join(f'> - [[{R}/일별/{d}|{d[3:13]}]] {a}\n' for d, a in dl[T]) if dl[T] else '')+'\n'
Tx[ix] = h; gone = [f for f in O.glob('*/*.md') if f not in Tx]; print('소재별', len(Y), {T: len(rows[T]) for T in L.TP}, '지울 옛 노트', len(gone), '새 PDF', sum(not (PD/n).exists() for n in pdf.values()), '긴 이름', [n for n in names if len(L.ud.normalize('NFD', n).encode()) > 146])
if WR:
    for i, n in pdf.items():
        if not (PD/n).exists(): shutil.copy(P[i]['src'], PD/n)
    for f in gone: f.unlink()  # 이 도구가 만든 옛 지문 노트. 위에서 기록이 없음을 확인했다
    for f, t in Tx.items(): f.parent.mkdir(exist_ok=True); f.write_text(t)
    print('씀', len(Tx))
