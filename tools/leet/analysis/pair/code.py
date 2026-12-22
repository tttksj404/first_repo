"""구조 코딩: code.py A C ..."""
import sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
sys.path.insert(0,'/Users/tttksj/first_repo/scripts'); import leet_structure_gate as sg
C=Path(__file__).parent; O=C/'coded'; O.mkdir(exist_ok=True)
P=[p for n in('pair1','pair2') for p in (C/n/'psg').glob('*.txt') if p.stem.split('_')[1] in sys.argv[1:]]
def one(p):
    o=O/(p.stem+'.json')
    if not o.exists():
        d=sg.code_passage(p.read_text(),'claude-opus-5-5')
        if d: o.write_text(json.dumps(d,ensure_ascii=False))
with ThreadPoolExecutor(8) as ex: list(ex.map(one,P))
S=json.load(open(sg.PROFILE))['skeletons']
def tvd(a,b):
    na,nb=sum(a.values()),sum(b.values()); return round(sum(abs(a[k]/na-b[k]/nb) for k in set(a)|set(b))/2,2)
import statistics as st
for v in sys.argv[1:]:
    D=[json.load(open(f)) for f in O.glob(f'*_{v}.json')]
    print(v,len(D),{k:tvd(Counter(d[k] for d in D),Counter(s[k] for s in S)) for k in('macro','opening','ending','author_voice')},{k:(round(st.mean(d[k] for d in D),1),round(st.mean(s[k] for s in S),1)) for k in('n_positions','examples','quant','abstraction','inference_load')})
    for k in('macro','ending','author_voice'): print('  ',k,{a:(round(b/len(D),2),round(Counter(s[k] for s in S)[a]/len(S),2)) for a,b in Counter(d[k] for d in D).most_common(5)})
print('DONE')
