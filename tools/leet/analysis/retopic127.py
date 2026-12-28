"""audit124에서 두 모델이 함께 다른 소재로 본 글을 옮긴다. 파일 자리, 속성, 제목, 목록을 같이 고친다. python retopic127.py [write]"""
import json, re, sys, pathlib, shutil, unicodedata as U, datetime
B = pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기'; A = json.loads((pathlib.Path.home()/'.cache/leet_work/audit124/psg.json').read_text()); K = ['opus-5-5', 'sonnet-5-6']; WR = sys.argv[1:] == ['write']; nf = lambda s: U.normalize('NFC', str(s))
M = {i: e[K[0]]['main'] for i, e in A.items() if e['kind'] == '우리' and e[K[0]]['main'] == e[K[1]]['main'] != e['lab']}; F = {nf(p.relative_to(B)): p for p in B.rglob('*.md')}; IX, PL = B/'03. 소재별 지문.md', B/'01. 200일 계획표.md'; ix, pl = IX.read_text(), PL.read_text(); today = str(datetime.date.today()); done = 0
P = re.split(r'(?m)^(?=## )', ix); H = {}; pre = []
for s in P:
    m = re.match(r'## (\S+) \((\d+)편\)\n', s)
    if m: H[m[1]] = dict(rows=re.findall(r'(?m)^\| \[\[.*\|$', s), day=re.findall(r'(?m)^> - \[\[.*$', s), raw=s)
    else: pre.append(s)
assert sum(len(h['rows']) for h in H.values()) == 297 and sum(len(h['day']) for h in H.values()) == 145, [(k, len(h['rows']), len(h['day'])) for k, h in H.items()]
for i, new in M.items():
    p = F[i]; t = p.read_text(); old = A[i]['lab']
    if '완료: true' in t or today in i: print('그대로', i); continue
    H.setdefault(new, dict(rows=[], day=[], raw='')); stem = nf(p.stem)
    if i.startswith('소재별/'):
        u = re.sub(r'(?m)^소재: ".*"$', f'소재: "{new}"', t, count=1); assert u != t; r = [x for x in H[old]['rows'] if f'/{stem}\\|' in nf(x)]; assert len(r) == 1, (i, r)
        H[old]['rows'].remove(r[0]); H[new]['rows'].append(nf(r[0]).replace(f'소재별/{old}/', f'소재별/{new}/'))
        d = next((x for x in (B/'소재별').iterdir() if nf(x.name) == new), B/'소재별'/new)
        if WR: d.mkdir(exist_ok=True); assert not (d/p.name).exists(); p.write_text(u); shutil.move(p, d/p.name)
    else:
        u = re.sub(r'(?m)^분야: ".*"$', f'분야: "{new}"', t, count=1).replace(f'({old})"', f'({new})"', 1).replace(f'({old})\n', f'({new})\n', 1); n = re.search(r'제목: "(지문 \d+) ', t)[1]; assert u.count(f'{n} ({new})') == 2, i
        r = [x for x in H[old]['day'] if stem in nf(x)]; assert len(r) == 1; H[old]['day'].remove(r[0]); H[new]['day'].append(r[0]); assert nf(pl).count(f'{n} ({old})') == 1; pl = nf(pl).replace(f'{n} ({old})', f'{n} ({new})')
        if WR: p.write_text(u)
    done += 1
star = lambda x: x.count('★'); out = ''.join(pre)
for t, h in sorted(H.items(), key=lambda a: -len(a[1]['rows'])):
    out = out.rstrip('\n')+f'\n\n## {t} ({len(h["rows"])}편)\n\n| 지문 | 난도 |\n|---|---|\n'+'\n'.join(sorted(h['rows'], key=star))+'\n'
    if h['day']: out += f'\n> [!note]- 평일 계획에 들어 있는 같은 소재 {len(h["day"])}편\n'+'\n'.join(sorted(h['day'], key=lambda x: re.search(r'\d{4}-\d\d-\d\d', x)[0]))+'\n'
if WR: IX.write_text(out); PL.write_text(pl)
print('옮김', done, {t: (len(h['rows']), len(h['day'])) for t, h in H.items()}); print([nf(s)[:60] for s in pre])
