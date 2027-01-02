"""만든 다섯 선지 세트가 기출만큼 생각하게 하는지 잰다. 선지마다 한 곳 확인/두 곳 잇기/적용·추론으로 나누고 기출과 견준다(look161의 자). python need163.py [cand.json 꼴 파일]  없으면 앱에 든 세트"""
import json, os, sys; A = sys.argv[1:]; sys.argv = ['x', 'none']; import look161 as L, random, statistics as st; from concurrent.futures import ThreadPoolExecutor; import hard152 as H
W = H.R/'need163'; W.mkdir(exist_ok=True); Q = '지문과 진술들이다. 진술마다 참거짓을 가리려면 무엇이 드는지 매긴다. kind: 1=지문 한 곳의 말을 바꿔 쓴 것이라 그 문장만 찾으면 됨, 2=지문의 두 곳 이상을 이어야 함, 3=지문에 없는 경우나 가정, 보기에 지문의 원리를 적용하거나 추론해야 함. 진술 순서대로. 도구를 쓰지 않는다. JSON만: {"k":[1,2]}\n\n'
if A:
    T = json.loads((H.R/'item153/texts.json').read_text()); D = {}; [D.setdefault(c['set'], []).append(c) for c in json.loads(open(A[0]).read())]; M = [(s, T[v[0]['h']], v) for s, v in D.items()]
else: M = [(x['id'], '\n\n'.join(x['psg']), x['items']) for x in json.loads((L.H.E.parent/'만든 문항.json').read_text())]
G = [(x['id'], L.body(x), x['items']) for x in L.G]
def one(a):
    (k, t, I), m = a; P = [f'{i["stem"]} → {o}' for i in I for o in i['opt']]; z = H.call(Q+'[지문]\n'+t+'\n\n'+'\n'.join(f'{n}. {p}' for n, p in enumerate(P, 1)), m, W/f'{k}_{m[7:10]}.json', lambda z: len(z['k']) == len(P), 'medium', 400); return z and z['k']
sh = lambda Z: [round(sum(v == n for z in Z for v in z)/max(1, sum(map(len, Z))), 2) for n in (1, 2, 3)]
with ThreadPoolExecutor(6) as e:
    for m in ('claude-opus-5-6', 'claude-sonnet-5-6'):
        R = list(e.map(one, [(x, m) for x in M+G])); a, b = R[:len(M)], R[len(M):]; print(m, '한 곳/두 곳/적용 만든 것', sh([z for z in a if z]), '기출', sh([z for z in b if z]), '못 물음', R.count(None)); print('  세트마다 한 곳 비율', {x[0]: round(z.count(1)/len(z), 2) for x, z in zip(M, a) if z}, '기출', sorted(round(z.count(1)/len(z), 2) for z in b if z), flush=True)
