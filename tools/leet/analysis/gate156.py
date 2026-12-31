"""새로 만든 세트가 요즘 기출(2020, 2021학년도)급인지 가른다. 기준은 결과를 보기 전에 정했다(2026-12-31).
질: 어느 쪽 글인지 알리지 않고 지문 세 가지와 문항 네 가지를 두 모델이 0~10으로 매긴다. 세트마다 일곱 가지 모두 요즘 기출의 아래 4분의 1 선 이상이어야 한다.
난도: 두 풀이의 '글 보고' 정답률이 요즘 기출보다 .05 넘게 높지 않고, '글 없이'도 .05 넘게 높지 않아야 한다(전체). 세트마다: 두 풀이가 글을 보고 여섯 번씩 푼 것이 모두 정답이면 뺀다.
옳음: 세 문항 모두 풀이 셋이 정답이고 선지의 참·거짓을 두 모델이 같게 본다(item155의 검사).
python gate156.py quality 기출|폴더 | level 폴더 | pass 폴더"""
import hashlib, json, sys, statistics as st; from concurrent.futures import ThreadPoolExecutor
import hard152 as H, cmp153 as C
W = H.R/'gate156'; W.mkdir(exist_ok=True); AX = ['dens', 'turn', 'prose', 'depth', 'lure', 'sole', 'core']; MS = ('claude-opus-5-6', 'claude-fable-5-2'); SH = {'소': 'claude-sonnet-5-6', '하': 'claude-haiku-5-5'}
P = '''LEET 언어이해 검토위원으로 지문과 세 문항을 채점한다. 누가 썼는지, 어디서 나왔는지는 따지지 않는다. 0~10을 쓰고 소수 첫째 자리까지 적는다. 흠이 있으면 아끼지 말고 깎는다.
지문: dens(문장마다 새 판단이 있고 앞뒤가 서로 물리는 정도), turn(조건, 예외, 입장 차이가 결론을 바꾸는 짜임의 깊이), prose(뜻이 한 번에 정해지는 문장, 군더더기와 비약이 없음)
문항(세 문항 평균): depth(떨어진 곳을 이어야 정답이 정해지는 정도), lure(틀린 쪽 선지가 대충 읽은 사람을 끄는 정도), sole(답이 하나로 분명한 정도), core(글의 중심 논리를 묻는 정도)
weak에는 가장 큰 흠 하나를 60자 안으로 적는다. 도구를 쓰지 않는다. JSON만: {"dens":0,"turn":0,"prose":0,"depth":0,"lure":0,"sole":0,"core":0,"weak":""}

[지문]
'''
def sets(d):  # 우리 것은 문항이 바뀌면 이름도 바뀌어 옛 답을 다시 쓰지 않는다
    return H.recent(20) if d == '기출' else [dict(s, id=s['id']+'h'+hashlib.md5(json.dumps([(i['stem'], i['opt'], i['ans']) for i in s['items']], ensure_ascii=False).encode()).hexdigest()[:6]) for s in C.item153(d)]
def quality(d):
    S = sets(d); J = [(s, m) for s in S for m in MS]
    f = lambda j: H.call(P+'\n\n'.join(j[0]['psg'])+'\n\n'+'\n\n'.join(f'[{n}] {i["stem"]}\n'+'\n'.join(f'{k}. {o}' for k, o in enumerate(i['opt'], 1))+f'\n(정답 {i["ans"]})' for n, i in enumerate(j[0]['items'], 1)), j[1], W/f'{j[0]["id"]}_{len(j[0]["items"])}_{j[1][7:9]}.json', lambda z: all(0 <= float(z[a]) <= 10 for a in AX), 'medium', 400)
    with ThreadPoolExecutor(8) as e: Z = list(e.map(f, J))
    O = {}
    for (s, _), z in zip(J, Z):
        if z: O.setdefault(s['id'], []).append(z)
    return {k: dict({a: st.mean(float(z[a]) for z in v) for a in AX}, weak=[z['weak'] for z in v]) for k, v in O.items()}
def line(d, Q): print(d, len(Q), {a: (round(st.mean(q[a] for q in Q.values()), 1), round(st.quantiles([q[a] for q in Q.values()], n=4)[0], 1)) for a in AX}, '(평균, 아래 4분의 1)', flush=True)
def level(d, n=6):
    S = [dict(s, id='S'+s['id']) for s in (H.recent(14) if d == '기출' else sets(d))]; O = {}
    for k, m in SH.items():
        H.WEAK = m; H.table.__defaults__ = (m, 'low')
        for c in ('full', 'blind'): O[k, c] = {q: sum(x == i['ans'] for x in L)/len(L) for q, (i, L) in H.cond(S, c, n).items()}
    return O
if __name__ == '__main__':
    a, d = sys.argv[1], sys.argv[2]
    if a == 'quality': Q = quality(d); line(d, Q)
    if a == 'level': print(d, {k: round(st.mean(v.values()), 3) for k, v in level(d).items()}, flush=True)
    if a == 'pass':
        R, Q, L, B = quality('기출'), quality(d), level(d), level('기출'); line('기출', R); line(d, Q); cut = {x: st.quantiles([q[x] for q in R.values()], n=4)[0] for x in AX}; m = lambda o: {k: st.mean(v.values()) for k, v in o.items()}; x, y = m(L), m(B)
        for k in x: print(k, f'우리 {x[k]:.2f} 기출 {y[k]:.2f}', '통과' if x[k] <= y[k]+.05 else '못 미침')
        for s in sets(d):
            q = Q[s['id']]; lo = [f'{t} {q[t]:.1f}<{cut[t]:.1f}' for t in AX if q[t] < cut[t]-1e-9]; e = all(L[k, 'full'][('S'+s['id'], i['no'])] == 1 for k in SH for i in s['items'])
            print(s['id'], '문항', len(s['items']), '통과' if not lo and not e and len(s['items']) == 3 else '뺌', lo, '너무 쉬움' if e else '', {k: round(st.mean(L[k, c][('S'+s['id'], i['no'])] for i in s['items']), 2) for k, c in L for _ in [0] if c == 'full'}, q['weak'], flush=True)
