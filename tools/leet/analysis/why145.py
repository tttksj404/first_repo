"""AI에게 맡기는 몫을 한 단계씩 늘려 어디서 기출 같지 않게 되는지 본다. 지문은 모두 실제 기출이다.
R 실제 그대로 / P 실제 내용, 선지의 말만 AI / K 발문과 정답 선지는 실제, 나머지 넷은 AI / T 발문만 실제, 다섯 선지 모두 AI / W 문항을 통째로 AI
P는 심판이 기출을 외워 알아보는 몫과 말씨 몫을 잰다. python why145.py 새논문폴더 평일재료폴더 [묶음수]"""
import sys, json, random, statistics as st, collections as CC
A1 = sys.argv[:]; sys.argv = A1[:3]+['10']; import item139 as I; from item139 import *
P6 = b.R/'why145'; W6 = P6/'w'; W6.mkdir(parents=True, exist_ok=True); I.W = W6; NS = int(A1[3]) if len(A1) > 3 else 15; R6 = random.Random(145); sq = b.sq
RULE = f'''- 거짓 진술은 지문으로 따지면 분명히 거짓이고 대충 읽은 사람은 맞다고 여길 만하다. 지문을 안 읽어도 틀린 것이 보이면 안 되고 지문 문장의 방향만 뒤집지 않는다. 참 진술은 지문 두 곳 이상을 이어야 참임이 드러난다. 지문 문장을 옮기지 않는다.
- 다섯 선지가 발문 하나에 답하는 한 문항으로 읽혀야 한다. 길이는 고르지 않다. 기억나는 실제 선지를 옮기지 않는다.
갈래: {TR}. 도구를 쓰지 않는다.'''
SH = '{"items":[{"no":1,"stem":"","opt":["","","","",""],"ans":1,"trap":["","","","",""],"p":[0,0,0,0,0],"why":["","","","",""]}]}'
def gen(a):
    z, c = a; t = Q.num('\n\n'.join(z['psg'])); it = z['items']
    if c == 'R': return c, dict(id='R'+z['id'], t='\n\n'.join(z['psg']), items=it)
    if c == 'P': q = '아래 LEET 문항 셋에서 선지의 뜻과 참·거짓은 그대로 두고 말만 바꾼다. 선지마다 낱말과 말차례를 반 넘게 바꾸고 길이는 비슷하게 둔다. 발문은 그대로다. 도구를 쓰지 않는다. JSON만: {"o":[["다섯"],["다섯"],["다섯"]]}\n\n[지문]\n'+t+'\n\n'+'\n\n'.join(show(i, False) for i in it)
    elif c == 'K': q = '실제 LEET 문항 셋에서 정답 선지만 남고 나머지 넷이 지워졌다. 문항마다 지워진 넷을 새로 써서 다섯 자리를 채운다. 정답 선지는 그 번호 자리에 글자 그대로 둔다.\n'+RULE+'\nJSON만: {"o":[["다섯"],["다섯"],["다섯"]]}\n\n[지문]\n'+t+'\n\n'+'\n\n'.join(f'[문항 {n}] {i["stem"]}\n정답 {i["ans"]}번: {i["opt"][i["ans"]-1]}' for n, i in enumerate(it, 1))
    elif c == 'T': q = '실제 LEET 문항 셋의 발문이다. 문항마다 다섯 선지를 모두 새로 쓴다. 정답은 적힌 번호 자리에 둔다.\n'+RULE+'\nJSON만: {"o":[["다섯"],["다섯"],["다섯"]]}\n\n[지문]\n'+t+'\n\n'+'\n\n'.join(f'[문항 {n}] {i["stem"]}\n정답 번호 {i["ans"]}' for n, i in enumerate(it, 1))
    else:
        d = R6d[z['id']]; y = k.ask(W6/f'{z["id"]}_W.json', '아래 [지문]에 딸릴 LEET 언어이해 문항 셋을 새로 쓴다. 발문의 꼴은 [견본]의 문항처럼 다양하게 하되 내용은 모두 [지문]에서 가져온다. 그림과 표는 쓰지 않는다.\n'+RULE+'\nJSON만: '+SH+' (셋)\n\n[견본]\n'+'\n\n'.join(show(i) for i in d['items'])+'\n\n[지문]\n'+t, lambda y: ok(y) or 1/0, 'high', q1.O6)
        return c, dict(id='W'+z['id'], t='\n\n'.join(z['psg']), items=[dict(i, no=n) for n, i in enumerate(y['items'], 1)]) if y else None
    y = k.ask(W6/f'{z["id"]}_{c}.json', q, lambda y: (len(y['o']) == 3 and all(len(o) == 5 for o in y['o']) and (c != 'K' or all(sq(o[i['ans']-1])[-12:] == sq(i['opt'][i['ans']-1])[-12:] for o, i in zip(y['o'], it)))) or 1/0, 'high' if c != 'P' else 'medium', q1.O6)
    return c, dict(id=c+z['id'], t='\n\n'.join(z['psg']), items=[dict(i, opt=[k.strip(v) for v in o]) for o, i in zip(y['o'], it)]) if y else None
if __name__ == '__main__':
    Z = R6.sample(O, NS); R6d = {z['id']: R6.choice([d for d in O if d['id'] != z['id']]) for z in Z}; nm = dict(R='실제 그대로', P='내용 실제, 말만 AI', K='정답만 실제, 넷은 AI', T='발문만 실제, 다섯 AI', W='통째로 AI')
    with T(20) as e:
        G = list(e.map(gen, [(z, c) for c in 'RPKTW' for z in Z])); S = {}
        for m in (q1.O5, q1.FA):
            r = list(e.map(lambda g: real(g[1], m) if g[1] else [], G))
            for (c, _), v in zip(G, r): S.setdefault(c, {}).setdefault(m, []).extend(v)
        bl = list(e.map(lambda g: blind(g[1], q1.SO) if g[1] else [], G)); ck = list(e.map(lambda g: check(g[1]['id'], g[1]['t'], g[1]['items'], q1.O5) if g[1] else None, G))
    f = lambda v: round(sum(v)/max(1, len(v)), 2)
    for c in 'RPKTW':
        x = [y for (a, _), y in zip(G, ck) if a == c and y]; print(nm[c], '| 실제일 확률', {m[-8:]: (round(st.mean(v)), round(st.stdev(v)/len(v)**.5, 1)) for m, v in S[c].items()}, '| 글 없이', f([v for (a, _), y in zip(G, bl) if a == c for v in y]), '| 정답과 같음', f([v for y in x for v in y['right']]), '| 흠', f([bool(v) for y in x for v in y['kinds']]), dict(CC.Counter(w for y in x for v in y['kinds'] for w in v)), len(x), flush=True)
