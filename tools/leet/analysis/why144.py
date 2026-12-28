"""왜 선지가 안 되는지 가르는 시험. 실제 기출의 지문, 발문, 나머지 네 선지는 그대로 두고 거짓 진술 하나만 바꿔 끼운다.
새로: 모델이 내용부터 새로 지은 거짓. 말만: 실제 선지의 내용은 그대로 두고 말만 모델이 바꾼 것. 두 가지를 심판이 집어내는 비율(우연 20%)의 차이가 내용 탓이다.
줄세우기: 새로 지은 여섯과 말만 바꾼 실제 하나(말씨 조건을 맞춤)를 섞어 실제 내용을 고르게 한다(우연 14%). python why144.py 새논문폴더 평일재료폴더 [문항수]"""
import sys, json, random, statistics as st, collections as CC
A0 = sys.argv[:]; sys.argv = A0[:3]+['10']; import item139 as I; from item139 import *
from difflib import SequenceMatcher as SM
P5 = b.R/'why144'; W5 = P5/'w'; W5.mkdir(parents=True, exist_ok=True); N = int(A0[3]) if len(A0) > 3 else 40; sq = b.sq; R5 = random.Random(144)
def pick():
    L = []
    for z in O:
        for i in z['items']:
            X = [n for n in range(5) if i['trap'][n] != '맞음' and len(sq(i['opt'][n])) >= 18]
            if X and max(map(len, i['opt'])) > 12: L.append(dict(id=f'{z["id"]}_{i["no"]}', t='\n\n'.join(z['psg']), i=i, j=R5.choice(X), neg=i['trap'][i['ans']-1] != '맞음'))
    return R5.sample(L, min(N, len(L)))
HD = lambda x: '[지문]\n'+Q.num(x['t'])+f'\n\n[발문] {x["i"]["stem"]}\n\n'
def new(x):
    o = x['i']['opt']; rest = '\n'.join(f'- {v}' for n, v in enumerate(o) if n != x['j'])
    return k.ask(W5/f'{x["id"]}_new.json', f'''실제 LEET 문항에서 선지 하나가 지워졌다. 그 자리에 들어갈 선지를 여섯 가지 써라. 지문으로 따지면 분명히 거짓이고, 틀린 갈래는 '{x["i"]["trap"][x["j"]]}', 근거는 {x["i"]["p"][x["j"]]}문단이다. 갈래: {TR}.
남은 선지와 결, 길이, 말씨가 같아야 하고, 지문을 대충 읽은 사람이 맞다고 여길 만해야 한다. 지문을 안 읽어도 틀린 것이 보이면 안 되고, 지문 문장을 옮기거나 방향만 뒤집지 않는다. 기억나는 실제 선지를 옮기지 말고 새로 짓는다. 여섯은 서로 다른 판단이다. 도구를 쓰지 않는다. JSON만: {{"o":["여섯"]}}\n\n{HD(x)}[남은 선지]\n{rest}''', lambda y: len(y['o']) == 6 or 1/0, 'high', q1.O6)
def para(x):
    return k.ask(W5/f'{x["id"]}_para.json', '아래 LEET 선지를 뜻과 틀린 곳은 그대로 두고 말만 바꿔 다시 쓴다. 낱말과 말차례를 반 넘게 바꾸고 길이는 비슷하게 둔다. 판단을 더하거나 빼지 않는다. 도구를 쓰지 않는다. JSON만: {"o":""}\n\n'+HD(x)+'[선지]\n'+x['i']['opt'][x['j']], lambda y: len(y['o']) > 8 or 1/0, 'medium', q1.O6)
def odd(x, o, tag, m):  # 다섯 가운데 하나는 다른 사람이 썼다. 자리도 섞는다
    p = list(range(5)); random.Random(x['id']).shuffle(p); L = list(x['i']['opt']); L[x['j']] = o; L = [L[a] for a in p]
    y = k.ask(W5/f'{x["id"]}_odd_{tag}_{m}.json', '실제 LEET 문항의 다섯 선지 가운데 하나는 원래 선지를 빼고 다른 사람이 써넣은 것이다. 어느 것인가? 실제 기출을 기억해서 맞히지 말고 글로 판단한다. k는 가장 큰 까닭 하나를 [뻔함(틀린 곳이 쉽게 보임), 뒤집기(지문 내용을 뒤집기만 함), 베낌, 근거없음, 말씨, 용어, 결(다른 선지와 묻는 깊이나 방식이 다름)]에서 고른다. 도구를 쓰지 않는다. JSON만: {"n":1,"k":"","why":"한 문장"}\n\n'+HD(x)+'\n'.join(f'{n}. {v}' for n, v in enumerate(L, 1)), lambda y: 1 <= int(y['n']) <= 5 or 1/0, 'medium', m)
    return (p[int(y['n'])-1] == x['j'], y['k'], y['why']) if y else None
