"""item147에서 고른 두 세트를 사람이 읽고 손본 뒤(고친 말은 W/item147/edit.json) 다시 검사해 final.json으로 쓴다. 인자는 item147과 같다."""
import sys, json
import item147 as X; from item147 import *
E = json.loads((P8/'edit.json').read_text()); J0 = {x['id']: x for x in json.loads((P8/'cand.json').read_text())}; V.W4 = W8; V.J.W2 = W8; V.J.I.W = W8; L = []
for d in E:
    i = {a: v for a, v in J0[d['id']].items() if a not in ('miss', 'q', 'F', 'notes', 'hit')}; o, w = list(i['opt']), list(i['why'])
    for n, (t, y) in d['set'].items(): o[int(n)-1] = t; w[int(n)-1] = y or w[int(n)-1]
    a, c = d['swap']; o[a-1], o[c-1] = o[c-1], o[a-1]; w[a-1], w[c-1] = w[c-1], w[a-1]; ans = d.get('ans') or {a: c, c: a}.get(i['ans'], i['ans']); L.append(dict(i, id=i['id'].replace('_v0', '_e3'), opt=o, why=w, ans=ans))
with T(20) as e: R = list(e.map(test, L)); ST = {(h, m): e.submit(check, h+'_set3', [x for x in L if x['h'] == h][0]['t'], [x for x in L if x['h'] == h], m) for h in dict.fromkeys(x['h'] for x in L) for m in (q1.O5, q1.FA)}
for x in R: print(x['id'], '답', x['ans'], x['miss'] or '흠 없음', {a: round(v, 1) for a, v in x['q'].items()}, '글 없이', x['hit'], '/2', x['notes'], {n: [y for y in l if '한 문장만' not in y] for n, l in x['F'].items()})
for a, f in ST.items(): print(a, f.result())
(P8/'final.json').write_text(json.dumps(R, ensure_ascii=False))
