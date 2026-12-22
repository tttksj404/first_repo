"""한 지문에 담은 개념의 수와 들킨 비율. 개념어는 어절에서 조사를 뗀 어간으로 어림한다."""
import json,glob,re,collections,statistics as st,random,sys
from pathlib import Path
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair14')]; import go14 as q
from duel import norm
J=re.compile(r'(으로부터|에서는|에게는|으로는|이라는|라는|이라고|라고|에서|에게|으로|부터|까지|처럼|보다|이나|은|는|이|가|을|를|의|에|로|와|과|도|만)$')
def st_(w): 
    v=J.sub('',w); return v if len(v)>1 else w
def F(t):
    w=[st_(x) for x in re.findall('[가-힣]{2,}',t)]; c=collections.Counter(w); P=[p for p in t.split('\n\n') if p]; PS=[{st_(x) for x in re.findall('[가-힣]{2,}',p)} for p in P]; N=len(w)
    once=sum(v==1 for v in c.values())/N; core=sum(v for v in c.values() if v>=5)/N
    link=st.mean(len(PS[i]&set().union(*PS[:i]))/len(PS[i]) for i in range(1,len(PS))) if len(PS)>1 else 0
    drop=sum(1 for k in c if c[k]>=2 and sum(k in s for s in PS)==1)/N
    return {'한 번만 쓴 말':once,'다섯 번 이상 쓴 말':core,'앞 문단 말 이어받기':link,'한 문단에만 나온 되풀이 말':drop}
real=[F(t) for t in q.y.N.values()]; G=[]
for p,v in(('pair15','E'),('pair15','F'),('pair16','G'),('pair17','L'),('hold','H'),('pair13','Z'),('pair14','T')):
    for f in glob.glob(str(C/p/'psg'/f'*_{v}.txt')):
        d=Path(f).stem[:-2]; h=[json.load(open(x))['hit'] for x in glob.glob(str(C/p/'duel'/f'{d}_{v}__*.json'))]
        if len(h)>=6: G.append((p+v,d,st.mean(h),F(norm(Path(f).read_text()))))
r=random.Random(0)
for k in real[0]:
    R=[x[k] for x in real]; o=[k,'기출',round(st.mean(R),3)]
    for s in('pair15E','pair16G','holdH'): X=[g[3][k] for g in G if g[0]==s]; o+=[s,round(st.mean(X),3),'AUC',round(st.mean((a>b)+.5*(a==b) for a in X for b in R),2)]
    print(*o)
    a=[(g[3][k],g[2]) for g in G]; B=sorted(st.correlation(*zip(*r.choices(a,k=len(a)))) for _ in range(500)); print('   들킨 비율과 상관 전체',round(st.correlation(*zip(*a)),2),(round(B[12],2),round(B[487],2)),'새 논문만',round(st.correlation(*zip(*[(g[3][k],g[2]) for g in G if g[0]=='holdH'])),2))
bad=[(k,re.findall(r'[^\n]{0,40}(?:사적 질서 민사소송|범례|<그림|\[그림)[^\n]{0,30}',t)[:2]) for k,t in q.y.N.items()]; print('도표 글자가 섞인 기출',[b for b in bad if b[1]])
W=re.compile('범례|그림 축|곡선 이름|도표|PDF|흔적'); n=[(Path(f).stem,json.load(open(f))['hit']) for f in glob.glob('hold/duel/*_H__*.json') if W.search(open(f).read()) or W.search(json.dumps(json.load(open(f)),ensure_ascii=False))]; print('새 논문 비교 중 도표 흔적 언급',n)
