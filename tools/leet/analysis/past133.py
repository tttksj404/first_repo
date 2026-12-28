"""보관함의 기출 글에서 언어이해 묶음과 추리논증 문항, 공식 정답(홀수형)을 뽑는다. 뽑은 글은 레포 밖에만 둔다. python past133.py"""
import re, json, pathlib, unicodedata as U, collections as C
nf = lambda s: U.normalize('NFC', s); V = pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note'; R = V/'02. Resources/LEET/01. 기출 텍스트화'; O = pathlib.Path.home()/'.cache/leet_work/past133'; O.mkdir(exist_ok=True); D = '①②③④⑤'
def find(y, s, ans): c = [p for p in R.rglob('*.md') if nf(str(p.relative_to(R))).startswith(str(y)) and s in nf(p.name) and ('정답' in nf(p.name)) == ans and '짝' not in nf(p.name) and '예비' not in nf(p.name)]; c = [p for p in c if 'vision' in nf(p.name)] or c; assert len(c) == 1, (y, s, c); return nf(c[0].read_text())
def key(y, s):
    t = find(y, s, True); z = re.findall(r'(?m)^(\d+): ?([①-⑤])', t)
    if z: return {int(a): D.index(c)+1 for a, c in z}
    m = re.search(r'홀수?형', t); u = t[m.start():] if m else t; e = u.find('짝'); a = {}
    for n, x in re.findall(r'(?<!\d)(\d{1,2})\s*\|?\s*([①-⑤])', u[:e] if m and e > 0 else u): a.setdefault(int(n), D.index(x)+1)
    return a
def clean(t): t = re.sub(r'\s*\* 확인 사항.*', '', t, flags=re.S); t = re.sub(r'\s*\n\n(\d{1,2})\. (?=\d)', r' \1.', t); return '\n\n'.join(x.strip() for x in t.split('\n\n') if x.strip() and not re.match(r'^(20\d\d학년도 (법학|언어|추리)|제\d교시|.*\| ?\d+$|\d+ ?\|)', x.strip()) and not re.fullmatch(r'\d{1,2}|언어이해|추리논증|홀수형|\* 확인 사항.*', x.strip()))
def items(t, lo, hi):
    P = [(int(m[1]), m.start(), m.end()) for m in re.finditer(r'(?m)^(\d{1,2})\s*\.\s*', t)]; q, w = [], lo
    for n, a, b in P:
        if n == w and w <= hi: q.append((n, a, b)); w += 1
    r = []
    for i, (n, a, b) in enumerate(q):
        s = t[b:q[i+1][1] if i+1 < len(q) else len(t)]; k = [s.find(c) for c in D]
        r.append(dict(no=n, a=a, stem=clean(s[:k[0]]), opt=[clean(s[k[j]+1:k[j+1] if j < 4 else len(s)]) for j in range(5)]) if min(k) >= 0 and k == sorted(k) else dict(no=n, a=a, bad=1))
    return r
def verbal(y):
    t = find(y, '언어이해', False); K = key(y, '언어이해'); H = list(re.finditer(r'(?m)^\[\s*(\d+)\s*[~∼～\-–]\s*(\d+)\s*\][^\n]*\n', t)); Z = []
    for i, m in enumerate(H):
        lo, hi = int(m[1]), int(m[2]); s = t[m.end():H[i+1].start() if i+1 < len(H) else len(t)]; q = items(s, lo, hi)
        if len(q) != hi-lo+1 or any('bad' in x for x in q): Z.append(dict(id=f'V{y}_{lo}-{hi}', bad='문항')); continue
        Z.append(dict(id=f'V{y}_{lo}-{hi}', psg=clean(s[:q[0]['a']]), items=[dict(no=x['no'], stem=dedupe(x['stem']), opt=[re.sub(r'\s*\|\s*', ' / ', o.split('\n\n')[0].strip(' |')) if '|' in o else o for o in x['opt']], ans=K.get(x['no'])) for x in q]))
    return Z
def dedupe(s):  # 표를 옮기며 같은 줄이 두 번 적힌 것을 하나로
    P = [x for x in s.split('\n\n') if x.strip()]; nz = lambda x: re.sub(r'[\s|·.]', '', x); K = []
    for i, x in enumerate(P):
        rest = nz(''.join(P[i+1:])); L = [nz(l) for l in x.split('\n') if nz(l)]
        if len(nz(x)) > 12 and all(l in rest for l in L): continue
        K.append(x)
    return '\n\n'.join(K)
