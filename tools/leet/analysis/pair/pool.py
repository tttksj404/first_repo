"""지금까지 나란히 비교한 생성 지문 전부에서, 같은 원문 안에서 무엇이 달라질 때 덜 들키는지 본다."""
import json,glob,re,collections,statistics as st,random,sys
from pathlib import Path
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair14')]; import go14 as q, go10 as g
from duel import norm
n=lambda x:len(re.sub(r'\s','',x)); S=lambda t:[x for x in re.split(r'(?<=[다까]\.)\s*(?=[^\s])',re.sub(r'\n+',' ',t)) if len(x)>4]; Z=lambda x:re.sub(r'[^가-힣A-Za-z0-9]','',x)
H=collections.defaultdict(list)
for p in(10,11,13,14):
    for f in glob.glob(str(C/f'pair{p}/duel/*.json')):
        a,k=Path(f).stem.split('__'); m=re.match(r'(\d{3})_([A-Z]+\d?)$',a)
        if m and not(p==14 and m[2]=='F' and (C/f'pair13/duel/{Path(f).name}').exists()): H[(p,m[1],m[2])].append(json.load(open(f))['hit'])
src={}
def SR(d):
    if d not in src:
        try: src[d]=(q.SRC(int(d)) if int(d) in q.go8.SRC else g.src(int(d)))
        except Exception: src[d]=''
    return src[d]
R=[]
for (p,d,v),h in H.items():
    f=C/f'pair{p}/psg/{d}_{v}.txt'
    if not f.exists() or len(h)<5: continue
    t=norm(f.read_text()); L=[n(x) for x in S(t)]; k=n(t)/1000; s=Z(SR(d)); z=Z(t); G={s[i:i+7] for i in range(len(s)-6)}; ov=[z[i:i+7] in G for i in range(len(z)-6)]
    R.append(dict(d=d,v=v,p=p,hit=st.mean(h),ko=len(re.findall('[가-힣]',s))/max(1,len(s)),원문겹침=st.mean(ov),문장길이=st.mean(L),문장SD=st.pstdev(L),짧은35=st.mean(x<35 for x in L),긴80=st.mean(x>=80 for x in L),문단SD=st.pstdev(map(n,t.split('\n\n'))),글자=n(t),물음=t.count('?')/k,관형절=len(re.findall(r'[가-힣](?:는|은|던|할|될|한|된) [가-힣]+(?:을|를|이|가|은|는|에)',t))/k,연결어미=len(re.findall(r'(?:지만|으며|하며|면서|므로|는데|아서|어서|하여|하고|거나|더라도|으면|하면)[ ,]',t))/k,것이다=len(re.findall('것이다|셈이다|때문이다',t))/k,인용부호=len(re.findall('[‘“\'"]',t))/k,한다체짧=len(re.findall(r'(?:^|\. )[^.]{3,22}다\.',t))/k))
print('지문',len(R),'원문',len({r['d'] for r in R}),'비교',sum(map(len,H.values())))
K=[k for k in R[0] if k not in('d','v','p','hit')]; by=collections.defaultdict(list); [by[r['d']].append(r) for r in R]
W=[(d,X) for d,X in by.items() if len(X)>1]; rr=random.Random(0)
def co(W,k):
    a=[];b=[]
    for d,X in W: m=st.mean(x[k] for x in X); h=st.mean(x['hit'] for x in X); a+=[x[k]-m for x in X]; b+=[x['hit']-h for x in X]
    return st.correlation(a,b) if st.pstdev(a) else 0
for k in K:
    if k=='ko': continue
    B=sorted(co(rr.choices(W,k=len(W)),k) for _ in range(400)); c=co(W,k); print(f'{k:7} 같은 원문 안 상관 {c:+.2f} [{B[10]:+.2f}, {B[389]:+.2f}]','***' if B[10]*B[389]>0 else '')
for lo,hi,nm in((0,.5,'외국어 원문'),(.5,1.1,'한국어 원문')):
    X=[r for r in R if lo<=r['ko']<hi]; print(nm,len({r['d'] for r in X}),'편 들킨 비율',round(st.mean(r['hit'] for r in X),3),'F만',round(st.mean([r['hit'] for r in X if r['v']=='F'] or [0]),3))
for v in sorted({r['v'] for r in R}): X=[r for r in R if r['v']==v]; print(v,len(X),*(f"{k} {st.mean(r[k] for r in X):.2f}" for k in('hit','원문겹침','문장길이','짧은35','긴80','연결어미')))
X=[r['원문겹침'] for r in R if r['ko']>.5]; print('한국어 원문 겹침 중앙',round(st.median(X),3)); 
for a,b in((0,.33),(.33,.67),(.67,1)):
    Y=sorted((r for r in R if r['ko']>.5),key=lambda r:r['원문겹침']); Y=Y[int(a*len(Y)):int(b*len(Y))]; print('겹침',round(st.mean(r['원문겹침'] for r in Y),3),'들킨 비율',round(st.mean(r['hit'] for r in Y),3),len(Y))
