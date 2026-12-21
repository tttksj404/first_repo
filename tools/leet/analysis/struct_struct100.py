import json,glob,os
from pathlib import Path
from collections import Counter
H=Path(__file__).parent
V=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT'))
def load(lo,hi): return {d:json.load(open(H/'coded'/f'G{d}.json')) for d in range(lo,hi) if (H/'coded'/f'G{d}.json').exists()}
new,old=load(143,152),load(89,116)
real=[json.load(open(f)) for f in glob.glob(str(H/'coded'/'R*.json'))]
def share(L,k): c=Counter(x.get(k) for x in L); return {a:round(b/len(L),2) for a,b in c.most_common()}
L=list(new.values())
T={'T1_macro_kinds':len(set(x['macro'] for x in L)),'T2_통설비판':sum(x['macro']=='통설비판·대안' for x in L),
   'T3_입장주장':sum(x['author_voice']=='입장주장' for x in L),'T4_평가확정':sum(x['ending']=='평가확정' for x in L)}
match=0; rows=[]
for d,x in new.items():
    f=sorted(V.glob(f'LEET_언어_Day{d}_*.md.struct.json'))
    sj=json.load(open(f[0])) if f else None
    pl=sj['plan'] if sj else {}
    ok=bool(sj) and pl.get('macro') in (x.get('macro'),x.get('macro_secondary')) and pl.get('ending')==x.get('ending')
    match+=ok; rows.append((d,pl.get('macro'),pl.get('ending'),pl.get('author_voice'),'→',x['macro'],x['ending'],x['author_voice'],'gate',(sj or {}).get('fails')))
T['T5_plan_match']=match
T['pass']={'T1':T['T1_macro_kinds']>=5,'T2':T['T2_통설비판']<=2,'T3':T['T3_입장주장']<=2,'T4':T['T4_평가확정']<=3,'T5':match>=7}
out={'T':T,'rows':rows,'share_new':{k:share(L,k) for k in ('macro','ending','author_voice','opening')},
     'share_old':{k:share(list(old.values()),k) for k in ('macro','ending','author_voice','opening')},
     'share_real':{k:share(real,k) for k in ('macro','ending','author_voice','opening')}}
tr=[json.load(open(H/'trace'/f'G{d}.json')) for d in range(143,152) if (H/'trace'/f'G{d}.json').exists()]
if tr:
    out['transform_new']={'numbers':dict(Counter(x.get('numbers') for x in tr)),'n_sources':dict(Counter(str(x.get('n_sources')) for x in tr)),
      'explain_add_mean':round(sum((x.get('added_by_writer') or {}).get('개념설명보충',0) for x in tr)/len(tr),1),
      'stance':dict(Counter(x.get('stance') for x in tr)),'type':dict(Counter((x.get('sources') or [{}])[0].get('type') for x in tr))}
(H/'struct100.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)); print(json.dumps(T,ensure_ascii=False))
import sys,statistics as st
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_structure_gate import role_distance
dist=[];gate_pass=0
for d,x in new.items():
    f=sorted(V.glob(f'LEET_언어_Day{d}_*.md.struct.json'))
    if not f: continue
    sj=json.load(open(f[0])); gate_pass+= not sj['fails']
    if sj['plan'].get('paragraph_roles'): dist.append(role_distance(sj['plan']['paragraph_roles'],x['paragraph_roles']))
T['T5_gate_pass']=gate_pass; T['T6_median_dist']=round(st.median(dist),2) if dist else None
T['pass']['T5']=gate_pass>=7; T['pass']['T6']=bool(dist) and st.median(dist)<=0.45
for k in ('n_positions','examples','inference_load'): T[f'mean_{k}']=round(st.mean([x.get(k) or 0 for x in L]),2)
out['T']=T; (H/'struct100.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)); print(json.dumps(T,ensure_ascii=False))
