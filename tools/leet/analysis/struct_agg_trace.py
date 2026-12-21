import json,glob
from pathlib import Path
from collections import Counter
H=Path(__file__).parent
out=[]
def P(*a): out.append(' '.join(str(x) for x in a))
for pre in ('R','G'):
    L=[json.load(open(f)) for f in glob.glob(str(H/'trace'/f'{pre}*.json')) if not f.endswith('_source.md')]
    if pre=='R': L=[x for x in L if x.get('found')]
    P(f'## {pre} n={len(L)}')
    for k in ('order','terms_preserved','examples','stance','generalization','ending_from','numbers','n_sources'):
        P(f'- {k}:',dict(Counter(str(x.get(k)) for x in L).most_common()))
    P('- type:',dict(Counter(s.get('type') for x in L for s in (x.get('sources') or [])[:1]).most_common()))
    add=Counter(); 
    for x in L:
        for kk,v in (x.get('added_by_writer') or {}).items(): add[kk]+= (v if isinstance(v,(int,float)) else 0)
    P('- added mean:',{k:round(v/len(L),1) for k,v in add.items()} if L else {})
    P('- omitted:',dict(Counter(o for x in L for o in (x.get('omitted') or [])).most_common()))
    P('- compression:',[x.get('compression') for x in L][:14])
(H/'trace_report.md').write_text('\n'.join(out)); print('\n'.join(out))
