"""gate90: 기출로 보정한 관문. gate90.py calib
목적: '한 번에 잘 쓴다'는 장담하지 못한다. 대신 실제 기출이 통과하는 검사를 관문으로 세우고, 관문을 모두 통과한 세트만 내보낸다.
관문마다 (1) 실제 2027 열 세트가 얼마나 통과하는지, (2) 실패작(make89 아홉 벌)이 얼마나 걸러지는지를 먼저 잰다. 둘을 가르지 못하는 검사는 관문으로 쓰지 않는다.
세트 꼴: {"name":..., "psg":지문, "items":[{"stem","view","opts":[5],"ans":정답 또는 None}]}"""
import sys, re, json, statistics as st
from pathlib import Path
c = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else ''
sys.argv = [sys.argv[0], 'x', '8']; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import base82 as b
import check89 as k
G = b.R/'gate90'; G.mkdir(exist_ok=True); sq = b.sq; WK = k.WK
P = eval(re.search(r"^P = ('.*')$", (HERE/'solo83.py').read_text(), re.M)[1])  # 지문 채점 지시문은 지금까지 쓴 자 그대로
ISTY = ('다음은 법학적성시험 언어이해의 한 지문에 딸린 세 문항이다. 지문은 주지 않는다. 실제 기출 문항이거나 AI가 기출을 흉내 내어 만든 문항이다. 둘의 비율은 반반이다. '
        '소재가 아니라 발문, <보기>, 선지의 꼴과 말씨를 보고 실제 기출일 확률을 적는다. 도구를 쓰지 않는다. JSON만: {"p":0~100,"why":"한 문장"}\n\n')
SOLVE = '다음은 법학적성시험 언어이해 지문과 문항이다. 지문만을 근거로 푼다. 도구를 쓰지 않는다. JSON만: {"a":[답 셋]}\n\n[지문]\n'
KJ, KW, KS, KI, KP = 2, 2, 5, 3, 4
def clean(t): return '\n'.join(' '.join(x.split()) for x in re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', t).translate(str.maketrans('“”‘’', '""\'\'')).split('\n') if x.strip())
def pform(t):
    t = clean(t); Q = t.split('\n'); s = max(1, len(re.findall(r'[다까요음][.?]', t)))
    return dict(n=len(sq(t)), para=len(Q), minp=min(len(sq(p)) for p in Q), sent=s, comma=round(t.count(',')/s, 2))
def tup(S): return [(f'{S["name"]}_{n}', S['psg'], x['stem'], x.get('view') or '', x['opts'], x.get('ans')) for n, x in enumerate(S['items'], 1)]
def units(S, paper=None, score=True, tag=''):
    I = tup(S); U = [('cj', it, r) for it in I for r in range(KJ)]+[('wj', it, r) for it in I for r in range(KW)]+[('w'+g, S, r) for g in 'pb' for r in range(KS)]+[('is', S, r) for r in range(KI)]
    return [(u, tag) for u in U+([('ps', S, r) for r in range(KP)] if score else [])+([('fa', S, paper)] if paper else [])]
def do(a):
    (kind, x, r), tag = a
    if kind == 'cj': return k.ask(G/f'{x[0]}{tag}_cj{r}.json', k.JUDGE+k.text(x), lambda y: 3 <= len(y['v']) <= 5 and set(y['v']) <= set('TFU'))
    if kind == 'wj': return k.ask(G/f'{x[0]}{tag}_wj{r}.json', k.JUDGE+k.text(x), lambda y: 3 <= len(y['v']) <= 5 and set(y['v']) <= set('TFU'), 'low', WK)
    if kind in ('wp', 'wb'): return k.ask(G/f'{x["name"]}{tag}_{kind}{r}.json', (SOLVE+x['psg']+'\n\n' if kind == 'wp' else k.BLIND)+k.sheet3(tup(x)), lambda y: len(y['a']) == 3, 'low', WK)
    if kind == 'is': return k.ask(G/f'{x["name"]}{tag}_is{r}.json', ISTY+k.sheet3(tup(x)), lambda y: 0 <= float(y['p']) <= 100)
    if kind == 'ps': return b.call(G/f'{x["name"]}{tag}_ps{r}.json', P+clean(x['psg']), b.J, lambda y: 0 <= float(y['p']) <= 100)
    if kind == 'fa': return k.ask(G/f'{x["name"]}{tag}_fa.json', k.FACT+'[논문]\n'+r+'\n\n[지문]\n'+x['psg'], lambda y: isinstance(y['bad'], list))
def num(v):
    try: return k.num(v)
    except Exception: return 0  # 답을 비운 풀이는 틀린 것으로 센다
