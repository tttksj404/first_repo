"""지문의 수치·기호 밀도와 들킨 비율, 기출과의 비교."""
import json,glob,re,random,sys,statistics as st
from pathlib import Path
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair14')]; import go14 as q
from duel import norm
def F(t):
    n=len(re.sub(r'\s','',t))/1000
    return {'숫자':len(re.findall(r'\d+(?:[.,]\d+)*',t))/n,'기호·로마자':len(re.findall(r'[A-Za-z]+[′\']?|[<>=+×%≤≥∈→]',t))/n,'둘 합':len(re.findall(r'\d+(?:[.,]\d+)*|[A-Za-z]+|[<>=+×%≤≥∈→]',t))/n,'인명·괄호':len(re.findall(r'\(',t))/n}
real={k:F(t) for k,t in q.y.N.items()}; h={}
for f in glob.glob(str(C/'ref/duel/*.json')): a,b=Path(f).stem.split('__'); x=json.load(open(f))['hit']; h.setdefault(a,[]).append(1-x); h.setdefault(b,[]).append(x)
G=[]
for p,v,n in(('pair15','E','E'),('pair15','F','F'),('pair16','G','G'),('hold','H','H'),('pair17','L','L'),('pair19','L','N'),('pair20','B','B'),('pair13','Z','Z'),('pair13','F','F13'),('pair14','F','F14'),('pair14','T','T')):
    for f in glob.glob(str(C/p/'psg'/f'*_{"E" if v=="B" else v}.txt')):
        k=Path(f).stem[:-2]; d=[json.load(open(x))['hit'] for x in glob.glob(str(C/p/'duel'/f'{k}_{v}__*.json'))]
        if len(d)>=6: G.append((n,k,st.mean(d),F(norm(Path(f).read_text()))))
r=random.Random(0); print('지문',len(G))
def c(z):
    B=sorted(st.correlation(*zip(*b)) for b in (r.choices(z,k=len(z)) for _ in range(600)) if len({i for i,_ in b})>1 and len({i for _,i in b})>1); return round(st.correlation(*zip(*z)),2),round(B[len(B)//40],2),round(B[-len(B)//40],2)
for x in G[0][3]:
    print(x,'기출',round(st.mean(a[x] for a in real.values()),1),{n:round(st.mean(g[3][x] for g in G if g[0]==n),1) for n in('E','G','H','B','L','N')}); print('   상관 전체',c([(g[3][x],g[2]) for g in G]),'한국어(G·H)',c([(g[3][x],g[2]) for g in G if g[0] in 'GH']),'기출끼리(양수=가짜로 몰림)',c([(real[k][x],1-st.mean(v)) for k,v in h.items() if k in real]))
print({(g[0],g[1]):(round(g[3]['둘 합'],1),round(g[2],2)) for g in G if g[0] in 'LNB'})
A=sorted((round(a['둘 합'],1),k) for k,a in real.items()); print('기출 둘 합 분포',[a for a,_ in A])
