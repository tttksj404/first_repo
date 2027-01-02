"""사람 정답률과 같이 움직이는 난도 자를 찾는다. 실제 응시자 정답률이 알려진 기출 40문항(2024 18개, 2026 12개, 2027 10개; 법률저널 예측 시스템 표본)으로 견준다.
결과를 보기 전에 정한 것(2027-01-02): 방법은 2024로 고르고 2026·2027로 확인한다. 확인 쪽 순위 상관이 .5 이상이라야 쓴다.
자: memo(하이쿠가 메모만 보고 푼 정답률), nt(생각을 끈 하이쿠가 글을 보고 푼 정답률), tok(소네트가 풀 때 쓴 글 양), pred_모델(응시자가 선지마다 몇 % 고를지 내다본 값).
python human165.py run 자 | score | ours 폴더:세트id,... """
import json, os, re, subprocess, sys, statistics as st; from concurrent.futures import ThreadPoolExecutor; import hard152 as H, past133 as K
W = H.R/'human165'; W.mkdir(exist_ok=True); MS = dict(O='claude-opus-5-6', F='claude-fable-5-2', S='claude-sonnet-5-6')
P = {2024: {1: 33.6, 2: 91.4, 3: 60.9, 7: 84.2, 8: 81.6, 9: 75.1, 10: 58.4, 11: 29.2, 12: 40.7, 19: 33.4, 20: 67.5, 21: 17.2, 22: 56.2, 23: 27.3, 24: 13.3, 28: 81.1, 29: 76.1, 30: 70.3},
     2026: {5: 25.1, 6: 30.6, 10: 44.7, 15: 27.3, 16: 49.9, 17: 31.9, 26: 28.9, 27: 42.3, 7: 92, 11: 92, 20: 92, 22: 92}, 2027: {16: 57.2, 17: 20.2, 18: 39.7, 26: 38.3, 27: 37.0, 29: 36.0, 2: 86.5, 3: 86.5, 4: 86.5, 5: 86.5}}
def sets():
    L = [dict(x, y=y) for y in (2024, 2026) for x in K.verbal(y) if 'bad' not in x]
    for s in json.loads((H.R/'study89/verbal_2027.json').read_text())['sets']: L.append(dict(id=f'V2027_{s["range"]}', y=2027, psg='\n\n'.join(s['paragraphs']), items=[dict(no=int(q['num']), stem=q['stem']+('\n\n<보기>\n'+q['bogi'] if q.get('bogi') else ''), opt=[re.sub(r'^[①-⑤]\s*', '', o) for o in q['choices']], ans=None) for q in s['questions']]))
    L = [dict(s, psg=s['psg'].split('\n\n')) for s in L if any(i['no'] in P[s['y']] for i in s['items'])]
    for s in L:  # 정답: 오퍼스 둘과 페이블이 함께 고른 것. 공식 정답이 있으면 그것
        for n, i in enumerate(s['items']):
            if not i['ans']: i['ans'] = key(s, i)
    return L
def key(s, i):
    Z = [H.call('LEET 언어이해 문항을 푼다. 지문의 근거를 확인하고 답을 고른다. 도구를 쓰지 않는다. JSON만: {"ans":1}\n\n'+full(s, i), m, W/f'{s["id"]}_{i["no"]}_key{m[7:9]}{r}.json', lambda z: 1 <= int(z['ans']) <= 5, 'medium', 400) for m, r in ((MS['O'], 0), (MS['O'], 1), (MS['F'], 0))]
    A = [int(z['ans']) for z in Z if z]; return max(set(A), key=A.count)
def full(s, i): return '[지문]\n'+'\n\n'.join(s['psg'])+f'\n\n[문항]\n{i["stem"]}\n'+'\n'.join(f'{n}. {o}' for n, o in enumerate(i['opt'], 1))
PQ = '''한국 법학적성시험(LEET) 언어이해 문항이다. 로스쿨을 준비하는 응시자 수천 명이 시험장에서 70분에 30문항을 풀 때 선지마다 몇 %가 고를지 내다본다. 응시자는 지문을 한 번 빠르게 읽고, 기억에 기대어 지우고, 다시 찾아볼 시간이 거의 없다.
알아 둘 것: 전체 평균 정답률은 65% 안팎이지만 문항마다 15%에서 92%까지 크게 벌어진다. 네가 쉽게 풀었다고 사람에게도 쉬운 것은 아니다. 먼저 사람이 밟아야 할 단계, 헷갈리는 이름표와 방향, 대충 읽은 사람이 고를 선지를 따진 뒤 수를 정한다. 맞는 답은 %d번이다. 도구를 쓰지 않는다.
JSON만: {"why":"150자 안","p":[0,0,0,0,0]} (합이 100)

'''
def pred(a):
    s, i, k = a; z = H.call(PQ.replace('%d', str(i['ans']))+full(s, i), MS[k], W/f'{s["id"]}_{i["no"]}_pred{k}.json', lambda z: len(z['p']) == 5 and 90 < sum(z['p']) < 110, 'medium', 400); return z and z['p'][i['ans']-1]
def tok(a):
    s, i, r = a; f = W/f'{s["id"]}_{i["no"]}_tok{r}.json'
    if f.exists(): return json.loads(f.read_text())['t']
    for _ in range(3):
        try:
            z = json.loads(subprocess.run(['claude', '-p', '--model', MS['S'], '--effort', 'medium', '--output-format', 'json', '--tools', ''], input='시험 문항을 푼다. 지문의 근거를 확인하고 답을 고른다. JSON만: {"ans":1}\n\n'+full(s, i), capture_output=True, text=True, timeout=300, cwd=W).stdout); t = z['usage']['output_tokens']; f.write_text(json.dumps(dict(t=t, r=z['result'][:80]))); return t
        except Exception as e: err = e
    return None
