"""요즘 기출(2020, 2021학년도)을 본으로 세 문항 세트를 쓰고, 약한 풀이가 틀리는 정도까지 요즘 기출에 맞춘다. 앞의 세트(item147)는 2013~2017학년도를 본으로 삼아 요즘 기출보다 쉬웠다(hard152).
한 바퀴: 쓰기 → 옳은가(강한 풀이 셋이 정답, 선지마다 참·거짓을 두 모델이 가림) → 어려운가(약한 풀이: 글 보고, 메모만, 글 없이) → 걸린 문항만 고침(두 번까지).
python item153.py 지문id,지문id 되풀이수"""
import json, random, re, sys, statistics as st, collections as CC
from concurrent.futures import ThreadPoolExecutor
import hard152 as H
R = H.R; W = R/'item153'; W.mkdir(exist_ok=True); O6, S6, FA = 'claude-opus-5-6', 'claude-sonnet-5-6', 'claude-fable-5-2'
LURE = ['V2021_10-12', 'V2020_28-30', 'V2021_22-24', 'V2021_28-30', 'V2020_19-21', 'V2020_7-9']  # 약한 풀이가 많이 틀린 요즘 묶음
neg = lambda s: bool(re.search(r'(않은|없는|아닌|어긋나는|못한) [^\n?]*\?', s.split('<보기>')[0]))
def text(i, a=True): return i['stem']+'\n'+'\n'.join(f'{n}. {o}' for n, o in enumerate(i['opt'], 1))+(f'\n(정답 {i["ans"]})' if a else '')
def model(r):
    S = {s['id']: s for s in H.recent(20)}; k = LURE[r % len(LURE)]; s = S[k]; T = H.table([s], 4); M = H.cond([s], 'memo', 4); L = []
    for i in s['items']:
        x = T[(k, i['no'])][1]+M[(k, i['no'])][1]; w = CC.Counter(a for a in x if a != i['ans']).most_common(1); L.append(text(i)+(f'\n(서둘러 읽은 응시자 여덟 가운데 {w[0][1]}명이 {w[0][0]}번을 골랐다)' if w else ''))
    return '[본의 지문]\n'+'\n\n'.join(s['psg'])+'\n\n[본의 문항]\n'+'\n\n'.join(L)
RULE = '''- 정답은 지문의 떨어진 두 곳 이상을 이어야 정해진다. 한 문장과 맞대어 끝나지 않는다.
- 문항마다 끌리는 오답이 하나 있다. 지문에 나온 말이고 그럴듯하지만, 다른 입장의 까닭이거나, 앞 문단에서만 맞고 뒤에서 조건이 바뀌었거나, 물음이 묻지 않은 것에 답한 진술이다. 글을 끝까지 이어 읽은 사람은 분명히 버릴 수 있어야 한다.
- 지문을 못 본 사람이 상식이나 말투로 답을 고를 수 없어야 한다. 정답만 조심스럽거나 길거나 자세하면 안 된다. 틀린 선지에 '만', '전혀', '반드시', '모두' 같은 센 말을 몰아 쓰지 않는다. 맞는 진술 가운데에도 뜻밖이거나 상식과 어긋나 보이는 것을 넣는다.
- 선지는 지문만으로 참인지 거짓인지 반드시 정해진다. 지문이 말하지 않은 정도, 시기, 수량을 끼우지 않는다.
- 선지는 공백을 빼고 평균 40자 안팎이고 25자에서 55자 사이로 들쭉날쭉하다. 지문 문장을 옮기지 않고 뜻을 한 단계 묶어 말한다. 같은 대상은 지문의 용어로 부른다.
- 문어체로 짧고 단단하게 쓴다. '~에 대해', '~를 통해', 이중 피동을 피한다.
- <보기>는 글의 논리를 새 사례에 대게 하는 150~300자의 사실이다. 보기만 읽어서는 어느 선지도 가려지지 않는다.'''
def okI(i): L = [len(re.sub(r'\s', '', o)) for o in i['opts']]; return len(L) == 5 and len(i['why']) == 5 and 1 <= int(i['ans']) <= 5 and '?' in i['stem'] and max(L) <= 75
def pack(h, r, n, i, v):  # 정답 자리는 코드가 섞는다
    p = list(range(5)); random.Random(f'{h}{r}{n}{v}').shuffle(p); s = i['stem'].split('\n')[0].strip(); return dict(id=f'{h}_{r}_{n}_v{v}', no=n, stem=s+('\n\n<보기>\n\n'+i['view'].strip() if i.get('view') else ''), opt=[re.sub(r'^\s*(\d\.|[①-⑤])\s*', '', i['opts'][x]).strip() for x in p], why=[i['why'][x] for x in p], ans=p.index(int(i['ans'])-1)+1)
