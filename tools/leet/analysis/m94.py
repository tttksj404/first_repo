"""m94: 선지 재료를 논문에서 뽑아(사람이 쓴 문장) 옮겨 고치기로 문항을 낱개로 만든다. m94.py mat|items [후보수]
근거: 낱개 꼴 점수 66 이상이 나온 비율이 옮겨 고치기(k) 9/18, 실제 문항 틀(u) 6/18, 모델이 선지를 새로 생각해 낸 방식들(n, v, 명제 은행) 0/135.
실제 출제는 논문 저자의 해석을 지문에서 빼 선지로 돌리고 옆 사례를 <보기>로 쓴다(STUDY89 2절 나).
만든 낱개 문항은 gen90의 w/{논문}_{지문}_ntm*.json으로 들어가 `gen90.py pick2`가 거른다."""
import sys, re, json, statistics as st
c = sys.argv[1] if len(sys.argv) > 1 else 'items'; A = sys.argv[:]
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
W = G9.W; sq = b.sq; T = {p: G9.passers(p, True)[0][1] for p in G9.PAPERS}
MAT = '''아래 [논문]에서 [지문]에 딸릴 문항의 재료가 될 문장을 그대로 뽑는다. 문장을 고치거나 줄이지 않고 논문에 적힌 대로 옮긴다. 도구를 쓰지 않는다.
- a: 논문 저자가 적은 해석, 귀결, 견줌, 평가 가운데 [지문]이 다루는 내용에 관한 것이지만 [지문]에는 적히지 않은 문장. [지문]을 읽은 사람이 지문의 내용을 이어서 참인지 가릴 수 있는 것만 고른다. 서른 개 안팎.
- b: [떼어 둔 사례]를 다룬 문장 전부(사실, 인용, 경과). 스무 개까지.
- c: [지문]이 다루는 입장·단계·사례 각각에 대해 논문이 적은 구체적인 사실 가운데 [지문]에 들어간 것과 짝이 되는 문장(지문 문장의 바탕이 된 논문 문장). 스무 개 안팎.
문장마다 para에 관련된 지문 문단 번호(1부터)를 적는다.
JSON만: {"a":[{"t":"논문 문장","para":2}],"b":[{"t":"논문 문장"}],"c":[{"t":"논문 문장","para":1}]}

'''
def mat(p):
    D = json.loads((W/f'w/{p}_{T[p].rstrip("f")}_design.json').read_text())
    return p, k.ask(W/f'w/{p}_{T[p]}_mat.json', MAT+'[떼어 둔 사례]\n'+json.dumps(D['held'], ensure_ascii=False)+'\n\n[지문]\n'+(W/f'psg/{p}_{T[p]}.txt').read_text()+'\n\n[논문]\n'+G9.full(p), lambda y: len(y['a']) >= 12 and len(y['b']) >= 4, 'medium', G9.DM)
ITEM = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 문항 하나를 쓴다. 도구를 쓰지 않는다.
[선지는 새로 짓지 않는다] 선지의 재료는 사람이 쓴 문장이다: [지문]의 문장과 [논문 문장](지문의 바탕이 된 논문에서 그대로 뽑은 것. 수험생은 보지 못한다).
- 선지마다 재료 문장 하나나 둘에서 출발한다. 할 수 있는 일은 다섯뿐이다: 필요 없는 말 지우기, 두 문장을 하나로 합치기, 논문의 용어를 지문의 용어로 맞추기, 주어·대상·방향·까닭 가운데 하나를 지문의 다른 것으로 바꿔 끼우기(거짓인 선지), 문장 끝을 선지에 맞게 고치기.
- 재료의 낱말과 말차례는 되도록 그대로 둔다. 매끄럽게 다듬지 않는다. 까닭이나 풀이를 덧붙이지 않는다. 다만 재료에 문법이 틀린 곳('~에 부담하는 것으로 했다' 같은 비문)이 있으면 그 곳만 바로잡고, 한 문항 안에서 문장 끝의 시제는 맞춘다.
- 참인 선지 가운데 둘 이상은 [논문 문장]의 a(저자가 적었지만 지문에는 없는 해석·귀결)에서 출발한다. 지문을 읽은 사람이 지문의 대목들을 이어 참임을 가릴 수 있어야 한다. 가릴 수 없으면 쓰지 않는다.
- 거짓인 선지는 바꿔 끼운 한 곳 말고는 재료 그대로다. 지문만으로 거짓임이 분명해야 한다.
- 길이: 지워서 줄인다. 다섯 선지의 길이는 들쭉날쭉하다. 가장 짧은 것은 공백을 빼고 25자 안팎, 가장 긴 것은 50자 안팎이고 평균은 30~40자다. 길이를 서로 맞추지 않는다.
- %s
- 답은 하나다. src에 선지마다 출발한 재료 문장의 첫 10자를 적는다.
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"src":["다섯"]}]}

