"""말씨와 기억을 걷어 낸 견주기. 실제 기출과 우리 문항의 발문·선지를 같은 모델이 같은 지시로 바꿔 쓴 뒤 한 문항씩 진짜 같은지 재고, 문항의 질도 짝을 지어 견준다.
python why146.py 새논문폴더 평일재료폴더"""
import sys, json, random, statistics as st, collections as CC
A2 = sys.argv[:]; sys.argv = A2[:3]+['15']; import why145 as Y; from why145 import *
P7 = b.R/'why146'; W7 = P7/'w'; W7.mkdir(parents=True, exist_ok=True); I.W = W7; R7 = random.Random(146)
def re1(x):
    y = k.ask(W7/f'{x["id"]}_pa.json', '아래 LEET 문항에서 선지의 뜻과 참·거짓은 그대로 두고 말만 바꾼다. 선지마다 낱말과 말차례를 반 넘게 바꾸고 길이는 비슷하게 둔다. 발문은 그대로다. 도구를 쓰지 않는다. JSON만: {"o":["다섯"]}\n\n[지문]\n'+Q.num(x['t'])+'\n\n'+show(x['i'], False), lambda y: len(y['o']) == 5 or 1/0, 'medium', q1.O6)
    return dict(x, i=dict(x['i'], opt=[k.strip(v) for v in y['o']])) if y else None
def qual(x, m):  # 읽기 훈련 문항으로서의 질. 출처를 묻지 않는다
    y = k.ask(W7/f'{x["id"]}_q_{m}.json', 'LEET 언어이해 문항을 출제 검토위원으로 채점한다. 누가 썼는지는 따지지 않고 말씨도 보지 않는다. 판단의 짜임만 본다. 0~10으로 적는다. depth: 정답을 고르려면 지문의 떨어진 곳을 이어 판단해야 하는 정도. lure: 틀린 쪽 선지가 대충 읽은 사람을 끌어당기는 정도. sole: 답이 하나로 분명한 정도. core: 글의 중심 논리를 묻는 정도(구석의 사실이면 낮다). 도구를 쓰지 않는다. JSON만: {"depth":0,"lure":0,"sole":0,"core":0}\n\n[지문]\n'+Q.num(x['t'])+'\n\n'+show(x['i'], False), lambda y: all(0 <= float(y[v]) <= 10 for v in ('depth', 'lure', 'sole', 'core')) or 1/0, 'medium', m); return y
if __name__ == '__main__':
    L = [dict(id=f'real{z["id"]}_{n}', g='기출', t='\n\n'.join(z['psg']), i=i) for z in Y.R6.sample(O, 14) for n, i in enumerate(z['items'], 1)][:40]
    for d, nm in (('item141', '1차'), ('item142', '2차'), ('item143', '3차')):
        L += [dict(id=f'{d}{z["id"]}_{i["no"]}', g=nm, t=z['t'], i=i) for z in json.loads((b.R/d/'final.json').read_text()) for i in z['items']]
    ZZ = [dict(id=f'{z["id"]}_{n}', g='새로 지음', t=z['t'], i=i) for z in json.loads((P/'made.json').read_text()) for n, i in enumerate(z['items'], 1)]; L += R7.sample(ZZ, 20)
    with T(20) as e:
        PA = [x for x in e.map(re1, L) if x]; o1 = lambda x, m, tag: real(dict(id=x['id']+tag, t=x['t'], items=[dict(x['i'], no=1)]), m); S = {}
        for tag, D in (('raw', L), ('pa', PA)):
            for m in (q1.O5, q1.FA):
                for x, v in zip(D, e.map(lambda x: o1(x, m, tag), D)): S.setdefault((x['g'], tag), []).extend(v)
        QL = {}
        for m in (q1.O5, q1.FA):
            for x, y in zip(PA, e.map(lambda x: qual(x, m), PA)):
                if y: QL.setdefault(x['g'], []).append({a: float(v) for a, v in y.items() if a in ('depth', 'lure', 'sole', 'core')})
    s = lambda v: f'{st.mean(v):.0f}±{st.stdev(v)/len(v)**.5:.0f}' if len(v) > 1 else '-'
    for g in ('기출', '1차', '2차', '3차', '새로 지음'): print(g, '문항', len(S[(g, 'raw')])//2, '| 진짜 확률 원래', s(S[(g, 'raw')]), '말을 똑같이 바꾼 뒤', s(S[(g, 'pa')]), '| 질(10점)', {a: round(st.mean(q[a] for q in QL[g]), 1) for a in ('depth', 'lure', 'sole', 'core')}, '±', round(st.stdev(q['depth'] for q in QL[g])/len(QL[g])**.5, 1))
