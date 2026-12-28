"""근거를 먼저 정하는 다섯 선지. 지문에서 이어야 할 두 문장을 먼저 고르고, 거기에 맞는 논문 문장만 진술로 고친다. 진술마다 두 모델이 따로 참·거짓을 가려 일치한 것만 남기고, 코드가 다섯을 골라 문항으로 짠다.
지문, 기출, 거름망, 마지막 심판은 item141과 같다(기출의 마지막 판정은 item141 것을 그대로 쓴다). python item142.py 새논문폴더 평일재료폴더 논문글.json"""
import sys, json, re, random, itertools, shutil, statistics as st, collections as CC
import item141 as J; from item141 import *
W1 = J.W2; P3 = b.R/'item142'; W3 = P3/'w'; W3.mkdir(parents=True, exist_ok=True); RR = random.Random(142)
SAY = '''LEET 언어이해 선지로 쓸 진술을 만든다. 도구를 쓰지 않는다. 차례를 지킨다.
1. [지문]에서 이어 읽어야 새 판단이 나오는 두 문장을 먼저 고른다. %s 두 문장을 글자 그대로 g1, g2에 옮긴다. 한 문장만 읽어도 판단이 끝나는 짝은 버린다.
2. 그 판단을 담은 [논문 문장]을 찾아 src에 앞 25자를 그대로 옮긴다. 맞는 논문 문장이 없으면 그 짝을 버린다.
3. 그 논문 문장을 진술 t로 고친다. 지우기, 합치기, 지문의 용어로 맞추기, 끝맺음 고치기만 한다. 거짓 진술은 한 곳(주체, 방향, 까닭, 조건)만 지문의 다른 것으로 바꿔 끼운다. 매끄럽게 다듬거나 까닭을 덧붙이지 않는다.
- v는 두 문장으로 따졌을 때 O(반드시 참) 또는 X(반드시 거짓)다. 그럴 법한 정도이거나 지문이 말하지 않은 것(정도, 시기, 범위, 수량)이 끼면 쓰지 않는다.
- 진술은 지문의 어느 대목과도 공백을 빼고 12자 넘게 이어 같지 않다. 지문 문장을 말만 바꾼 진술도 쓰지 않는다.
- 상식만 아는 사람에게는 O인 진술도 의심스럽고 X인 진술도 그럴듯해야 한다. '만으로', '오직', '전혀', '완전히' 같은 말로 X를 만들지 않는다.
- 길이는 공백을 빼고 22자에서 55자까지 들쭉날쭉하게 한다. 진술끼리 판단이 겹치지 않는다. O와 X를 비슷한 수로, 모두 열여섯 개 안팎을 낸다.
%s
JSON만: {"view":"","s":[{"g1":"","g2":"","src":"","t":"","v":"O"}]}

'''
KD = {'a': ('두 문장은 서로 다른 문단에서 고른다.', '- 특정 표지(㉠, ㉡)를 쓰지 않는다. view는 빈 문자열이다.'), 'b': ('두 문장 가운데 하나 이상은 [표지]의 대상을 다룬다.', "- 진술마다 ㉠이나 ㉡을 주어나 견줄 대상으로 쓴다. 절반쯤은 '㉠은 ㉡과 달리', '㉠과 ㉡은 모두' 꼴이다. view는 빈 문자열이다."),
      'c': ('먼저 [논문 문장]의 b를 지우고 합쳐 150~300자의 <보기>를 만들어 view에 적는다. 사실과 경과만 싣고 평가하는 말은 뺀다. g1은 [지문]에서, g2는 view에서 고른다.', '- 진술은 지문의 개념이나 입장으로 <보기>의 한 대목을 판단한다. <보기>만 읽어도 가려지는 진술은 쓰지 않는다.')}
def lcs(o, p):
    from difflib import SequenceMatcher as SM
    return SM(None, o, p, autojunk=False).find_longest_match(0, len(o), 0, len(p)).size