'''
ITEM2 = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 문항 하나를 쓴다. 도구를 쓰지 않는다.
[선지는 새로 짓지 않는다] 선지의 재료는 [논문 문장]이다. 지문의 바탕이 된 논문에서 그대로 뽑은 것으로, 저자가 적었지만 지문에는 없는 해석·귀결·견줌이다. 수험생은 보지 못한다.
- 선지마다 재료 문장 하나나 둘에서 출발한다. 할 수 있는 일은 필요 없는 말 지우기, 두 문장을 하나로 합치기, 논문의 용어를 지문의 용어로 맞추기, 문장 끝을 선지에 맞게 고치기, 그리고 거짓인 선지에서 아래의 틀리게 하기뿐이다.
- [지문을 옮기지 않는다] 지문에 이미 적힌 문장을 옮기거나 뒤집거나 주어만 바꿔 선지로 쓰지 않는다. 어느 선지도 지문의 한 대목과 공백을 빼고 15자 넘게 이어서 같으면 안 된다. 실제 기출의 선지는 지문에 그대로 적혀 있지 않고, 지문의 두 대목을 이어야 참과 거짓이 갈린다.
- 참인 선지는 모두 재료에서 출발한다. 지문을 읽은 사람이 지문의 대목들을 이어 참임을 가릴 수 있어야 한다. 가릴 수 없는 재료는 쓰지 않는다.
- 거짓인 선지도 재료에서 출발한다. 틀리게 하는 길은 셋이다. (가) 저자가 한 입장·단계·사례를 두고 적은 귀결을 지문의 다른 입장·단계·사례에 갖다 댄다. (나) 귀결의 방향이나 까닭을 지문의 내용과 어긋나게 바꾼다. (다) 저자가 견준 둘의 자리를 맞바꾼다. (다)는 한 문항에 한 번까지만 쓴다. 지문만으로 거짓임이 분명해야 하지만, 지문의 한 문장과 맞대기만 하면 곧바로 지워지는 선지는 쓰지 않는다.
- 재료의 낱말과 말차례는 되도록 그대로 둔다. 매끄럽게 다듬지 않는다. 까닭이나 풀이를 덧붙이지 않는다. 다만 재료에 문법이 틀린 곳이 있으면 그 곳만 바로잡고, 한 문항 안에서 문장 끝의 시제는 맞춘다.
- 길이: 지워서 줄인다. 다섯 선지의 길이는 들쭉날쭉하다. 가장 짧은 것은 공백을 빼고 25자 안팎, 가장 긴 것은 50자 안팎이고 평균은 30~40자다. 길이를 서로 맞추지 않는다.
- %s
- 답은 하나다. src에 선지마다 출발한 재료 문장의 첫 10자를 적는다.
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"src":["다섯"]}]}

'''
def nocopy(y, psg):  # 실제 2027 선지는 지문과 이어서 같은 곳이 가장 긴 것도 20자, 선지 길이의 0.52다
    from difflib import SequenceMatcher as SM
    P = sq(psg); L = [(lambda o: SM(None, o, P, autojunk=False).find_longest_match(0, len(o), 0, len(P)).size/max(1, len(o)))(sq(k.strip(o))) for o in y['items'][0]['opts']]; return max(L) <= .5