def measure(S, m, only=lambda s, i: True):
    J = [(s, i) for s in S for i in s['items'] if only(s, i)]; k = lambda s, i: (s['id'], i['no'])
    if m in ('memo', 'nt'):
        if m == 'nt': os.environ['MAX_THINKING_TOKENS'] = '0'
        T = H.cond([dict(s, id=('N' if m == 'nt' else '')+s['id']) for s in S], 'memo' if m == 'memo' else 'full', 8); pre = 'N' if m == 'nt' else ''
        return {k(s, i): 100*sum(x == i['ans'] for x in T[pre+s['id'], i['no']][1])/len(T[pre+s['id'], i['no']][1]) for s, i in J if (pre+s['id'], i['no']) in T}
    with ThreadPoolExecutor(8) as e:
        if m == 'tok': Z = list(e.map(tok, [(s, i, r) for s, i in J for r in range(3)])); return {k(*j): -st.mean(x for x in Z[3*n:3*n+3] if x) for n, j in enumerate(J) if any(Z[3*n:3*n+3])}
        return {k(*j): z for j, z in zip(J, e.map(pred, [(s, i, m[-1]) for s, i in J])) if z is not None}
def rho(a, b):
    r = lambda v: [sum(y < x for y in v)+(sum(y == x for y in v)-1)/2 for x in v]; return st.correlation(r(a), r(b)) if len(set(a)) > 1 else 0
def score(M=('memo', 'nt', 'tok', 'pred_O', 'pred_F', 'pred_S')):
    S = sets(); on = lambda s, i: i['no'] in P[s['y']]; R = {m: measure(S, m, on) for m in M}; h = {(s['id'], i['no']): P[s['y']][i['no']] for s in S for i in s['items'] if on(s, i)}; print('문항', len(h)); yr = lambda k: int(k[0][1:5])
    R['pred_평균'] = {k: st.mean(R[m][k] for m in M if m[:4] == 'pred' and k in R[m]) for k in h if any(k in R[m] for m in M if m[:4] == 'pred')}
    for m, z in R.items():
        o = {n: [k for k in h if k in z and ok(yr(k))] for n, ok in (('2024 고르기', lambda y: y == 2024), ('확인', lambda y: y > 2024))}; print(m, {n: (len(v), round(rho([z[k] for k in v], [h[k] for k in v]), 2), '평균', round(st.mean(z[k] for k in v)), '사람', round(st.mean(h[k] for k in v))) for n, v in o.items() if v}, flush=True)
    return R, h
def fit(A):  # 내다본 값을 사람 정답률 눈금으로. A: [(내다봄, 사람)]
    x, y = zip(*A); b = st.covariance(x, y)/st.variance(x); return st.mean(y)-b*st.mean(x), b
def ruler():
    S = sets(); R = [measure(S, 'pred_'+k, lambda s, i: i['no'] in P[s['y']]) for k in MS]; h = {(s['id'], i['no']): P[s['y']][i['no']] for s in S for i in s['items'] if i['no'] in P[s['y']]}
    D = [(k[0], st.mean(r[k] for r in R), h[k]) for k in h]; e = []
    for s, x, y in D: a, b = fit([(u, v) for z, u, v in D if z != s]); e.append((a+b*x-y)*1)  # 같은 세트를 빼고 맞춰 본 오차
    a, b = fit([(u, v) for _, u, v in D]); print(f'자: 사람 = {a:.1f} + {b:.2f} x 내다봄, 세트를 빼고 잰 오차 평균 {st.mean(map(abs, e)):.1f}%p (늘 평균만 말할 때 {st.mean(abs(y-st.mean(v for _,_,v in D)) for _,_,y in D):.1f}%p)', flush=True); return a, b, st.stdev(e)
def rate(S):  # 세트마다 사람 정답률 어림
    a, b, sd = ruler(); R = [measure(S, 'pred_'+k) for k in MS]; O = {}
    for s in S: O[s['id']] = [round(a+b*st.mean(r[s['id'], i['no']] for r in R if (s['id'], i['no']) in r)) for i in s['items']]
    return O, sd
if __name__ == '__main__':
    if sys.argv[1] == 'app': L = json.loads((H.E.parent/'만든 문항.json').read_text()); S = [dict(x, id=x['id']+'_'+x['src'].split(':')[1]) for x in L]
    if sys.argv[1] == 'ours': import gate156 as G; S = [s for x in sys.argv[2:] for s in G.sets(x.split(':')[0]) if any(k in s['id'] for k in x.split(':')[1].split(','))]
    if sys.argv[1] in ('app', 'ours'):
        O, sd = rate(S); [print(k, v, '평균', round(st.mean(v)), flush=True) for k, v in O.items()]; z = [x for v in O.values() for x in v]; print('모두', len(z), '평균', round(st.mean(z), 1), f'오차 ±{1.96*sd/len(z)**.5:.0f}%p(자의 치우침은 빼고)', '50 밑', sum(x < 50 for x in z), '80 위', sum(x > 80 for x in z))
    if sys.argv[1] == 'run': S = sets(); print(sys.argv[2], len(measure(S, sys.argv[2], lambda s, i: i['no'] in P[s['y']])))
    if sys.argv[1] == 'score': score()