def write(a):
    h, r, t, M = a
    q = f'''너는 LEET 언어이해 출제위원이다. [지문]에 딸린 세 문항을 한 세트로 쓴다. 도구를 쓰지 않는다.
먼저 [본]을 읽고, 서둘러 읽은 응시자가 왜 그 오답을 골랐는지, 그 선지가 어떻게 지어졌는지 살핀다. 본의 내용과 문장은 가져오지 않는다.
다음에 plan에 적는다: 이 글에서 서둘러 읽은 사람이 잘못 잡기 쉬운 곳 넷(어디서 조건이 바뀌는가, 누구의 말인가, 무엇이 까닭이고 무엇이 결과인가)과 세 문항이 각각 그 가운데 무엇을 가려내는지. 세 문항은 겹치지 않는다. 하나는 글 전체의 이해나 추론, 하나는 ㉠과 ㉡의 견줌, 하나는 <보기>의 새 사례에 글의 논리를 대는 문항이다. '적절하지 않은 것'을 묻는 문항은 하나나 둘이다.
{RULE}
JSON만: {{"plan":["","","",""],"items":[{{"stem":"","view":"","opts":["","","","",""],"ans":1,"why":["선지마다 근거가 된 지문의 곳과 까닭 한 문장","","","",""],"lure":1}}]}} (lure는 끌리는 오답의 번호)

[본]
{model(int(h[:6], 36)+r)}

[저자 문장] (선지와 보기의 판단은 되도록 여기서 가져온다)
{json.dumps(dict(a=M['a'], b=M['b']), ensure_ascii=False)}

[지문]
{t}'''
    z = H.call(q, O6, W/f'{h}_{r}.json', lambda z: len(z['items']) == 3 and all(map(okI, z['items'])), 'high', 900); return dict(id=f'{h}_{r}', h=h, r=r, psg=[t], M=M, items=[pack(h, r, n, i, 0) for n, i in enumerate(z['items'], 1)]) if z else None
def valid(s, i, tag):  # 옳은가
    t = s['psg'][0]; A = [H.call('LEET 언어이해 문항을 푼다. 지문을 끝까지 읽고 선지마다 근거를 확인한 뒤 답을 고른다. 답이 둘로 보이거나 없으면 two에 까닭을 적고, 아니면 빈 글이다. 도구를 쓰지 않는다. JSON만: {"ans":1,"two":""}\n\n[지문]\n'+t+'\n\n'+text(i, False), m, W/f'{i["id"]}_a_{m[7:9]}.json', lambda z: 1 <= int(z['ans']) <= 5, 'medium', 400) for m in (O6, S6, FA)]
    D = [H.call('LEET 문항의 다섯 선지를 하나씩 따로 살핀다. 답은 알려 주지 않는다. v: O(글로 보아 참), X(글로 보아 거짓이거나 글과 어긋남), U(글만으로 정할 수 없음). 글에서 이어 내면 따라 나오는 것은 O다. odd: 뜻이 바로 서지 않거나 어색한 곳, 없으면 빈 글. 도구를 쓰지 않는다. JSON만: {"r":[{"v":"O","why":"","odd":""}]} (다섯)\n\n[지문]\n'+t+'\n\n'+text(i, False), m, W/f'{i["id"]}_d_{m[7:9]}.json', lambda z: len(z['r']) == 5 and all(e['v'] in 'OXU' for e in z['r']), 'medium', 400) for m in (O6, FA)]
    B = [f'답이 갈림: 풀이는 {a["ans"]}번' for a in A if a and int(a['ans']) != i['ans']]+['답이 둘로 보임: '+a['two'] for a in A if a and a['two'] and int(a['ans']) != i['ans']]+(['검사 못 함'] if not all(A) or not all(D) else [])
    for n in range(1, 6):
        w = 'X' if (n == i['ans']) == neg(i['stem']) else 'O'; V = [d['r'][n-1] for d in D if d]
        if V and all(v['v'] != w and not (w == 'X' and v['v'] == 'U') for v in V): B.append(f'{n}번은 {"참" if w == "O" else "거짓"}이어야 하는데 두 검토자가 달리 봄: {V[0]["why"]}')
        for v in V[:1]:
            if v['odd']: B.append(f'{n}번 말: {v["odd"]}')
    return B
