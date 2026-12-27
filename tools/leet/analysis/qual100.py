"""논리 흠과 글의 질을 실제 기출과 견준다. 어느 쪽이 실제인지는 묻지도 알리지도 않는다. python qual100.py cmp 새논문폴더 평일재료폴더"""
import sys, json, re, random
A = sys.argv[:]; sys.argv = ['x', 'none', A[2], A[3]]; import fix99 as f, polish98 as p; sys.argv = A
from concurrent.futures import ThreadPoolExecutor
v, k, b, lg = f.v, f.k, f.b, f.lg; W = b.R/'qual100'; [(W/d).mkdir(parents=True, exist_ok=True) for d in ('logic', 'q')]
O6, O5, SO, FA = 'claude-opus-5-6', 'claude-opus-5-5', 'claude-sonnet-5-6', 'claude-fable-5-2'; REAL = [r for r in v.RL if r != 'R2027n_7']  # 소설 제외
LQ = '''아래 글의 논리를 검수한다. 이 글만 읽는 사람의 처지에서 본다. 글을 두 번 읽고, 뒤에 답이 있는지 확인한 다음에도 남는 흠만 적는다.
contra: 두 진술이 함께 참일 수 없다 / gap: '따라서', '그러므로', '이 때문에'로 이어진 결론이 글에 있는 근거에서 나오지 않는다 / undef: 논지를 따라가는 데 꼭 필요한 용어나 기호가 끝까지 풀이되지 않는다 / ref: 가리키는 대상을 글에서 정할 수 없다.
읽는 사람이 한 걸음 추론하면 메울 수 있는 곳, 일부러 어렵게 쓴 곳, 내용에 대한 이견, 띄어쓰기와 오탈자는 흠이 아니다. 없으면 빈 목록. 도구를 쓰지 않는다. JSON만: {"flaws":[{"kind":"contra|gap|undef|ref","quote":"구절 그대로","why":"한 문장"}]}

[글]
'''
QQ = '''고난도 독해 훈련에 쓸 글 두 편을 견준다. 소재에 대한 선호, 길이는 보지 않는다. 도구를 쓰지 않는다. 항목마다 나은 쪽을 A, B, 같음 가운데 고른다.
logic: 논증이 빈틈없이 이어지는가 / flow: 하나의 물음 아래 문단이 이어지고 끝에서 거두어지는가 / prose: 문장이 정확하고 고른가 / dense: 한 번 읽고 관계(구분, 조건, 예외, 반박)를 붙들기가 더 까다로우면서도 글 안에서 답이 정해지는가 / all: 훈련용 글로서 전체 질
JSON만: {"why":"한 문장","logic":"","flow":"","prose":"","dense":"","all":""}

[A]
%s

[B]
%s'''
KEY = ('logic', 'flow', 'prose', 'dense', 'all')
def logic(n, t, m): z = k.ask(W/f'logic/{n}_{m[7:]}.json', LQ+v.cl(t), lambda z: isinstance(z['flaws'], list), 'medium', m); return z and z['flaws']
def qual(n, t, r, m):
    s = []
    for h in (0, 1):
        q = (v.cl(t), v.cl(v.RT[r])); z = k.ask(W/f'q/{n}_{r}_{m[7:]}_{h}.json', QQ % (q[::-1] if h else q), lambda z: all(z[x] in ('A', 'B', '같음') for x in KEY), 'medium', m)
        if not z: return None
        s.append({x: .5 if z[x] == '같음' else float(z[x] == 'AB'[h]) for x in KEY})
    return {x: (s[0][x]+s[1][x])/2 for x in KEY}  # 1이면 우리가 나음, 0.5면 비슷함
def table(S, ms_l, ms_q, thr=16):
    """S: {방식: [(이름, 글, 맞댈 실제)]}"""
    L = [(w, n, t, m) for w, q in S.items() for n, t, _ in q for m in ms_l]+[('실제', r, v.RT[r], m) for r in REAL for m in ms_l]; Q = [(w, n, t, r, m) for w, q in S.items() for n, t, r in q for m in ms_q]
    with ThreadPoolExecutor(thr) as e: a = e.map(lambda x: (x[0], x[3], logic(x[1], x[2], x[3])), L); c = e.map(lambda x: (x[0], x[4], qual(*x[1:])), Q); a, c = list(a), list(c)
    for w in list(S)+['실제']:
        for m in ms_l: q = [z for x, y, z in a if x == w and y == m and z is not None]; print(w, m[7:], '논리 흠 편당', round(sum(map(len, q))/len(q), 2), '흠 있는 편', f'{sum(map(bool, q))}/{len(q)}', flush=True)
    for w in S:
        for m in ms_q: q = [z for x, y, z in c if x == w and y == m and z]; print(w, m[7:], '질(0.5=기출과 같음)', {x: round(sum(z[x] for z in q)/len(q), 2) for x in KEY}, len(q), flush=True)
if __name__ == '__main__' and A[1] == 'cmp':
    P = random.Random(97).sample(v.OK, 48)[:16]; rr = random.Random(3); op = {y['id']: rr.choice(REAL) for y in P}; S = {'고친 원래 글': [], '문장만 새로': [], '짜임부터 새로': []}
    for y in P:
        n = y['id']; S['고친 원래 글'].append((n+'_fx', json.loads((b.R/f'fix99/out/{n}.json').read_text())['psg'], op[n]))
        for w, m in (('문장만 새로', 'A'), ('짜임부터 새로', 'B')):
            g = b.R/f'polish98/{m}/{n}.json'
            if g.exists(): S[w].append((n+'_'+m, json.loads(g.read_text())['psg'], op[n]))
    table(S, (O5, SO), (O5, FA))
