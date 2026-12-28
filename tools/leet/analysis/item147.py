"""새 기준으로 세 문항 세트를 만든다. 무엇을 물을지 먼저 정하고, 선지는 논문 저자의 문장에서 가져오며, 말씨는 실제 기출 두 묶음을 본으로 삼는다.
기준(why144~146 뒤에 바꿈): 답이 하나(풀이 셋 일치), 선지마다 참·거짓이 정해짐(두 모델), 근거없음·답둘·베낌 없음, 이어 읽는 깊이·끌어당김·중심 논리가 기출 평균 이상. '실제 같아 보이는가'는 쓰지 않는다. 기출도 같은 기준에 넣는다.
python item147.py 새논문폴더 평일재료폴더 논문글.json 지문id,지문id"""
import sys, json, random, statistics as st, collections as CC
A7 = sys.argv[:]; sys.argv = A7[:4]; import item143 as V; from item143 import *
P8 = b.R/'item147'; W8 = P8/'w'; W8.mkdir(parents=True, exist_ok=True); HS = A7[4].split(','); R8 = random.Random(147)
QL = 'LEET 언어이해 문항을 출제 검토위원으로 채점한다. 누가 썼는지는 따지지 않고 말씨도 보지 않는다. 판단의 짜임만 본다. 0~10으로 적는다. depth: 정답을 고르려면 지문의 떨어진 곳을 이어 판단해야 하는 정도. lure: 틀린 쪽 선지가 대충 읽은 사람을 끌어당기는 정도. sole: 답이 하나로 분명한 정도. core: 글의 중심 논리를 묻는 정도(구석의 사실이면 낮다). 도구를 쓰지 않는다. JSON만: {"depth":0,"lure":0,"sole":0,"core":0}\n\n[지문]\n'
def qual(i, m): return k.ask(W8/f'{i["id"]}_q_{m}.json', QL+Q.num(i['t'])+'\n\n'+show(i, False), lambda y: all(0 <= float(y[v]) <= 10 for v in ('depth', 'lure', 'sole', 'core')) or 1/0, 'medium', m)
def write(a):
    h, M, r = a; psg = marked(h, M); D = R8b[(h, r)]
    q = f'''너는 LEET 언어이해 출제위원이다. [지문]에 딸린 문항 셋을 한 세트로 쓴다. 도구를 쓰지 않는다. 차례를 지킨다.
1. plan: 이 글의 중심 논리(무엇과 무엇이 어디서 갈리는가, 어떤 조건이 결론을 바꾸는가)를 한 문장으로 적고, 세 문항이 각각 무엇을 가려내는지 서로 겹치지 않게 정한다. 하나는 글 전체의 이해나 추론, 하나는 ㉠과 ㉡의 견줌, 하나는 <보기>의 새 사례에 글의 논리를 대는 문항이다. 하나 이상은 '적절하지 않은 것'을 묻는다.
2. 문항마다 정답의 근거가 될 지문의 떨어진 두 곳을 먼저 정한다. 그 판단을 담은 [저자 문장]을 찾아 지우기, 합치기, 지문의 용어로 맞추기로 선지를 만든다.
3. 틀린 진술은 글의 논리를 잘못 이은 것이다. 다른 입장의 까닭을 갖다 붙이거나, 조건이 바뀌면 달라지는 결론을 그대로 두거나, 원인과 함께 나타난 것을 섞는다. 지문 문장의 방향만 뒤집거나 '만으로', '전혀' 같은 말로 틀리게 하지 않는다.
- 선지는 지문만으로 참인지 거짓인지 반드시 정해져야 한다. 지문이 말하지 않은 정도, 시기, 수량을 끼워 넣지 않는다.
- 지문 문장을 옮기지 않는다. 한 문장만 찾으면 풀리는 정답은 쓰지 않는다.
- 말씨는 [본]의 선지를 따른다. 짧고 단단한 문어체로 쓰고, 같은 대상은 지문의 용어 그대로 부른다. '㉠은 ㉡과 달리' 꼴은 한 문항에 둘까지만 쓴다. [본]의 내용은 가져오지 않는다.
- <보기>는 [저자 문장]의 b를 써서 150~300자의 사실로만 적고, <보기>만 읽어서는 어느 선지도 가려지지 않게 한다.
JSON만: {{"plan":["중심 논리","문항1","문항2","문항3"],"items":[{{"stem":"","view":"","opts":["","","","",""],"ans":1,"why":["선지마다 근거 두 곳과 까닭 한 문장","","","",""]}}]}}

[본]
'''+'\n\n'.join(show(i, False) for d in D for i in d['items'])+'\n\n[저자 문장]\n'+json.dumps(dict(a=M['a'], b=M['b']), ensure_ascii=False)+'\n\n[지문]\n'+psg+'\n\n[표지]\n'+json.dumps(dict(zip('㉠㉡', M['marks'])), ensure_ascii=False)
    y = k.ask(W8/f'{h}_s{r}.json', q, lambda y: (len(y['items']) == 3 and all(len(i['opts']) == len(i['why']) == 5 and 1 <= int(i['ans']) <= 5 for i in y['items']) and any(i.get('view') for i in y['items'])) or 1/0, 'high', q1.O6)
    if not y: return []
    out = []
    for n, i in enumerate(y['items'], 1):  # 정답 자리는 코드가 섞는다
        p = list(range(5)); random.Random(f'{h}{r}{n}').shuffle(p); out.append(dict(id=f'{h}_s{r}_{n}_v0', h=h, r=r, no=n, kd='c' if i.get('view') else 'a', stem=i['stem'].split('\n')[0]+(('\n<보기>\n'+i['view']) if i.get('view') else ''), opt=[k.strip(i['opts'][x]) for x in p], why=[i['why'][x] for x in p], ans=p.index(int(i['ans'])-1)+1, t=psg, plan=y['plan'][0]))
    return out