def bank(a):
    h, M, kd, n = a; psg = marked(h, M); src = dict(a=M['a'][n::2] if len(M['a']) >= 24 and kd != 'c' else M['a'], **({'b': M['b']} if kd == 'c' else {'c': M['c'][n::2]}))
    y = k.ask(W3/f'{h}_{kd}{n}_bank.json', SAY % KD[kd]+'[논문 문장]\n'+json.dumps(src, ensure_ascii=False)+'\n\n[지문]\n'+psg+'\n\n[표지]\n'+json.dumps(dict(zip('㉠㉡', M['marks'])), ensure_ascii=False), lambda y: len(y['s']) >= 8 and (kd != 'c' or len(sq(y['view'])) >= 100) or 1/0, 'high', q1.O6)
    if not y: return []
    P = sq(psg); V = sq(y['view']); F = sq(PAP[h]); raw = y['s']
    S = [s for s in raw if sq(s['g1'])[:25] in P+V and sq(s['g2'])[:25] in P+V and sq(s['g1']) != sq(s['g2']) and sq(s['src'])[:14] in F and 18 <= len(sq(s['t'])) <= 60 and lcs(sq(s['t']), P) <= max(12, .4*len(sq(s['t'])))]
    if len(S) < 5: return []
    RR2 = random.Random(h+kd+str(n)); RR2.shuffle(S); L = '\n'.join(f'{i}. {s["t"]}' for i, s in enumerate(S, 1)); head = '\n\n[<보기>]\n'+y['view'] if kd == 'c' else ''; okv = lambda z: len(z['r']) == len(S) or 1/0
    ver = [k.ask(W3/f'{h}_{kd}{n}_v_{m}.json', '지문'+('과 <보기>' if kd == 'c' else '')+'를 읽고 진술마다 따로 판정한다. v는 O(글로 보아 반드시 참), X(글로 보아 반드시 거짓), U(글만으로 정할 수 없음)다. 조금이라도 글에 없는 정도, 시기, 범위가 끼면 U다. easy는 글의 문장 하나를 찾아 맞대기만 하면 끝나면 true다. 도구를 쓰지 않는다. JSON만: {"r":[{"v":"O","easy":false}]} (진술 차례대로)\n\n[지문]\n'+psg+head+'\n\n[진술]\n'+L, okv, 'medium', m) for m in (q1.SO, q1.O6)]
    bl = [k.ask(W3/f'{h}_{kd}{n}_g{r}_{m}.json', '지문을 잃어버린 진술들이다. 상식과 말투만 보고 진술마다 참일 확률(0~100)을 적는다. 도구를 쓰지 않는다. JSON만: {"r":[50]} (진술 차례대로)\n\n'+head+'\n\n[진술]\n'+L, okv, 'low', m) for r, m in ((0, q1.SO), (0, q1.O6))]
    if not all(ver) or not all(bl): return []
    out = []
    for i, s in enumerate(S):
        vs = [z['r'][i]['v'] for z in ver]; out.append(dict(s, h=h, kd=kd, n=n, view=y['view'], psg=psg, agree=vs == [s['v']]*2, easy=sum(bool(z['r'][i]['easy']) for z in ver), p=st.mean(float(z['r'][i]) for z in bl), N=len(raw)))
    return out
def near4(x, y): g = lambda t: {sq(t)[a:a+4] for a in range(len(sq(t))-3)}; return len(g(x) & g(y))/max(1, min(len(g(x)), len(g(y))))
STEM = {'a': {'X': ['윗글의 내용과 일치하지 않는 것은?', '윗글에 대한 이해로 적절하지 않은 것은?'], 'O': ['윗글에서 추론한 내용으로 가장 적절한 것은?', '윗글의 내용과 일치하는 것은?']}, 'b': {'X': ['㉠과 ㉡에 대한 이해로 적절하지 않은 것은?'], 'O': ['㉠과 ㉡에 관한 설명으로 가장 적절한 것은?']}, 'c': {'X': ['윗글을 바탕으로 <보기>를 이해한 것으로 적절하지 않은 것은?'], 'O': ['윗글을 바탕으로 <보기>를 평가한 것으로 가장 적절한 것은?']}}
def build(S, want=4):  # 다섯을 짠다: 글 없이 볼 때 답이 가장 두드러지지 않는 짝부터
    S = [s for s in S if s['agree'] and s['easy'] < 2]; C = []
    for v in 'XO':
        for z in [s for s in S if s['v'] == v]:
            R = [s for s in S if s['v'] != v and near4(s['t'], z['t']) < .45 and {sq(s['g1']), sq(s['g2'])} != {sq(z['g1']), sq(z['g2'])}]
            odd = lambda s: s['p'] if v == 'O' else 100-s['p']  # 답처럼 보이는 정도
            for c in itertools.combinations(sorted(R, key=lambda s: -odd(s))[:8], 4):
                if any(near4(x['t'], y['t']) >= .45 for x, y in itertools.combinations(c, 2)): continue
                L = [len(sq(s['t'])) for s in (z,)+c]
                if st.pstdev(L) < 4: continue
                C.append((sum(odd(s) > odd(z) for s in c)-.5*z['easy']-.2*sum(s['easy'] for s in c), z, c))
    C.sort(key=lambda x: -x[0]); out = []; use = CC.Counter()
    for sc, z, c in C:
        if len(out) == want: break
        if sc < 1 or use['z'+z['t']] or max([use[s['t']] for s in c]) >= 2: continue
        use['z'+z['t']] += 1; use.update(s['t'] for s in c); o = list((z,)+c); random.Random(z['t']).shuffle(o); kd = z['kd']; X = STEM[kd][z['v']]
        st0 = X[len(out) % len(X)]; out.append(dict(id=f'{z["h"]}_{kd}{z["n"]}q{len(out)}', h=z['h'], kd=kd, no=1, stem=st0+('\n<보기>\n'+z['view'] if kd == 'c' else ''), opt=[s['t'] for s in o], ans=o.index(z)+1, t=z['psg'], g=[z['g1'], z['g2']]))
    return out
