"""Z·F를 2027 9세트와도 비교해 기출 36편 기준으로 합산한다."""
import sys,json,glob,random,collections,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair11'),str(C/'pair10')]
import go11 as y, duel
from duel import norm
R7={'R2027_'+duel.key[i]['origin'][5:]:t for i,t in duel.REAL.items()}
for x in json.load(open(Path.home()/'.claude/skills/leet-verbal-generate/references/official_2027/verbal_2027.json'))['sets']:
    if x['range']!='22-24': R7.setdefault('R2027_'+x['range'],norm('\n\n'.join(x['paragraphs'])))
y.N.update(R7); K=[p.stem[:3] for p in sorted(Path('psg').glob('*_Z.txt'))]; V=[v for v in 'ZF']; r=random.Random(27); J=[]
for i,d in enumerate(K):
    for q,k in enumerate(r.sample(sorted(R7),4)):
        J+=[(d,v,k,1+(q+i)%2) for v in V if Path(f'psg/{d}_{v}.txt').exists()]
with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:y.vs(norm(Path(f'psg/{a[0]}_{a[1]}.txt').read_text()),a[2],a[3],Path('duel')/f'{a[0]}_{a[1]}__{a[2]}.json'),J))
print('2027 비교 누락',sum(z is None for z in Z),'/',len(Z)); h=collections.defaultdict(lambda:collections.defaultdict(list))
for f in glob.glob('duel/*.json'):
    n,k=Path(f).stem.split('__'); d,v=n.split('_'); h[v][d].append((k[:5]=='R2027',json.load(open(f))['hit']))
w=9/36   # 2027이 36편에서 차지하는 비율로 가중
def m(L): a=[x for t,x in L if t]; b=[x for t,x in L if not t]; return w*st.mean(a)+(1-w)*st.mean(b)
ref=collections.defaultdict(list)
for f in glob.glob('../ref/duel/*.json'):
    a,b=Path(f).stem.split('__'); x=json.load(open(f))['hit']; ref[a].append(x); ref[b].append(1-x)
RF=[st.mean(v) for v in ref.values()]; S={}
for v in V:
    D=[d for d in K if d in h[v]]; S[v]={d:m(h[v][d]) for d in D}; g=list(S[v].values()); B=sorted(st.mean(r.choices(g,k=len(g))) for _ in range(4000)); u=st.mean((a>b)+.5*(a==b) for a in g for b in RF)
    print(v,len(g),'들킨 비율',round(st.mean(g),3),(round(B[100],2),round(B[3900],2)),'2027만',round(st.mean(x for d in D for t,x in h[v][d] if t),2),'이전 연도',round(st.mean(x for d in D for t,x in h[v][d] if not t),2),'진짜 분포와 AUC',round(u,2),sorted(round(x,2) for x in g))
D=[d for d in S['F'] if d in S['Z']]; z=[S['Z'][d]-S['F'][d] for d in D]; B=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)); print('Z-F',round(st.mean(z),3),(round(B[100],2),round(B[3900],2)))