SLOT = {'a': ["여러 문단에 걸친 문항. 발문은 '윗글의 내용과 일치하지 않는 것은?'. <보기> 없음.", "여러 문단에 걸친 문항. 발문은 '윗글에서 추론한 내용으로 가장 적절한 것은?'. <보기> 없음.", "여러 문단에 걸친 문항. 발문은 '윗글에 대한 이해로 적절하지 않은 것은?'. <보기> 없음."],
        'b': ["[표지]의 밑줄 친 대상을 묻는 문항. 발문은 '㉠에 대한 설명으로 가장 적절한 것은?' 꼴. <보기> 없음.", "[표지]의 밑줄 친 대상 둘을 묻는 문항. 발문은 '㉠과 ㉡에 관한 설명으로 가장 적절한 것은?' 꼴. 선지는 '㉠은 ㉡과 달리', '㉠은 ㉡과 마찬가지로' 같은 꼴을 섞는다. <보기> 없음.", "[표지]의 밑줄 친 대상을 묻는 문항. 발문은 '㉠에 대한 이해로 적절하지 않은 것은?' 꼴. <보기> 없음."],
        'c': ["<보기> 문항. <보기>는 [논문 문장]의 b에서 문장을 골라 지우기·합치기·용어 맞추기만으로 150~300자로 만든다(지문에 이미 쓴 내용은 빼고, 평가하는 말은 지운다). <보기>에는 사실과 경과만 싣는다. 그 사례를 두고 논문 저자가 내린 해석·견줌을 적은 문장은 <보기>에서 빼고 선지의 재료로 쓴다. 선지는 <보기>의 구절을 그대로 되풀이하지 않고, 지문의 입장이나 개념에 비추어 <보기>의 서로 다른 대목을 판단한다. 같은 구절을 두 선지에 쓰지 않는다. 발문은 '윗글을 바탕으로 <보기>를 이해한 것으로 적절하지 않은 것은?' 또는 '윗글을 바탕으로 <보기>를 평가한 것으로 가장 적절한 것은?'."]}
def ok(y):
    if not (len(y['items']) == 1 and len(y['items'][0]['opts']) == 5 and 1 <= int(y['items'][0]['ans']) <= 5): return False
    L = [len(sq(k.strip(o))) for o in y['items'][0]['opts']]; return max(L) <= 58 and st.mean(L) <= 43 and st.pstdev(L) >= 5
def item(a):
    p, j = a; kd, m, n = j[0], j[1], int(j[2:]); M = json.loads((W/f'w/{p}_{T[p]}_mat.json').read_text()); src = dict(a=M['a'], c=M.get('c', [])) if kd != 'c' else dict(b=M['b'], a=M['a'])
    v2 = n > 20 and kd != 'c'; psg = (W/f'psg/{p}_{T[p]}.txt').read_text()  # 21번부터는 지문을 옮기지 않는 지시문
    q = (ITEM2 if v2 else ITEM) % SLOT[kd][(n-1) % len(SLOT[kd])]+'[논문 문장]\n'+json.dumps(dict(a=M['a'][(kd == 'b')::2] if n > 30 else M['a']) if v2 else src, ensure_ascii=False)  # 31번부터는 확인 문항과 밑줄 문항이 재료를 반씩 나눠 쓴다(서로 같은 문장에서 나오면 세트로 묶을 수 없다)
    q = q+'\n\n'+G9.ctx(p, T[p])
    return a, bool(k.ask(W/f'w/{p}_{T[p]}_ntm{j}.json', q, lambda y: ok(y) and (kd != 'c' or y['items'][0]['view']) and (not v2 or nocopy(y, psg)), 'high', G9.DM if m == 'd' else G9.WM))
