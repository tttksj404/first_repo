"""표면 특징만으로 기출과 생성을 가르는 분류기(한 편씩 빼고 맞히기)."""
import sys,re,math,random,statistics as st; sys.argv=['x']
import go24 as g
N=g.q.y.N; G={p.stem:g.norm(p.read_text()) for p in (g.H/'psg').glob('*.txt')}
W='또한 즉 하지만 그러나 그런데 반면 따라서 그러므로 예컨대 이러한 이때 통해 위해 대해 의해 있다 없다 아니라 것이다 한다. 된다. 이다. 본다 수있 때문 가령 이처럼 결국 다만'.split()
def f(t):
    s=re.sub(r'\s','',t); P=[p for p in t.split('\n\n') if p.strip()]; S=[x for x in re.split(r'(?<=[.?!])\s+',t) if len(x)>3]; L=[len(re.sub(r'\s','',x)) for x in S]; Q=[len(re.sub(r'\s','',x)) for x in P]; k=1000/len(s)
    return [len(s),len(P),st.pstdev(Q) if len(Q)>1 else 0,st.mean(L),st.pstdev(L),max(L),min(L),s.count(',')*k,s.count('?')*k,s.count('(')*k,len(re.findall("['‘“\"]",s))*k,len(re.findall(r'\d',s))*k,len(re.findall('[A-Za-z]',s))*k]+[s.count(w)*k for w in W]
def auc(A,B):
    X=[f(t) for t in A+B]; y=[1]*len(A)+[0]*len(B); n=len(X); d=len(X[0]); out=[]
    for i in range(n):
        T=[j for j in range(n) if j!=i]; m=[st.mean(X[j][c] for j in T) for c in range(d)]; s=[st.pstdev([X[j][c] for j in T]) or 1 for c in range(d)]; Z=lambda j:[(X[j][c]-m[c])/s[c] for c in range(d)]; ZT={j:Z(j) for j in T}
        w=[0]*d; b=0; wt={1:.5/sum(y[j] for j in T),0:.5/sum(1-y[j] for j in T)}
        for _ in range(150):
            gw=[0]*d; gb=0
            for j in T:
                p=1/(1+math.exp(-max(-30,min(30,b+sum(a*c for a,c in zip(w,ZT[j])))))); e=(p-y[j])*wt[y[j]]; gb+=e
                for c in range(d): gw[c]+=e*ZT[j][c]
            w=[a-.5*(q+.05*a) for a,q in zip(w,gw)]; b-=.5*gb
        z=Z(i); out.append(b+sum(a*c for a,c in zip(w,z)))
    a=[o for o,t in zip(out,y) if t]; c=[o for o,t in zip(out,y) if not t]; return st.mean((x>v)+.5*(x==v) for x in a for v in c)
R=list(N.values()); print('기출',len(R),'생성',len(G),'가르기 AUC',round(auc(list(G.values()),R),3)); r=random.Random(1); b=[]
for _ in range(6): z=R[:]; r.shuffle(z); b.append(auc(z[:14],z[14:]))
print('기출끼리 무작위 14편 대 나머지',[round(x,2) for x in b]); y7=[t for k,t in N.items() if '2027' in k]; print('2027 대 이전 기출',round(auc(y7,[t for k,t in N.items() if '2027' not in k]),3))
A=[f(t) for t in G.values()]; B=[f(t) for t in R]; nm='글자 문단 문단편차 문장평균 문장편차 최장 최단 쉼표 물음표 괄호 따옴표 숫자 로마자'.split()+W; E=sorted(((st.mean(a[c] for a in A)-st.mean(b_[c] for b_ in B))/(st.pstdev([b_[c] for b_ in B]) or 1),nm[c],round(st.mean(a[c] for a in A),2),round(st.mean(b_[c] for b_ in B),2)) for c in range(len(nm))); print('적은 것',E[:5]); print('많은 것',E[-5:])
