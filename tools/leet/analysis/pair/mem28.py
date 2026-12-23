import go28 as z,json,glob,random,statistics as st
from concurrent.futures import ThreadPoolExecutor
N=z.sty.N; vs=z.q.y.vs; z.q.y.H=z.H; Y7=sorted(k for k in N if '2027' in k); O=sorted(k for k in N if '2027' not in k)
def tab(d):
    A={'옛':{}, '2027':{}}
    for f in glob.glob(d+'/*__*.json'):
        n,y=f.split('/')[-1][:-5].split('__')
        if n.startswith('M7'): continue
        A['2027' if '2027' in y else '옛'].setdefault(n,[]).append(json.load(open(f))['hit'])
    return {a:(round(st.mean(map(st.mean,b.values())),3),sum(map(len,b.values()))) for a,b in A.items() if b}
C=str(z.C)
for p in ('pair24','pair25','pair28'): print(p,tab(f'{C}/{p}/duel'))
J=[(k,y,1+i%2) for k in Y7 for i,y in enumerate(random.Random(f'm{k}').sample(O,4))]
with ThreadPoolExecutor(18) as e: R=list(e.map(lambda a:(a[0],vs(N[a[0]],a[1],a[2],z.H/'duel'/f'M7{a[0]}__{a[1]}.json')),J))
h={k:st.mean([r['hit'] for a,r in R if a==k and r]) for k in Y7}; print('2027 기출 지문이 옛 기출과 붙어 가짜로 몰린 비율',round(st.mean(h.values()),3),len(R),h)
