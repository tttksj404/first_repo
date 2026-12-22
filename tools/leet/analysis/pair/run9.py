import sys,json,random,statistics as st,collections
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=['../pair6']; import duel; from duel import b,ex,P,norm,REAL,key
H=Path('duel'); N={p.stem:norm(p.read_text()) for p in sorted(Path('real').glob('*.txt'))}; G={p.stem:norm(p.read_text()) for p in sorted(Path('../pair8/psg').glob('*_F.txt'))}; T7={key[i]['origin'].replace('2027 ','R2027_'):t for i,t in REAL.items()}
rnd=random.Random(9); jobs=[]; pool=[]
for n in N:
    s=[]
    while len(s)<6:
        if not pool: pool=list(G); rnd.shuffle(pool)
        g=next((x for x in pool if x not in s),None)
        if g is None: pool=list(G)+pool; continue
        pool.remove(g); s.append(g)
    o=[1,1,1,2,2,2]; rnd.shuffle(o); jobs+=[('G',n,g,q) for g,q in zip(s,o)]
for t in T7: o=[1]*5+[2]*5; rnd.shuffle(o); jobs+=[('R',t,n,q) for n,q in zip(rnd.sample(list(N),10),o)]
A={**N,**G,**T7}
def one(a):
    k,x,y,o=a; f=H/f'{k}__{x}__{y}.json'
    for _ in range(3):
        if f.exists(): break
        r=ex(b.run_coder(P%((A[x],A[y]) if o==1 else (A[y],A[x])),b.M,lite=True))
        if r and str(r.get('real')) in '12': r['hit']=int(int(r['real'])==o); f.write_text(json.dumps(r,ensure_ascii=False))
    return a,json.load(open(f)) if f.exists() else None
with ThreadPoolExecutor(20) as e: Z=list(e.map(one,jobs))
print('누락',sum(d is None for _,d in Z),'/',len(Z)); Z=[z for z in Z if z[1]]
g=[(a[1],a[2],d['hit']) for a,d in Z if a[0]=='G']; by=collections.defaultdict(list); bg=collections.defaultdict(list)
for x,y,h in g: by[x].append(h); bg[y].append(h)
def bs(): 
    w=collections.Counter(rnd.choices(list(by),k=len(by))); v=collections.Counter(rnd.choices(list(bg),k=len(bg))); W=[(w[x]*v[y],h) for x,y,h in g]; s=sum(a for a,_ in W); return sum(a*h for a,h in W)/s if s else .5
B=sorted(bs() for _ in range(2000)); print('G 정답률',round(st.mean(h for *_,h in g),3),(round(B[50],2),round(B[1949],2)))
print('기출별',{k[1:]:sum(v) for k,v in sorted(by.items(),key=lambda z:-sum(z[1]))}); print('연도별',{y:round(st.mean(h for x,_,h in g if x[1:5]==y),2) for y in('2022','2023','2025','2026')})
r7=collections.defaultdict(list); [r7[a[1]].append(d['hit']) for a,d in Z if a[0]=='R']; print('R 2027을 고른 비율',{k[6:]:sum(v)/len(v) for k,v in r7.items()},round(st.mean(h for v in r7.values() for h in v),2))
print('생성별',{k[:3]:round(st.mean(v),2) for k,v in sorted(bg.items(),key=lambda z:-st.mean(z[1]))})
