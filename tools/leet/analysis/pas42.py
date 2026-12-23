"""pas42: 들킨 비율을 지문 효과와 상대(기출 세트) 효과로 나눈다. 판정 이유도 센다."""
import json,glob,re,statistics as st,collections as C
import numpy as np
D=[]
for f in glob.glob('duel*/duel/p32_h*.json'):
    m=re.match(r'(p32_h\d+)_(.+?)__(R2027_[\d-]+)_\d\.json',f.split('/')[-1])
    if m:
        d=json.load(open(f))
        if 'hit' in d: D.append((m[1][4:],m[2],m[3],int(bool(d['hit'])),d['reasons'],d.get('confidence')))
K=sorted({d[0] for d in D}); O=sorted({d[2] for d in D}); print('판정',len(D),'들킴',round(np.mean([d[3] for d in D]),2))
print('상대별',{o[6:]:(round(np.mean([d[3] for d in D if d[2]==o]),2),sum(d[2]==o for d in D)) for o in O})
def fit(K_,O_,y):
    X=np.array([[d[0]==k for k in K_]+[d[2]==o for o in O_] for d in D],float); L=1.0; b=np.linalg.solve(X.T@X+L*np.eye(X.shape[1]),X.T@(y-y.mean())); return b,1-((y-y.mean()-X@b)**2).sum()/((y-y.mean())**2).sum()
y=np.array([d[3] for d in D],float); b,r=fit(K,O,y); print('상대를 감안한 지문 효과',{k:round(y.mean()+v,2) for k,v in sorted(zip(K,b),key=lambda t:t[1])}); print('설명력: 지문만',round(fit(K,[],y)[1],2),'상대만',round(fit([],O,y)[1],2),'둘 다',round(r,2))
g=[(k,{d[2] for d in D if d[0]==k}) for k in K]
A=[k for k,v in zip(K,b) if v<0]; 
for n,S in(('덜 들킴',A),('더 들킴',[k for k in K if k not in A])):
    v=[d for d in D if d[0] in S and d[3]]; c=C.Counter(r.get('aspect') for d in v for r in d[4]); t=sum(c.values()); print(n,S,len(v),{a:round(100*x/t) for a,x in c.most_common(6)})
json.dump([[d[0],d[1],r.get('aspect'),r.get('fake_quote'),r.get('why')] for d in D if d[3] for r in d[4]],open('why42.json','w'),ensure_ascii=False)