def weak(S, n=4): return {c: H.cond(S, c, n) for c in ('full', 'memo', 'blind')}
def rate(T, s, i): return {c: sum(x == i['ans'] for x in T[c][(s['id'], i['no'])][1])/max(1, len(T[c][(s['id'], i['no'])][1])) for c in T}
def cut(B): return [b for b in B if not re.match(r'\d번 말', b)]
def judge(s, i, v): B = valid(s, i, v); return B
def easy(p): return p['blind'] >= .75 or (p['memo'] == 1 and p['full'] == 1)
def repair(a):
    s, i, B, p, T, v = a; t = s['psg'][0]; g = CC.Counter(T['blind'][(s['id'], i['no'])][1]).most_common(2); m = CC.Counter(T['memo'][(s['id'], i['no'])][1]).most_common(3)
    note = ([f'- {b}' for b in B])+([f'- 지문을 못 본 응시자 넷이 고른 답: {g}. 정답이 말투나 상식으로 드러난다. 어느 선지가 왜 그냥 버려지는지 찾아 그 선지들을 고친다.'] if p['blind'] >= .75 else [])+([f'- 서둘러 읽은 응시자도 모두 맞혔다(고른 답 {m}). 끌리는 오답이 없다.'] if p['memo'] == 1 and p['full'] == 1 else [])
    q = f'''LEET 언어이해 문항 하나를 고친다. 도구를 쓰지 않는다. 걸린 점을 없애되, 답이 하나로 분명해야 한다는 것이 먼저다. 어렵게 만들려고 지문으로 정할 수 없는 말을 넣지 않는다. 필요하면 정답과 물음까지 바꿔도 되지만 이 문항이 가려내는 것은 그대로 둔다.
{RULE}
JSON만: {{"stem":"","view":"","opts":["","","","",""],"ans":1,"why":["","","","",""]}}

[걸린 점]
{chr(10).join(note)}

[문항]
{text(i)}

[저자 문장]
{json.dumps(dict(a=s['M']['a'], b=s['M']['b']), ensure_ascii=False)}

[지문]
{t}'''
    z = H.call(q, O6, W/f'{i["id"]}_fix.json', okI, 'high', 900); return pack(s['h'], s['r'], i['no'], z, v) if z else None
def show(nm, S, T, B):
    P = [(s, i, rate(T, s, i)) for s in S for i in s['items']]; print(nm, '문항', len(P), '옳음', sum(not cut(B[i['id']]) for _, i, _ in P), '약한 풀이', {c: round(st.mean(p[c] for *_, p in P), 2) for c in ('full', 'memo', 'blind')}, '옳은 것만', {c: round(st.mean([p[c] for _, i, p in P if not cut(B[i['id']])] or [0]), 2) for c in ('full', 'memo', 'blind')}, flush=True)
if __name__ == '__main__':
    HS, N = sys.argv[1].split(','), int(sys.argv[2]); C0 = {c['h']: c['t'] for c in json.loads((R/'item147/cand.json').read_text())}; C0.update(json.loads((W/'texts.json').read_text()) if (W/'texts.json').exists() else {})
    mat = lambda h: json.loads(next(f for f in [*R.glob(f'item14*/**/{h}_mat.json'), W/f'{h}_mat.json'] if f.exists()).read_text())
    with ThreadPoolExecutor(6) as e: S = [s for s in e.map(write, [(h, r, C0[h], mat(h)) for h in HS for r in range(N)]) if s]
    print('쓴 세트', len(S), flush=True); best = {}
    for v in range(3):
        now = [dict(s, id=f'{s["id"]}v{v}') for s in S]
        with ThreadPoolExecutor(6) as e: J = [(s, i) for s in now for i in s['items']]; B = dict(zip((i['id'] for _, i in J), e.map(lambda j: valid(*j, v), J)))
        T = weak(now); show(f'{v}번 고침', now, T, B); rows = [dict(i, set=s['id'][:-2], h=s['h'], r=s['r'], bad=B[i['id']], p=rate(T, s, i)) for s in now for i in s['items']]
        for x in rows:
            k = (x['set'], x['no']); sc = lambda y: (len(cut(y['bad'])), easy(y['p']), y['p']['blind']+y['p']['memo'])
            if k not in best or sc(x) < sc(best[k]): best[k] = x
        (W/'cand.json').write_text(json.dumps(list(best.values()), ensure_ascii=False))
        if v == 2: break
        F = [(s, i, cut(B[i['id']]) or ([] if not B[i['id']] else B[i['id']]), rate(T, s, i), T, v+1) for s in now for i in s['items'] if cut(B[i['id']]) or easy(rate(T, s, i))]
        with ThreadPoolExecutor(6) as e: X = {(f[0]['id'], f[1]['no']): z for f, z in zip(F, e.map(repair, F)) if z}
        for s, n in zip(S, now): s['items'] = [X.get((n['id'], i['no']), i) for i in s['items']]
    L = list(best.values()); G = [x for x in L if not cut(x['bad'])]; print('마지막', len(L), '옳음', len(G), {c: round(st.mean(x['p'][c] for x in G), 2) for c in ('full', 'memo', 'blind')}, '쉬운 것', sum(easy(x['p']) for x in G))
