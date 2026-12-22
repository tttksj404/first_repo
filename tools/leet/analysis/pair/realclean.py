import json,statistics as st
from concurrent.futures import ThreadPoolExecutor
import duel
from duel import *
b.H=H; (H/'jdg').mkdir(exist_ok=True)
T={i:norm((C/'judge/verify101_psg/items'/f'{i}.txt').read_text()) for i,m in key.items() if m['batch']=='real27'}
assert all('[지문]' not in t for t in T.values())
with ThreadPoolExecutor(8) as e: list(e.map(lambda a:b.judge('real'+a[0],T[a[0]],a[1]),[(i,j) for i in T for j in range(5)]))
m={i:[json.load(open(f))['p_real'] for f in (H/'jdg').glob(f'real{i}_*.json')] for i in T}
R=[st.mean(v) for v in m.values()]; print('판정',sum(map(len,m.values())),'기출(머리말 없음)',round(st.mean(R),1),{key[i]['origin'][5:]:round(st.mean(v)) for i,v in m.items()})
A=[]
for v in 'AN':
    S={}
    for f in (C/'pair4/jdg').glob(f'2*_{v}_*.json'): S.setdefault(f.stem[:3],[]).append(json.load(open(f))['p_real'])
    G=[st.mean(x) for x in S.values()]; u=st.mean((x>y)+.5*(x==y) for x in R for y in G); gr=st.mean(x>=50 for x in R); g=st.mean(x>=50 for x in G)
    print(v,len(G),round(st.mean(G),1),'P1',st.mean(G)>=st.mean(R)-5,'AUC',round(u,3),u<=.65,'>=50',round(g,2),'기준',round(gr-.15,2),g>=gr-.15)
