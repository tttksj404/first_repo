"""item141(다섯 선지를 한 번에 쓰기)과 item142(선지마다 근거 두 문장 확인)를 합친다. item141의 처음 문항 90개에서 시작해 선지마다 참·거짓, 근거, 용어, 말씨를 보고 걸린 선지만 고친다(최대 두 번).
고르기: sonnet-5-6, opus-5-6. 마지막 재기: opus-5-5, fable(item141, 142와 같은 기출 판정). python item143.py 새논문폴더 평일재료폴더 논문글.json"""
import sys, json, re, shutil, statistics as st, collections as CC
import item141 as J; from item141 import *
W1 = J.W2; P4 = b.R/'item143'; W4 = P4/'w'; W4.mkdir(parents=True, exist_ok=True); neg = lambda s: bool(re.search('않은|않는', s.split('\n')[0]))
def diag(i, m):  # 답을 알리지 않고 선지마다
    q = '''LEET 문항의 다섯 선지를 하나씩 따로 살핀다. 답은 알려 주지 않는다. 도구를 쓰지 않는다.
- v: O(글로 보아 반드시 참), X(글로 보아 반드시 거짓), U(글만으로 정할 수 없음). 글에 없는 정도, 시기, 범위, 수량이 끼면 U다.
- e: 판정에 쓴 문장을 글자 그대로(지문이나 <보기>에서 하나나 둘).
- easy: 글의 한 문장을 찾아 맞대기만 하면 끝나면 true.
- term: 선지의 말 가운데 지문이 같은 것을 다른 말로 부르는 것. "선지의 말 → 지문의 말". 뜻을 압축한 바꿔 쓰기는 괜찮으니 적지 않는다. 헷갈리게 하는 것만 적는다.
- odd: 문법이 틀리거나 뜻이 바로 서지 않는 곳. 없으면 빈 문자열.
JSON만: {"r":[{"v":"O","e":["",""],"easy":false,"term":[],"odd":""}]} (선지 차례대로 다섯)

'''
    return k.ask(W4/f'{i["id"]}_dg_{m}.json', q+'[지문]\n'+i['t']+'\n\n[문항]\n'+show(i, False), lambda y: len(y['r']) == 5 and all(e['v'] in ('O', 'X', 'U') for e in y['r']) or 1/0, 'medium', m)
def flags(i, D):  # 선지 번호 → 걸린 점. 답은 easy여도 걸리고, 다른 선지는 easy가 셋을 넘을 때만 건다
    N = neg(i['stem']); F = {}; ez = sum(bool(e['easy']) for e in D['r'])
    for n, e in enumerate(D['r'], 1):
        w = 'X' if (n == i['ans']) == N else 'O'; L = []
        if e['v'] != w: L.append(f'{"반드시 참" if w == "O" else "반드시 거짓"}이어야 하는데 검토자는 {dict(O="참", X="거짓", U="글만으로 정할 수 없음")[e["v"]]}으로 보았다. 본 문장: {" / ".join(e["e"])}')
        if e['easy'] and (n == i['ans'] or ez > 3): L.append('한 문장만 맞대면 풀린다. 지문의 떨어진 두 문장을 이어야 풀리게 한다')
        if e['term']: L.append('용어: '+', '.join(map(str, e['term'])))
        if e['odd']: L.append('말씨: '+str(e['odd']))
        if L: F[n] = L
    return F
