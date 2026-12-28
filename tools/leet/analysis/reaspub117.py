"""추리논증 모래주머니를 옵시디언에 넣는다. 하루 세 문항, 평일 순서대로. 이미 있는 날의 노트는 건드리지 않고 뒤에만 붙인다. python reaspub117.py [write]"""
import hashlib, json, re, sys, pathlib, random, unicodedata as U
H = pathlib.Path.home(); W = H/'.cache/leet_work/reas116/out'; V = H/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note'; B = V/'03. Knowledge/LEET 200일 읽기'; O = B/'추리논증'; SH = json.loads((W.parent/'shown.json').read_text()) if (W.parent/'shown.json').exists() else {}; ky = lambda t: hashlib.md5(t.encode()).hexdigest()[:8]; PL = H/'.cache/leet_work/reas116/plan.json'
WR = sys.argv[1:] == ['write']; YRS = ['2024', '2023', '2022', '2021', '2020', '2019', '2018', '2017']; D = {y: json.loads(p.read_text()) for y in YRS if (p := W/f'{y}.json').exists()}
esc = lambda t: re.sub(r'([*_<>]|\[(?=\[)|(?<=\[)\[|~(?=~))', r'\\\1', t); ox = lambda b: 'O' if b else 'X'; wy = lambda w: esc(re.sub(r'\bTrue\b|참\(O\)', 'O', re.sub(r'\bFalse\b', 'X', re.sub(r'(?<=[TF])(rue|alse)(?=[가-힣])', lambda m: m[0]+' ', w))).replace('O 로', 'O로').replace('X 로', 'X로').replace('X 에서', 'X에서').replace('O 에서', 'O에서'))
def para(t): return '\n\n'.join(re.sub(r'^(\d+)\.', r'\1\\.', esc(x.strip())) for x in t.split('\n') if x.strip())
def quote(t, k=1): return '\n'.join(('> '*k+x).rstrip() for x in t.split('\n'))
def item(no, y, i, x):
    lab = ['ㄱ', 'ㄴ', 'ㄷ', 'ㄹ', 'ㅁ'] if x['combo'] else ['1', '2', '3', '4', '5']; m = x['mut']; L = list(zip(lab, x['units'], x['key'], x['why'], m['v'], m['why']))
    s = f'## {no}번째 문항\n\n**{esc(re.sub(r"^\d+\.\s*", "", x["stem"]))}**\n\n{para(x["body"])}\n\n'+'\n\n'.join(f'**{a}.** {esc(u)}' for a, u, *_ in L)+'\n\n'
    s += '> [!tip]- 모두 판정한 뒤 펼친다\n'+f'> {y}학년도 {i}번. 원래 정답은 {"①②③④⑤"[x["ans"]-1]}이다.\n>\n'+'\n'.join(f'> - **{a} {ox(t)}** {wy(w)}' for a, u, t, w, *_ in L)+'\n\n'
    return s+'> [!example]- 조건을 바꿔 다시 판정한다\n'+quote(para(m['change']))+'\n>\n> 무엇이 뒤집히고 무엇이 그대로인지 정한 뒤 아래를 펼친다.\n>\n> > [!tip]- 바꾼 뒤의 판정\n'+'\n'.join(f'> > - **{a} {ox(n)}** ({"뒤집힘" if n != t else "그대로"}) {wy(w)}' for a, u, t, _, n, w in L)+'\n'
TY = {y: json.loads(p.read_text()) for y in YRS if (p := W.parent/f'type_{y}.json').exists()}
HD = {'평가': ('새 증거로 강화·약화를 판정한다', '겨눌 주장', '각 증거가 이 주장을 강화하는지, 약화하는지, 어느 쪽도 아닌지 정한다.'), '논쟁·분석': ('입장이 무엇을 받아들일지 판정한다', '따질 입장', '이 입장이 각 진술을 받아들일지, 거부할지, 글만으로는 정해지지 않는지 정한다.')}
def extra(y, i):  # 평가와 논쟁·분석은 유형에 맞는 판정을 하나 더 붙인다
    z = TY.get(y, {}).get(str(i))
    if not z: return ''
    a, b, c = HD[z['typ']]; return f'\n> [!question]- {a}\n> **{b}:** {esc(z["target"])}\n>\n> {c}\n>\n'+'\n>\n'.join(f'> **{n}.** {esc(u)}' for n, u in zip('가나다', z['items']))+'\n>\n> > [!tip]- 판정과 근거\n'+'\n'.join(f'> > - **{n} {v}** {esc(w)}' for n, v, w in zip('가나다', z['v'], z['why']))+'\n'
