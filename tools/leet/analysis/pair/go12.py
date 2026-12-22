import sys,json,re,random,shutil,collections,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair11'),str(C/'pair10')]
import go11 as y, go10 as g, leet_passage_make as pm
y.H=H; D=g.D; pairs={d:sorted(f.stem.split('__')[1] for f in (C/'pair10/duel').glob(f'{d}_X__*.json')) for d in D}
src={'A':'pair7','A2':'pair7','A3':'pair7','W':'pair10','X':'pair10',**{f'Y{i}':'pair11' for i in range(4)}}
def sc(a):
    d,v=a; t=(C/src[v]/'psg'/f'{d}_{v}.txt').read_text(); (H/'psg'/f'{d}_{v}.txt').write_text(t)
    if src[v]=='pair7': 
        for j in range(3):
            f=C/'pair7/sel'/f'{d}_{v}_{j}.json'; o=H/'sel'/f'{d}_{v}_v{j}.json'
    return d,v,pm.score(f'{d}_{v}',t,'claude-opus-5-5',H/'sel')
with ThreadPoolExecutor(20) as e: Z=list(e.map(sc,[(d,v) for d in D for v in src]))
s=collections.defaultdict(dict); [s[d].__setitem__(v,x) for d,v,x in Z]
print('방식별 단독',{v:round(st.mean(s[d][v] for d in D),1) for v in src})
for d in D: m=max(s[d],key=s[d].get); shutil.copy(H/'psg'/f'{d}_{m}.txt',H/'psg'/f'{d}_M.txt'); print(d,m,round(s[d][m]),end=' / ')
print(); hm=y.report(D,['M'],pairs)
V=[x for x in json.load(open(Path.home()/'.claude/skills/leet-verbal-generate/references/official_2027/verbal_2027.json'))['sets'] if x['range']!='22-24']; R7={k[6:]:v for k,v in {duel_k:t for duel_k,t in []}} if False else {}
import duel; R7={duel.key[i]['origin'][5:]:t for i,t in duel.REAL.items()}
for x in V: R7.setdefault(x['range'],duel.norm('\n\n'.join(x['paragraphs'])))
r=random.Random(12); J=[]
for i,k in enumerate(sorted(R7)): J+=[(k,c,1+(q+i)%2) for q,c in enumerate(r.sample(g.TE,6))]
with ThreadPoolExecutor(20) as e: B=list(e.map(lambda a:(a[0],y.vs(R7[a[0]],a[1],a[2],H/'duel'/f'B{a[0]}__{a[1]}.json')),J))
b=collections.defaultdict(list); [b[k].append(q['hit']) for k,q in B if q]; bb=sorted(st.mean(st.mean(b[k]) for k in r.choices(list(b),k=len(b))) for _ in range(2000)); print('참고선 B(진짜 2027)',round(st.mean(st.mean(v) for v in b.values()),3),(round(bb[50],2),round(bb[1949],2)),{k:round(st.mean(v),1) for k,v in b.items()},'누락',54-sum(map(len,b.values())))
