"""past133의 기출 문항이 글만으로 풀리는지 보고 선지마다 까닭을 단다. python past134.py 새논문폴더 평일재료폴더 [verbal|reason] [개수]
정답은 공식 정답표 것이다. 까닭은 모델이 쓰고 다른 모델이 살핀다."""
import sys, json
A = sys.argv[:]; import check129 as Q; from concurrent.futures import ThreadPoolExecutor as T
k, q1, b = Q.k, Q.q1, Q.b; P = b.R/'past133'; W = P/'w'; [d.mkdir(exist_ok=True) for d in (W, P/'out')]; TRAP = ['맞음', '범위', '방향', '주체', '조건', '섞음', '없음']; USED = {'V2015_24-26', 'V2016_26-28', 'V2017_33-35'}
def show(x): return ('[지문]\n'+Q.num(x['psg'])+'\n\n' if x['psg'] else '')+'\n\n'.join(f'[문항 {i["no"]}]\n{i["stem"]}\n'+'\n'.join(f'{n}. {o}' for n, o in enumerate(i['opt'], 1)) for i in x['items'])
def fix(z, x):  # 번호를 달리 적었거나 답을 못 고른 풀이도 받는다. 못 고른 것은 0이다
    if len(z['r']) != len(x['items']): return False
    for e, i in zip(z['r'], x['items']): e['no'] = i['no']; e['ans'] = int(e['ans']) if str(e.get('ans')) in list('12345') else 0; e['lost'] = e.get('lost') or ''
    return True
def one(x):
    f = P/f'out/{x["id"]}.json'
    if f.exists(): return json.loads(f.read_text())
    n = len(x['items']); t = show(x); S = [k.ask(W/f'{x["id"]}_s_{m}.json', f'시험 문항을 푼다. 문항은 문서 파일에서 뽑은 글이라 표나 그림, 밑줄이 빠졌을 수 있다. 문항마다 ans는 답 번호, lost는 빠진 것 때문에 풀 수 없을 때만 무엇이 빠졌는지 적고 아니면 빈 글이다. 도구를 쓰지 않는다. JSON만: {{"r":[{{"no":1,"ans":1,"lost":""}}]}} (문항 {n}개)\n\n'+t, lambda z: fix(z, x) or 1/0, 'medium', m) for m in (q1.O5, q1.SO)]
    if not all(S): return dict(id=x['id'], fail='풀이 없음')
    g = [[s['r'][j]['ans'] == i['ans'] for s in S] for j, i in enumerate(x['items'])]; ls = [[bool(s['r'][j]['lost']) for s in S] for j in range(n)]; keep = [all(a) or (any(a) and not any(l)) for a, l in zip(g, ls)]
    if not (all(keep) if x['psg'] else keep[0]) and sum(keep) < max(1, n-1): return dict(id=x['id'], fail='글만으로 안 풀림', g=g)
    x = dict(x, items=[i for i, c in zip(x['items'], keep) if c]); t = show(x); a = ', '.join(f'문항 {i["no"]} 답 {i["ans"]}' for i in x['items'])
    q = f'공식 정답을 받고 선지마다 왜 답이거나 답이 아닌지 적는다. why는 근거를 짚은 한두 문장(90자 안팎), p는 근거가 있는 지문 문단 번호(지문이 없으면 0), trap은 그 선지의 진술이 맞으면 "맞음", 틀리면 틀린 꼴 하나다. 범위: 지문보다 넓거나 세게 말함. 방향: 원인과 결과나 늘고 줆을 뒤집음. 주체: 남의 주장으로 돌림. 조건: 단서나 예외를 빠뜨림. 섞음: 따로인 두 내용을 이음. 없음: 지문에서 정할 수 없음. 선지가 ㄱ, ㄴ, ㄷ의 묶음이면 why에 어느 보기 때문인지 적고 trap은 답인 선지만 "맞음"으로 한다. 정답이 이상해 보여도 공식 정답을 따르고 까닭을 다시 찾는다. 도구를 쓰지 않는다. JSON만: {{"r":[{{"no":1,"o":[{{"why":"","p":0,"trap":""}}]}}]}} (문항마다 o는 다섯)\n\n[공식 정답] {a}\n\n'+t
    for r in range(2):
        z = k.ask(W/f'{x["id"]}_e{r}.json', q, lambda z: (fix(z, x) and all(len(e['o']) == 5 and all(o.setdefault('trap', '') in TRAP+[''] and o['why'] and isinstance(o.setdefault('p', 0), int) for o in e['o']) for e in z['r'])) or 1/0, 'medium', q1.O6)
        if not z: return dict(id=x['id'], fail='까닭 없음')
        L = [(e['no'], j) for e in z['r'] for j in range(5)]; c = k.ask(W/f'{x["id"]}_c{r}.json', f'[까닭]의 줄 가운데 지문이나 문항과 어긋나거나, 공식 정답과 모순되거나, 문단 번호가 틀린 것의 번호만 bad에 적는다. 짧다는 이유로는 적지 않는다. 도구를 쓰지 않는다. JSON만: {{"bad":[{{"i":0,"why":""}}]}}\n\n[공식 정답] {a}\n\n{t}\n\n[까닭]\n'+'\n'.join(f'{m}. 문항 {no} 선지 {j+1} ({e["trap"]}, {e["p"]}문단): {e["why"]}' for m, (no, j) in enumerate(L) for e in [next(v for v in z['r'] if v['no'] == no)['o'][j]]), lambda z: isinstance(z['bad'], list), 'medium', q1.O5)
        if c is None: return dict(id=x['id'], fail='검사 없음')
        if not c['bad']: break
        q += '\n\n[앞에 쓴 것에서 잘못된 줄]\n'+'\n'.join(f'문항 {L[e["i"]][0]} 선지 {L[e["i"]][1]+1}: {e["why"]}' for e in c['bad'] if e['i'] < len(L))
    B = {L[e['i']] for e in c['bad'] if e['i'] < len(L)}; o = dict(id=x['id'], psg=x['psg'].split('\n\n') if x['psg'] else [], items=[dict(i, why=[None if (i['no'], j) in B else e['why'] for j, e in enumerate(v['o'])], p=[e['p'] for e in v['o']], trap=[e['trap'] for e in v['o']]) for i, v in zip(x['items'], z['r'])], bad=len(B), right=g)
    f.write_text(json.dumps(o, ensure_ascii=False)); return o
if __name__ == '__main__':
    L = [x for x in json.loads((P/f'{A[3]}.json').read_text()) if x['id'] not in USED and 'bad' not in x]; L = L[:int(A[4])] if len(A) > 4 else L
    with T(20) as e: Z = list(e.map(one, L))
    G = [z for z in Z if 'fail' not in z]; print('묶음', len(Z), '됨', len(G), '문항', sum(len(z['items']) for z in G), '지운 까닭', sum(z['bad'] for z in G), '실패', [(z['id'], z['fail']) for z in Z if 'fail' in z])
