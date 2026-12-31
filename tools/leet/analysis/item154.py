"""선지 하나를 가르는 데 드는 판단의 수를 요즘 기출에 맞춘다. item153은 고칠 때 쓴 작은 풀이에만 어려웠고, 다른 풀이는 글을 보면 모두 맞혔다(cmp153).
기출에서 다른 풀이가 틀린 문항은 세 대상을 한꺼번에 견주거나, 가정을 바꾸거나, 때와 양을 셈해야 했다. 여기서는 옳음만 고치고, 난도로는 고르지도 고치지도 않는다.
python item154.py 되풀이수 → W/item154/cand.json"""
import json, sys, collections as CC; from concurrent.futures import ThreadPoolExecutor
import item153 as I, hard152 as H
I.W = W = I.R/'item154'; W.mkdir(exist_ok=True)
I.LURE = ['V2020_13-15', 'V2020_19-21', 'V2020_28-30', 'V2020_4-6', 'V2020_22-24', 'V2021_10-12']
I.RULE += '''
- 선지 하나를 가르는 데 판단이 두세 번 든다. 한 번 찾아보고 끝나는 선지는 문항마다 하나를 넘지 않는다. 짓는 법은 넷이다. (1) 셋을 한꺼번에 견준다: 'ㄱ과 달리 ㄴ과 ㄷ은 …'에서 하나만 어긋난다. (2) 가정을 하나 바꾼다: '…라고 가정하면 ㄱ의 처지에서는 …'에서 그 처지의 원리를 바뀐 가정에 다시 대야 한다. (3) 규칙과 예외를 차례로 댄다: 어느 규칙이 걸리는지 먼저 정하고, 그 규칙의 예외에 드는지 따진 뒤 결과를 낸다. (4) 때, 차례, 양의 방향을 글의 원리로 셈한다.
- 틀린 진술은 두세 판단 가운데 마지막 하나만 어긋난다. 앞의 판단은 맞으므로 거기서 멈춘 사람은 참으로 본다.
- <보기>에는 행위자나 대상이 둘 이상이고 때나 조건이 둘 이상 들어, 선지마다 서로 다른 사실의 짝을 써야 한다. 글의 규칙 가운데 적어도 하나의 예외나 조건이 걸리게 한다. <보기>가 글의 용어로 답을 일러 주지 않는다.
- 어려움은 이어야 할 판단에서만 나온다. 말을 꼬거나 뜻을 흐려서 어렵게 하지 않는다.'''
if __name__ == '__main__':
    C0 = {c['h']: c['t'] for c in json.loads((I.R/'item147/cand.json').read_text())}; MT = {f.name[:8]: json.loads(f.read_text()) for f in I.R.glob('item14*/**/*_mat.json')}; J = [(h, r, C0[h], MT[h]) for h in sorted(set(C0) & set(MT)) for r in range(int(sys.argv[1]))]
    with ThreadPoolExecutor(8) as e: S = [s for s in e.map(I.write, J) if s]
    print('쓴 세트', len(S), '/', len(J), flush=True); D = {}
    for v in range(3):
        P = [(s, i) for s in S for i in s['items'] if i['id'] not in D]
        with ThreadPoolExecutor(6) as e:
            D.update(zip((i['id'] for _, i in P), e.map(lambda p: I.valid(*p, v), P))); F = [(s, i) for s in S for i in s['items'] if D[i['id']]]
            print(f'{v}번 고침', '문항', sum(len(s['items']) for s in S), '옳지 않음', sum(bool(I.cut(D[i['id']])) for _, i in F), '말만', sum(not I.cut(D[i['id']]) for _, i in F), flush=True)
            if v == 2: break
            z0 = CC.defaultdict(lambda: (None, [])); X = {i['id']: z for (s, i), z in zip(F, e.map(lambda p: I.repair((*p, D[p[1]['id']], dict(full=0, memo=0, blind=0), dict(blind=z0, memo=z0), v+1)), F)) if z}
        for s in S: s['items'] = [X.get(i['id'], i) for i in s['items']]
    (W/'cand.json').write_text(json.dumps([dict(i, set=s['id'], h=s['h'], r=s['r'], bad=D[i['id']]) for s in S for i in s['items']], ensure_ascii=False)); print('마지막', flush=True)
