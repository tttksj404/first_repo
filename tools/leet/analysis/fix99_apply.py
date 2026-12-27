"""고친 지문을 옵시디언 노트에 바꿔 넣는다. python3 fix99_apply.py [write]  (write 없으면 세기만)
지문 구절과 글자 수만 바꾸고 사용자가 적은 기록은 건드리지 않는다."""
import json, re, sys, pathlib
H = pathlib.Path.home(); L = H/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기'
R = [json.loads(f.read_text()) for f in (H/'.cache/leet_work/fix99/out').glob('*.json')]; R = [r for r in R if r['psg'] != r['old']]
N = {p: p.read_text() for p in L.rglob('*.md')}; z = lambda t: len(re.sub(r'\s', '', t)); hit = 0; miss = []; many = []; out = {}
for r in R:
    q = [p for p, t in N.items() if r['old'] in t]
    if not q: miss.append(r['id']); continue
    if len(q) > 1: many.append(r['id'])
    for p in q:
        t = out.get(p, N[p]); a, c = z(r['old']), z(r['psg']); t = t.replace(r['old'], r['psg'])
        for x, y in ((f'{a:,}자', f'{c:,}자'), (f'글자: {a}\n', f'글자: {c}\n')): t = t.replace(x, y)
        m = re.search(r'이 글에서는 (\d+)번째 문단', t)
        if m:
            s = 0
            for i, g in enumerate(r['psg'].split('\n\n'), 1):
                s += z(g)
                if s >= 1515: break
            if abs(int(m[1])-i) > 1: print('문단 어긋남', p.name, m[1], i)
        out[p] = t; hit += 1
print('바뀐 지문', len(R), '노트', hit, '못 찾음', miss, '여러 곳', many); bad = [p.name for p, t in out.items() if re.sub(r'## 지문.*?(?=\n## )', '', N[p], flags=re.S).count('\n') != re.sub(r'## 지문.*?(?=\n## )', '', t, flags=re.S).count('\n')]; print('지문 밖 줄 수 달라짐', bad)
if sys.argv[1:] == ['write']:
    for p, t in out.items(): p.write_text(t)
    print('씀', len(out))
