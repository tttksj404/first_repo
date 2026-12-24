"""probe90d: 실제 2027 문항의 띄어쓰기 흔적(시험지를 옮겨 적을 때 생긴 것)을 고친 뒤 문항 꼴 판정을 다시 돌린다.
지문 채점은 처음부터 이 손질(base82.norm)을 거쳤는데 문항에는 하지 않았다. 점수가 크게 내려가면 문항 꼴 잣대는 흔적을 본 것이다."""
import sys, re, json, statistics as st
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
def fixit(it):
    f = g.G/f'{it[0]}_norm.json'
    if f.exists(): return it, json.loads(f.read_text())
    t = '\n'.join([it[2]]+([l for l in it[3].split('\n') if l.strip()] if it[3] else [])+list(it[4])); q = b.fix('\n'.join(' '.join(x.split()) for x in t.split('\n')), 3)
    if q: f.write_text(json.dumps(q.split('\n'), ensure_ascii=False)); return it, q.split('\n')
    return it, None
R = [it for S in g.sets_real() for it in g.tup(S)]; Z = b.run(fixit, R); N = []; ch = 0
for it, q in Z:
    if not q: continue
    nv = len(q)-6; new = (it[0]+'n', '', q[0], '\n'.join(q[1:1+nv]), q[1+nv:], it[5]); N.append(new); ch += sum(a != ' '.join(x.split()) for a, x in zip(q, [it[2]]+([l for l in it[3].split('\n') if l.strip()] if it[3] else [])+list(it[4])))
print('손질된 문항', len(N), '/ 30, 띄어쓰기가 바뀐 줄', ch)
b.run(G9.one, [(it, r) for it in N for r in range(2)]); m = lambda nm: st.mean(float(g.ld(g.G/f'{nm}_i1_{r}.json')['p']) for r in range(2))
old = [m(it[0][:-1]) for it in N]; new = [m(it[0]) for it in N]; print('손질 전', round(st.mean(old), 1), '손질 후', round(st.mean(new), 1), '| 66 이상', sum(x >= 66 for x in new), '40 미만', sum(x < 40 for x in new))