if c == 'mat':
    for p, y in b.run(mat, list(G9.PAPERS)):
        if not y: print(p, '실패'); continue
        full = sq(G9.full(p)); V = [x['t'] for kk in 'abc' for x in y.get(kk, [])]; print(p, {kk: len(y.get(kk, [])) for kk in 'abc'}, '논문에 그대로 있는 문장', sum(sq(t)[:25] in full for t in V), '/', len(V))
if c == 'items':
    N = int(A[2]) if len(A) > 2 else 4; N0 = int(A[3]) if len(A) > 3 else 1; PP = A[4].split(',') if len(A) > 4 else G9.PAPERS; KK = A[5] if len(A) > 5 else 'abc'; J = [(p, kd+m+str(n)) for p in PP for kd in KK for m in ('d', 'w') for n in range(N0, N+1)]
    print('쓰기 실패', [a for a, y in b.run(item, J) if not y])
REAL = dict(def_='R2017_33-35', gov='R2026_28-30', lef='R2021_13-15')
def near(p, it):
    """같은 논문에서 나온 실제 기출 선지와 겹치는 정도(가장 긴 공통 부분 / 선지 길이)의 최댓값. 기출을 베끼지 않았는지 본다."""
    from difflib import SequenceMatcher as SM
    if p not in ('def', 'gov', 'lef'): return 0
    R = [sq(ch) for i in b.L[REAL['def_' if p == 'def' else p]]['items'] for ch in i['ch']]; m = 0
    for o in it[4]:
        o = sq(o)
        for r in R: m = max(m, SM(None, o, r, autojunk=False).find_longest_match(0, len(o), 0, len(r)).size/max(len(o), 1))
    return m
