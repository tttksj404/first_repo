"""probe90: 문항 꼴 심판이 무엇을 보는지 가른다. 실제 2027 문항을 뜻은 그대로 두고 모델이 문장만 다시 쓰게 한 뒤 같은 판정을 돌린다.
점수가 크게 떨어지면 심판은 '모델이 지은 문장'의 겉을 보는 것이고, 그대로면 문항을 짜는 방식(내용)을 보는 것이다."""
import sys, json, statistics as st
import gate90 as g
import base82 as b
import check89 as k
RW = ('아래는 시험 문항 세 개다. 발문과 <보기>는 그대로 두고, 선지만 뜻을 하나도 바꾸지 않고 다른 문장으로 다시 쓴다. 참과 거짓이 바뀌면 안 된다. 길이는 비슷하게 한다. 도구를 쓰지 않는다. '
      'JSON만: {"opts":[[첫 문항 선지 다섯],[둘째],[셋째]]}\n\n')
def rw(S): return S, k.ask(g.G/f'{S["name"]}_rw.json', RW+k.sheet3(g.tup(S)), lambda y: len(y['opts']) == 3 and all(len(o) == len(it['opts']) for o, it in zip(y['opts'], S['items'])), 'medium', 'claude-opus-5-5')
RS = g.sets_real(); Z = b.run(rw, RS); NS = []
for S, y in Z:
    if y: NS.append(dict(name=S['name']+'rw', psg=S['psg'], items=[dict(it, opts=[o if k.COMBO.match(x.strip()) else o for o, x in zip(y['opts'][n], it['opts'])]) for n, it in enumerate(S['items'])]))
b.run(g.do, [(('is', S, r), '') for S in NS for r in range(g.KI)])
m = lambda nm: round(st.mean(float(g.ld(g.G/f'{nm}_is{r}.json')['p']) for r in range(g.KI)), 1)
print('원래', [m(S['name']) for S in RS]); print('선지만 다시 씀', [m(S['name']) for S in NS]); print('평균', round(st.mean(m(S['name']) for S in RS), 1), '→', round(st.mean(m(S['name']) for S in NS), 1))
