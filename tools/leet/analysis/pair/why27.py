import go27b as z,statistics as st,random
sty=z.p.sty; N=sty.N; T={k:z.norm((z.H/'psg'/f'{k}_S.txt').read_text()) for k in z.y.S if (z.H/'psg'/f'{k}_S.txt').exists()}
A=[sty.f(t) for t in T.values()]; B=[sty.f(t) for t in N.values()]; nm='글자 문단 문단편차 문장평균 문장편차 최장 최단 쉼표 물음표 괄호 따옴표 숫자 로마자'.split()+sty.W
E=sorted(((st.mean(a[c] for a in A)-st.mean(b[c] for b in B))/(st.pstdev([b[c] for b in B]) or 1),nm[c],round(st.mean(a[c] for a in A),2),round(st.mean(b[c] for b in B),2)) for c in range(len(nm)))
print('적음',[(n,a,b,round(e,2)) for e,n,a,b in E[:8]]); print('많음',[(n,a,b,round(e,2)) for e,n,a,b in E[-8:]])
f0=sty.f
def drop(cs):
    I=[i for i,x in enumerate(nm) if x not in cs]; sty.f=lambda t:[f0(t)[i] for i in I]; r=round(sty.auc(list(T.values()),list(N.values())),3); sty.f=f0; return r
top=[n for e,n,a,b in sorted(E,key=lambda e:-abs(e[0]))[:9]]; print('하나씩 빼면',{c:drop([c]) for c in top}); 
r=random.Random(9); L=list(N.values()); b=[]
for _ in range(10): q=L[:]; r.shuffle(q); b.append(round(sty.auc(q[:16],q[16:]),2))
print('기출 무작위 16편 대 나머지',sorted(b))
