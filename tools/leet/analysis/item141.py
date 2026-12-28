"""평일 지문 열 편에 다섯 선지 문항을 다시 붙인다. 선지는 새로 짓지 않고 바탕 논문의 문장을 옮겨 고친다(m94 방식). item139와 같은 지문, 같은 기출, 같은 마지막 검사로 견준다.
고르기와 되돌려 고치기는 sonnet-5-6과 opus-5-6만 쓰고, 마지막에 재는 것은 opus-5-5와 fable이다. python item141.py 새논문폴더 평일재료폴더 논문글.json"""
import sys, json, re, statistics as st, collections as CC
AR = sys.argv[:]; sys.argv = AR[:3]+['10']; import item139 as I; from item139 import *
import gen90 as G9; import m94_text as MT
P2 = b.R/'item141'; W2 = P2/'w'; W2.mkdir(parents=True, exist_ok=True); I.W = W2; sq = b.sq; NV = 3; BAD = ('근거없음', '답둘', '베낌', '상식', '헐거움')
ZS = {z['id']: z for z in json.loads((P/'made.json').read_text())}; PAP = json.loads(open(AR[3]).read())
MAT = MT.MAT.replace('[떼어 둔 사례]를 다룬 문장 전부(사실, 인용, 경과). 스무 개까지.', '논문이 다루지만 [지문]에는 나오지 않는 사례나 경우 하나를 골라 그것을 다룬 문장(사실, 인용, 경과). 여섯 개에서 스무 개.').replace('JSON만: {"a"', '- marks: [지문]에서 서로 견줄 수 있는 두 대상(입장, 개념, 단계)을 가리키는 말 둘을 지문에 적힌 글자 그대로 옮긴다. 각각 25자 안쪽이다.\nJSON만: {"marks":["",""],"a"')
def mat(h):
    t = ZS[h]['t']; M = k.ask(W2/f'{h}_mat.json', MAT+'[지문]\n'+t+'\n\n[논문]\n'+PAP[h][:60000], lambda y: len(y['a']) >= 10 and len(y['b']) >= 4 and len(y['marks']) == 2 and all(m in t for m in y['marks']) or 1/0, 'medium', q1.O6)
    if not M: return h, None
    F = sq(PAP[h]); 
    for x in 'abc': M[x] = [v for v in M.get(x, []) if sq(v['t'])[:20] in F]
    return h, M
def marked(h, M):
    t = ZS[h]['t']
    for s, m in zip('㉠㉡', M['marks']): t = t.replace(m, s+m, 1)
    return t
def ok1(y): x = y['items'][0]; L = [len(sq(o)) for o in x['opts']]; return len(y['items']) == 1 and len(L) == 5 and 1 <= int(x['ans']) <= 5 and '?' in x['stem'] and max(L) <= 60 and st.mean(L) <= 45
def item(h, M, kd, n, back=None):
    psg = marked(h, M); v2 = kd != 'c'; q = (MT.ITEM2 if v2 else MT.ITEM) % MT.SLOT[kd][n % len(MT.SLOT[kd])]+'[논문 문장]\n'+json.dumps(dict(a=M['a'][(kd == 'b')::2] if v2 and len(M['a']) >= 16 else M['a']) if v2 else dict(b=M['b'], a=M['a']), ensure_ascii=False)
    q += '\n\n[지문]\n'+psg+'\n\n[표지]\n'+json.dumps(dict(zip('㉠㉡', M['marks'])), ensure_ascii=False)
    if back: q += '\n\n[앞서 쓴 문항]\n'+json.dumps(back[0], ensure_ascii=False)+'\n\n[걸린 점] 재료 문장을 바꾸거나 바꿔 끼운 곳을 옮겨 이 점을 없앤다. 선지를 새로 짓지 않는 규칙은 그대로다.\n'+'\n'.join(back[1])
    y = k.ask(W2/f'{h}_{kd}{n}{"r" if back else ""}.json', q, lambda y: (ok1(y) and (kd != 'c' or y['items'][0]['view']) and (not v2 or MT.nocopy(y, psg))) or 1/0, 'high', q1.O6)
    if not y: return None
    x = y['items'][0]; return dict(id=f'{h}_{kd}{n}{"r" if back else ""}', h=h, kd=kd, n=n, raw=x, no=1, stem=x['stem']+(('\n<보기>\n'+x['view']) if x.get('view') else ''), opt=[k.strip(o) for o in x['opts']], ans=int(x['ans']), t=psg)