def test(i):
    C3 = [c for c in (check(i['id'], i['t'], [i], m) for m in (q1.SO, q1.O5, q1.FA)) if c]; DG = [diag(i, m) for m in (q1.SO, q1.O6)]; QS = [y for y in (qual(i, m) for m in (q1.O5, q1.FA)) if y]
    F = {}
    for D in DG:
        for n, L in (flags(i, D) if D else {}).items(): F.setdefault(n, []).extend(x for x in L if x not in F.get(n, []))
    N = neg(i['stem']); bad_v = [n for n in range(1, 6) if any(D and D['r'][n-1]['v'] != ('X' if (n == i['ans']) == N else 'O') for D in DG)]
    kinds = [x for c in C3 for x in c['kinds'][0]]; q = {a: st.mean(float(y[a]) for y in QS) for a in ('depth', 'lure', 'sole', 'core')}
    miss = ([f'풀이 불일치'] if len(C3) < 3 or not all(c['right'][0] for c in C3) else [])+([f'참거짓 흔들림 {bad_v}'] if bad_v else [])+[x for x in kinds if x in ('근거없음', '답둘', '베낌')]
    return dict(i, miss=miss, q=q, F=F, notes=[w for c in C3 for w in c['bad'][0]], hit=sum(sum(blind(dict(id=f'{i["id"]}_n{m[-3:]}', items=[i]), m)) for m in (q1.SO, q1.O5)))
def cycle(a):
    i, M = a; best = test(i)
    for r in (1, 2):
        if not best['miss']: break
        F = {int(n): L for n, L in best['F'].items()} or {i['ans']: []}
        for w in best['notes']: F.setdefault(best['ans'], []).append('검토: '+w)
        z = fix({x: v for x, v in best.items() if x not in ('miss', 'q', 'F', 'notes', 'hit')}, F, 0, M, r)
        if not z: break
        n = test(z); best = n if len(n['miss']) <= len(best['miss']) else best
    return best
if __name__ == '__main__':
    MM = {h: V.J.mat(h)[1] for h in HS}; V.W4 = W8; V.J.W2 = W8; I = V.J.I; I.W = W8; R8b = {(h, r): R8.sample([z for z in O if max(len(i['stem']) for i in z['items']) < 700], 2) for h in HS for r in range(3)}
    RL = [dict(i, id=f'real{z["id"]}_{n}', kd='a', t='\n\n'.join(z['psg'])) for z in random.Random(9).sample(O, 6) for n, i in enumerate(z['items'], 1)]
    with T(20) as e:
        S0 = [i for L in e.map(write, [(h, MM[h], r) for h in HS for r in range(3)]) for i in L]; print('쓴 문항', len(S0), flush=True)
        fr = [e.submit(test, i) for i in RL]; fo = [e.submit(cycle, (i, MM[i['h']])) for i in S0]; RT = [f.result() for f in fr]; OT = [f.result() for f in fo]
    (P8/'cand.json').write_text(json.dumps(OT, ensure_ascii=False)); av = lambda L: {a: round(st.mean(x['q'][a] for x in L), 1) for a in ('depth', 'lure', 'sole', 'core')}
    for nm, L in (('기출', RT), ('우리', OT)): print(nm, len(L), '흠 없음', sum(not x['miss'] for x in L), '질', av(L), '글 없이', round(sum(x['hit'] for x in L)/2/len(L), 2), CC.Counter(m.split(' [')[0] for x in L for m in x['miss']), flush=True)
    for h in HS:
        for r in range(3): G = [x for x in OT if x['h'] == h and x['r'] == r]; print(h, r, [('O' if not x['miss'] else ','.join(x['miss'])[:30], round(st.mean(x['q'].values()), 1), x['hit']) for x in G])
