import sys; sys.argv=['x']; sys.path.insert(0,'../pair32'); import go32 as g, re, statistics as st, random
N=list(g.w.N.values()); sty=g.z.p.sty; f=sty.f; n=lambda s:len(re.sub(r'\s','',s))
A={v:[p.read_text() for p in (g.H.parent/v/'psg').glob('*.txt')] for v in('pair32','pair33')}; O=[t for v in('pair33',) for t in A[v]]
nm='글자 문단 문단편차 문장평균 문장편차 최장 최단 쉼표'.split(); X=[f(t) for t in O]; Y=[f(t) for t in N]; m=len(X[0]); print('특징 수',m,'글',len(O),'기출',len(N))
W=sty.W if isinstance(sty.W,(list,tuple)) else sty.W.split(); names=nm+['?']*(m-len(nm)); r=[]
for i in range(m):
    a=[x[i] for x in X]; b=[y[i] for y in Y]; s=st.pstdev(a+b) or 1; r.append((round((st.mean(a)-st.mean(b))/s,2),i,round(st.mean(a),2),round(st.mean(b),2)))
r.sort(key=lambda x:-abs(x[0])); print(r[:14])
b=[]; R=random.Random(3)
for _ in range(20): z=N[:]; R.shuffle(z); b.append(sty.auc(z[:10],z[10:]))
b.sort(); print('기출 10편 대 나머지 AUC(진짜끼리)',[round(x,2) for x in b],'평균',round(st.mean(b),2)); print({v:round(sty.auc(T,N),3) for v,T in A.items()},'합친 20편',round(sty.auc(O,N),3))