def judge(i):  # 고르는 심판: 글 없이 세 번, 흠과 답을 두 모델이, 문항 꼴
    one = [i]; z = lambda r: dict(id=f'{i["id"]}_b{r}', items=one); hit = sum(sum(blind(z(r), q1.SO)) for r in range(3)); it = (i['id'], '', i['stem'], '', i['opt'], i['ans'])
    ck = [c for c in (check(i['id'], i['t'], one, m) for m in (q1.SO, q1.O6)) if c]; sh = k.ask(W2/f'{i["id"]}_sh.json', G9.Q1+show(i, False), lambda y: 0 <= float(y['p']) <= 100, 'medium', q1.SO)
    bad = [w for c in ck for w in c['bad'][0]]; hard = len(ck) < 2 or not all(c['right'][0] for c in ck) or any(x in BAD for c in ck for x in c['kinds'][0])
    if hit >= 2: bad.append(f'지문을 보지 못한 풀이가 세 번 가운데 {hit}번 답을 맞혔다. 오답도 상식으로는 그럴듯해야 하고 정답만 두드러지면 안 된다')
    return dict(i, hit=hit, hard=hard, bad=bad, sh=float(sh['p']) if sh else 0, good=not hard and hit <= 1)
def both(a):
    h, M, kd, n = a; i = item(h, M, kd, n)
    if not i: return []
    j = judge(i); out = [j]
    if not j['good']:
        r = item(h, M, kd, n, (i['raw'], j['bad'])); out += [judge(r)] if r else []
    return out
def overlap(x, y): g = lambda t: {sq(t)[a:a+4] for a in range(len(sq(t))-3)}; return max(len(g(a) & g(c))/max(1, min(len(g(a)), len(g(c)))) for a in x['opt'] for c in y['opt'])
if __name__ == '__main__':
    I.R.sample([y for y in Q.N.notes() if y['id'].startswith('일별')], 10); C = [dict(id='real'+z['id'], t='\n\n'.join(z['psg']), items=z['items'], src='기출') for z in I.R.sample(O, 20)[10:]]
    with T(20) as e:
        MM = dict(e.map(mat, ZS)); print('재료', {h: (len(M['a']), len(M['b'])) if M else None for h, M in MM.items()}, flush=True)
        J = [j for L in e.map(both, [(h, M, kd, n) for h, M in MM.items() if M for kd in 'abc' for n in range(NV)]) for j in L]
        RJ = list(e.map(judge, [dict(i, id=f'{z["id"]}_{n}', t=z['t']) for z in C for n, i in enumerate(z['items'])]))
        for nm, L in (('우리 처음', [j for j in J if not j['id'].endswith('r')]), ('우리 고침', [j for j in J if j['id'].endswith('r')]), ('기출', RJ)): print(nm, len(L), '통과', sum(j['good'] for j in L), '흠', sum(j['hard'] for j in L), '글 없이 맞힘', round(sum(j['hit'] for j in L)/3/max(1, len(L)), 2), '꼴', round(st.mean([j['sh'] for j in L] or [0])), flush=True)
        print('종류별 통과', CC.Counter(j['kd'] for j in J if j['good']), '지문별', dict(CC.Counter(j['h'] for j in J if j['good'])), flush=True); (P2/'cand.json').write_text(json.dumps(J, ensure_ascii=False)); F = []
        for h in MM:
            got = []
            for kd in 'abc':
                c = sorted([j for j in J if j['h'] == h and j['kd'] == kd and j['good'] and all(overlap(j, g) < .5 for g in got)], key=lambda j: (-j['sh'], j['hit'])); got += c[:1]
            if got: F.append(dict(id=h+'s', t=got[0]['t'], items=[dict(g, no=n) for n, g in enumerate(got, 1)], src='우리'))
        (P2/'final.json').write_text(json.dumps(F, ensure_ascii=False)); print('고른 문항', sum(len(z['items']) for z in F), '세 문항 다 찬 지문', sum(len(z['items']) == 3 for z in F), flush=True); SC = {}
        for nm, G in (('우리', F), ('기출', C)):
            ck = [c for m in (q1.O5, q1.FA) for c in e.map(lambda z: check(z['id'], z['t'], z['items'], m), G) if c]; bl = [x for m in (q1.O5, q1.FA) for L in e.map(lambda z: blind(z, m), G) for x in L]; rl = [p for m in (q1.O5, q1.FA) for L in e.map(lambda z: real(z, m), G) for p in L]; SC[nm] = rl; f = lambda L: round(sum(L)/max(1, len(L)), 2)
            print(nm, '글 보고 맞힘', f([x for c in ck for x in c['right']]), '| 글 없이', f(bl), '| 흠', f([bool(x) for c in ck for x in c['kinds']]), dict(CC.Counter(x for c in ck for w in c['kinds'] for x in w)), '| 실제일 확률', round(st.mean(rl)), flush=True)
        print('가려내기(0.5면 못 가림)', round(sum((x > y)+.5*(x == y) for x in SC['기출'] for y in SC['우리'])/len(SC['기출'])/len(SC['우리']), 2))