def ld(f): return json.loads(f.read_text()) if f.exists() else None
def ev(S, tag='', paper=False):
    """캐시에 든 판정으로 세트 하나의 수치를 낸다."""
    I = tup(S); o = {'name': S['name']}; keys = []; dis = []; per = []
    for it in I:
        J = [ld(G/f'{it[0]}{tag}_cj{r}.json') for r in range(KJ)]; V = [k.verdict(it, y['v']) if y else 0 for y in J]; ok = bool(V[0]) and len(set(V)) == 1
        keys.append(it[5] if it[5] else (V[0] if ok else 0)); per.append(dict(closed=ok, pick=V, key=it[5]))
        if all(J) and J[0]['v'] == J[1]['v']:
            for r in range(KW):
                w = ld(G/f'{it[0]}{tag}_wj{r}.json')
                if w and len(w['v']) == len(J[0]['v']): dis += [a != x for a, x in zip(w['v'], J[0]['v'])]
    o['closed'] = sum(p['closed'] and (p['key'] is None or p['pick'][0] == p['key']) for p in per); o['items'] = per
    o['wdis'] = round(100*sum(dis)/len(dis), 1) if dis else None
    for g in 'pb':
        A = [y['a'] for y in (ld(G/f'{S["name"]}{tag}_w{g}{r}.json') for r in range(KS)) if y]
        o['w'+g] = sum(num(a[n]) == keys[n] for a in A for n in range(3)); o['w'+g+'_n'] = 3*len(A)
        o['w'+g+'_item'] = [sum(num(a[n]) == keys[n] for a in A) for n in range(3)]
    v = [float(y['p']) for y in (ld(G/f'{S["name"]}{tag}_is{r}.json') for r in range(KI)) if y]; o['isty'] = round(st.mean(v), 1) if v else None
    v = [float(y['p']) for y in (ld(G/f'{S["name"]}{tag}_ps{r}.json') for r in range(KP)) if y]; o['ps'] = round(st.mean(v), 1) if v else None
    L = [len(sq(k.strip(x))) for it in I for x in it[4] if not k.COMBO.match(x.strip())]; o['olen'] = round(st.mean(L)) if L else None
    o['olsd'] = round(st.pstdev(L), 1) if L else None
    o['neg'] = sum(bool(k.NEG.search(it[2])) for it in I); o['view'] = sum(bool(it[3]) for it in I)
    o['longkey'] = sum(bool(keys[n]) and len(sq(it[4][keys[n]-1])) == max(len(sq(x)) for x in it[4]) for n, it in enumerate(I))
    if paper: y = ld(G/f'{S["name"]}{tag}_fa.json'); o['fact'] = sum(x['kind'].startswith('어긋') for x in y['bad']) if y else None
    o.update(pform(S['psg'])); return o
def sets_real(): return [dict(name='R27s%02d' % n, psg=S[0][1], items=[dict(stem=it[2], view=it[3], opts=it[4], ans=None) for it in S]) for n, S in enumerate(k.rsets(), 1)]
def sets_m89(): return [dict(name='m89_'+S[0][0][:5], psg=S[0][1], items=[dict(stem=it[2], view=it[3], opts=it[4], ans=it[5]) for it in S]) for S in k.osets()]
TH = lambda: json.loads((G/'calib.json').read_text())['th']
def verdict(o, th=None, need_score=True):
    """관문별 통과 여부. 모두 True여야 내보낸다."""
    th = th or TH(); r = {}
    r['지문 길이'] = th['n'][0] <= o['n'] <= th['n'][1]; r['문단'] = th['para'][0] <= o['para'] <= th['para'][1] and o['minp'] >= th['minp'][0]
    r['문장 수'] = th['sent'][0] <= o['sent'] <= th['sent'][1]; r['쉼표'] = o['comma'] <= th['comma'][1]
    if need_score: r['지문 점수'] = o['ps'] is not None and o['ps'] >= th['ps']
    r['답이 하나'] = o['closed'] == 3; r['지문 주면 풀림'] = o['wp'] >= th['wp']; r['지문 없이 안 풀림'] = o['wb'] <= th['wb']
    r['문항 꼴'] = o['isty'] is not None and o['isty'] >= th['isty']; r['선지 길이'] = th['olen'][0] <= o['olen'] <= th['olen'][1]
    r['선지 길이 들쭉날쭉'] = o['olsd'] is not None and o['olsd'] >= th['olsd']
    r['약한 판정자 헷갈림'] = o['wdis'] is not None and o['wdis'] >= th['wdis']
    if 'fact' in o: r['사실'] = o['fact'] == 0
    return r
if c == 'calib':
    RS, MS = sets_real(), sets_m89(); U = [u for S in RS+MS for u in units(S, score=False)]
    print('호출', len(U), '빠짐', sum(y is None for y in b.run(lambda a: do(a), U)))
    R = [ev(S) for S in RS]; M = [ev(S) for S in MS]
    for nm, X in (('실제', R), ('make89', M)):
        for f in ('closed', 'wp', 'wb', 'wdis', 'isty', 'olen', 'olsd', 'neg', 'view', 'longkey'): print(nm, f, [o[f] for o in X])
    ks = [n for n in b.L if (b.W/f'norm/{n}.txt').exists()]; F = [pform(b.T(n)) for n in ks]; F = [f for f in F+[pform(S['psg']) for S in RS] if f['sent'] > 15]  # 문장 끝을 못 센 글은 뺀다
    rng = lambda f: (lambda v: [v[0], v[-1]])(sorted(x[f] for x in F))  # 꼴은 실제가 보인 범위 전체를 허용한다
    sec = lambda f, hi=False: (lambda v: v[-2] if hi else v[1])(sorted(o[f] for o in R))  # 실제 열 세트 가운데 아홉이 통과하는 값
    th = dict(n=rng('n'), para=rng('para'), minp=rng('minp'), sent=rng('sent'), comma=rng('comma'), ps=69, wp=sec('wp'), wb=sec('wb', True), isty=min(o['isty'] for o in R), wdis=sec('wdis'), olsd=sec('olsd'),
              olen=[sorted(o['olen'] for o in R)[0]-3, sorted(o['olen'] for o in R)[-1]+3])
    (G/'calib.json').write_text(json.dumps(dict(th=th, real=R, m89=M, pform_n=len(F)), ensure_ascii=False)); print('문턱', th)
    for nm, X in (('실제', R), ('make89', M)):
        V = [verdict(o, th, need_score=False) for o in X]; print(nm, '관문별 통과', {g: sum(v[g] for v in V) for g in V[0]}, '| 전부 통과', sum(all(v.values()) for v in V), '/', len(V))
