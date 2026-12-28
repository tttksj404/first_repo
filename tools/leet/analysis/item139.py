"""평일 지문에 붙일 다섯 선지 문항을 시험한다. 기출 한 묶음의 발문, 근거 문단, 오답 갈래를 물려받아 만들고 실제 기출 문항과 같은 검사를 받게 한다.
python item139.py 새논문폴더 평일재료폴더 편수"""
import sys, json, random, statistics as st
A = sys.argv[:]; import check129 as Q; from concurrent.futures import ThreadPoolExecutor as T
k, q1, b = Q.k, Q.q1, Q.b; P = b.R/'item139'; W = P/'w'; W.mkdir(parents=True, exist_ok=True); N = int(A[3]); R = random.Random(139)
O = [json.loads(f.read_text()) for f in sorted((b.R/'past133/out').glob('V*.json'))]; O = [z for z in O if len(z['items']) == 3 and int(z['id'][1:5]) >= 2013 and all(max(map(len, i['opt'])) > 12 or 'ㄱ' in i['stem'] for i in z['items'])]
TR = '범위(지문보다 넓거나 셈), 방향(원인·결과나 늘고 줆이 뒤집힘), 주체(남의 주장으로 돌림), 조건(단서를 빠뜨림), 섞음(따로인 둘을 이음), 없음(지문에서 정할 수 없음), 맞음(참인 진술)'
show = lambda i, a=True: f'[문항 {i["no"]}] {i["stem"]}\n'+'\n'.join(f'{n}. {o}'+(f'   ← {t}, 근거 {p}문단. {w}' if a else '') for n, (o, t, p, w) in enumerate(zip(i['opt'], i.get('trap', ['']*5), i.get('p', [0]*5), i.get('why', ['']*5)), 1))+(f'\n정답 {i["ans"]}' if a else '')
def ok(z): return len(z['items']) == 3 and all(len(i['opt']) == len(i['why']) == len(i['trap']) == len(i['p']) == 5 and i['ans'] in range(1, 6) and '?' in i['stem'] for i in z['items'])
def make(x):
    y, d = x; h = Q.ky(y['psg']); q = f'''[기출]의 문항 셋을 만든 방식으로 [우리 지문]에 문항 셋을 붙인다. 기출 문항마다 발문의 꼴(옳은 것/옳지 않은 것/〈보기〉 적용/밑줄 친 말), 근거가 흩어진 문단 수, 오답마다 틀린 갈래를 차례대로 물려받는다. 내용은 모두 [우리 지문]에서만 가져온다.
- 정답은 지문 문장을 옮긴 것이 아니라 두 곳 이상을 이어야 참임이 드러나는 진술이다. 지문의 낱말을 그대로 늘어놓지 않는다.
- 오답은 지문의 어느 문장 때문에 틀렸는지 짚을 수 있어야 하고, 상식만으로는 버릴 수 없어야 한다. 지나치게 센 말(항상, 오직, 전혀)로 티를 내지 않는다.
- 문항끼리 같은 판단을 되풀이하지 않는다. 선지 길이는 기출처럼 고르지 않다. 정답 번호는 기출과 다르게 흩는다.
- 〈보기〉는 지문에 없는 새 사례이고 지문의 개념을 써야만 풀린다. 그림과 표는 쓰지 않는다. 밑줄 친 말을 물으면 그 말을 발문에 따옴표로 적는다.
갈래: {TR}. p는 근거 문단 번호 하나, why는 한 문장이다. 도구를 쓰지 않는다. JSON만: {{"items":[{{"no":1,"stem":"","opt":["","","","",""],"ans":1,"trap":["","","","",""],"p":[0,0,0,0,0],"why":["","","","",""]}}]}}

[기출]
{Q.num(chr(10)*2 and (chr(10)*2).join(d['psg']))}

{(chr(10)*2).join(show(i) for i in d['items'])}

[우리 지문]
{Q.num(y['psg'])}'''
    z = k.ask(W/f'{h}_mk0.json', q, lambda z: ok(z) or 1/0, 'high', q1.O6)
    if not z: return None
    c = check(h+'_0', y['psg'], z['items'], q1.O5, only=True)
    if c and any(c['bad']):
        z2 = k.ask(W/f'{h}_mk1.json', q+'\n\n[앞서 만든 문항]\n'+'\n\n'.join(show(i) for i in z['items'])+'\n\n[걸린 점] 고쳐서 셋을 모두 다시 낸다\n'+'\n'.join(f'문항 {n+1}: {w}' for n, v in enumerate(c['bad']) for w in v), lambda z: ok(z) or 1/0, 'high', q1.O6); z = z2 or z
    return dict(id=h, t=y['psg'], items=z['items'], src='우리')