def reason(y):  # 번호가 빠진 해가 있어 선지 다섯이 한 벌인 것으로 끊는다
    pt = O.parent/f'page121/{y}.txt'; t = nf(pt.read_text()) if pt.exists() else find(y, '추리논증', False); K = key(y, '추리논증'); t = t.split('* 확인 사항')[0]; t = t[t.find('홀수형'):] if '홀수형' in t[:4000] else t; B = list(re.finditer(r'①((?:(?!①).)*?)②((?:(?!①).)*?)③((?:(?!①).)*?)④((?:(?!①).)*?)⑤((?:(?!\n\n|①|\n\s*\**\d{1,2}\s*\.\s|\n\s*\[\d).)*)', t, re.S)); Z = []; e = 0
    G, u = [], 0  # 물음표가 없는 틈 뒤의 벌은 앞 문항의 표 선지가 두 번 뽑힌 것이다
    for m in B: G.append((u, m, '?' in t[u:m.start()] and m.start()-u >= 60)); u = m.end()
    G = [(a, m) for a, m, ok in G if ok]; hi = len(K)
    if y == 2012 and len(G) == len(K)-1: hi = 30  # 뒤쪽 그림 선지 문항 하나가 안 뽑혔다. 30번까지는 풀이 답과 정답표가 맞물리는 것을 보았다
    elif len(G) != len(K): print('문항 수가 안 맞음', y, len(G), len(K)); return []
    for n, (e, m) in enumerate(G[:hi], 1):
        s = re.sub(r'^.*\n\s*\**%d\s*\.\s(?!\d)' % n, '', '\n'+t[e:m.start()], count=1, flags=re.S); s = dedupe(clean(re.sub(r'^◦.*$', '', s, flags=re.M))); s = re.sub(r'^\d{1,2}\s*\.\s*', '', s); op = [clean(x) for x in m.groups()]
        if any('|' in o or '\n\n' in o or not o for o in op) or max(map(len, op)) > 260: continue  # 선지가 표이거나 깨졌다
        Z.append(dict(id=f'R{y}_{n}', psg='', items=[dict(no=n, stem=s, opt=op, ans=K[n])]))
    return Z
def verbal0(y):  # 문항 번호가 빠진 해. 묶음 머리의 문항 수와 선지 벌의 수가 같을 때만 쓴다
    t = find(y, '언어이해', False).split('* 확인 사항')[0]; K = key(y, '언어이해'); H = list(re.finditer(r'(?m)^\[\s*(\d+)\s*[~∼～\-–]\s*(\d+)\s*\][^\n]*\n', t)); Z = []
    for i, m in enumerate(H):
        lo, hi = int(m[1]), int(m[2]); s = t[m.end():H[i+1].start() if i+1 < len(H) else len(t)]; I = f'V{y}_{lo}-{hi}'
        B = list(re.finditer(r'①((?:(?!①).)*?)②((?:(?!①).)*?)③((?:(?!①).)*?)④((?:(?!①).)*?)⑤((?:(?!\n\n|①).)*)', s, re.S))
        if len(B) != hi-lo+1: Z.append(dict(id=I, bad='문항 수')); continue
        e = 0; q = []; psg = ''
        for j, b in enumerate(B):
            g = clean(s[e:b.start()]).split('\n\n'); e = b.end()
            if j == 0:  # 지문과 첫 물음을 가른다
                a = [k for k, x in enumerate(g) if re.search(r'(것은|것|는가|인가|은|것을 고르면)\s*\?\s*$', x.split('\n')[0]) and len(x.split('\n')[0]) < 130]
                if not a: break
                psg = '\n\n'.join(g[:a[-1]]); g = g[a[-1]:]
            q.append(dict(no=lo+j, stem=dedupe('\n\n'.join(g)), opt=[clean(x) for x in b.groups()], ans=K[lo+j]))
        if len(q) != len(B) or len(psg) < 900 or any('|' in o or '\n\n' in o or not o for x in q for o in x['opt']) or not all('?' in x['stem'] for x in q): Z.append(dict(id=I, bad='꼴')); continue
        Z.append(dict(id=I, psg=psg, items=q))
    return Z
if __name__ == '__main__':
    US = json.loads((O/'used_r.json').read_text())  # 평일 추리논증 노트에 이미 쓴 문항
    for nm, f, Y in (('verbal', lambda y: verbal0(y) if y < 2013 else verbal(y), range(2009, 2018)), ('reason', reason, [*range(2009, 2015), *range(2017, 2025)])):
        A = []
        for y in Y: z = f(y); A += z; g = [x for x in z if 'bad' not in x]; q = [i for x in g for i in x['items']]; print(nm, y, '묶음', len(z), '문항', len(q), '못 뽑음', [x['id'] for x in z if 'bad' in x], '정답 없음', [i['no'] for i in q if not i['ans']], '긴 선지', sum(max(map(len, i['opt'])) > 260 for i in q), '지문 길이', sorted(len(x['psg']) for x in g)[:2] if nm == 'verbal' else '')
        A = [x for x in A if nm == 'verbal' or int(x['id'][1:5]) < 2017 or int(x['id'].split('_')[1]) not in US.get(x['id'][1:5], [])]; (O/f'{nm}.json').write_text(json.dumps(A, ensure_ascii=False))