def fix(i, F, hit, M, r):
    src = dict(a=M['a'], b=M['b']) if i['kd'] == 'c' else dict(a=M['a']); free = 2 if hit == 2 else 0
    q = f'''LEET 언어이해 문항에서 걸린 선지만 고친다. 걸리지 않은 선지는 글자 하나 바꾸지 않는다. 발문과 정답 번호도 그대로 둔다. 도구를 쓰지 않는다.
고치는 차례: 먼저 [지문]에서 이어야 판단이 서는 두 문장을 정한다. 다음에 거기에 맞는 [논문 문장]을 골라 지우기, 합치기, 용어 맞추기, 한 곳 바꿔 끼우기(거짓인 선지)로 선지를 만든다. 새로 짓지 않는다.
- 가리키는 대상이 같으면 지문의 용어를 쓴다. 다만 지문 문장을 12자 넘게 이어 옮기지 않는다.
- 다섯 선지가 발문 하나에 답하는 한 문항으로 읽혀야 한다. 고친 선지가 다른 선지와 같은 판단을 되풀이하지 않게 한다. 길이는 들쭉날쭉한 채로 둔다.
- 지문 문장을 방향만 뒤집은 거짓은 만들지 않는다.
{"- 지문을 못 본 사람도 답을 맞혔다. 답이 두드러지지 않도록 걸리지 않은 선지도 둘까지 바꿔도 되고 <보기>가 답을 알려 주면 <보기>도 고친다." if free else "- <보기>는 그대로 둔다."}
JSON만: {{"view":"<보기> 본문 또는 빈 문자열","opts":["다섯"]}}

[논문 문장]
{json.dumps(src, ensure_ascii=False)}

[지문]
{i["t"]}

[문항] 정답 {i["ans"]}
{show(i, False)}

[걸린 점]
'''+'\n'.join(f'{n}번: '+' '.join(L) for n, L in F.items())+('\n글 없이도 풀림' if free else '')
    old = [sq(o) for o in i['opt']]
    def okf(y):
        o = [k.strip(x) for x in y['opts']]; ch = [n for n in range(5) if sq(o[n]) != old[n] and n+1 not in F]; L = [len(sq(x)) for x in o]; assert len(o) == 5 and len(ch) <= free and max(L) <= 62 and (i['kd'] != 'c' or y['view']); return True
    y = k.ask(W4/f'{i["id"]}_fx.json', q, okf, 'high', q1.O6)
    if not y: return None
    s = i['stem'].split('\n')[0]; v = y['view'] if free and i['kd'] == 'c' else i['stem'].partition('<보기>\n')[2]
    return dict(i, id=f'{i["id"].split("_v")[0]}_v{r}', opt=[k.strip(o) for o in y['opts']], stem=s+(('\n<보기>\n'+v) if v else ''))
def loop(a):
    i, M = a; i = dict(i, id=i['id']+'_v0'); log = []
    for r in range(3):
        D = diag(i, q1.SO); hit = sum(sum(blind(dict(id=f'{i["id"]}_l{x}', items=[i]), q1.SO)) for x in range(2))
        if not D: return dict(i, clean=False, log=log)
        F = flags(i, D); log.append((len(F), hit))
        if not F and hit < 2: return dict(i, clean=True, log=log)
        if r == 2: break
        z = fix(i, F, hit, M, r+1)
        if not z: break
        i = z
    return dict(i, clean=False, log=log)
def rl1(i): return [p for m in (q1.SO, q1.O6) for p in real(dict(id=i['id']+'_1', t=i['t'], items=[i]), m)]
def last(i):  # 고르는 마지막 거름망: item141의 judge + opus-5-6의 선지별 확인 + 진짜 같은 정도
    j = judge(i); D = diag(i, q1.O6); F = flags(i, D) if D else {0: ['없음']}; hard = [n for n, L in F.items() if any(not x.startswith(('용어', '말씨')) for x in L)]
    return dict(j, good=j['good'] and not hard, two=F, rl=st.mean(rl1(i) or [0]))