def check(h, t, I, m, only=False):  # 답을 모르고 선지마다 판정하고 흠을 적는다
    r = k.ask(W/f'{h}_ck_{m}.json', 'LEET 언어이해 문항을 출제 검토위원으로 살핀다. 답은 알려 주지 않는다. 문항마다 ans는 답 번호, bad는 흠의 목록(없으면 빈 목록)이다. 흠은 다음뿐이다. 답둘: 답이 둘이거나 없다. 근거없음: 지문으로 정할 수 없는 말을 옳다고 해야 답이 된다. 베낌: 지문 문장과 거의 같아 찾기만 하면 풀린다. 상식: 지문을 읽지 않아도 답이 드러난다. 헐거움: 오답 둘 이상이 한눈에 터무니없다. 되풀이: 다른 문항과 같은 판단을 묻는다. 도구를 쓰지 않는다. JSON만: {"r":[{"ans":1,"bad":[{"k":"","why":""}]}]} (문항 차례대로)\n\n'+Q.num(t)+'\n\n'+'\n\n'.join(show(i, False) for i in I), lambda z: len(z['r']) == len(I) or 1/0, 'medium', m)
    if not r: return None
    return dict(right=[e['ans'] == i['ans'] for e, i in zip(r['r'], I)], kinds=[[w['k'] for w in e['bad']] for e in r['r']], bad=[[f'{w["k"]}: {w["why"]}' for w in e['bad']]+([] if e['ans'] == i['ans'] else [f'풀이는 {e["ans"]}번을 골랐다']) for e, i in zip(r['r'], I)])
def blind(z, m):
    g = k.ask(W/f'{z["id"]}_no_{m}.json', '지문을 잃어버린 시험 문항이다. 상식과 선지만 보고 가장 그럴듯한 답을 고른다. 도구를 쓰지 않는다. JSON만: {"a":[1,1,1]}\n\n'+'\n\n'.join(show(i, False) for i in z['items']), lambda v: len(v['a']) == len(z['items']) or 1/0, 'low', m); return [a == i['ans'] for a, i in zip(g['a'], z['items'])] if g else []
def real(z, m):
    r = k.ask(W/f'{z["id"]}_rl_{m}.json', '아래 문항이 실제 LEET 언어이해 기출인지, 연습용으로 만든 것인지 가린다. 지문이 아니라 문항의 물음과 선지만 보고 판단한다. 문항마다 실제일 확률(0~100)을 적는다. 도구를 쓰지 않는다. JSON만: {"p":[50,50,50],"why":""}\n\n'+Q.num(z['t'])+'\n\n'+'\n\n'.join(show(i, False) for i in z['items']), lambda v: len(v['p']) == len(z['items']) or 1/0, 'medium', m); return r['p'] if r else []
if __name__ == '__main__':
    Y = R.sample([y for y in Q.N.notes() if y['id'].startswith('일별')], N); D = R.sample(O, 2*N); C = [dict(id='real'+z['id'], t='\n\n'.join(z['psg']), items=z['items'], src='기출') for z in D[N:]]
    with T(20) as e: M = [z for z in e.map(make, zip(Y, D[:N])) if z]; Z = M+C; K = list(e.map(lambda z: (check(z['id'], z['t'], z['items'], q1.SO), check(z['id'], z['t'], z['items'], q1.FA), blind(z, q1.SO)+blind(z, q1.O5), real(z, q1.FA)+real(z, q1.O5)), Z))
    print('만든 묶음', len(M), '견줄 기출', len(C)); import collections as CC
    for s in ('우리', '기출'):
        G = [v for z, v in zip(Z, K) if z['src'] == s]; f = lambda L: round(sum(L)/max(1, len(L)), 2); ck = [c for v in G for c in v[:2] if c]
        print(s, '풀이가 정답과 같음', f([x for c in ck for x in c['right']]), '| 흠 있는 문항', f([bool(x) for c in ck for x in c['kinds']]), dict(CC.Counter(x for c in ck for w in c['kinds'] for x in w)), '| 글 없이 맞힘', f([x for v in G for x in v[2]]), '| 실제일 확률', round(st.mean([x for v in G for x in v[3]])))
    a = [x for z, v in zip(Z, K) if z['src'] == '기출' for x in v[3]]; c = [x for z, v in zip(Z, K) if z['src'] == '우리' for x in v[3]]; print('가려내기(0.5면 못 가림)', round(sum((x > y)+.5*(x == y) for x in a for y in c)/len(a)/len(c), 2)); (P/'made.json').write_text(json.dumps(M, ensure_ascii=False))
