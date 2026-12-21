import json,glob,os,statistics as st
from pathlib import Path
from collections import Counter,defaultdict
H=Path(__file__).parent
items={i['id']:i for i in json.load(open(H/'passages.json'))}
C={Path(f).stem:json.load(open(f)) for f in glob.glob(str(H/'coded'/'*.json'))}
G={'법학':'법·정치','정치학':'법·정치','경제학':'경제·사회','사회학':'경제·사회','역사':'역사','철학':'철학·윤리','윤리학':'철학·윤리',
   '생명과학':'과학','물리·화학·지구과학':'과학','공학·기술':'기술','예술':'예술·문학','문학·국어학':'예술·문학','기타':'기타'}
def grp(c): return G.get(c.get('field'),'기타')
rows=[(k,items[k]['src'],grp(c),c) for k,c in C.items()]
out=[]
def P(*a): out.append(' '.join(str(x) for x in a))
def dist(L,key):
    c=Counter(); 
    for x in L:
        v=x.get(key); 
        for vv in (v if isinstance(v,list) else [v]): c[vv]+=1
    n=len(L); return {k:round(v/n,2) for k,v in c.most_common()}
for src in ('real','gen'):
    L=[c for _,s,_,c in rows if s==src]
    P(f'## {src} n={len(L)} field groups',dict(Counter(grp(c) for c in L)))
for g in ['법·정치','경제·사회','역사','철학·윤리','과학','기술','예술·문학']:
    R=[c for _,s,gg,c in rows if s=='real' and gg==g]; Gn=[c for _,s,gg,c in rows if s=='gen' and gg==g]
    P(f'\n### {g}: real {len(R)} / gen {len(Gn)}')
    for key in ('macro','opening','ending','author_voice','position_relation'):
        P(f'- {key}: real',dist(R,key),'| gen',dist(Gn,key))
    for key in ('n_positions','examples','quant','abstraction','inference_load'):
        f=lambda L: round(st.mean([x.get(key) or 0 for x in L]),1) if L else None
        P(f'- {key}: real',f(R),'gen',f(Gn))
    P('- devices: real',dict(list(dist(R,'key_devices').items())[:6]),'| gen',dict(list(dist(Gn,'key_devices').items())[:6]))
    P('- n_paras: real',round(st.mean([len(x['paragraph_roles']) for x in R]),1) if R else None,'gen',round(st.mean([len(x['paragraph_roles']) for x in Gn]),1) if Gn else None)
    P('- role seq real:',[ '>'.join(x['paragraph_roles']) for x in R][:5])
    P('- role seq gen :',[ '>'.join(x['paragraph_roles']) for x in Gn][:4])
# overall
R=[c for _,s,_,c in rows if s=='real']; Gn=[c for _,s,_,c in rows if s=='gen']
P('\n## 전체')
for key in ('macro','opening','ending','author_voice','paragraph_roles','key_devices'):
    P(f'- {key}: real',dist(R,key)); P(f'  {key}: gen ',dist(Gn,key))
for key in ('n_positions','examples','quant','abstraction','inference_load'):
    P(f'- {key}: real',round(st.mean([x.get(key) or 0 for x in R]),2),'gen',round(st.mean([x.get(key) or 0 for x in Gn]),2))
# year trend
P('\n## 연도별(real)')
for y in range(2022,2028):
    L=[c for k,s,_,c in rows if s=='real' and items[k]['year']==y]
    P(y,'macro',dist(L,'macro'),'fields',dict(Counter(grp(c) for c in L)))
(H/'struct_report.md').write_text('\n'.join(out)); print('\n'.join(out[:3])); print(len(out),'lines')
