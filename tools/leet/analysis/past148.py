"""past135가 묶은 기출을 폰에서 읽을 수 있게 다듬는다. 겹친 표 줄을 진짜 표로 되살리고, 깨지거나 표·그림이 빠진 문항을 뺀다.
python past148.py look  : 다듬은 뒤 표·그림이 든 문항을 두 모델에게 읽힌다(결과는 past133/look148)
python past148.py write : 보관함의 기출.json에 쓴다(앞의 파일은 past133/기출_before148.json)"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
P = Path.home()/'.cache/leet_work/past133'; W = P/'look148'
F = Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기/시간 재기/기출.json'
sq = lambda t: re.sub(r'\s', '', t)
def quotes(t): return t.replace('\U000f0854', '『').replace('\U000f0855', '』')
def rows(t):
    """'가 | 나' 줄 뒤에 칸마다 되풀이된 줄을 지우고, 이어진 줄들을 표로 묶는다."""
    L = [l.strip() for l in re.split(r'\n+', t) if l.strip()]; out, i = [], 0
    while i < len(L):
        if ' | ' in L[i] and not L[i].startswith('|'):
            c = [x.strip() for x in L[i].split('|')]; j, want = i+1, [x for x in c if x]
            while want and j < len(L) and L[j] in want: want.remove(L[j]); j += 1
            out.append(c); i = j
        else: out.append(L[i]); i += 1
    R, k = [], 0
    while k < len(out):
        if isinstance(out[k], list):
            e = k
            while e < len(out) and isinstance(out[e], list): e += 1
            g = out[k:e]; n = max(map(len, g))
            if len(g) >= 2: g = [['']*(n-len(r))+r for r in g]; R.append('\n'.join(['| '+' | '.join(g[0])+' |', '|'+' --- |'*n]+['| '+' | '.join(r)+' |' for r in g[1:]]))
            else: R.append(' / '.join(x for x in g[0] if x))
            k = e
        else:
            if not (R and R[-1] == out[k] and len(out[k]) <= 40): R.append(out[k])
            k += 1
    return '\n\n'.join(R)
def tidy(E):
    E = json.loads(quotes(json.dumps(E, ensure_ascii=False)))
    for k in E:
        for x in E[k]:
            s = P/f"space148_{x['id']}.json"  # 띄어쓰기만 되살린 글. 글자가 같을 때만 쓴다
            if s.exists():
                z = json.loads(s.read_text()); i = x['items'][0]
                if sq(z['stem']) == sq(i['stem']) and list(map(sq, z['opt'])) == list(map(sq, i['opt'])): i.update(z)
            for i in x['items']:
                if ' | ' in i['stem'] or re.search(r'(?m)^(.{1,40})\n+\1$', i['stem']): i['stem'] = rows(i['stem'])
    return E
def broken(i):  # 수식 글자가 빠졌거나 띄어쓰기가 사라짐
    t = i['stem']+' '+' '.join(i['opt']); ko = len(re.findall('[가-힣]', t)); return bool(re.search('[\ue000-\uf8ff]', t)) or (ko > 150 and t.count(' ')/ko < .15)
def risky(x, i, k):
    t = i['stem']; L = [l for l in t.split('\n') if l.strip()]; return sum(len(l) <= 8 for l in L) >= 7 or '| --- |' in t or bool(re.search(r'그림|그래프|도표|<표|표로|다음 표|아래 표|\(%\)', t))
def ask(j):
    x, i, m = j; f = W/f"{x['id']}_{i['no']}_{m}.json"
    if f.exists(): return json.loads(f.read_text())
    q = ('시험 문항을 PDF에서 글로 뽑아 휴대폰 화면에 보여 준다. 수험생이 이 화면만 보고 풀 수 있는지 본다. 답을 맞힐 필요는 없고 기억에 기대지도 않는다.\n'
         'read는 "됨" 또는 "안 됨"이다. 풀이에 필요한 표의 칸, 그림, 그래프, 밑줄, 기호가 빠졌거나 칸이 뒤섞여 어느 값이 어디 것인지 알 수 없으면 "안 됨"이다. 모양이 거칠어도 필요한 내용을 모두 알아볼 수 있으면 "됨"이다. why는 한 줄이다.\n도구를 쓰지 않는다. JSON만: {"read":"됨","why":""}\n\n'
         + ('[지문]\n'+'\n'.join(x['psg'])+'\n\n' if x['psg'] else '')+f"[문항 {i['no']}]\n{i['stem']}\n"+'\n'.join(f'{n}. {o}' for n, o in enumerate(i['opt'], 1)))
    for _ in range(2):
        try:
            r = subprocess.run(['claude', '-p', '--model', m, '--output-format', 'text'], input=q, capture_output=True, text=True, timeout=150, cwd=W).stdout; z = json.loads(re.search(r'\{.*\}', r, re.S)[0]); assert z['read'] in ('됨', '안 됨'); f.write_text(json.dumps(z, ensure_ascii=False)); return z
        except Exception as e: err = e
    print('못 물음', f.name, type(err).__name__); return None
def sweep(E):  # 표시가 없는 문항도 모두 한 번 읽힌다. 안 된다고 한 것만 다른 모델이 다시 본다
    def one(j):
        x, L = j; f = W/f"all_{x['id']}.json"
        if f.exists(): return json.loads(f.read_text())
        q = ('시험 문항을 PDF에서 글로 뽑아 휴대폰 화면에 보여 준다. 수험생이 이 화면만 보고 풀 수 있는지 문항마다 본다. 답을 맞힐 필요는 없고 기억에 기대지 않는다.\n'
             '풀이에 필요한 그림, 그래프, 표의 칸, 기호나 수식이 빠졌거나(예: "에서 로 이동", "값은 이다"처럼 자리가 빔) 글이 도중에 끊기거나 뒤섞여 풀 수 없으면 "안 됨", 아니면 "됨"이다. 밑줄이 안 보여도 ㉠ 같은 표시로 자리를 알 수 있으면 "됨"이다. why는 "안 됨"일 때만 한 줄 적는다.\n도구를 쓰지 않는다. JSON만: {"r":[{"no":1,"read":"됨","why":""}]}\n\n'
             + ('[지문]\n'+'\n'.join(x['psg'])+'\n\n' if x['psg'] else '')+'\n\n'.join(f"[문항 {i['no']}]\n{i['stem']}\n"+'\n'.join(f'{n}. {o}' for n, o in enumerate(i['opt'], 1)) for i in L))
        for _ in range(2):
            try:
                r = subprocess.run(['claude', '-p', '--model', 'claude-sonnet-5-6', '--output-format', 'text'], input=q, capture_output=True, text=True, timeout=200, cwd=W).stdout; z = json.loads(re.search(r'\{.*\}', r, re.S)[0]); assert [str(e['no']) for e in z['r']] == [str(i['no']) for i in L]; f.write_text(json.dumps(z, ensure_ascii=False)); return z
            except Exception as e: err = e
        print('못 물음', x['id'], type(err).__name__, flush=True); return None
    J = [(x, x['items']) for k in E for x in E[k]]
    with ThreadPoolExecutor(6) as e: Z = list(e.map(one, J))
    return [(x, i, e['why']) for (x, L), z in zip(J, Z) for i, e in zip(L, z['r'] if z else [dict(read='안 됨', why='못 물음')]*len(L)) if e['read'] == '안 됨']
if __name__ == '__main__':
    B = P/'기출_before148.json'
    if not B.exists(): B.write_bytes(F.read_bytes())
    E = tidy(json.loads(B.read_text())); W.mkdir(exist_ok=True); M = ('claude-sonnet-5-6', 'claude-opus-5-6'); J = [(x, i, m) for k in E for x in E[k] for i in x['items'] if not broken(i) and risky(x, i, k) for m in M]
    if sys.argv[1] == 'count': print(len(J)//2, [f"{x['id']}#{i['no']}" for k in E for x in E[k] for i in x['items'] if broken(i)]); sys.exit()
    with ThreadPoolExecutor(6) as e: Z = list(e.map(ask, J))
    bad = {(x['id'], i['no']) for (x, i, m), z in zip(J, Z) if not z or z['read'] == '안 됨'} | {(x['id'], i['no']) for k in E for x in E[k] for i in x['items'] if broken(i)}
    print('물은 문항', len(J)//2, '뺄 문항', len(bad), sorted(f'{a}#{b}' for a, b in bad))
    for (x, i, m), z in zip(J, Z):
        if (x['id'], i['no']) in bad: print(' ', x['id'], i['no'], m[7:13], z and z['read'], z and z['why'][:80])
    for k in E:
        for x in E[k]: x['items'] = [i for i in x['items'] if (x['id'], i['no']) not in bad]
        E[k] = [x for x in E[k] if x['items']]
    S = sweep(E)
    with ThreadPoolExecutor(6) as e: Z = list(e.map(ask, [(x, i, M[1]) for x, i, _ in S]))
    more = {(x['id'], i['no']) for (x, i, _), z in zip(S, Z) if not z or z['read'] == '안 됨'}; more.add(('V2014_26-29', 29)); print('모두 읽혀 더 나온 것', len(S), '두 모델 모두 안 됨', len(more))
    for (x, i, w), z in zip(S, Z): print('  ', x['id'], i['no'], '뺌' if (x['id'], i['no']) in more else '둠', w[:90], '/', z and z['why'][:70])
    for k in E:
        for x in E[k]: x['items'] = [i for i in x['items'] if (x['id'], i['no']) not in more]
        E[k] = [x for x in E[k] if x['items']]; print(k, len(E[k]), sum(len(x['items']) for x in E[k]))
    if (P/'add150.json').exists():  # 원본 쪽 그림에서 되살린 추리 문항(orig150.py). 2012~2024학년도 196문항을 먼저 풀고(7/8에 끝남) 2010, 2011, 2009는 뒤에 둔다
        H = {x['id'] for x in E['reason']}; E['reason'] = sorted(E['reason']+[x for x in json.loads((P/'add150.json').read_text()) if x['id'] not in H], key=lambda x: (['2012' > x['id'][1:5], x['id'][1:5] == '2009'], x['id'][1:5], int(x['id'].split('_')[1]))); print('되살린 것까지', len(E['reason']))
    if (P/'final151.json').exists() and (P/'check151.json').exists(): import orig151; E = orig151.merge(E)  # 원본에서 되살린 언어이해와 원본대로 고친 글자
    if sys.argv[1] == 'write': F.write_text(json.dumps(E, ensure_ascii=False)); print('씀', F.stat().st_size)
