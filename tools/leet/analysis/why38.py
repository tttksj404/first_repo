import sys; from why37 import *; setup()
import numpy as np
r=[v for v in Rr]; row('기출 2·3번 어려움',[v for v in r if v[1]>0 and v[2]<=60])
def ex(P,ch,a):
    ch=[c_(x) for x in ch]; l=[len(x) for x in ch]; return l.index(max(l))==a-1, l.index(min(l))==a-1
R_=[ex('\n'.join(L.SET[z]['para']),L.SET[z]['items'][i]['ch'],KL.ky(z)[i]) for z,i,_,_ in r]; print('기출 정답이 가장 긴/짧은 비율',[round(100*st.mean(x[j] for x in R_)) for j in(0,1)],len(R_))
A=[]
for t in('MI','NA','K3c','KI'):
    v=ours(t); A+=v; o=[]
    for f in (H/'q').glob(f'p32_*_{t}[0-9]1.json'): o+=[ex('',q['choices'],int(cv(q['answer']))) for q in json.load(open(f))['questions']]
    print(t,[round(100*st.mean(x[j] for x in o)) for j in(0,1)],len(o))
def sp(V,k,n=2000):
    rk=lambda x:np.argsort(np.argsort(x)).astype(float); x,y=rk([v[3][k] for v in V]),rk([v[2] for v in V]); c=np.corrcoef(x,y)[0,1]; g=np.random.default_rng(1); p=np.mean([abs(np.corrcoef(g.permutation(x),y)[0,1])>=abs(c) for _ in range(n)]); return round(c,2),round(p,3)
for n,V in(('기출',r),('우리',A)):
    for v in V: v[3]['겹침차']=v[3]['정답겹침']-v[3]['오답겹침']
    print(n,len(V),{k:sp(V,k) for k in V[0][3]})
