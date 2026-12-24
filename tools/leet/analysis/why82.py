"""why82: base82에서 실제가 5%만 들킨 까닭. why82.py solo|j55"""
import sys; m=sys.argv.pop(1); sys.path.insert(0,'/Users/tttksj/first_repo/tools/leet/analysis')
import base82 as b, random, json, statistics as st, collections
(b.W/'solo').mkdir(exist_ok=True); (b.W/'d55').mkdir(exist_ok=True)
if m=='solo':
    r=random.Random(82); X=[o for y in (2024,2025,2026) for o in r.sample(sorted(o for o in b.L if b.L[o]['year']==y and not b.FIG.search(b.L[o]['text'])),3)][:8]
    print('손질 실패',[n for n,i in b.run(b.norm,X) if i is None])
    S=[n for n in b.REAL+b.OPP+b.GEN+X if (b.W/f'norm/{n}.txt').exists()]
    f=lambda a:(a[0],b.call(b.W/f'solo/{a[0]}_{a[1]}.json','다음 글은 실제 법학적성시험 언어이해 기출 지문이거나 AI가 기출을 흉내 내어 쓴 지문이다. 둘의 비율은 반반이다. 소재가 아니라 글의 짜임과 문장을 보고 실제 기출일 확률을 적는다. 도구를 쓰지 않는다. JSON만: {"p":0~100,"why":"한 문장"}\n\n'+b.T(a[0]),b.J,lambda y:0<=float(y['p'])<=100))
    D=collections.defaultdict(list); [D[n].append(float(y['p'])) for n,y in b.run(f,[(n,i) for n in S for i in (1,2)]) if y]
    g=lambda n:'닻' if n in b.ANC else '옛 생성' if n in b.GEN else str(b.L[n]['year'])
    G=collections.defaultdict(list); [G[g(n)].append(round(st.mean(v))) for n,v in D.items()]
    for k in sorted(G): print(k,'평균',round(st.mean(G[k])),G[k])
else:
    S=random.Random(55).sample([n for n in b.REAL if n!='R2021_7-9'],8); b.J='claude-opus-5-5'; W=b.W
    class P(type(W)): pass
    d=W/'d55'; (d/'duel').mkdir(exist_ok=True); (d/'norm').exists() or (d/'norm').symlink_to(W/'norm'); b.W=d
    H=collections.defaultdict(list); O=collections.defaultdict(list)
    for n,o,z,h in b.run(b.duel,[(n,o,z) for n in S for o in b.OPP for z in (1,2)]):
        if h is not None: H[n].append(h); O[o].append(h)
    q=json.load(open(W/'p.json')); print('5.5 평균',round(100*st.mean(h for v in H.values() for h in v)),'같은 8편 5.6 평균',round(st.mean(q[n] for n in S)))
    print({n:(round(100*st.mean(v)),round(q[n])) for n,v in H.items()}); print({o:round(100*st.mean(v)) for o,v in O.items()})
