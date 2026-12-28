"""고친 지문을 옵시디언 노트에 바꿔 넣는다. 날짜·제목·순서는 그대로 두고 지문, 글자 수, 맞춰 보기만 바꾼다.
기록을 적은 노트와 오늘까지의 평일 노트는 건드리지 않는다. python swap120.py 재료폴더 앞글폴더 새글폴더 [write]"""
import sys, re, json, pathlib, datetime, ast
A = sys.argv[:]; sys.argv = ['x', A[1]]; import long96_topics as L; sys.argv = A; sq = L.sq; B, O = L.B, L.O; NS = dict(re=re, sq=sq)
SRC = (pathlib.Path(__file__).parent/'publish105.py').read_text(); K = [n for n in ast.parse(SRC).body if (isinstance(n, ast.FunctionDef) and n.name in ('at', 'tip', 'head')) or (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'esc')]; exec(compile(ast.Module(K, []), 'publish105', 'exec'), NS)  # 노트 모양은 publish105의 것을 그대로 쓴다
esc, tip, head = NS['esc'], NS['tip'], NS['head']; rd = lambda d: {p.stem: json.loads(p.read_text()) for p in pathlib.Path(d).glob('*.json')}
old, new = rd(A[2]), rd(A[3]); I = {esc(y['psg']).strip(): i for i, y in old.items()}; today = str(datetime.date.today()); T, C = {}, dict(바꿈=0, 그대로=0, 기록있음=0, 지난날=0, 모름=0)
F = [f for f in sorted((B/'일별').glob('읽기*.md')) if '## 지문\n' in f.read_text()]+sorted(O.glob('*/*.md'))
base = json.loads((L.W/'daily_src.json').read_text())['rec'].strip()
for f in F:
    t = f.read_text(); m = re.search(r'## 지문\n\n(.*?)\n\n(## 기록.*?)\n\n(?=> \[!tip)', t, re.S); i = m and I.get(m[1].strip())
    if not i: C['모름'] += 1; print('모름', f.name[:40]); continue
    if re.search(r'^완료: true|^초: *\d', t, re.M) or m[2].strip() != base: C['기록있음'] += 1; continue
    if f.parent.name == '일별' and L.ud.normalize('NFC', f.stem)[3:13] <= today: C['지난날'] += 1; continue
    r = new.get(i, old[i])
    if r['psg'] == old[i]['psg']: C['그대로'] += 1; continue
    line = re.search(r'^> \*\*바탕 .*$', t, re.M)[0]; h0 = head(old[i]['psg']); assert t.count(h0) == 1, f.name
    u = t[:m.start()]+f'## 지문\n\n{esc(r["psg"])}\n\n{m[2]}\n\n{tip(r, line)}'; u = u.replace(h0, head(r['psg'])); u = re.sub(r'^글자: \d+$', f'글자: {sq(r["psg"])}', u, flags=re.M); T[f] = u; C['바꿈'] += 1
print(len(F), C)
if A[4:] == ['write']: [f.write_text(u) for f, u in T.items()]; print('씀', len(T))
