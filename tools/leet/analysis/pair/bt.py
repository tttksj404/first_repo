"""비교 상대(기출)의 세기를 함께 추정해 지문 묶음의 실력을 같은 자로 잰다(브래들리-테리, 능선 벌점). 단독 점수 관문도 본다."""
import json,glob,math,random,collections,re,statistics as st
from pathlib import Path
C=Path.home()/'.cache/leet_work'; X=[]
for f in glob.glob(str(C/'ref/duel/*.json')): a,b=Path(f).stem.split('__'); X.append((a,b,1-json.load(open(f))['hit'],'ref'))
for p,v in(('pair16','G'),('pair16','E'),('pair16','F'),('pair17','L'),('pair19','L'),('pair20','B'),('pair22','M'),('hold','H')):
    for f in glob.glob(str(C/p/f'duel/*_{v}__*.json')): a,k=Path(f).stem.split('__'); v2='N' if p=='pair19' else v; X.append((f'{v2}:{a[:-2]}',k,1-json.load(open(f))['hit'],v2))   # 1 = 앞이 진짜로 뽑힘
def fit(X,lam=.15,it=250):
    s=collections.defaultdict(float)
    for _ in range(it):
        g=collections.defaultdict(float); h=collections.defaultdict(float)
        for a,b,y,_v in X:
            p=1/(1+math.exp(s[b]-s[a])); d=y-p; w=p*(1-p); g[a]+=d; g[b]-=d; h[a]+=w; h[b]+=w
        for k in g: s[k]+=.6*(g[k]-lam*s[k])/(h[k]+lam)
    return s
s=fit(X); real=[k for k in s if k[0]=='R']; m=st.mean(s[k] for k in real); sig=lambda x:1/(1+math.exp(-x))
def exp_hit(S,ks): return st.mean(st.mean(sig(S[r]-S[k]) for r in real) for k in ks)   # 기출 36편 전체와 붙었을 때 들킬 비율
print('기출끼리 기대값',round(exp_hit(s,real),3))
for v in 'FEGLNBHM': ks=[k for k in s if k.startswith(v+':')]; raw=st.mean(st.mean(1-y for a,b,y,_ in X if a==k) for k in ks); opp=st.mean(s[b] for a,b,y,q in X if q==v)-m; print(v,len(ks),'그대로',round(raw,3),'상대를 맞춘 값',round(exp_hit(s,ks),3),'만난 기출의 평균 세기',round(opp,2))
# 단독 점수와 들킨 비율
S={}
for f in glob.glob(str(C/'hold/js/*_make.json')):
    c,l=json.load(open(f)); k=Path(f).stem[:-5]
    if c==0: q=[int(x) for x in re.search(r'초고 ([\d/]+)',l)[1].split('/')]; i=int(re.findall(r'(\d)번 결함',l)[-1])-1; S['H:'+k]=q[i]
for l in open(C/'pair15/run.log'):
    z=re.match(r'(\d{3}) (\d) \[([\d, ]+)\]',l)
    if z: S['G:'+z[1]]=int(z[3].split(', ')[int(z[2])])
raw={k:st.mean(1-y for a,b,y,_ in X if a==k) for k in S if any(a==k for a,*_ in X)}; r=random.Random(0)
for v in('G','H','GH'):
    ks=[k for k in raw if k[0] in v]; z=[(S[k],raw[k]) for k in ks]; B=sorted(st.correlation(*zip(*r.choices(z,k=len(z)))) for _ in range(800)); print(v,len(ks),'단독 점수 평균',round(st.mean(S[k] for k in ks),1),'들킨 비율과 상관',round(st.correlation(*zip(*z)),2),(round(B[20],2),round(B[779],2)))
for t in(60,80,84,86,88): ks=[k for k in raw if k[0]=='H' and S[k]>=t]; kg=[k for k in raw if k[0]=='G' and S[k]>=t]; print(f'{t}점 이상: 새 논문',len(ks),round(st.mean(raw[k] for k in ks),3),'| 개발용',len(kg),round(st.mean(raw[k] for k in kg),3) if kg else '')
js=[json.load(open(f)) for f in glob.glob(str(C/'pair8/jdg/*.json'))[:1]]