OLD = '1분은 조건을 바꿔 다시 판정한다.'; NEW = '1분은 맨 아래 접힌 칸의 연습을 한다. 강화·약화나 입장 판정 칸이 있으면 그것을 먼저 하고, 조건 바꾸기는 시간이 남을 때 한다.'
if __name__ == '__main__':
    days = sorted(U.normalize('NFC', f.stem)[3:13] for f in (B/'일별').glob('읽기*.md') if '## 지문\n' in f.read_text()); plan = json.loads(PL.read_text()) if PL.exists() else []; used = {tuple(a) for d in plan for a in d}
    for y in YRS:
        Q = [(y, i) for i, x in D.get(y, {}).items() if x['mut'] and SH.get(f"{y}_{i}_{ky(x['mut']['change'])}") and (y, i) not in used]; random.Random(int(y)).shuffle(Q); plan += [[list(a) for a in Q[j:j+3]] for j in range(0, len(Q)-2, 3)]
    plan = plan[:len(days)]; T = {}
    for k, (d, q) in enumerate(zip(days, plan), 1):
        f = O/f'추리 {d}.md'
        t = f'---\ntype: summary\ncreated: 2026-12-27\nsources: ["LEET 추리논증 기출 {", ".join(sorted({a[0] for a in q}))}학년도"]\ntags: [wiki, leet/추리논증]\n날짜: {d}\n제목: "추리논증 {k:02d}"\n완료: false\n맞은판정: \n모두: {sum(len(D[a]["%s" % i]["key"]) for a, i in q)}\n---\n\n# 추리논증 {k:02d}\n\n한 문항에 5분을 쓴다. 3분은 진술을 하나씩 O, X, 모름으로 적고, 1분은 판정마다 근거가 된 조건을 짚고, 1분은 조건을 바꿔 다시 판정한다. 선택지는 일부러 뺐다. 진술이 옳으면 O, 옳지 않으면 X다.\n\n'+'\n'.join(item(n, y, i, D[y][i]) for n, (y, i) in enumerate(q, 1))+'\n## 기록\n\n- 틀린 진술과 놓친 조건: \n'
        new = t.replace(OLD, NEW)
        for n, (y, i) in enumerate(q, 1): a = item(n, y, i, D[y][i]); assert a in new; new = new.replace(a, a+extra(y, i))
        if f.exists() and f.read_text() != t: continue  # 적은 것이 있거나 이미 새 모양이면 그대로 둔다
        T[f] = new
    print('문항', {y: sum(bool(x['mut']) for x in d.values()) for y, d in D.items()}, '날', len(plan), '새 노트', len(T))
    if WR:
        O.mkdir(exist_ok=True); [f.write_text(t) for f, t in T.items()]; PL.write_text(json.dumps(plan)); ix = B/'00. 오늘 읽기.md'; t = ix.read_text()
        if '## 오늘 추리논증' not in t: ix.write_text(t.replace('## 밀린 것', '## 오늘 추리논증\n\n```dataview\nTABLE WITHOUT ID file.link AS "열기", 제목, 완료\nFROM "03. Knowledge/LEET 200일 읽기/추리논증"\nWHERE 날짜 = date(today) OR (날짜 < date(today) AND !완료)\nSORT 날짜 DESC\nLIMIT 5\n```\n\n하루 세 문항, 15분이다. 선택지 없이 진술을 모두 판정하고, 조건을 바꿔 다시 판정한다. 2025~2027학년도 기출은 실력을 재는 날에 쓰도록 넣지 않았다.\n\n## 밀린 것', 1))
        print('씀')