def line(x, n6, pa, m):
    L = n6+[pa]; p = list(range(7)); random.Random(x['id']+'L').shuffle(p); rest = '\n'.join(f'- {v}' for n, v in enumerate(x['i']['opt']) if n != x['j'])
    y = k.ask(W5/f'{x["id"]}_line_{m}.json', '실제 LEET 문항의 거짓 선지 자리에 들어갈 후보 일곱이다. 하나는 실제 출제위원의 선지를 말만 바꾼 것이고 나머지는 연습용으로 새로 지은 것이다. 출제위원의 것을 고른다. 도구를 쓰지 않는다. JSON만: {"n":1,"why":"한 문장"}\n\n'+HD(x)+'[남은 선지]\n'+rest+'\n\n[후보]\n'+'\n'.join(f'{n}. {L[a]}' for n, a in enumerate(p, 1)), lambda y: 1 <= int(y['n']) <= 7 or 1/0, 'medium', m)
    return (p[int(y['n'])-1] == 6, y['why']) if y else None
def plaus(x, os, m):  # 글 없이: 참일 확률. 실제, 말만, 새로 여섯을 섞어 한꺼번에
    p = list(range(len(os))); random.Random(x['id']+'P').shuffle(p); y = k.ask(W5/f'{x["id"]}_pl_{m}.json', '지문을 잃어버린 진술들이다. 상식과 말투만 보고 참일 확률(0~100)을 하나씩 적는다. 도구를 쓰지 않는다. JSON만: {"r":[50]}\n\n'+f'[물음] {x["i"]["stem"]}\n'+'\n'.join(f'{n}. {os[a]}' for n, a in enumerate(p, 1)), lambda y: len(y['r']) == len(os) or 1/0, 'low', m)
    if not y: return None
    r = [0]*len(os)
    for a, v in zip(p, y['r']): r[a] = float(v)
    return r
def valid(x, os, m):  # 글로 보아 정말 거짓인가
    y = k.ask(W5/f'{x["id"]}_vd_{m}.json', '지문을 읽고 진술마다 O(반드시 참), X(반드시 거짓), U(정할 수 없음)를 가린다. 도구를 쓰지 않는다. JSON만: {"r":["O"]}\n\n'+HD(x)+'\n'.join(f'{n}. {v}' for n, v in enumerate(os, 1)), lambda y: len(y['r']) == len(os) or 1/0, 'medium', m); return y['r'] if y else None
if __name__ == '__main__':
    X = pick()
    with T(20) as e:
        NW, PA = [f.result() for f in [e.submit(lambda: 0)]*0] or list(e.map(new, X)), list(e.map(para, X)); D = [(x, n['o'], p['o']) for x, n, p in zip(X, NW, PA) if n and p]; print('문항', len(D), flush=True); rate = lambda v: (round(sum(v)/max(1, len(v)), 2), len(v)); lc = lambda a, c: SM(None, sq(a), sq(c), autojunk=False).find_longest_match().size/len(sq(a)); OUT = {}
        print('실제 선지와 가장 길게 같은 곳: 새로', round(st.mean([lc(v, x['i']['opt'][x['j']]) for x, n, _ in D for v in n]), 2), '말만', round(st.mean([lc(p, x['i']['opt'][x['j']]) for x, _, p in D]), 2), flush=True)
        for m in (q1.O5, q1.FA):
            for tag, g in (('new', lambda d: d[1][0]), ('para', lambda d: d[2])):
                r = [y for y in e.map(lambda d: odd(d[0], g(d), tag, m), D) if y]; OUT[tag+m] = r; print('집어내기(우연 .20)', m[-8:], {'new': '새로 지은 내용', 'para': '실제 내용, 말만 바꿈'}[tag], rate([y[0] for y in r]), CC.Counter(y[1] for y in r if y[0]).most_common(5), flush=True)
        for m in (q1.O6, q1.O5): r = [y for y in e.map(lambda d: line(d[0], d[1], d[2], m), D) if y]; OUT['line'+m] = r; print('일곱 가운데 출제위원 것 고르기(우연 .14)', m[-8:], rate([y[0] for y in r]), flush=True)
        pl = [y for y in e.map(lambda d: plaus(d[0], [d[0]['i']['opt'][d[0]['j']], d[2]]+d[1], q1.SO), D) if y]; print('글 없이 참 같아 보이는 정도: 실제', round(st.mean(y[0] for y in pl)), '말만', round(st.mean(y[1] for y in pl)), '새로', round(st.mean(v for y in pl for v in y[2:])), '새로 가운데 가장 그럴듯한 것', round(st.mean(max(y[2:]) for y in pl)), flush=True)
        vd = [y for y in e.map(lambda d: valid(d[0], [d[0]['i']['opt'][d[0]['j']], d[2]]+d[1], q1.SO), D) if y]; print('글로 보아 분명히 거짓: 실제', rate([y[0] == 'X' for y in vd]), '말만', rate([y[1] == 'X' for y in vd]), '새로', rate([v == 'X' for y in vd for v in y[2:]]), flush=True)
    (P5/'out.json').write_text(json.dumps(OUT, ensure_ascii=False))
