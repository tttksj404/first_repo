"""check129의 답과 진술을 노트의 기록 칸 아래, 맞춰 보기 칸 위에 접어 넣는다. 지문과 적은 기록은 건드리지 않는다. python put130.py [write]"""
import sys, json, re, hashlib, pathlib, unicodedata as U, collections as C
WR = sys.argv[1:] == ['write']; B = pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기'; O = pathlib.Path.home()/'.cache/leet_work/check129/out'; ky = lambda t: hashlib.md5(t.encode()).hexdigest()[:8]; esc = lambda t: re.sub(r'([*_<>~`\[\]|$])', r'\\\1', t.replace('\n', ' '))
H1, H2 = '> [!question]- 글을 덮고 O, X로 판정한다', '> [!check]- 적은 것과 견줄 답'; TIP = '> [!tip]- 다 읽은 뒤'
NM = {'풀이': '풀이·사례', '원인': '까닭', '결과': '결과·다음', '맞섬': '반박·한계', '견줌': '나란히', '맺음': '맺음'}
def box(z, st):
    I, K = z['items'], z['key']; g = lambda n, L: f'> **{n}**\n'+'\n'.join('> - '+x for x in L)
    a = H1+'\n'+'\n>\n'.join(f'> **{i}.** {esc(x["s"])}' for i, x in enumerate(I, 1))+'\n>\n> > [!tip]- 판정과 근거\n'+'\n'.join(f'> > - **{i} {"O" if x["v"] else "X"}** {x["kind"]}, {x["p"]}문단. {esc(x["why"])}' for i, x in enumerate(I, 1))
    b = H2+'\n'+'\n>\n'.join([g('문단', [f'{i}문단 **{esc(e["w"])}**: {esc(e["s"])}' for i, e in enumerate(K['para'], 1)]), g('주체', [f'**{esc(e["who"])}**: {esc(e["say"])} ({e["p"]}문단)' for e in K['who']]), g('인과', [f'{esc(e["a"])} → {esc(e["b"])} ({e["p"]}문단)' for e in K['cause']]), g('예외', [f'{esc(e["s"])} ({e["p"]}문단)' for e in K['limit']])]+([g('구조', [f'{e["p"]}문단 {NM[e["role"]]} ({e["from"]}문단을 받음)' for e in st])] if st else [])); return a+'\n\n'+b+'\n\n'
C_ = C.Counter(); T = {}
for d in ('일별', '소재별'):
    for p in (B/d).rglob('*.md'):
        t = p.read_text(); m = re.search(r'\n## 지문\n(.*?)(?=\n> \[!|\n## |\Z)', t, re.S)
        if not m: continue
        f = O/f'{ky(re.sub(chr(92)*2+"(.)", lambda x: x[1], m[1]).strip())}.json'
        if not f.exists(): C_[d+' 없음'] += 1; continue
        sf = O.parent/'struct'/f.name; C_[d+' 구조 없음'] += not sf.exists()
        u = re.sub(re.escape(H1)+r'\n(?:>.*\n)+\n+'+re.escape(H2)+r'\n(?:>.*\n)+\n+', '', t); assert u.count(TIP) == 1, p; u = u.replace(TIP, box(json.loads(f.read_text()), json.loads(sf.read_text()) if sf.exists() else [])+TIP)
        C_[d+(' 그대로' if u == t else ' 넣음')] += 1
        if u != t: T[p] = u
print(dict(C_))
if WR: [p.write_text(u) for p, u in T.items()]; print('씀', len(T))
