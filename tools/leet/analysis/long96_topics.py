"""합격 지문을 옵시디언 '소재별' 폴더에 넣는다. 평일 노트 145편은 건드리지 않고 색인에서 링크만 건다.
python long96_topics.py 재료폴더(new) — 재료폴더에는 good*.json, meta.json, topic.json이 있어야 한다."""
import json, glob, re, sys, pathlib, shutil, unicodedata as ud, collections as C
H = pathlib.Path.home(); N = pathlib.Path(sys.argv[1]); W = H/'.cache/leet_work'
B = H/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기'; O = B/'소재별'; PD = O/'논문 원문'
TP = ['철학·윤리', '법·인권', '정치·사회', '경제·제도', '역사', '과학·기술', '의학·생명윤리', '예술·미학', '언어·심리']
rd = lambda f: json.loads(pathlib.Path(f).read_text()); sq = lambda t: len(re.sub(r'\s', '', t))
P = {x['id']: x for f in sorted(N.glob('good?.json')) for x in rd(f) if x.get('good')}; META, TOP = rd(N/'meta.json'), rd(N/'topic.json')
Y = [y for y in map(rd, glob.glob(str(W/'long96s/out/*.json'))) if y['ok'] and y['doc'] in P]
def name(s, room=150):
    s = re.sub(r'\s+', ' ', re.sub(r'[\\/:*?"<>|#^\[\]%]', ' ', re.sub('[\U000F0000-\U0010FFFF]', '', s))).strip(' .')
    while len(ud.normalize('NFD', s).encode()) > room-4: s = s[:-1].strip(' .')
    return s
def main():
    miss = [y['id'] for y in Y if not TOP.get(y['id']) or not META.get(y['doc'])]; assert not miss, miss
    old = {f.stem: f.read_text() for f in O.glob('*/*.md')} if O.exists() else {}
    if any('완료: true' in t or re.search(r'^초: *\S', t, re.M) for t in old.values()): raise SystemExit('적은 기록이 있다')
    PD.mkdir(parents=True, exist_ok=True); used = set(); pdf = {}
    for i, x in sorted(P.items()):
        if x['j'] == 'horizon': continue
        s = pathlib.Path(x['src']); n = name(META[i]['title'], 146); k = n
        while k in used: k = name(n, 138)+' '+i[-4:]
        used.add(k); pdf[i] = k+'.pdf'
        if not (PD/pdf[i]).exists(): shutil.copy(s, PD/pdf[i])
    hs = sorted(y['h'] for y in Y); q1, q2 = hs[len(hs)//3], hs[2*len(hs)//3]; lv = lambda h: '★' if h <= q1 else '★★' if h <= q2 else '★★★'
    rows = C.defaultdict(list); names = set(); tmpl = next((B/'일별').glob('읽기*.md')).read_text(); rec = re.search(r'## 기록\n.*?(?=\n## |\n> \[!tip|\Z)', tmpl, re.S)[0].strip()
    for y in sorted(Y, key=lambda y: (y['h'], y['id'])):
        t, m = TOP[y['id']], META[y['doc']]; x = P[y['doc']]; n = name(t['title'])
        while n in names: n = name(t['title'], 140)+f' {sum(a.startswith(n[:6]) for a in names)+1}'
        names.add(n); (O/t['topic']).mkdir(exist_ok=True); c = j = 0
        for p in y['psg'].split('\n\n'):
            c += sq(p); j += 1
            if c >= 1515: break
        L = lambda v: ''.join(f'> - {e}\n' for e in v); by = ', '.join(e for e in (m['author'], m['journal'] or ('고등과학원 HORIZON' if x['j'] == 'horizon' else '')) if e)
        src = f'[웹에서 원문 보기]({x["url"]})' if x['j'] == 'horizon' else f'[[03. Knowledge/LEET 200일 읽기/소재별/논문 원문/{pdf[y["doc"]]}|원문 PDF]]'
        (O/t['topic']/f'{n}.md').write_text(f'''---
type: summary
created: 2026-12-27
sources: ["{re.sub(r'["]', '', m['title'])}"]
tags: [wiki, leet/소재별]
소재: "{t['topic']}"
난도: "{lv(y['h'])}"
글자: {sq(y['psg'])}
완료: false
초: 
---

# {t['title']}

공백 빼고 {sq(y['psg']):,}자다. 기출 한 지문은 보통 1,515자이고, 이 글에서는 {j}번째 문단 끝쯤이다.

타이머 4분 30초를 켜고 읽는다. 다 못 읽어도 멈추고 그 자리를 적는다.

## 지문

{y['psg']}

{rec}

> [!tip]- 다 읽은 뒤 펼쳐서 맞춰 보기
> **이 글이 따라가는 물음**: {y['axis']}
>
> **어렵게 만든 관계**
{L(y['hard'])}>
> **지문에 적지 않은, 스스로 내릴 수 있는 판단**
{L(y['moved'])}>
> **바탕 {'글' if x['j'] == 'horizon' else '논문'}**: {m['title']} ({by}) · {src}
''')
        rows[t['topic']].append((n, lv(y['h'])))
    day = {re.search(r'## 지문\n\n(.*?)\n\n## 기록', f.read_text(), re.S)[1].strip(): f.stem for f in (B/'일별').glob('읽기*.md') if '## 지문' in f.read_text()}
    dl = C.defaultdict(list)
    for y in map(rd, glob.glob(str(W/'long96s/out/*.json'))):
        if y['ok'] and y['psg'].strip() in day and TOP.get(y['id']): dl[TOP[y['id']]['topic']].append((day[y['psg'].strip()], TOP[y['id']]['title']))
    R = '03. Knowledge/LEET 200일 읽기'; h = f'''---
type: synthesis
created: 2026-12-27
sources: []
tags: [wiki, leet/소재별]
---

# 소재별 지문

새 논문으로 만든 기출형 지문 {len(Y)}편이다. 평일 계획과 따로, 약한 소재를 골라 더 읽을 때 쓴다. 읽는 법은 평일과 같다(4분 30초, 기록 칸 채우기).

별은 이 {len(Y)}편 안에서의 상대 난도다. ★가 가장 쉽고 ★★★가 가장 어렵다.

## 얼마나 읽었나

```dataview
TABLE WITHOUT ID 소재, length(rows) AS "전체", length(filter(rows, (r) => r.완료)) AS "읽음", round(average(filter(rows, (r) => r.초).초)) AS "평균 초"
FROM "{R}/소재별"
WHERE 소재
GROUP BY 소재
```

'''
    for t in TP:
        if not rows[t] and not dl[t]: continue
        h += f'## {t} ({len(rows[t])}편)\n\n| 지문 | 난도 |\n|---|---|\n'+''.join(f'| [[{R}/소재별/{t}/{n}\\|{n}]] | {l} |\n' for n, l in rows[t])
        if dl[t]: h += f'\n> [!note]- 평일 계획에 들어 있는 같은 소재 {len(dl[t])}편\n'+''.join(f'> - [[{R}/일별/{d}|{d[3:13]}]] {a}\n' for d, a in sorted(dl[t]))
        h += '\n'
    (B/'03. 소재별 지문.md').write_text(h)
    print('지문', len(Y), '논문', len(pdf), {t: (len(rows[t]), len(dl[t])) for t in TP}, '평일 이음', sum(map(len, dl.values())))
if __name__ == '__main__': main()
