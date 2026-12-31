"""item154에 글 없이도 답이 새는 길을 막는 단계를 더한다. 새는 길은 둘이었다: 다른 선지가 ㉠㉡의 뜻을 흘린다, 보기 안에서 셈이 끝난다.
고침에는 옳음과 하이쿠의 '글 없이' 결과만 쓴다. 글을 보고 푼 난도와 소네트의 결과로는 고르지도 고치지도 않는다(cmp153.py로 끝에 잰다).
python item155.py 세트수 [나갈폴더 지문id,지문id 시작번호] → W/item155/cand.json
나갈 폴더를 주면(item159부터) 글 없이 새는지를 하이쿠와 소네트 둘 다로 본다. 하이쿠만 볼 때는 소네트에게 답이 샜다(.82, 기출 .72)."""
import json, re, sys, collections as CC; from concurrent.futures import ThreadPoolExecutor
import item154 as J, item153 as I, hard152 as H
OUT = sys.argv[2] if len(sys.argv) > 2 else 'item155'; I.W = W = I.R/OUT; W.mkdir(exist_ok=True)
I.RULE += '''
- 지문이 없는 사람이 선지와 <보기>만 맞대어 답을 고를 수 없어야 한다. 선지가 ㉠과 ㉡의 뜻이나 누구의 입장인지를 풀어 적으면, 다른 선지의 참과 거짓이 그것으로 드러난다. 뜻은 적지 말고 이름만 부른다.
- 선지 다섯을 나란히 놓았을 때 하나만 나머지와 어긋나거나, 하나만 두 가지를 고르게 견주거나, 하나만 말이 약하면 안 된다. 지문 없이 보면 다섯이 모두 있을 법한 주장이어야 하고, 틀린 선지 가운데 적어도 하나는 정답보다 더 그럴듯해 보여야 한다.
- 세 문항은 서로 다른 판단을 묻는다. 한 문항의 정답이나 선지가 다른 문항의 선지를 가려 주지 않는다.
- <보기>의 수나 때로 셈하는 선지는 지문에만 있는 규칙(비율, 기준, 예외, 방향)이 있어야 셈이 된다. 보기에 그 규칙을 적지 않는다.'''
Q = '시험 문항인데 지문이 없다. 그런데도 응시자들이 정답을 골랐다. 지문 없이 선지와 보기만으로 정답이 드러나는 단서를 짚는다. 상식, 말투, 선지끼리의 어긋남, 보기 안에서 셈이 끝남 가운데 무엇인지와 어느 말인지 쓴다. 도구를 쓰지 않는다. JSON만: {"kind":"","clue":"150자 안"}\n\n'
if __name__ == '__main__':
    C0 = {c['h']: c['t'] for c in json.loads((I.R/'item147/cand.json').read_text())}; HS = sys.argv[3].split(',') if len(sys.argv) > 3 else sorted(C0); r0 = int(sys.argv[4]) if len(sys.argv) > 4 else 1; C0.update(json.loads((I.R/'item153/texts.json').read_text())); SV = [H.WEAK, I.S6] if len(sys.argv) > 2 else [H.WEAK]; MT = {f.name[:8]: json.loads(f.read_text()) for f in I.R.glob('item14*/**/*_mat.json')}; G = [(h, r, C0[h], MT[h]) for h in HS for r in range(r0, r0+int(sys.argv[1]))]
    with ThreadPoolExecutor(8) as e: S = [s for s in e.map(I.write, G) if s]
    print('쓴 세트', len(S), '/', len(G), flush=True); D = {}; best = {}
    for v in range(4):
        P = [(s, i) for s in S for i in s['items'] if i['id'] not in D]; T = {}
        for m in SV: H.table.__defaults__ = (m, 'low'); T[m] = H.cond([dict(s, id=f'{s["id"]}y{v}') for s in S], 'blind', 4)
        H.table.__defaults__ = (H.WEAK, 'low')
        rt = lambda s, i, m: (lambda L: sum(x == i['ans'] for x in L)/max(1, len(L)))(T[m].get((f'{s["id"]}y{v}', i['no']), (i, []))[1]); lk = {i['id']: max(rt(s, i, m) for m in SV) for s in S for i in s['items']}
        with ThreadPoolExecutor(8) as e:
            D.update(zip((i['id'] for _, i in P), e.map(lambda p: I.valid(*p, v), P)))
            for s in S:
                for i in s['items']:
                    k = (s['id'], i['no']); x = dict(i, set=s['id'], h=s['h'], r=s['r'], bad=D[i['id']], leak=lk[i['id']]); sc = lambda y: (len(I.cut(y['bad'])), y['leak'] >= .75, y['leak'] if len(SV) > 1 else 0, len(y['bad']))
                    if k not in best or sc(x) < sc(best[k]): best[k] = x
            (W/'cand.json').write_text(json.dumps(list(best.values()), ensure_ascii=False))
            F = [(s, i) for s in S for i in s['items'] if D[i['id']] or lk[i['id']] >= .75]; print(f'{v}번 고침', '문항', len(lk), '옳지 않음', sum(bool(I.cut(D[k])) for k in lk), '샘', sum(x >= .75 for x in lk.values()), '글 없이', round(sum(lk.values())/len(lk), 2), flush=True)
            if v == 3: break
            z0 = CC.defaultdict(lambda: (None, [])); note = dict(zip((i['id'] for _, i in F), e.map(lambda p: H.call(Q+I.text(p[1]), I.O6, W/f'{p[1]["id"]}_leak.json', lambda z: z['clue'], 'medium') if lk[p[1]['id']] >= .75 else None, F)))
            fix = lambda p: I.repair((*p, D[p[1]['id']]+([f'지문 없이도 답이 드러난다: {n["kind"]}. {n["clue"]} 그 단서를 없앤다. 답을 가르는 데 드는 판단의 수는 줄이지 않는다.'] if (n := note[p[1]['id']]) else []), dict(full=0, memo=0, blind=0), dict(blind=z0, memo=z0), v+1))
            X = {i['id']: z for (s, i), z in zip(F, e.map(fix, F)) if z}
        for s in S: s['items'] = [X.get(i['id'], i) for i in s['items']]
    print('마지막', len(best), '옳음', sum(not I.cut(x['bad']) for x in best.values()), '샘', sum(x['leak'] >= .75 for x in best.values()), flush=True)