if __name__ == '__main__':
    J.I.R.sample([y for y in Q.N.notes() if y['id'].startswith('일별')], 10); C = [dict(id='real'+z['id'], t='\n\n'.join(z['psg']), items=z['items'], src='기출') for z in J.I.R.sample(O, 20)[10:]]
    MM = {h: J.mat(h)[1] for h in ZS}; ST = [(i, M) for h, M in MM.items() for kd in 'abc' for n in range(3) if (i := J.item(h, M, kd, n))]; J.W2 = W4; J.I.W = W4
    for f in W1.glob('real*'):
        if re.search(r'^realV[^_]*_[\d-]+_(ck|no|rl)_', f.name) and not (W4/f.name).exists(): shutil.copy(f, W4/f.name)
    with T(20) as e:
        RR1 = [p for L in e.map(rl1, [dict(i, id=f'{z["id"]}_{n}', t=z['t']) for z in C for n, i in enumerate(z['items'])]) for p in L]; print('시작 문항', len(ST), '| 고르는 심판이 본 기출의 진짜 확률', round(st.mean(RR1)), flush=True)
        L = list(e.map(loop, ST)); print('고친 차례마다 걸린 선지 평균', [round(st.mean([x['log'][r][0] for x in L if len(x['log']) > r] or [0]), 1) for r in range(3)], '글 없이 두 번 다 맞힌 문항', [sum(x['log'][r][1] == 2 for x in L if len(x['log']) > r) for r in range(3)], '남은 문항', [sum(len(x['log']) > r for x in L) for r in range(3)], '깨끗해진 문항', sum(x['clean'] for x in L), flush=True)
        JD = list(e.map(last, [x for x in L if x['clean']])); (P4/'cand.json').write_text(json.dumps(JD, ensure_ascii=False)); G = [j for j in JD if j['good']]
        print('거름망 통과', len(G), CC.Counter(j['kd'] for j in G), '진짜 확률 거르기 전', round(st.mean([j['rl'] for j in JD] or [0])), '통과분', round(st.mean([j['rl'] for j in G] or [0])), CC.Counter(w.split(':')[0][:12] for j in JD for w in j['bad']).most_common(5), flush=True); F = []
        for h in MM:
            got = []
            for j in sorted([j for j in G if j['h'] == h], key=lambda j: -j['rl']):
                if len(got) < 3 and j['kd'] not in [g['kd'] for g in got] and all(overlap(j, g) < .5 for g in got): got.append(j)
            while len(got) > 1:  # 같은 판단을 되풀이하면 점수가 낮은 문항을 뺀다
                c = check(h+f'_set{len(got)}', got[0]['t'], got, q1.O6)
                if not c or not any('되풀이' in x for x in c['kinds']): break
                got.pop()
            got.sort(key=lambda j: j['kd'])
            if got: F.append(dict(id=h+'s', t=got[0]['t'], items=[dict(g, no=n) for n, g in enumerate(got, 1)], src='우리'))
        (P4/'final.json').write_text(json.dumps(F, ensure_ascii=False)); print('고른 문항', sum(len(z['items']) for z in F), '지문', len(F), '세 문항 다 찬 지문', sum(len(z['items']) == 3 for z in F), flush=True); SC = {}
        for nm, Gx in (('우리', F), ('기출', C)):
            SC[nm] = {}; ck = [c for m in (q1.O5, q1.FA) for c in e.map(lambda z: check(z['id'], z['t'], z['items'], m), Gx) if c]; bl = [x for m in (q1.O5, q1.FA) for v in e.map(lambda z: blind(z, m), Gx) for x in v]
            for m in (q1.O5, q1.FA): SC[nm][m] = [p for v in e.map(lambda z: real(z, m), Gx) for p in v]
            rl = [p for v in SC[nm].values() for p in v]; f = lambda v: round(sum(v)/max(1, len(v)), 2)
            print(nm, '글 보고 맞힘', f([x for c in ck for x in c['right']]), '| 글 없이', f(bl), '| 흠', f([bool(x) for c in ck for x in c['kinds']]), dict(CC.Counter(x for c in ck for w in c['kinds'] for x in w)), '| 실제일 확률', round(st.mean(rl)), {m[-8:]: round(st.mean(v)) for m, v in SC[nm].items()}, flush=True)
        a, c = [[p for v in SC[n].values() for p in v] for n in ('기출', '우리')]; print('가려내기(0.5면 못 가림)', round(sum((x > y)+.5*(x == y) for x in a for y in c)/len(a)/len(c), 2))
