"""우리 문항이 기출만큼 어려운지 잰다. 약한 풀이(작은 모델, 생각 적게)가 선지 자리를 바꿔 가며 여러 번 풀게 하고, 맞힌 비율과 어느 오답으로 끌렸는지를 기출과 나란히 본다.
python hard152.py [기출 묶음 수] [되풀이]"""
import json, random, re, subprocess, sys, statistics as st, collections as CC
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path.home()/'.cache/leet_work'; W = R/'hard152'; W.mkdir(exist_ok=True); E = Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기/시간 재기/기출.json'
WEAK = 'claude-haiku-5-5'
def call(q, m, f, ok, eff='low', t=240):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        try:
            r = subprocess.run(['claude', '-p', '--model', m, '--effort', eff, '--output-format', 'text', '--tools', ''], input=q, capture_output=True, text=True, timeout=t, cwd=W, stdin=None).stdout
            z = json.loads(re.search(r'\{.*\}', r, re.S)[0]); assert ok(z); f.write_text(json.dumps(z, ensure_ascii=False)); return z
        except Exception as e: err = e
    print('못 물음', f.name, type(err).__name__, str(err)[:80], flush=True)
def solve(s, r, m=WEAK, eff='low'):
    """s: id, psg(문단 목록), items(stem, opt, ans). 고른 선지를 원래 번호로 돌려준다"""
    P = []; q = []
    for n, i in enumerate(s['items'], 1):
        p = list(range(5)); random.Random(f'{s["id"]}{n}{r}').shuffle(p); P.append(p); q.append(f'[{n}] {i["stem"]}\n'+'\n'.join(f'{k}. {i["opt"][x]}' for k, x in enumerate(p, 1)))
    z = call('시험 문항을 푼다. 글은 한 번 읽고 풀이를 적지 않고 바로 답 번호만 적는다. JSON만: {"a":['+','.join(['1']*len(P))+']}\n\n[글]\n'+'\n\n'.join(s['psg'])+'\n\n'+'\n\n'.join(q), m, W/f'{s["id"]}_{m[7:11]}{eff[0]}_{r}.json', lambda z: len(z['a']) == len(P) and all(1 <= int(a) <= 5 for a in z['a']), eff)
    return [p[int(a)-1]+1 for p, a in zip(P, z['a'])] if z else None
def table(S, n, m=WEAK, eff='low'):
    with ThreadPoolExecutor(8) as e: Z = list(e.map(lambda j: (j[0], solve(*j, m, eff)), [(s, r) for s in S for r in range(n)]))
    O = {}
    for s, a in Z:
        for i, x in zip(s['items'], a or []): O.setdefault((s['id'], i['no']), (i, []))[1].append(x)
    return O
def line(nm, O):
    p = [sum(x == i['ans'] for x in L)/len(L) for i, L in O.values()]; T = [max(CC.Counter(x for x in L if x != i['ans']).values(), default=0)/len(L) for i, L in O.values()]
    print(f'{nm}: 문항 {len(p)}, 맞힘 {st.mean(p):.2f}, 늘 맞힘 {sum(x == 1 for x in p)/len(p):.2f}, 절반 아래 {sum(x < .5 for x in p)/len(p):.2f}, 가장 센 오답 {st.mean(T):.2f}, 분포', [sum(a <= x < b for x in p) for a, b in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1), (1, 2))], flush=True); return p
def real(n):
    L = [x for x in json.loads(E.read_text())['verbal'] if x['id'][1:5] >= '2013' and len(x['items']) == 3]; return random.Random(152).sample(L, n)
def recent(n):  # 요즘 기출(2020~2024학년도). 표나 그림이 든 묶음은 뺀다
    sys.path.insert(0, str(Path(__file__).parent)); import past133 as K; L = []
    for y in range(2020, 2025):
        try: L += [dict(x, psg=x['psg'].split('\n\n') if isinstance(x['psg'], str) else x['psg']) for x in K.verbal(y) if 'bad' not in x and len(x['items']) == 3 and all(i['ans'] and '|' not in i['stem'] and '그림' not in i['stem'] for i in x['items'])]
        except AssertionError as e: print('못 읽음', y, str(e)[:80])
    print('요즘 묶음', len(L), dict(CC.Counter(x['id'][1:5] for x in L)), flush=True); return random.Random(152).sample(L, min(n, len(L)))
def ours():
    G = {}
    for c in json.loads((R/'item147/cand.json').read_text()): G.setdefault((c['h'], c['r']), []).append(c)
    return [dict(id=f'o{k[0]}_{k[1]}'.replace('#', '_').replace('/', '_'), psg=[v[0]['t']], items=v) for k, v in G.items()]
def memo(s, r):  # 물음을 보기 전에 글을 한 번 읽고 남긴 짧은 메모. 사람이 머리에 남긴 것을 흉내 낸다
    t = '\n\n'.join(s['psg']); z = call('시험 글이다. 물음은 아직 모른다. 나중에 이 메모만 보고 문항을 풀 수 있게 글의 뼈대와 갈라지는 조건을 350자 안으로 적는다. JSON만: {"m":""}\n\n[글]\n'+t, WEAK, W/f'{s["id"]}_memo_{r}.json', lambda z: 100 < len(z['m']) < 700)
    return dict(s, id=f'{s["id"]}M{r}', psg=['(글은 볼 수 없고 읽으며 남긴 메모만 있다)\n'+z['m']]) if z else None
def cond(S, c, r):
    if c == 'full': return table(S, r)
    if c == 'blind': return {(i[:-1], n): v for (i, n), v in table([dict(s, id=s['id']+'B', psg=['(글이 없다. 선지만 보고 가장 그럴듯한 답을 고른다)']) for s in S], r).items()}
    with ThreadPoolExecutor(8) as e: M = [m for m in e.map(lambda j: memo(*j), [(s, k) for s in S for k in range(r)]) if m]
    O = {}
    for (i, n), (it, L) in table(M, 1).items(): O.setdefault((i.rsplit('M', 1)[0], n), (it, []))[1].extend(L)
    return O
if __name__ == '__main__':
    n, r, c, who = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]; S = dict(기출=real, 요즘=recent).get(who, lambda n: ours())(n); line(f'{who} {c}', cond(S, c, r))
