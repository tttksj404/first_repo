"""실전 점검 일정과 4월 이후 추리논증을 노트에 넣는다. python mock132.py"""
import pathlib, unicodedata as U
V = pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note'; B = V/'03. Knowledge/LEET 200일 읽기'; R = V/'02. Resources/LEET/01. 기출 텍스트화'; nf = lambda s: U.normalize('NFC', s)
def link(y, s, ans):
    pdf = y >= 2025  # 글로 옮긴 것이 덜 된 해는 원본 PDF를 건다
    c = [p for p in (R.parent/'00. 기출 PDF (원본)' if pdf else R).rglob('*.pdf' if pdf else '*.md') if '예비' not in nf(p.name) and nf(p.name).startswith(str(y)) and s in nf(p.name) and ('정답' in nf(p.name)) == ans and '짝' not in nf(p.name)]; assert len(c) == 1, (y, s, ans, c); return f'[[{nf(str(c[0].relative_to(V)))[:None if pdf else -3]}{chr(92)}|{"정답" if ans else f"{y} {s}"}]]'
M = [('1차', '2027-01-09', '1/9', 2019, 30, 70, 2016, 35, 109), ('2차', '2027-04-10', '4/10', 2018, 35, 82, 2015, 35, 109), ('3차', '2027-05-15', '5/15', 2025, 30, 70, 2025, 40, 125), ('4차', '2027-06-12', '6/12', 2026, 30, 70, 2026, 40, 125)]
row = '\n'.join(f'| {a} | {d} 토 | {link(l, "언어이해", 0)} {ln}문항 {lt}분, {link(l, "언어이해", 1)} | {link(r, "추리논증", 0)} {rn}문항 {rt}분, {link(r, "추리논증", 1)} |' for a, _, d, l, ln, lt, r, rn, rt in M)
old = '\n'.join(f'| {w} | {link(y, "추리논증", 0)} | {link(y, "추리논증", 1)} |' for w, y in [('4/8~4/23', 2014), ('4/26~5/11', 2013), ('5/12~5/27', 2012), ('5/28~6/14', 2011), ('6/15~6/30', 2010), ('7/1~7/14', 2009)])
(B/'05. 실전 점검.md').write_text(f'''---
type: synthesis
created: 2026-12-28
sources: []
tags: [wiki, leet/200일읽기]
---

# 실전 점검

평일 훈련이 점수로 이어지는지는 여기서만 판정한다. 그날은 책 읽기를 쉬고, 언어이해를 푼 뒤 20분 쉬고 추리논증을 푼다. 시간이 끝나면 거기까지만 채점한다.

| 회 | 날짜 | 언어이해 | 추리논증 |
|---|---|---|---|
{row}

35문항인 해는 지금 시험의 문항당 시간에 맞춰 시간을 정했다. 이미 풀어 본 해라면 적어 두고, 점수는 참고만 한다. 2027학년도는 정답표를 구하면 7월 3일에 마지막으로 푼다.

## 기록

| 회 | 언어 맞음/문항 | 못 푼 지문 수 | 추리 맞음/문항 | 못 푼 문항 수 | 전에 풀어 봤나 |
|---|---|---|---|---|---|
| 1차 |  |  |  |  |  |
| 2차 |  |  |  |  |  |
| 3차 |  |  |  |  |  |
| 4차 |  |  |  |  |  |

## 판정

두 과목을 합친 정답률로 본다. 해마다 난도가 달라서 한 번의 차이는 작으면 믿지 않는다.

- **8%p 넘게 올랐다:** 훈련을 그대로 이어 간다. 실력이 그대로여도 운으로 이만큼 오르는 일이 여섯 번에 한 번쯤 있으니 다음 회에서 다시 확인한다.
- **0~8%p 올랐다:** 아직 모른다. 못 푼 지문과 문항 수가 줄었는지 함께 본다.
- **그대로이거나 떨어졌다:** 평일 다섯 번 가운데 두 번을 기출 다섯 선지 풀이와 틀린 선지 복습으로 바꾼다.
- **평일 O, X는 5개 이상인데 언어이해가 낮다:** 읽기보다 선지 고르기가 문제다. 새 지문보다 기출 복습을 늘린다.

## 4월 8일부터의 추리논증

매일 풀던 추리논증 노트는 4월 7일에 끝난다. 그 뒤에는 평일마다 아래 기출을 세 문항씩 다섯 선지 그대로 풀고, 틀린 문항은 진술마다 O, X를 다시 매긴다.

| 기간 | 문제 | 정답 |
|---|---|---|
{old}

## 이 자료에 없는 것

- 논술: 반영하는 비율이 학교마다 다르다. 지원할 학교를 정한 뒤 넣는다.
''')
for a, d, *_ in M:
    p = next(p for p in (B/'일별').glob('주말*.md') if d in p.name); t = p.read_text(); h = '## 토요일: 책 한 장\n'; add = f'\n> [!important] 이번 토요일은 책 대신 실전 점검 {a}이다. [[03. Knowledge/LEET 200일 읽기/05. 실전 점검|실전 점검]]\n'
    if add not in t: assert t.count(h) == 1; p.write_text(t.replace(h, h+add))
for n, x in (('00. 오늘 읽기.md', '- [[03. Knowledge/LEET 200일 읽기/01. 200일 계획표|200일 계획표]]\n'),):
    p = B/n; t = p.read_text(); add = '- [[03. Knowledge/LEET 200일 읽기/05. 실전 점검|실전 점검]]: 전체 문항을 시간 재고 푸는 네 번(1/9, 4/10, 5/15, 6/12)과 4월 8일부터의 추리논증\n'
    if add not in t: assert t.count(x) == 1; p.write_text(t.replace(x, add+x))
p = V/'03. Knowledge/_index.md'; t = p.read_text(); i = next((l for l in t.splitlines() if 'LEET 200일 읽기' in nf(l)), None); print('색인 줄', i and i[:200]); print((B/'05. 실전 점검.md').read_text()[180:1500])
