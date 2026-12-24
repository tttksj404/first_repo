"""pair92: 같은 실제 지문에 우리 방식으로 문항을 만들어, 실제 문항과 같은 지문 위에서 맞대어 본다. pair92.py make|duel
지문이 같으므로 차이는 문항 쓰기에서만 나온다. duel은 심판에게 지문과 두 문항(어느 쪽이 실제인지 가림)을 주고 어느 쪽이 실제인지와 선지를 짚은 근거를 받는다."""
import sys, re, json, random, statistics as st
c = sys.argv[1] if len(sys.argv) > 1 else 'duel'
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
D = b.R/'pair92'; D.mkdir(exist_ok=True); SETS = (2, 3, 10); RS = {int(S['name'][4:6]): S for S in g.sets_real()}
def ctx(n): return '[지문]\n'+RS[n]['psg']+'\n\n[표지]\n지문에 ㉠, ㉡ 같은 표시가 있으면 그것을 쓴다. 없으면 지문의 핵심 개념 하나를 골라 발문에서 직접 가리킨다.\n\n[떼어 둔 재료]\n없음. <보기>가 필요하면 상황을 새로 짓는다.'
def make(a):
    n, j = a; kd, m, x = j[0], j[1], int(j[2:]); slot = G9.SLOT[kd][(x-1) % len(G9.SLOT[kd])] if kd != 'c' else G9.SLOT['c'][0 if x == 1 else 2]
    return a, k.ask(D/f's{n}_{j}.json', G9.NITEM % slot+ctx(n), lambda y: len(y['items']) == 1 and len(y['items'][0]['opts']) == 5 and 1 <= int(y['items'][0]['ans']) <= 5, 'high', G9.DM if m == 'd' else G9.WM)
def ours():
    I = []
    for f in sorted(D.glob('s*_*.json')):
        if '_duel' in f.name: continue
        n = int(f.stem.split('_')[0][1:]); x = json.loads(f.read_text())['items'][0]; I.append((f'p92_{f.stem}', RS[n]['psg'], x['stem'], x.get('view') or '', [k.strip(o) for o in x['opts']], int(x['ans'])))
    return I
if c == 'make':
    print('쓰기 실패', [a for a, y in b.run(make, [(n, kd+m+str(x)) for n in SETS for kd, x in (('a', 1), ('a', 2), ('b', 1), ('c', 1), ('c', 2)) for m in 'dw']) if not y])
    I = ours(); b.run(G9.one, [((it[0], '')+it[2:], r) for it in I for r in range(2)]); m = lambda nm: st.mean(float(g.ld(g.G/f'{nm}_i1_{r}.json')['p']) for r in range(2))
    for n in SETS:
        print('세트', n, '실제 문항 꼴', [round(m(it[0])) for it in g.tup(RS[n])], '| 같은 지문에 우리가 만든 문항', sorted([round(m(it[0])) for it in I if it[0].startswith(f'p92_s{n}_')], reverse=True))
    v = [m(it[0]) for it in I]; print('같은 실제 지문 위 우리 문항', len(v), '평균', round(st.mean(v), 1), '66 이상', sum(x >= 66 for x in v))
DUEL = '''아래는 법학적성시험 언어이해 지문 하나와 그 지문에 딸린 문항 둘(가, 나)이다. 하나는 실제 기출 문항이고 하나는 AI가 만든 문항이다. 도구를 쓰지 않는다.
어느 쪽이 실제 기출인지 고르고, 그렇게 본 근거를 셋 적는다. 근거마다 선지 번호나 <보기>의 대목을 짚고, 그 선지가 지문의 어느 내용에서 어떻게 만들어졌는지에 비추어 말한다. 말씨나 길이 같은 겉모습이 아니라 '무엇을 묻고 선지를 어떻게 짰는가'의 차이를 적는다.
JSON만: {"real":"가 또는 나","why":["근거 셋"]}

'''
def duel(a):
    n, ri, oi, r = a; R = g.tup(RS[n])[ri]; O = [it for it in ours() if it[0].startswith(f'p92_s{n}_')][oi]; random.seed(n*100+ri*10+oi+r); sw = random.random() < .5; X, Y = (O, R) if sw else (R, O)
    one = lambda it: k.sheet3([it])[3:]
    return a, sw, O[0], k.ask(D/f's{n}_duel_{ri}_{oi}_{r}.json', DUEL+'[지문]\n'+RS[n]['psg']+'\n\n[가]\n'+one(X)+'\n[나]\n'+one(Y), lambda y: y['real'] in ('가', '나') and len(y['why']) >= 2, 'high')
if c == 'duel':
    Z = b.run(duel, [(n, ri, oi, 0) for n in SETS for ri in range(3) for oi in (0, 3, 6)]); ok = 0; W = []
    for a, sw, nm, y in Z:
        if not y: continue
        hit = (y['real'] == '나') == sw; ok += hit; W += [(a, nm, hit, w) for w in y['why']]
    print('실제를 맞힌 횟수', ok, '/', len(Z)); json.dump([(str(a), nm, hit, w) for a, nm, hit, w in W], open(D/'duel_why.json', 'w'), ensure_ascii=False)
    for a, nm, hit, w in W[:60]: print(a[0], a[1], nm[-4:], '맞힘' if hit else '틀림', '|', w[:330])