if c == 'pick':
    LB = A[2] if len(A) > 2 else 'z'; sty = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(g.G/f'{it[0]}_i1_{r}.json') for r in range(2)) if y]); J = []
    b.run(G9.one, [((it[0], '')+it[2:], r) for p in G9.PAPERS for it in G9.pool2(p, T[p]) if '_nm' in it[0] for r in range(2)])
    for p in G9.PAPERS:
        PO = [it for it in G9.pool2(p, T[p]) if '_nm' in it[0]]; kd = lambda it: {'a': '확인', 'b': '밑줄', 'c': '<보기>'}[it[0].split('_nm')[1][0]]
        R = {x: sorted([it for it in PO if kd(it) == x and near(p, it) < .5], key=lambda it: -sty(it))[:int(A[3]) if len(A) > 3 else 9] for x in ('확인', '밑줄', '<보기>')}; print(p, '실제 기출 선지와 절반 넘게 겹쳐 뺀 문항', sum(near(p, it) >= .5 for it in PO))
        b.run(g.do, [(('cj', it, r), '') for x in R for it in R[x] for r in range(2)]); b.run(G9.bl1, [(it, r) for x in R for it in R[x] for r in range(3)])
        def closed(it): V = [k.verdict(it, y['v']) if y else 0 for y in (g.ld(g.G/f'{it[0]}_cj{r}.json') for r in range(2))]; return bool(V[0]) and V[0] == V[1] == it[5]
        hit = lambda it: sum(g.num(y['a']) == it[5] for y in (g.ld(g.G/f'{it[0]}_b1_{r}.json') for r in range(3)) if y)
        for x in R: n0 = len(R[x]); R[x] = sorted([it for it in R[x] if closed(it)], key=lambda it: (sty(it) < 62, hit(it) == 3, -sty(it))); print(p, x, '답이 하나', len(R[x]), '/', n0, [(round(sty(it)), hit(it), round(st.mean(len(sq(o)) for o in it[4])), it[0].split('_nm')[1][:-2]) for it in R[x]])
        for r in range(3):
            if all(len(R[x]) > r for x in R): (W/f'w/{p}_{T[p]}_it{LB}{r+1}.json').write_text(json.dumps(dict(items=[dict(stem=R[x][r][2], view=R[x][r][3], opts=R[x][r][4], ans=R[x][r][5], src=R[x][r][0]) for x in ('확인', '밑줄', '<보기>')]), ensure_ascii=False)); J.append((p, T[p], f'{LB}{r+1}'))
    b.run(g.do, [u for a in J for u in g.units(G9.IS(*a), score=False)])
    for a in J: o = G9.evi(*a); v = g.verdict(o, G9.TH); print(a, '통과' if G9.allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
if c == 'compose':  # 낱개 문항끼리 같은 문구를 되풀이하지 않는 세 문항을 짝지어 세트로. m94.py compose 라벨 [겹침 한도]
    import itertools
    from difflib import SequenceMatcher as SM
    LB = A[2] if len(A) > 2 else 'v'; LIM = int(A[3]) if len(A) > 3 else 9; NS = int(A[4]) if len(A) > 4 else 3; SIM = float(A[6]) if len(A) > 6 else 1; HM = int(A[7]) if len(A) > 7 else 1; J = []
    sty = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(g.G/f'{it[0]}_i1_{r}.json') for r in range(2)) if y])
    def closed(it): V = [k.verdict(it, y['v']) if y else 0 for y in (g.ld(g.G/f'{it[0]}_cj{r}.json') for r in range(2))]; return bool(V[0]) and V[0] == V[1] == it[5]
    hit = lambda it: sum(g.num(y['a']) == it[5] for y in (g.ld(g.G/f'{it[0]}_b1_{r}.json') for r in range(3)) if y)
    bg = lambda t: {t[i:i+2] for i in range(len(t)-1)}
    def sim(x, y): return max(len(bg(sq(o)) & bg(sq(q)))/max(1, min(len(bg(sq(o))), len(bg(sq(q))))) for o in x[4] for q in y[4])
    def ov(x, y): return max(SM(None, sq(o), sq(q), autojunk=False).find_longest_match(0, len(sq(o)), 0, len(sq(q))).size for o in x[4]+[x[3]] for q in y[4] if o)
    for p in (A[5].split(',') if len(A) > 5 else G9.PAPERS):
        PO = [it for it in G9.pool2(p, T[p]) if '_nm' in it[0] and sty(it) >= 62 and (g.G/f'{it[0]}_cj0.json').exists() and closed(it) and near(p, it) < .5]; K = {x: [it for it in PO if it[0].split('_nm')[1][0] == x] for x in 'abc'}
        C = [(max(ov(a, bb), ov(a, cc), ov(bb, cc)), a, bb, cc) for a in K['a'] for bb in K['b'] for cc in K['c'] if max(sim(a, bb), sim(a, cc), sim(bb, cc)) <= SIM]; sd = lambda t: st.mean(st.pstdev([len(sq(o)) for o in x[4]]) for x in t[1:]); C = sorted([t for t in C if t[0] <= LIM and sd(t) >= 5.2], key=lambda t: (sum(hit(x) == 3 for x in t[1:]) > HM, -min(sty(x) for x in t[1:]), -sum(sty(x) for x in t[1:]))); print(p, '후보', {x: len(K[x]) for x in K}, '겹치지 않는 조합', len(C)); used = set(); n = 0
        for o, *tr in C:
            if n == NS: break
            if sum(x[0] in used for x in tr) > 1: continue
            n += 1; used |= {x[0] for x in tr}; (W/f'w/{p}_{T[p]}_it{LB}{n}.json').write_text(json.dumps(dict(items=[dict(stem=x[2], view=x[3], opts=x[4], ans=x[5], src=x[0]) for x in tr]), ensure_ascii=False)); J.append((p, T[p], f'{LB}{n}')); print('  ', f'{LB}{n}', [(x[0].split('_nm')[1][:-2], round(sty(x)), hit(x)) for x in tr], '겹침', o)
    b.run(g.do, [u for a in J for u in g.units(G9.IS(*a), score=False)])
    for a in J: o = G9.evi(*a); v = g.verdict(o, G9.TH); print(a, '통과' if G9.allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