if __name__ == '__main__':
    C = [z for z in O]; J.I.R.sample([y for y in Q.N.notes() if y['id'].startswith('일별')], 10); C = [dict(id='real'+z['id'], t='\n\n'.join(z['psg']), items=z['items'], src='기출') for z in J.I.R.sample(O, 20)[10:]]
    MM = {h: J.mat(h)[1] for h in ZS}; J.W2 = W3; J.I.W = W3
    for f in W1.glob('real*'):
        if re.search(r'^realV[^_]*_[\d-]+_(ck|no|rl)_', f.name) and not (W3/f.name).exists(): shutil.copy(f, W3/f.name)
    with T(20) as e:
        B = list(e.map(bank, [(h, M, kd, n) for h, M in MM.items() for kd in 'abc' for n in range(2)])); S = [s for x in B for s in x]
        print('진술', sum(x[0]['N'] for x in B if x), '형식 통과', len(S), '두 모델과 일치', sum(s['agree'] for s in S), '한 문장으로 안 풀림', sum(s['agree'] and s['easy'] < 2 for s in S), '빈 묶음', sum(not x for x in B), flush=True)
        QS = [q for x in B if x for q in build(x)]; JD = list(e.map(judge, QS)); (P3/'cand.json').write_text(json.dumps(JD, ensure_ascii=False))
        print('짠 문항', len(JD), CC.Counter(j['kd'] for j in JD), '통과', sum(j['good'] for j in JD), CC.Counter(j['kd'] for j in JD if j['good']), '흠', sum(j['hard'] for j in JD), '글 없이', round(sum(j['hit'] for j in JD)/3/max(1, len(JD)), 2), '꼴', round(st.mean([j['sh'] for j in JD] or [0])), CC.Counter(w.split(':')[0][:12] for j in JD for w in j['bad']).most_common(6), flush=True); F = []
        for h in MM:
            got = []
            for kd in 'abc':
                c = sorted([j for j in JD if j['h'] == h and j['kd'] == kd and j['good'] and all(overlap(j, g) < .5 and set(map(sq, j['g'])) != set(map(sq, g['g'])) for g in got)], key=lambda j: (-j['sh'], j['hit'])); got += c[:1]
            if got: F.append(dict(id=h+'s', t=got[0]['t'], items=[dict(g, no=n) for n, g in enumerate(got, 1)], src='우리'))
        (P3/'final.json').write_text(json.dumps(F, ensure_ascii=False)); print('고른 문항', sum(len(z['items']) for z in F), '지문', len(F), '세 문항 다 찬 지문', sum(len(z['items']) == 3 for z in F), flush=True); SC = {}
        for nm, G in (('우리', F), ('기출', C)):
            ck = [c for m in (q1.O5, q1.FA) for c in e.map(lambda z: check(z['id'], z['t'], z['items'], m), G) if c]; bl = [x for m in (q1.O5, q1.FA) for L in e.map(lambda z: blind(z, m), G) for x in L]; rl = [p for m in (q1.O5, q1.FA) for L in e.map(lambda z: real(z, m), G) for p in L]; SC[nm] = rl; f = lambda L: round(sum(L)/max(1, len(L)), 2)
            print(nm, '글 보고 맞힘', f([x for c in ck for x in c['right']]), '| 글 없이', f(bl), '| 흠', f([bool(x) for c in ck for x in c['kinds']]), dict(CC.Counter(x for c in ck for w in c['kinds'] for x in w)), '| 실제일 확률', round(st.mean(rl)), flush=True)
        print('가려내기(0.5면 못 가림)', round(sum((x > y)+.5*(x == y) for x in SC['기출'] for y in SC['우리'])/len(SC['기출'])/len(SC['우리']), 2))
