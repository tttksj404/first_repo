"""기출 틀로 다시 쓴 지문(remake103)과 과학·경제 지문(new104)을 옵시디언에 넣는다. python publish105.py 재료폴더 [write]
평일 노트는 쉬운 글부터 어려운 글로 다시 놓는다. 적은 기록이 하나라도 있으면 멈춘다."""
import json, re, sys, pathlib, shutil, collections as C
A = sys.argv[:]; sys.argv = ['x', A[1]]; import long96_topics as L; sys.argv = A; WR = A[2:] == ['write']
B, O, PD, rd, sq, name = L.B, L.O, L.PD, L.rd, L.sq, L.name; Wk = L.W; N = L.N
OUT = {r['id']: r for d in ('remake103', 'new104', 'grain110') for r in map(rd, sorted((Wk/d/'out').glob('*.json')))}; BAD = set(rd(N/'drop.json')) if (N/'drop.json').exists() else set()
P = {x['id']: x for g in range(1, 7) for x in rd(N/f'good{g}.json') if x.get('good')}; META, TOP = rd(N/'meta.json'), rd(N/'topic.json')
esc = lambda t: re.sub(r'([*_]|\[(?=\[)|(?<=\[)\[)', r'\\\1', t)  # 별표나 밑줄이 기울임으로 바뀌지 않게 한다
if any(re.search(r'^완료: true|^초: *\d', f.read_text(), re.M) for f in list(O.glob('*/*.md'))+list((B/'일별').glob('*.md'))): raise SystemExit('적은 기록이 있다. 멈춘다')
hs = sorted(r['h'] for r in OUT.values() if r['id'] not in BAD); q1, q2 = hs[len(hs)//3], hs[2*len(hs)//3]; lv = lambda h: '★' if h <= q1 else '★★' if h <= q2 else '★★★'
def at(t):
    c = 0
    for j, p in enumerate(t.split('\n\n'), 1):
        c += sq(p)
        if c >= 1515: return j
    return j
def tip(r, line): b = lambda v: ''.join(f'> - {esc(e)}\n' for e in v); return f'> [!tip]- 다 읽은 뒤 펼쳐서 맞춰 보기\n> **이 글이 따라가는 물음**: {r["axis"]}\n>\n> **붙들기 어려운 관계**\n{b(r["hard"])}>\n> **지문에 적지 않은, 스스로 내릴 수 있는 판단**\n{b(r["moved"])}>\n{line}\n'
def head(t): n = sq(t); return f'공백 빼고 {n:,}자다. 기출 한 지문은 보통 1,515자이고, 이 글에서는 {at(t)}번째 문단 끝쯤이다.'
# 평일
D = sorted(f for f in (B/'일별').glob('읽기*.md') if '## 지문\n' in f.read_text()); Tx = {}; KP = Wk/'daily_src.json'  # 평일 논문의 출처 줄. 첫 실행 때 옛 노트에서 떠 둔다
if not KP.exists():
    base = {rd(f)['psg'].strip(): rd(f)['id'] for f in (Wk/'long96s/out').glob('*.json')}; K = {}
    for f in D:
        t = f.read_text(); p = re.search(r'## 지문\n\n(.*?)\n\n## 기록', t, re.S)[1].strip(); i = base.get(p); assert i, f.name; K[i.rsplit('_', 1)[0]] = dict(src=re.search(r'^sources: .*$', t, re.M)[0], line=re.search(r'^> \*\*바탕 .*$', t, re.M)[0]); K['rec'] = re.search(r'## 기록\n.*?(?=\n> \[!tip)', t, re.S)[0].strip()
    KP.write_text(json.dumps(K, ensure_ascii=False))
K = rd(KP); rec = K['rec']; used = set(); pdf = {}; WEB = ('horizon', 'kps')
for i, x in sorted(P.items()):
    if x['j'] in WEB: continue
    n = name(META[i]['title'], 146); q = n
    while q in used: q = name(n, 138)+' '+i[-4:]
    used.add(q); pdf[i] = q+'.pdf'
def org(d):  # 출처 줄 두 가지: 머리말, 바탕 논문
    if d not in P: return K[d]
    m, x = META[d], P[d]; w = x['j'] in WEB; by = ', '.join(e for e in (m['author'], m['journal'] or ('고등과학원 HORIZON' if x['j'] == 'horizon' else '')) if e); tt = re.sub(r'"', '', m['title'])
    src = f'[웹에서 원문 보기]({x["url"]})' if w else f'[[03. Knowledge/LEET 200일 읽기/소재별/논문 원문/{pdf[d]}|원문 PDF]]'; return dict(src=f'sources: ["{tt}"]', line=f'> **바탕 {"글" if w else "논문"}**: {m["title"]} ({by}) · {src}')
no = [i for i, r in OUT.items() if r['doc'] not in P and r['doc'] not in K]; print('출처 모름', no); DAY = rd(Wk/'daily108.json'); assert len(DAY) == len(D) and not set(DAY) & (BAD | set(no)), (len(DAY), len(D))
S = [dict(org(OUT[i]['doc']), id=i, bun=TOP[i]['topic']) for i in sorted(DAY, key=lambda i: (OUT[i]['h'], i))]; Q = []  # 쉬운 글부터. 가까운 난도 안에서 소재를 섞는다
while S: k0 = next((n for n, s in enumerate(S[:12]) if s['bun'] not in [q['bun'] for q in Q[-2:]]), 0); Q.append(S.pop(k0))
S = Q; plan = {}
for n, (f, s) in enumerate(zip(D, S), 1):
    r = OUT[s['id']]; day = f.stem[3:13]; ti = f'지문 {n:02d} ({s["bun"]})'; plan[f.stem] = ti
    Tx[f] = f'---\ntype: summary\ncreated: 2026-12-27\n{s["src"]}\ntags: [wiki, leet/200일읽기]\n날짜: {day}\n출처: "논문으로 만든 지문"\n분야: "{s["bun"]}"\n제목: "{ti}"\n완료: false\n초: \n---\n\n# {ti}\n\n{head(r["psg"])}\n\n타이머 4분 30초를 켜고 읽는다. 다 못 읽어도 멈추고 그 자리를 적는다.\n\n## 지문\n\n{esc(r["psg"])}\n\n{rec}\n\n{tip(r, s["line"])}'
print('평일', len(S), C.Counter(s['bun'] for s in S))
pl = B/'01. 200일 계획표.md'; t = pl.read_text(); k = 0
def rp(m):
    global k; k += 1; return m[1]+plan.get(m[2], m[3])+m[4]
Tx[pl] = re.sub(r'(\| \[\[[^\]|\\]*/일별/([^\]|\\]+)\\\|[^\]]*\]\] \| )(지문 \d+ \([^)]*\))( \|)', rp, t); print('계획표 줄', k)
# 소재별
Y = [r for i, r in OUT.items() if i not in BAD and i not in DAY and i not in no]; assert not (m := [r['id'] for r in Y if not TOP.get(r['id'])]), m
rows = C.defaultdict(list); names = set()
for r in sorted(Y, key=lambda r: (r['h'], r['id'])):
    T, o = TOP[r['id']], org(r['doc']); n = name(T['title'])
    while n in names: n = name(T['title'], 140)+f' {sum(a.startswith(n[:6]) for a in names)+1}'
    names.add(n)
    Tx[O/T['topic']/f'{n}.md'] = f'---\ntype: summary\ncreated: 2026-12-27\n{o["src"]}\ntags: [wiki, leet/소재별]\n소재: "{T["topic"]}"\n난도: "{lv(r["h"])}"\n글자: {sq(r["psg"])}\n완료: false\n초: \n---\n\n# {T["title"]}\n\n{head(r["psg"])}\n\n타이머 4분 30초를 켜고 읽는다. 다 못 읽어도 멈추고 그 자리를 적는다.\n\n## 지문\n\n{esc(r["psg"])}\n\n{rec}\n\n'+tip(r, o['line']); rows[T['topic']].append((n, lv(r['h'])))
ix = B/'03. 소재별 지문.md'; h = ix.read_text(); h = re.sub(r'기출형 지문 \d+편', f'기출형 지문 {len(Y)}편', h); h = re.sub(r'별은 (?:이|평일 지문까지) \d+편 안에서', f'별은 평일 지문까지 {len(hs)}편 안에서', h); h = h[:h.index('\n## ', h.index('```dataview'))]+'\n'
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
