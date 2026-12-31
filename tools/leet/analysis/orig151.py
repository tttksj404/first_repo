"""빠진 언어이해 기출을 원본 쪽 그림에서 묶음째 되살린다. python orig151.py where|read|settle|crop|solve|why|add
입력: past133/orig/v연도.pdf(한글 앱 인쇄 창에서 저장한 원본), past133/miss151.json(빠진 문항). 기출 글과 그림은 레포에 넣지 않는다. 묻기·견주기·자르기는 orig150의 것을 쓴다."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
import pymupdf
import orig150 as O
from orig150 import ask, P, MM, nz
import difflib
W = P/'tr151'; W.mkdir(exist_ok=True); C = P/'col151'; C.mkdir(exist_ok=True); G = P/'fig151'; G.mkdir(exist_ok=True); Y = range(2009, 2018)
arg = sys.argv[1] if __name__ == '__main__' else ''
def col(y, c):  # 단 하나를 그림으로
    f = C/f'{y}_{c//2:02d}_{c % 2}.png'
    if not f.exists(): d = pymupdf.open(P/f'orig/v{y}.pdf')[c//2]; r = d.rect; m = r.width/2; d.get_pixmap(clip=pymupdf.Rect(*((0, 0, m+4, r.height) if c % 2 == 0 else (m-4, 0, r.width, r.height))), dpi=131).save(f)
    return f
def where(j):
    y, p = j; a, b = col(y, p*2), col(y, p*2+1); q = f'그림 파일 {a} (왼단)와 {b} (오른단)를 Read로 연다. 시험지 한 쪽이다. 단마다 그 안에서 시작하는 것을 위에서부터 적는다. 문항은 물음 앞의 굵은 번호 "12."를 12로, 여러 문항이 함께 쓰는 글의 머리 "[13~15] 다음 글을 읽고"는 "13-15"로 적는다. 보기나 글 속의 번호는 세지 않는다. 없으면 []. JSON만: {{"L":["13-15",13],"R":[14]}}'
    return y, p, ask(q, MM[1], W/f'where_{y}_{p}.json', lambda z: isinstance(z['L'], list) and isinstance(z['R'], list), C)
if arg == 'where':
    J = [(y, p) for y in Y for p in range(len(pymupdf.open(P/f'orig/v{y}.pdf')))]
    with ThreadPoolExecutor(6) as e: Z = list(e.map(where, J))
    R = {}
    for y in Y:
        L = [(str(n), p*2+k) for yy, p, z in Z if yy == y and z for k, s in enumerate('LR') for n in z[s]]; R[y] = L; s = [int(n) for n, _ in L if '-' not in n]; print(y, len(s), '차례 맞음' if s == list(range(1, len(s)+1)) else s, [n for n, _ in L if '-' in n])
    (P/'where151.json').write_text(json.dumps(R))
def units():  # 빠진 문항을 묶음째 센다. 묶음이 통째로 빠졌으면 글부터, 글이 이미 있으면 글도 원본과 견주려고 함께 읽는다
    M = json.loads((P/'miss151.json').read_text()); L = json.loads((P/'where151.json').read_text()); U = []
    for y in Y:
        w = L[str(y)]; at = {n: c for n, c in w}; H = [tuple(map(int, n.split('-'))) for n, _ in w if '-' in n]; done = set()
        for n in M[str(y)]:
            if n in done: continue
            h = next(((a, b) for a, b in H if a <= n <= b), None); lo, hi = h or (n, n); ns = [k for k in M[str(y)] if lo <= k <= hi]; done |= set(ns)
            s = at[f'{lo}-{hi}'] if h else at[str(n)]; i = [k for k, _ in w].index(str(hi)); e = w[i+1][1] if i+1 < len(w) else max(at.values()); U.append((y, lo, hi, bool(h), ns, list(range(s, max(s, e)+1))))
    return U
RD = '''그림 파일을 Read로 연다: {ps}
시험지 한 단씩이고 차례대로 이어진다. {what} 원본 글자 그대로 옮겨 적는다. 단이 바뀌면 다음 그림으로 이어진다. 맞춤법이 이상해도 고치지 않고, 빠뜨리거나 보태지 않는다. 문제를 풀지 않는다.
- psg: 묶음이 함께 쓰는 글의 문단 목록. 머리말 "[1~3] 다음 글을 읽고…"은 뺀다. 원본에서 들여쓰기로 시작하는 것이 한 문단이다. 단이나 쪽이 바뀌어 끊긴 문단은 하나로 잇는다. (가), (나) 같은 표시와 글 끝의 출처, 각주(*로 시작하는 풀이)도 저마다 넣는다. 시의 행갈이는 \\n으로 남긴다. 함께 쓰는 글이 없으면 [].
- items: 문항마다 no, stem(물음부터 선지 앞까지, 번호는 뺀다), opt(선지 다섯, 번호는 뺀다). stem에서 문단 사이는 \\n\\n으로 띄우고, <보기> 이름표와 ㄱ. ㄴ. ㄷ.으로 시작하는 줄은 저마다 한 문단이다. 상자 테두리는 적지 않는다.
- 밑줄 친 말은 글, 물음, 보기, 선지 어디서나 <u>말</u>로 감싼다. ㉠ 같은 표시가 붙은 밑줄은 표시까지 감싼다. 밑줄이 없는 곳에는 쓰지 않는다. 물음의 "않은"에 그은 밑줄도 감싼다.
- 표는 마크다운 표(| 가 | 나 |, 둘째 줄은 | --- | --- |)로 칸마다 정확히 옮긴다. 합친 칸은 해당하는 칸마다 같은 말을 되풀이한다. 선지가 표의 줄이면 "㉠: 증가, ㉡: 감소"처럼 열 이름을 붙인 한 줄로 적는다. 한자는 한자로 적는다. 수식은 유니코드로 한 줄에 적는다.
- 글이나 표로 옮길 수 없는 그림(그래프, 도형, 지도, 사진)만 그 자리에 [그림1], [그림2]라고 적고 fig에 넣는다. psg에서는 문단 하나로 적는다. at은 "psg"나 문항 번호다. 번호는 at마다 1부터 센다. 글과 화살표뿐이라 글이나 표로 옮길 수 있으면 글로 적는다. box는 그 그림에 딸린 축 이름·범례·제목까지 넉넉히 감싼 네모의 왼쪽·위·오른쪽·아래 자리를 파일 가로와 세로에 대한 비율(0~1)로 적는다. 선지 자체가 그림이면 opt는 "①번 그림" … "⑤번 그림"으로 적고, 다섯 그림을 번호까지 감싼 네모를 stem 끝의 [그림]으로 넣는다.
JSON만: {{"psg":[""],"items":[{{"no":1,"stem":"","opt":["","","","",""]}}],"fig":[{{"at":"psg","id":1,"file":"","box":[0,0,1,1]}}]}}'''
def prompt(u): y, lo, hi, h, ns, cs = u; return RD.format(ps=', '.join(str(col(y, c)) for c in cs), what=(f'이 가운데 "[{lo}~{hi}]" 묶음이 함께 쓰는 글 전체와 {", ".join(map(str, ns))}번 문항만' if h else f'이 가운데 {ns[0]}번 문항만'))
def okr(u): return lambda z: [int(i['no']) for i in z['items']] == u[4] and all(i['stem'] and len(i['opt']) == 5 and all(i['opt']) for i in z['items']) and bool(z['psg']) == u[3] and all(len(f['box']) == 4 and f'[그림{f["id"]}]' in ('\n'.join(z['psg']) if f['at'] == 'psg' else next(i['stem'] for i in z['items'] if int(i['no']) == int(f['at']))) for f in z['fig'])
def name(u): return f'{u[0]}_{u[1]}-{u[2]}'
def read(j): u, m = j; return ask(prompt(u), m, W/f'R{name(u)}_{m}.json', okr(u), C, t=600)
if arg == 'read':
    U = units(); J = [(u, m) for u in U for m in MM]; [col(u[0], c) for u in U for c in u[5]]
    if len(sys.argv) > 2: print(len(U), [(name(u), u[4], len(u[5])) for u in U]); sys.exit()
    with ThreadPoolExecutor(6) as e: Z = list(e.map(read, J))
    print('읽은 것', sum(bool(z) for z in Z), '/', len(J), '그림', [(name(u), m[7:11], len(z['fig'])) for (u, m), z in zip(J, Z) if z and z['fig']])
flat = lambda z: '\n'.join([*z['psg'], *(x for i in z['items'] for x in [i['stem'], *i['opt']])])
def diffs(a, b):
    a, b = (nz(flat(z)) for z in (a, b)); return [(a[max(0, i-10):i]+'【'+a[i:j]+'】'+a[j:j+8], b[max(0, k-10):k]+'【'+b[k:l]+'】'+b[l:l+8]) for o, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o != 'equal']
def show0(z): return ('[함께 쓰는 글]\n'+'\n\n'.join(z['psg'])+'\n\n' if z['psg'] else '')+'\n\n'.join(f'[{i["no"]}번]\n{i["stem"]}\n'+'\n'.join(f'{n}. {o}' for n, o in enumerate(i['opt'], 1)) for i in z['items'])
def settle(u):
    Z = [json.loads(f.read_text()) if (f := W/f'R{name(u)}_{m}.json').exists() else None for m in MM]
    if not all(Z): return u, None, '옮긴 것 없음'
    D = diffs(*Z); base = prompt(u); z = Z[0]; par = len(Z[0]['psg']) != len(Z[1]['psg']); n = name(u)
    if D or par: z = ask(base+'\n\n두 사람이 옮긴 것이 아래와 같이 다르다. 다른 자리마다 원본 그림을 다시 보고 원본에 있는 대로 하나로 정해, 완성본을 같은 JSON으로만 답한다.'+(' 글의 문단 수도 서로 다르니 들여쓰기를 다시 본다.' if par else '')+'\n[첫째]\n'+json.dumps(Z[0], ensure_ascii=False)+'\n[둘째]\n'+json.dumps(Z[1], ensure_ascii=False)+'\n[다른 자리]\n'+'\n'.join(f'{a} / {b}' for a, b in D[:60]), MM[0], W/f'S{n}.json', okr(u), C, t=600)
    if not z: return u, None, '못 정함'
    for r in range(3):
        v = ask(f'그림 파일을 Read로 연다: {", ".join(str(col(u[0], c)) for c in u[5])}\n시험지의 일부를 아래처럼 글로 옮겼다. 원본과 한 줄씩 견주어 글자, 숫자, 기호, 한자, 표의 칸, 문단이 갈리는 곳, 밑줄(<u>…</u>)의 자리가 다르거나 빠진 곳을 모두 적는다. 표를 마크다운으로 바꾼 것, 상자 테두리와 줄바꿈이 없는 것, 띄어쓰기, 묶음 머리말과 다른 문항이 없는 것은 다름으로 치지 않는다. [그림N]은 그림이 들어갈 자리다. 문제를 풀지 않는다. JSON만: {{"bad":[{{"now":"옮긴 글의 자리","orig":"원본에 있는 그대로"}}]}}\n\n'+show0(z), MM[(r+1) % 2], W/f'V{n}_{r}.json', lambda v: isinstance(v['bad'], list), C, t=600)
        if v is None: return u, None, '못 견줌'
        if not v['bad']: return u, z, len(D)
        z2 = ask(base+'\n\n옮긴 것이 아래와 같은데, 살핀 사람이 몇 곳이 원본과 다르다고 했다. 자리마다 원본 그림을 다시 보고 원본에 있는 대로 고친 완성본을 같은 JSON으로만 답한다. 살핀 사람이 틀렸으면 그대로 둔다.\n[옮긴 것]\n'+json.dumps(z, ensure_ascii=False)+'\n[다르다고 한 곳]\n'+json.dumps(v['bad'], ensure_ascii=False), MM[0], W/f'F{n}_{r}.json', okr(u), C, t=600)
        if not z2: return u, None, '못 고침'
        same = flat(z) == flat(z2) and z['psg'] == z2['psg']; z = z2
        if same: return u, z, len(D)
    return u, z, '세 번 고침'
if arg == 'settle':
    with ThreadPoolExecutor(6) as e: Z = list(e.map(settle, units()))
    (P/'final151.json').write_text(json.dumps({name(u): dict(z, u=u) for u, z, _ in Z if z}, ensure_ascii=False)); print('정한 묶음', sum(bool(z) for _, z, _ in Z), '/', len(Z), '문항', sum(len(z['items']) for _, z, _ in Z if z), '두 옮김이 같던 것', sum(w == 0 for *_, w in Z), '볼 것', [(name(u), w) for u, z, w in Z if isinstance(w, str)])
def crop():  # 모델이 준 네모를 조금 넓혀 원본에서 또렷하게 자른다. box151.json에 적은 자리와 EDGE151에 든 것은 눈으로 보고 고친 것이다
    import io; from PIL import Image, ImageOps
    Z = json.loads((P/'final151.json').read_text()); B = json.loads(f.read_text()) if (f := P/'box151.json').exists() else {}; F = {}
    for k, z in Z.items():
        for f in z['fig']:
            n = f'V{k}_{f["at"]}_{f["id"]}'.replace('psg', 'p'); b = B.get(n, {}); y, p, c = map(int, re.search(r'(\d{4})_(\d\d)_(\d)', b.get('file') or f['file']).groups()); d = pymupdf.open(P/f'orig/v{y}.pdf')[p]; r = d.rect; m = r.width/2; a, e = ((0, m+4), (m-4, r.width))[c]
            x0, y0, x1, y1 = b['box'] if 'box' in b else (f['box'][0]-.015, f['box'][1]-.006, f['box'][2]+.015, f['box'][3]+.006)
            im = Image.open(io.BytesIO(d.get_pixmap(clip=pymupdf.Rect(a+(e-a)*max(0, x0), r.height*max(0, y0), a+(e-a)*min(1, x1), r.height*min(1, y1)), dpi=200).tobytes('png'))).convert('L')
            im = O.trim(im) if b.get('trim') else im; q = ImageOps.invert(im).point(lambda v: 255 if v > 40 else 0).getbbox(); im = im.crop(q) if q else im; ImageOps.expand(im, 8, 255).quantize(16).save(G/f'{n}.png', optimize=True); F.setdefault(k, {}).setdefault(str(f['at']), {})[str(f['id'])] = f'{n}.png'
    (P/'fig151.json').write_text(json.dumps(F)); print('그림', sum(len(v) for x in F.values() for v in x.values()), '바이트', sum(f.stat().st_size for f in G.glob('*.png')))
if arg == 'crop': crop()
def screen(k, z, F, it=None):  # 폰에 보일 글과 그림
    L = [i for i in z['items'] if it is None or i is it]; f = F.get(k, {}); pic = [f'[{"글" if a == "psg" else f"{a}번"}의 그림{n}] {G/v}' for a, x in f.items() for n, v in x.items() if a == 'psg' or any(str(i['no']) == a for i in L)]
    return show0(dict(psg=z['psg'], items=L))+('\n\n[그림 파일] 먼저 Read로 연다.\n'+'\n'.join(pic) if pic else ''), bool(pic)
def solve(j):
    k, z, F, A = j; t, pic = screen(k, z, F); ns = [int(i['no']) for i in z['items']]; R = []
    for m, r in ((MM[0], 0), (MM[1], 0), (MM[0], 1), (MM[0], 2)):
        s = ask(f'시험 문항을 푼다. 휴대폰 화면에 보이는 글과 그림이 아래 전부다. <u>…</u>는 밑줄이다. 문항마다 ans는 답 번호, lost는 글이나 그림이 빠지거나 잘려 풀 수 없을 때만 무엇이 빠졌는지 적고 아니면 빈 글이다.{"" if pic else " 도구를 쓰지 않는다."} JSON만: {{"r":[{{"no":1,"ans":1,"lost":""}}]}}\n\n'+t, m, W/f'A{k}_{m}_{r}.json', lambda s: [int(e['no']) for e in s['r']] == ns and all(0 <= int(e['ans'] or 0) <= 5 for e in s['r']), G, t=600)
        R.append([(int(e['ans'] or 0), e['lost']) for e in s['r']] if s else [(0, '못 물음')]*len(ns))
        if r == 0 and m == MM[1] and all(a == A[n] and not l for x in R for (a, l), n in zip(x, ns)): break
    return [(f'{k}#{n}', A[n], [x[i][0] for x in R], [x[i][1] for x in R if x[i][1]]) for i, n in enumerate(ns)]
def why(j):
    k, z, F, A, i = j; ans = A[int(i['no'])]; t, pic = screen(k, z, F, i); q = f'공식 정답을 받고 선지마다 왜 답이거나 답이 아닌지 적는다. why는 근거를 짚은 한두 문장(90자 안팎), p는 근거가 있는 글의 문단 번호(함께 쓰는 글이 없거나 한 문단으로 짚을 수 없으면 0), trap은 그 선지의 진술이 맞으면 "맞음", 틀리면 틀린 꼴 하나다. 범위: 글보다 넓거나 세게 말함. 방향: 원인과 결과나 늘고 줆을 뒤집음. 주체: 남의 주장으로 돌림. 조건: 단서나 예외를 빠뜨림. 섞음: 따로인 두 내용을 이음. 없음: 글에서 정할 수 없음. 어휘·어법 문항이면 why에 뜻과 규칙을 적고, 꼴이 맞지 않으면 trap은 빈 글로 둔다. 정답이 이상해 보여도 공식 정답을 따르고 까닭을 다시 찾는다. JSON만: {{"o":[{{"why":"","p":0,"trap":""}}]}} (o는 다섯)\n\n[공식 정답] {ans}\n\n'+t
    for r in range(3):
        w = ask(q, MM[0], W/f'W{k}_{i["no"]}_{r}.json', lambda w: len(w['o']) == 5 and all(e['why'] and e.get('trap', '') in O.TRAP+[''] and 0 <= int(e.get('p') or 0) <= len(z['psg']) for e in w['o']), G, t=600)
        if not w: return f'{k}#{i["no"]}', None, None
        c = ask(f'[까닭]의 줄 가운데 문항과 어긋나거나 공식 정답과 모순되거나 틀린 것의 번호(1~5)만 bad에 적는다. 짧다는 이유로는 적지 않는다. JSON만: {{"bad":[{{"i":1,"why":""}}]}}\n\n[공식 정답] {ans}\n\n{t}\n\n[까닭]\n'+'\n'.join(f'{n}. ({e.get("trap", "")}) {e["why"]}' for n, e in enumerate(w['o'], 1)), MM[1], W/f'C{k}_{i["no"]}_{r}.json', lambda c: isinstance(c['bad'], list), G, t=600)
        if c is None: return f'{k}#{i["no"]}', None, None
        if not c['bad']: break
        q += '\n\n[앞에 쓴 것에서 잘못됐다고 한 줄]\n'+'\n'.join(f'{e["i"]}번 선지: {e["why"]}' for e in c['bad'])
    return f'{k}#{i["no"]}', w['o'], [int(e['i']) for e in c['bad']]
if arg in ('solve', 'why'):
    import past133 as K
    Z = json.loads((P/'final151.json').read_text()); F = json.loads((P/'fig151.json').read_text()); A = {y: K.key(y, '언어이해') for y in Y}
    with ThreadPoolExecutor(8) as e:
        if arg == 'solve': R = [x for L in e.map(solve, [(k, z, F, A[int(k[:4])]) for k, z in Z.items()]) for x in L]; print('문항', len(R), '바로 둘 다 맞음', sum(set(r) == {a} for _, a, r, l in R), '볼 것', [x for x in R if x[3] or set(x[2]) != {x[1]}])
        else: R = list(e.map(why, [(k, z, F, A[int(k[:4])], i) for k, z in Z.items() for i in z['items']])); print('까닭', sum(bool(o) for _, o, _ in R), '/', len(R), '걸린 줄', [(i, b) for i, o, b in R if b])
    (P/f'{arg}151.json').write_text(json.dumps(R, ensure_ascii=False))
CK = '''그림 파일을 Read로 연다: {ps}
시험지의 "[{lo}~{hi}]" 묶음을 아래처럼 글로 옮겨 두었다. 원본과 한 줄씩 견준다. 문제를 풀지 않는다.
- fix: 글자, 숫자, 기호, 한자가 원본과 다르거나 빠지거나 두 번 적힌 곳. old는 아래 글에 있는 그대로의 짧은 토막(한 곳만 가리키게), new는 원본대로 고친 토막이다. 띄어쓰기, 문단 나눔, 따옴표 모양, 밑줄과 상자가 없는 것, 묶음에 있는데 아래에 없는 문항, 표를 줄로 푼 것은 적지 않는다. 다른 곳이 없으면 [].
- u: 원본에서 밑줄이 그어진 말 모두. at은 "psg"나 문항 번호, t는 아래 글에 있는 그대로의 밑줄 친 말이다. ㉠ 같은 표시에 밑줄이 이어지면 표시까지 넣는다. 없으면 [].
JSON만: {{"fix":[{{"old":"","new":""}}],"u":[{{"at":"psg","t":""}}]}}

'''
def ck(j):  # 앞서 글 파일에서 뽑아 쓰던 묶음도 원본과 견준다. 두 모델이 따로 보고, 다르면 셋째가 정한다
    x, cs = j; y = int(x['id'][1:5]); lo, hi = x['id'].split('_')[1].split('-'); z = dict(psg=x['psg'], items=x['items']); t = show0(z); q = CK.format(ps=', '.join(str(col(y, c)) for c in cs), lo=lo, hi=hi)
    ok = lambda r: isinstance(r['fix'], list) and isinstance(r['u'], list) and all(f['old'] != f['new'] for f in r['fix']); A = [ask(q+t, m, W/f'K{x["id"]}_{m}.json', ok, C, t=600) for m in MM]
    if not all(A): return x['id'], None
    key = lambda r: (sorted((nz(f['old']), nz(f['new'])) for f in r['fix'] if nz(f['old']) != nz(f['new'])), sorted((str(u['at']), nz(u['t'])) for u in r['u']))
    if key(A[0]) == key(A[1]): return x['id'], A[0]
    return x['id'], ask(q+t+'\n\n두 사람이 살핀 것이 아래와 같다. 다른 자리마다 원본을 다시 보고 맞는 것만 남긴 하나를 같은 JSON으로 답한다. 둘 다 틀렸으면 뺀다.\n'+'\n'.join(json.dumps(a, ensure_ascii=False) for a in A), MM[0], W/f'K{x["id"]}_z.json', ok, C, t=600)
if arg == 'check':
    from past148 import F as V; E = json.loads((P/'기출_before151.json' if (P/'기출_before151.json').exists() else V).read_text())['verbal']; (P/'기출_before151.json').exists() or (P/'기출_before151.json').write_bytes(V.read_bytes()); L = json.loads((P/'where151.json').read_text()); J = []
    for x in E:
        w = L[x['id'][1:5]]; r = x['id'].split('_')[1]; k = [n for n, _ in w]; s = w[k.index(r)][1]; i = k.index(r.split('-')[1]); e = w[i+1][1] if i+1 < len(w) else max(c for _, c in w); J.append((x, list(range(s, max(s, e)+1))))
    [col(int(x['id'][1:5]), c) for x, cs in J for c in cs]
    with ThreadPoolExecutor(5) as e: Z = dict(e.map(ck, J))
    (P/'check151.json').write_text(json.dumps(Z, ensure_ascii=False)); print('본 묶음', sum(bool(z) for z in Z.values()), '/', len(Z), '고칠 곳', sum(len(z['fix']) for z in Z.values() if z), '밑줄', sum(len(z['u']) for z in Z.values() if z))
g3 = lambda t: {nz(t)[i:i+3] for i in range(len(nz(t))-2)}
def merge(E, log=print):
    """기출 묶음에 되살린 문항을 넣고, 전에 뽑은 묶음은 원본과 견준 대로 고친다. past148.py write가 부른다"""
    import past133 as K
    Z = json.loads((P/'final151.json').read_text()); F = json.loads((P/'fig151.json').read_text()); S = {i: (a, r, l) for i, a, r, l in json.loads((P/'solve151.json').read_text())}; WY = {i: (o, b) for i, o, b in json.loads((P/'why151.json').read_text())}; CK1 = json.loads((P/'check151.json').read_text()); X = {x['id']: x for x in E['verbal']}; no = []; fx = un = 0; lost = []
    for i, x in X.items():
        for e in x['items']:  # 밑줄 친 말 뒤에서 끊긴 물음을 잇고, 물음 끝에 한 번 더 뽑힌 말을 지운다
            e['stem'] = re.sub(r'(?<!\n)\n(?=(에|의|와|과|을|를|은|는|이|가)\s?[^\n])', '', e['stem']); q = e['stem'].split('\n\n')
            if len(q) > 1 and len(q[-1]) < 30 and nz(q[-1]) in nz(''.join(q[:-1])): e['stem'] = '\n\n'.join(q[:-1])
        k = 0
        while k < len(x['psg']):  # 앞 문단에 이미 든 토막은 빼고, 숫자 가운데에서 끊긴 문단은 잇는다. 까닭의 문단 번호도 옮긴다
            a = x['psg'][k]; cut = k and len(nz(a)) > 15 and nz(a) in nz(x['psg'][k-1]); tie = k and x['psg'][k-1].endswith('～') and a[:1].isdigit()
            if cut or tie:
                if tie: x['psg'][k-1] += re.sub(r'^(\d+)\. ', r'\1.', a)
                del x['psg'][k]
                for e in x['items']: e['p'] = [v-1 if v > k else v for v in e['p']]
            else: k += 1
        c = CK1.get(i) or dict(fix=[], u=[])
        def sub(at, old, new, all_=False):  # at: psg, 번호, 또는 None(어디든 한 곳)
            H = [(x['psg'], n) for n in range(len(x['psg']))] if at in (None, 'psg') else []
            for it in x['items']:
                if at in (None, str(it['no'])): H += [(it, 'stem')]+[(it['opt'], n) for n in range(5)]
            if '1. ' in old and '1. ' in new: old, new = old.split('1. ')[0].rstrip(), new.split('1. ')[0].rstrip()  # 물음 끝에 딸려 온 표 제목
            q = re.compile(r'\s*'.join(map(re.escape, re.sub(r'\s', '', old)))); h = [(o, k) for o, k in H if q.search(o[k])]
            if len(h) != 1 and not (all_ and h): return False
            o, k = h[0]; o[k] = q.sub(lambda m: new, o[k], count=1).strip(); return True
        for f in c['fix']:
            if sub(None, f['old'], f['new']): fx += 1
            else: lost.append((i, f['old'][:30], f['new'][:30]))
        for u in c['u']:
            if '<u>' not in u['t'] and u['t'].strip() and sub(str(u['at']), u['t'], f'<u>{u["t"]}</u>', True): un += 1
    for k, z in (json.loads((P/'again151.json').read_text()) if (P/'again151.json').exists() else {}).items():  # 표째 다시 옮긴 문항
        for e in z['items']: next(i for i in X['V'+k]['items'] if i['no'] == int(e['no'])).update(stem=e['stem'], opt=e['opt'])
    for k, z in Z.items():
        i = 'V'+k; fig = F.get(k, {}); A = K.key(int(k[:4]), '언어이해'); its = []
        for e in z['items']:
            n = int(e['no']); key = f'{k}#{n}'; a, r, l = S[key]; o, b = WY[key]; assert a == A[n]
            if not o or r.count(a) < 2 or l: no.append(key); continue
            its.append(dict(no=n, stem=e['stem'], opt=e['opt'], ans=a, why=[None if m in b else w['why'] for m, w in enumerate(o, 1)], p=[int(w.get('p') or 0) for w in o], trap=[w.get('trap', '') for w in o], **({'fig': fig[str(n)]} if str(n) in fig else {})))
        if i in X:
            x = X[i]; N = [g3(p) for p in z['psg']]; mp = {0: 0, **{q: max(range(len(N)), key=lambda m: len(g3(p) & N[m]))+1 for q, p in enumerate(x['psg'], 1)}}
            for e in x['items']: e['p'] = [mp.get(v, 0) for v in e['p']]
            x['psg'] = z['psg']; x['items'] = sorted([*x['items'], *its], key=lambda e: e['no'])
        elif z['psg']: x = X[i] = dict(id=i, psg=z['psg'], items=its)
        else:  # 글이 딸리지 않은 어휘·어법 문항은 해마다 하나로 묶는다
            h = next((w for w in X.values() if w.get('solo') == k[:4]), None)
            if h: h['items'] += its
            else: X['solo'+k[:4]] = dict(id=i, psg=[], items=its, solo=k[:4])
            continue
        if 'psg' in fig: x['fig'] = fig['psg']
    for x in X.values():
        if 'solo' in x: x['id'] = f'V{x.pop("solo")}_{x["items"][0]["no"]}-{x["items"][-1]["no"]}'
    old = lambda x: not x['psg']  # 요즘 시험에 없는 어휘·어법·쓰기는 맨 뒤에 둔다
    E['verbal'] = sorted((x for x in X.values() if x['items']), key=lambda x: (old(x), x['id'][1:5] < '2013', x['id'][1:5], int(x['id'].split('_')[1].split('-')[0])))
    log('언어이해 묶음', len(E['verbal']), '문항', sum(len(x['items']) for x in E['verbal']), '못 넣은 것', no, '글자 고침', fx, '못 고침', lost[:12], '밑줄', un, '그림 묶음', sum('fig' in x or any('fig' in i for i in x['items']) for x in E['verbal'])); return E
if arg == 'add':
    import copy; from past148 import F as V; E = json.loads((P/'기출_before151.json').read_text()); E = merge(E); g = V.parent/'그림'; import shutil
    for x in E['verbal']:
        for n in [*x.get('fig', {}).values(), *(v for i in x['items'] for v in i.get('fig', {}).values())]: shutil.copy(G/n, g/n)
    if 'write' in sys.argv: V.write_text(json.dumps(E, ensure_ascii=False)); print('씀', V.stat().st_size)
AGAIN = {2011: [35], 2012: [17, 32], 2015: [16], 2016: [32]}  # 표가 줄로 풀려 칸을 알 수 없던 문항. 같은 차례로 원본에서 다시 옮긴다
if arg == 'again':
    (P/'miss151.json').rename(P/'miss151_0.json')
    try: (P/'miss151.json').write_text(json.dumps({str(y): AGAIN.get(y, []) for y in Y})); U = units()
    finally: (P/'miss151_0.json').rename(P/'miss151.json')
    n0 = name; name = lambda u: n0(u)+'x'; [col(u[0], c) for u in U for c in u[5]]
    with ThreadPoolExecutor(8) as e: list(e.map(read, [(u, m) for u in U for m in MM])); Z = list(e.map(settle, U))
    import past133 as K
    fz = {n0(u): dict(z, u=u) for u, z, _ in Z if z}; print(len(fz), '/', len(U), [w for *_, w in Z], '그림', [k for k, z in fz.items() if z['fig']])
    with ThreadPoolExecutor(5) as e: s = [x for L in e.map(solve, [(k+'x', z, {}, K.key(int(k[:4]), '언어이해')) for k, z in fz.items()]) for x in L]; print(s)
    (P/'again151.json').write_text(json.dumps(fz, ensure_ascii=False))
