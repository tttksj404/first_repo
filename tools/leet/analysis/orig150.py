"""빠진 추리 기출을 원본 쪽 그림에서 되살린다(1단계). 쪽마다 어느 문항이 시작되는지 찾는다. python orig150.py where
입력: past133/orig/r연도.pdf(보관함 원본의 사본), past133/miss150.json(빠진 문항). 기출 글과 그림은 레포에 넣지 않는다."""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pymupdf
P = Path.home()/'.cache/leet_work/past133'; W = P/'tr150'; W.mkdir(exist_ok=True); Y = [y for y in range(2009, 2025) if y not in (2015, 2016)]
def ask(q, m, f, ok, d, n=3, t=300):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(n):
        try:
            r = subprocess.run(['claude', '-p', q, '--model', m, '--allowedTools', 'Read', '--add-dir', str(d)], capture_output=True, text=True, timeout=t, cwd=d, stdin=subprocess.DEVNULL).stdout
            z = json.loads(re.search(r'\{.*\}', r, re.S)[0]); assert ok(z); f.write_text(json.dumps(z, ensure_ascii=False)); return z
        except Exception as e: err = (type(e).__name__, str(e)[:80])
    print('못 물음', f.name, err, flush=True)
def sheet(y, k):  # 네 쪽을 한 장에
    f = P/f'col150/s{y}_{k}.png'
    if not f.exists():
        d = pymupdf.open(P/f'orig/r{y}.pdf'); o = pymupdf.open(); g = o.new_page(width=1684, height=2382)
        for i in range(4):
            if k*4+i < len(d):
                a = pymupdf.open(); a.insert_pdf(d, from_page=k*4+i, to_page=k*4+i); x = d[k*4+i].get_pixmap(dpi=80); g.insert_image(pymupdf.Rect(i % 2*842, i//2*1191, i % 2*842+842, i//2*1191+1191), pixmap=x)
        g.get_pixmap(dpi=72).save(f)
    return f
def where(j):
    y, k = j; f = sheet(y, k); q = f'그림 파일 {f} 를 Read로 연다. 시험지 네 쪽이 2×2로 놓여 있고(왼위 0, 오른위 1, 왼아래 2, 오른아래 3) 쪽마다 왼단(L)과 오른단(R)이 있다. 단마다 그 안에서 시작하는 문항 번호를 위에서부터 적는다. 문항 번호는 물음 앞의 굵은 "12." 꼴이다. 보기 속 번호나 "[13~14]" 같은 묶음 머리는 세지 않는다. 빈 자리나 없는 쪽은 []. JSON만: {{"0L":[],"0R":[],"1L":[],"1R":[],"2L":[],"2R":[],"3L":[],"3R":[]}}'
    return y, k, ask(q, 'claude-sonnet-5-6', W/f'where_{y}_{k}.json', lambda z: len(z) == 8, P/'col150')
if __name__ == '__main__' and sys.argv[1] == 'where':
    J = [(y, k) for y in Y for k in range((len(pymupdf.open(P/f'orig/r{y}.pdf'))+3)//4)]
    for j in J: sheet(*j)
    with ThreadPoolExecutor(6) as e: Z = list(e.map(where, J))
    O = {}
    for y in Y:
        L = [(n, k*4+int(c[0]), c[1]) for yy, k, z in Z if yy == y and z for c in sorted(z) for n in z[c]]; O[y] = L; s = [n for n, *_ in L]; print(y, len(s), '차례 맞음' if s == list(range(1, len(s)+1)) else s, flush=True)
    (P/'where150.json').write_text(json.dumps(O))
RD = '''그림 파일을 Read로 연다: {ps}
시험지 한 단씩이고 차례대로 이어진다. 이 가운데 {n}번 문항만 원본 글자 그대로 옮겨 적는다. 문항은 "{n}." 물음에서 시작해 선지 ⑤에서 끝난다. 단이 바뀌면 다음 그림으로 이어진다. 맞춤법이 이상해도 고치지 않고, 빠뜨리거나 보태지 않는다. 문제를 풀지 않는다.
- group: 이 문항이 "[12~13] 다음 글을 읽고 물음에 답하시오."처럼 다른 문항과 함께 쓰는 글에 딸렸으면 그 머리말과 글 전체. 아니면 빈 글.
- stem: 물음부터 선지 앞까지. 번호는 뺀다. 문단 안의 줄바꿈은 이어 붙이고 문단 사이는 \\n\\n으로 띄운다. <보기>·<조건> 같은 이름표와 ㄱ. ㄴ. ㄷ., ◦로 시작하는 줄은 저마다 한 문단이다. 상자 테두리는 적지 않는다.
- 표는 마크다운 표(| 가 | 나 |, 둘째 줄은 | --- | --- |)로 칸마다 정확히 옮긴다. 합친 칸은 해당하는 칸마다 같은 말을 되풀이해 적는다. 수식은 유니코드로 한 줄에 적는다(첨자 x₁ x², 분수 a/b, → ¬ ∧ ∨ ≤).
- 글이나 표로 옮길 수 없는 그림(그래프, 도형, 지도, 배치도, 화살표 그림)만 그 자리에 한 문단으로 [그림1], [그림2]라고 적고 fig에 넣는다. 글과 화살표뿐이라 한 줄로 옮길 수 있으면 글로 적는다. box는 그 그림을 담은 파일 이름과, 그림에 딸린 축 이름·범례·제목까지 넉넉히 감싼 네모의 왼쪽·위·오른쪽·아래 자리를 파일 가로와 세로에 대한 비율(0~1)로 적는다.
- opt: 선지 다섯, 번호는 뺀다. 선지가 표의 줄이면 "ㄱ: 증가, ㄴ: 감소"처럼 열 이름을 붙인 한 줄로 적는다. 선지 자체가 그림이면 opt는 "①번 그림" … "⑤번 그림"으로 적고, 다섯 그림을 번호까지 모두 감싼 네모를 stem 끝의 마지막 [그림]으로 넣는다.
JSON만: {{"group":"","stem":"","opt":["","","","",""],"fig":[{{"id":1,"file":"","box":[0,0,1,1],"what":""}}]}}'''
MM = ('claude-opus-5-6', 'claude-sonnet-5-6')
def cols(y, n):  # 문항이 시작되는 단부터 다음 문항이 시작되는 단까지. 묶음 글이 앞에 있을 수 있어 앞 단도 준다
    L = json.loads((P/'where150.json').read_text())[str(y)]; C = [(a, p*2+(c == 'R')) for a, p, c in L]; s = dict(C)[n]; e = dict(C).get(n+1, s+1); first = [a for a, c in C if c == s][0] == n
    return [f'{y}_{c//2:02d}_{c % 2}.png' for c in range(s-(1 if first and s else 0), max(s, min(e, s+2))+1)]
def okr(z): return z['stem'] and len(z['opt']) == 5 and all(z['opt']) and all(f'[그림{f["id"]}]' in z['stem'] and len(f['box']) == 4 for f in z['fig'])
def read(j):
    y, n, m = j; c = [x for x in cols(y, n) if (P/'col150'/x).exists()]; return ask(RD.format(ps=', '.join(str(P/'col150'/x) for x in c), n=n), m, W/f'R{y}_{n}_{m}.json', okr, P/'col150')
if __name__ == '__main__' and sys.argv[1] == 'read':
    M = json.loads((P/'miss150.json').read_text()); J = [(y, n, m) for y in Y for n in M[str(y)] for m in MM]; J = [j for j in J if not (W/f'R{j[0]}_{j[1]}_{j[2]}.json').exists()][:int(sys.argv[2]) if len(sys.argv) > 2 else None]
    with ThreadPoolExecutor(6) as e: Z = list(e.map(read, J))
    print('읽은 것', sum(bool(z) for z in Z), '/', len(J), '그림', sum(len(z['fig']) for z in Z if z))
import difflib, unicodedata as U
nz = lambda t: re.sub(r'-{3,}|[\s|◦○o:"“”\'‘’*]', '', U.normalize('NFKC', t).translate(str.maketrans('∼～〜ᆞㆍ・−–', '~~~···--')))
flat = lambda z: '\n'.join([z['group'], z['stem'], *z['opt']])
def diffs(a, b):
    a, b = nz(flat(a)), nz(flat(b)); return [(a[max(0, i-10):i]+'【'+a[i:j]+'】'+a[j:j+8], b[max(0, k-10):k]+'【'+b[k:l]+'】'+b[l:l+8]) for o, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o != 'equal']
def settle(j):  # 두 옮김이 다르면 원본을 다시 보고 하나로 정한다. 그런 다음 다른 모델이 원본과 한 번 더 견준다
    y, n = j; Z = [json.loads(f.read_text()) if (f := W/f'R{y}_{n}_{m}.json').exists() else None for m in MM]
    if not all(Z): return y, n, None, '옮긴 것 없음'
    c = [str(P/'col150'/x) for x in cols(y, n)]; D = diffs(*Z); base = RD.format(ps=', '.join(c), n=n)
    if D: z = ask(base+'\n\n두 사람이 옮긴 것이 아래와 같이 다르다. 다른 자리마다 원본 그림을 다시 보고 원본에 있는 대로 하나로 정해, 완성본을 같은 JSON으로만 답한다.\n[첫째]\n'+json.dumps(Z[0], ensure_ascii=False)+'\n[둘째]\n'+json.dumps(Z[1], ensure_ascii=False)+'\n[다른 자리]\n'+'\n'.join(f'{a} / {b}' for a, b in D[:60]), MM[0], W/f'S{y}_{n}.json', okr, P/'col150')
    else: z = Z[0]
    if not z: return y, n, None, '못 정함'
    for r in range(3):
        v = ask(f'그림 파일을 Read로 연다: {", ".join(c)}\n시험지의 {n}번 문항을 아래처럼 글로 옮겼다. 원본과 한 줄씩 견주어 글자, 숫자, 기호, 표의 칸이 다르거나 빠진 곳을 모두 적는다. 표를 마크다운으로 바꾼 것, 합친 칸을 되풀이한 것, 밑줄과 상자 테두리와 줄바꿈이 없는 것, 띄어쓰기는 다름으로 치지 않는다. [그림N]은 그림이 들어갈 자리다. 문제를 풀지 않는다. JSON만: {{"bad":[{{"now":"옮긴 글의 자리","orig":"원본에 있는 그대로"}}]}}\n\n[함께 쓰는 글]\n{z["group"]}\n\n[문항]\n{z["stem"]}\n\n[선지]\n'+'\n'.join(z['opt']), MM[1] if r % 2 == 0 else MM[0], W/f'V{y}_{n}_{r}.json', lambda v: isinstance(v['bad'], list), P/'col150')
        if v is None: return y, n, None, '못 견줌'
        if not v['bad']: return y, n, z, len(D)
        z2 = ask(base+'\n\n옮긴 것이 아래와 같은데, 살핀 사람이 몇 곳이 원본과 다르다고 했다. 자리마다 원본 그림을 다시 보고 원본에 있는 대로 고친 완성본을 같은 JSON으로만 답한다. 살핀 사람이 틀렸으면 그대로 둔다.\n[옮긴 것]\n'+json.dumps(z, ensure_ascii=False)+'\n[다르다고 한 곳]\n'+json.dumps(v['bad'], ensure_ascii=False), MM[0], W/f'F{y}_{n}_{r}.json', okr, P/'col150')
        if not z2: return y, n, None, '못 고침'
        same = not diffs(z, z2); z = z2
        if same: return y, n, z, len(D)  # 원본을 다시 보고도 바꿀 것이 없었다
    return y, n, z, '세 번 고침'
if __name__ == '__main__' and sys.argv[1] == 'settle':
    M = json.loads((P/'miss150.json').read_text()); J = [(y, n) for y in Y for n in M[str(y)]]
    with ThreadPoolExecutor(6) as e: Z = list(e.map(settle, J))
    (P/'final150.json').write_text(json.dumps({f'R{y}_{n}': z for y, n, z, _ in Z if z}, ensure_ascii=False)); print('정한 것', sum(bool(z) for _, _, z, _ in Z), '/', len(Z), '두 옮김이 같던 것', sum(w == 0 for *_, w in Z), '볼 것', [(y, n, w) for y, n, z, w in Z if isinstance(w, str)])
G = P/'fig150'; G.mkdir(exist_ok=True)
EDGE = 'R2009_25_1 R2009_36_1 R2009_37_1 R2010_30_1 R2011_16_1 R2012_12_1 R2012_12_2 R2012_33_1 R2012_34_1 R2013_26_1 R2013_26_2 R2014_29_1 R2014_29_2 R2022_36_1 R2023_19_1 R2023_30_1 R2024_39_1 R2024_39_2'.split()  # 눈으로 보고 가장자리에 옆 글자나 상자 선이 낀 것
def trim(im):  # 가장자리의 상자 선을 지우고, 가장자리에 닿은 얇은 토막(잘린 옆 글자)을 뺀다
    import numpy as np
    A = np.array(im); K = A < 170
    for ax in (0, 1):
        n = K.shape[1-ax]; L = K.mean(axis=ax) > .6; m = max(1, int(n*.06))
        for r in [*range(m), *range(n-m, n)]:
            if L[r]:
                for q in range(max(0, r-2), min(n, r+3)): A[(slice(None), q) if ax == 0 else (q, slice(None))] = 255
    x = [0, A.shape[0], 0, A.shape[1]]
    for _ in range(2):
        for ax in (0, 1):
            for end in (0, 1):
                S = A[x[0]:x[1], x[2]:x[3]] < 170; v = S.any(axis=1-ax); v = v[::-1] if end else v; n = len(v); i = 0
                if v[:4].any():
                    while i < n and v[i:i+5].any(): i += 1
                    if i < n*.1: x[ax*2+end] += -i if end else i
    return __import__('PIL.Image').Image.fromarray(A[x[0]:x[1], x[2]:x[3]])
def crop(i, z):  # 모델이 준 네모를 조금 넓혀 원본 PDF에서 또렷하게 자르고 흰 테두리를 뺀다
    import io; from PIL import Image, ImageOps
    out = {}
    for f in z['fig']:
        s = re.search(r'(\d{4})_(\d\d)_(\d)', f['file']); y, p, c = map(int, s.groups()); ov = json.loads((P/'box150.json').read_text()).get(f'{i}_{f["id"]}') if (P/'box150.json').exists() else None
        d = pymupdf.open(P/f'orig/r{y}.pdf')[p]; r = d.rect; m = r.width/2; a, b = ((0, m+4), (m-4, r.width))[c]; x0, y0, x1, y1 = ov or f['box']
        if not ov: x0, y0, x1, y1 = x0-.015, y0-.006, x1+.015, y1+.006
        q = pymupdf.Rect(a+(b-a)*max(0, x0), r.height*max(0, y0), a+(b-a)*min(1, x1), r.height*min(1, y1)); im = Image.open(io.BytesIO(d.get_pixmap(clip=q, dpi=200).tobytes('png'))).convert('L')
        im = trim(im) if f'{i}_{f["id"]}' in EDGE else im; k = ImageOps.invert(im).point(lambda v: 255 if v > 40 else 0).getbbox(); im = im.crop(k) if k else im; n = f'{i}_{f["id"]}.png'; ImageOps.expand(im, 8, 255).quantize(16).save(G/n, optimize=True); out[str(f['id'])] = n
    return out
if __name__ == '__main__' and sys.argv[1] == 'crop':
    Z = json.loads((P/'final150.json').read_text()); F = {i: crop(i, z) for i, z in Z.items() if z['fig']}; (P/'fig150.json').write_text(json.dumps(F)); print('그림 문항', len(F), '그림', sum(map(len, F.values())), '바이트', sum(f.stat().st_size for f in G.glob('*.png')))
TRAP = ['맞음', '범위', '방향', '주체', '조건', '섞음', '없음']
def show(i, z, F):
    t = ('[함께 쓰는 글]\n'+z['group']+'\n\n' if z['group'] else '')+f'[문항]\n{z["stem"]}\n'+'\n'.join(f'{n}. {o}' for n, o in enumerate(z['opt'], 1)); return t+(('\n\n[그림 파일] 먼저 Read로 연다.\n'+'\n'.join(f'[그림{k}] {G/v}' for k, v in F[i].items())) if i in F else '')
def solve(j):
    i, z, F, ans = j; t = show(i, z, F); no = '' if i in F else ' 도구를 쓰지 않는다.'; R = []
    for m, r in (('claude-opus-5-6', 0), ('claude-sonnet-5-6', 0), ('claude-opus-5-6', 1), ('claude-opus-5-6', 2)):
        s = ask(f'시험 문항을 푼다. 휴대폰 화면에 보이는 글과 그림이 아래 전부다. ans는 답 번호, lost는 글이나 그림이 빠지거나 잘려 풀 수 없을 때만 무엇이 빠졌는지 적고 아니면 빈 글이다.{no} JSON만: {{"ans":1,"lost":""}}\n\n'+t, m, W/f'A{i}_{m}_{r}.json', lambda s: s['ans'] is None or 0 <= int(s['ans']) <= 5, G, t=600)
        R.append((int(s['ans'] or 0), s['lost']) if s else (0, '못 물음'))
        if r == 0 and m == MM[1] and all(a == ans and not l for a, l in R): break
        if r and R[-1][0] == ans and not R[-1][1]: break
    return i, R, sum(a == ans for a, _ in R), [l for _, l in R if l]
def why(j):
    i, z, F, ans = j; t = show(i, z, F); q = f'공식 정답을 받고 선지마다 왜 답이거나 답이 아닌지 적는다. why는 근거를 짚은 한두 문장(90자 안팎), p는 0, trap은 그 선지의 진술이 맞으면 "맞음", 틀리면 틀린 꼴 하나다. 범위: 글보다 넓거나 세게 말함. 방향: 원인과 결과나 늘고 줆을 뒤집음. 주체: 남의 주장으로 돌림. 조건: 단서나 예외를 빠뜨림. 섞음: 따로인 두 내용을 이음. 없음: 글에서 정할 수 없음. 선지가 ㄱ, ㄴ, ㄷ의 묶음이나 숫자, 이름이면 why에 어느 보기나 계산 때문인지 적고 trap은 답인 선지만 "맞음"으로 한다. 정답이 이상해 보여도 공식 정답을 따르고 까닭을 다시 찾는다. JSON만: {{"o":[{{"why":"","p":0,"trap":""}}]}} (o는 다섯)\n\n[공식 정답] {ans}\n\n'+t
    for r in range(3):
        w = ask(q, MM[0], W/f'W{i}_{r}.json', lambda w: len(w['o']) == 5 and all(e['why'] and e.get('trap', '') in TRAP+[''] for e in w['o']), G, t=600)
        if not w: return i, None, None
        c = ask(f'[까닭]의 줄 가운데 문항과 어긋나거나 공식 정답과 모순되거나 계산이 틀린 것의 번호(1~5)만 bad에 적는다. 짧다는 이유로는 적지 않는다. JSON만: {{"bad":[{{"i":1,"why":""}}]}}\n\n[공식 정답] {ans}\n\n{t}\n\n[까닭]\n'+'\n'.join(f'{n}. ({e.get("trap", "")}) {e["why"]}' for n, e in enumerate(w['o'], 1)), MM[1], W/f'C{i}_{r}.json', lambda c: isinstance(c['bad'], list), G, t=600)
        if c is None: return i, None, None
        if not c['bad']: break
        q += '\n\n[앞에 쓴 것에서 잘못됐다고 한 줄]\n'+'\n'.join(f'{e["i"]}번 선지: {e["why"]}' for e in c['bad'])
    return i, w['o'], [int(e['i']) for e in c['bad']]
if __name__ == '__main__' and sys.argv[1] in ('solve', 'why'):
    import past133 as K
    Z = json.loads((P/'final150.json').read_text()); F = json.loads((P/'fig150.json').read_text()); A = {y: K.key(y, '추리논증') for y in Y}; J = [(i, z, F, A[int(i[1:5])][int(i.split('_')[1])]) for i, z in Z.items()]
    with ThreadPoolExecutor(6) as e: R = list(e.map(solve if sys.argv[1] == 'solve' else why, J))
    (P/f'{sys.argv[1]}150.json').write_text(json.dumps(R, ensure_ascii=False))
    if sys.argv[1] == 'solve': print('문항', len(R), '바로 둘 다 맞음', sum(len(r[1]) == 2 for r in R), '볼 것', [(i, a, [x for x, _ in r], c, l) for (i, r, c, l), (*_, a) in zip(R, J) if l or c < 2])
    else: print('까닭', sum(bool(o) for _, o, _ in R), '/', len(R), '검사에 걸린 줄', [(i, b) for i, o, b in R if b])

if __name__ == '__main__' and sys.argv[1] == 'add':  # 풀이로 확인된 것만 묶고 그림은 보관함에 둔다
    import shutil; import past133 as K; from past148 import F as V, broken
    Z = json.loads((P/'final150.json').read_text()); FG = json.loads((P/'fig150.json').read_text()); S = {i: (r, c, l) for i, r, c, l in json.loads((P/'solve150.json').read_text())}; WY = {i: (o, b) for i, o, b in json.loads((P/'why150.json').read_text())}; HAND = json.loads((P/'hand150.json').read_text()) if (P/'hand150.json').exists() else {}
    A = {y: K.key(y, '추리논증') for y in Y}; R, no = [], []; g = V.parent/'그림'; g.mkdir(exist_ok=True)
    for i, z in Z.items():
        r, c, l = S[i]; o, b = WY[i]; it = dict(no=int(i.split('_')[1]), stem=z['stem'], opt=z['opt'])
        if HAND.get(i) == '뺌' or (c == 0 and i not in HAND) or not o or broken(it): no.append(i); continue
        it.update(ans=A[int(i[1:5])][it['no']], why=[None if n in b else e['why'] for n, e in enumerate(o, 1)], p=[0]*5, trap=[e.get('trap', '') for e in o])
        if i in FG: it['fig'] = FG[i]; [shutil.copy(G/n, g/n) for n in FG[i].values()]
        R.append(dict(id=i, psg=[z['group']] if z['group'] else [], items=[it]))
    (P/'add150.json').write_text(json.dumps(R, ensure_ascii=False)); print('넣을 것', len(R), '못 넣은 것', no, '지운 까닭', sum(w is None for x in R for w in x['items'][0]['why']), '그림', len(list(g.glob('*.png'))))
