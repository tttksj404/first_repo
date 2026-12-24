"""code91: 선지가 만들어진 방식을 같은 표로 분류한다. 실제 기출 문항과 우리 문항을 섞어 어느 쪽인지 알리지 않고 같은 판정자에게 맡긴다. code91.py"""
import sys, re, json, random, collections, statistics as st
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
W = b.R/'gen90'; D = b.R/'code91'; D.mkdir(exist_ok=True)
Q = '''아래는 시험 지문과 문항 하나다. 선지 다섯(ㄱㄴㄷ 조합형이면 <보기>의 ㄱㄴㄷ 진술)을 하나씩 분류한다. 평가하지 않고 분류만 한다. 도구를 쓰지 않는다.
- tf: 지문(과 <보기>)에 비추어 참이면 T, 거짓이면 F.
- nsrc: 이 선지를 가리는 데 꼭 필요한 지문 문장의 수(1, 2, 3 가운데 하나. 셋 이상은 3).
- far: 필요한 문장들이 서로 다른 문단에 있으면 1, 아니면 0.
- move: 선지가 지문과 맺는 관계 하나.
  A 지문의 한 대목을 낱말만 바꿔 옮김 / B 떨어진 두 대목을 하나로 묶음 / C 지문에 적히지 않은 귀결을 끌어냄 / D 지문의 일반 진술을 구체 사례(<보기> 포함)에 적용 / E 지문의 구체 사례에서 일반 진술을 끌어냄 / F 지문이 직접 견주지 않은 두 대상을 견줌 / G 지문의 대목들이 서로 통한다·부합한다·어긋난다고 평함
- what: 선지가 말하는 것. 1 구체적인 사실·사건·행위·수치 / 2 한 인물이나 입장의 주장·판단 / 3 둘 이상의 입장 사이의 관계 / 4 가정된 상황에서 일어날 일
- false: 거짓인 선지만. a 주체나 대상을 바꿈 / b 방향이나 인과를 뒤집음 / c 정도·범위·조건을 바꿈 / d 지문에 없는 내용을 덧붙임 / e 서로 다른 대목의 내용을 섞음 / f 맞는 내용에 틀린 까닭을 붙임. 참이면 빈 문자열.
- nc: 지문을 읽지 않은 사람이 상식이나 선지의 말투만으로 참·거짓을 짐작할 수 있으면 1, 아니면 0.
JSON만: {"o":[{"tf":"T","nsrc":1,"far":0,"move":"A","what":1,"false":"","nc":0}]}

'''
def code(it): return it, k.ask(D/f'{it[0]}.json', Q+k.text(it), lambda y: 3 <= len(y['o']) <= 5 and all(x['move'] in 'ABCDEFG' for x in y['o']))
if __name__ == '__main__':
    R = [it for S in g.sets_real() for it in g.tup(S)]; O = []; random.seed(91)
    sty = lambda nm: (lambda v: st.mean(v) if len(v) == 2 else None)([float(y['p']) for y in (g.ld(g.G/f'{nm}_i1_{r}.json') for r in range(2)) if y])
    for p in G9.PAPERS:
        i = G9.passers(p, True)[0][1]; psg = (W/f'psg/{p}_{i}.txt').read_text(); P = [(it[0], psg)+it[2:] for it in G9.pool(p, i) if sty(it[0]) is not None]
        for kd in ('확인', '밑줄', '<보기>'): X = sorted([it for it in P if G9.kind(it) == kd], key=lambda it: -sty(it[0])); O += X[:3]+X[-3:]
    Z = b.run(code, R+O); T = {it[0]: y for it, y in Z if y}
    def dist(I, f, only=None):
        C = collections.Counter(str(x[f]) for it in I if it[0] in T for x in T[it[0]]['o'] if (only is None or x['tf'] == only) and str(x[f]) != ''); n = sum(C.values()) or 1
        return {a: round(100*c/n) for a, c in sorted(C.items())}
    hi = [it for it in O if sty(it[0]) >= 60]; lo = [it for it in O if sty(it[0]) < 40]; hum = [it for it in R if int(it[0][4:6]) in (1, 2, 3, 5, 7, 10)]
    for nm, I in (('실제 30문항', R), ('실제 인문·사회·법 18문항', hum), ('우리 54문항', O), ('우리 꼴 60 이상', hi), ('우리 꼴 40 미만', lo)):
        print(nm, len(I)); [print('   ', f, dist(I, f, o)) for f, o in (('move', 'T'), ('move', 'F'), ('what', None), ('nsrc', None), ('far', None), ('false', 'F'), ('nc', None))]
    json.dump({a: y for a, y in T.items()}, open(D/'code91.json', 'w'), ensure_ascii=False)
