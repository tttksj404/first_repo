"""look161의 재기를 보조 에이전트에게 맡길 때: make는 이름표를 떼어 섞은 물음 파일을 쓰고, score는 답 파일을 채점한다."""
import json, random, statistics as st, sys; a = sys.argv[1]; sys.argv = ['x', 'none']; import look161 as L
Q = L.W/'q'; A = L.W/'a'; [d.mkdir(exist_ok=True) for d in (Q, A)]; X = L.S[:8]+L.G[:8]; random.Random(7).shuffle(X); ID = {f'T{n:02d}': x for n, x in enumerate(X, 1)}; O = {k: x for k, x in ID.items() if 'ox' in x}; ME = next(k for k, x in O.items() if L.ME in x['id'])
ST = lambda x: [s for _, s in x['ox']] if 'ox' in x else [f'{i["stem"]} → {o}' for i in x['items'] for o in i['opt']]; num = lambda T: '\n'.join(f'{n}. {t}' for n, t in enumerate(T, 1)); w = lambda f, P: (Q/f).write_text('\n\n==========\n\n'.join(P))
if a == 'make':
    w('flaw.txt', [f'[{k}]\n{L.body(x)}' for k, x in ID.items()]); w('need.txt', [f'[{k}]\n{L.body(x)}\n\n진술 {len(ST(x))}개\n{num(ST(x))}' for k, x in ID.items()])
    w('solve.txt', [f'[{k}]\n{L.body(x)}\n\n진술\n{num(ST(x))}\n\n문단 잇기\n'+'\n'.join(f'{p}문단은 {q}문단에 대해' for p, _, q in x['link']) for k, x in O.items()]); w('blind.txt', [f'[{k}]\n{num(ST(x))}' for k, x in O.items()]); print({f.name: f.stat().st_size for f in Q.iterdir()}, '푸신 글', ME)
if a == 'score':
    av = lambda Z: round(st.mean(Z), 2); rd = lambda f: json.loads((A/f).read_text())
    for m in ('opus', 'sonnet'):
        z = rd(f'flaw_{m}.json'); n = lambda g: sorted(len(z[k]) for k in ID if g(k)); print('흠', m, '푸신 글', len(z[ME]), '우리', av(n(lambda k: k in O)), n(lambda k: k in O), '기출', av(n(lambda k: k not in O)), n(lambda k: k not in O)); [print('   ', b) for b in z[ME]]
        z = rd(f'need_{m}.json'); assert all(len(z[k]) == len(ST(x)) for k, x in ID.items()); f = lambda K: (lambda V: [round(V.count(v)/len(V), 2) for v in (1, 2, 3)])([v for k in K for v in z[k]]); print('판단', m, '한 곳/두 곳/적용 푸신 글', z[ME], '우리', f(O), '기출', f([k for k in ID if k not in O]))
    for f in ('solve_sonnet', 'solve_opus', 'blind_haiku', 'blind_sonnet'):
        if not (A/f'{f}.json').exists(): continue
        z = rd(f'{f}.json'); h = {k: [p == x['key'][q] for p, (q, _) in zip(z[k]['ox'], x['ox'])] for k, x in O.items()}; print('OX', f, '푸신 글', av(h[ME]), '우리', av([y for v in h.values() for y in v]))
        if 'link' in z[ME]: g = {k: [p == q[1] for p, q in zip(z[k]['link'], x['link'])] for k, x in O.items()}; print('잇기', f, '푸신 글', f'{sum(g[ME])}/{len(g[ME])}', z[ME]['link'], '우리', av([y for v in g.values() for y in v]))
