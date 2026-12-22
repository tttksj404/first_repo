import sys,json,re,random,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path(__file__).parent.parent; sys.path[:0]=[str(C/'pair6')]
import duel; from duel import b,norm,key
b.H=C/'tok'; T={}; O={}
def add(k,t,fs):
    T[k]=t; O[k]=st.mean(float(json.load(open(f))['p_real']) for f in fs)
for i,m in key.items():
    if m['batch']=='real27': add('real'+i,norm((C/'judge/verify101_psg/items'/f'{i}.txt').read_text()),(C/'pair6/jdg').glob(f'real{i}_*.json'))
for d in range(201,219): add(f'{d}_A',(C/f'pair4/psg/{d}_A.txt').read_text(),(C/'pair4/jdg').glob(f'{d}_A_*.json'))
P=sorted((C/'pair5/psg').glob('*_P.txt')); random.Random(0).shuffle(P)
for p in P[:10]: add(p.stem,p.read_text(),(C/'pair5/jdg').glob(p.stem+'_*.json'))
with ThreadPoolExecutor(16) as e: list(e.map(lambda a:b.judge(a[0],T[a[0]],a[1]),[(k,j) for k in T for j in range(2)]))
N={k:[float(json.load(open(f))['p_real']) for f in (C/'tok/jdg').glob(k+'_*.json')] for k in T}; print('판정',sum(map(len,N.values())),'/',2*len(T))
mn={k:st.mean(v) for k,v in N.items()}
print('상관',round(st.correlation([O[k] for k in T],[mn[k] for k in T]),3),'반복간 SD',round(st.mean(abs(v[0]-v[1])/2**.5 for v in N.values()),1))
for n,f in(('기출',lambda k:k[0]=='r'),('A',lambda k:k.endswith('_A')),('P',lambda k:k.endswith('_P'))):
    ks=[k for k in T if f(k)]; print(n,len(ks),'기존',round(st.mean(O[k] for k in ks),1),'가볍게',round(st.mean(mn[k] for k in ks),1))
