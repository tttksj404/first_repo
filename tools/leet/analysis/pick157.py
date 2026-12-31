"""세트마다 다시 거른다. 앞의 여섯 번(0~5)으로 고르고, 쓰지 않은 새 여섯 번(6~11)으로 확인한다. 기출도 똑같이 잰다. python pick157.py 폴더"""
import sys, statistics as st; from concurrent.futures import ThreadPoolExecutor; import hard152 as H, gate156 as G
def run(S, c, m, rs):
    X = [dict(s, id='S'+s['id']+('B' if c == 'blind' else ''), psg=['(글이 없다. 선지만 보고 가장 그럴듯한 답을 고른다)'] if c == 'blind' else s['psg']) for s in S]
    with ThreadPoolExecutor(8) as e: Z = list(e.map(lambda j: (j[0]['id'], [int(a == i['ans']) for a, i in zip(H.solve(j[0], j[1], m, 'low') or [], j[0]['items'])]), [(x, r) for x in X for r in rs]))
    return {s['id']: [[z[n] for k, z in Z if k == x['id'] and z] for n in range(len(s['items']))] for s, x in zip(S, X)}
if __name__ == '__main__':
    G.SH['오'] = 'claude-opus-5-6'; N, E = G.sets(sys.argv[1]), H.recent(14); K = [(c, k) for c in ('full', 'blind') for k in G.SH if c == 'blind' or k != '오']; j = [(nm, S, c, k, a) for nm, S in (('우리', N), ('기출', E)) for c, k in K for a in (0, 6)]
    with ThreadPoolExecutor(3) as e: O = {(nm, c, k, a): z for (nm, S, c, k, a), z in zip(j, e.map(lambda q: run(q[1], q[2], G.SH[q[3]], range(q[4], q[4]+6)), j))}
    av = lambda z: st.mean(st.mean(x) for x in z if x); B = {(c, k): st.mean(av(z) for a in (0, 6) for z in O['기출', c, k, a].values()) for c, k in K}; print('기출', {k: round(v, 2) for k, v in B.items()})
    for a in (0, 6): print('우리 전체', a, {(c, k): round(st.mean(map(av, O['우리', c, k, a].values())), 2) for c, k in K})
    for s in N:
        r = lambda a: {f'{c[0]}{k}': round(av(O['우리', c, k, a][s['id']]), 2) for c, k in K}; ok = lambda a: all(av(O['우리', c, k, a][s['id']]) <= B[c, k]+.05 for c, k in K if c == 'blind') and st.mean(av(O['우리', 'full', k, a][s['id']]) for k in '소하') <= st.mean(B['full', k] for k in '소하')+.05
        print(s['id'], '고름' if ok(0) else '-', '확인' if ok(6) else '-', r(0), r(6), '문항별 소네트 글없이', [round(st.mean(O['우리', 'blind', '소', 0][s['id']][n]+O['우리', 'blind', '소', 6][s['id']][n]), 2) for n in range(3)], flush=True)
