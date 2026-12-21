import json,glob,sys,statistics as st
from pathlib import Path
from collections import Counter
H=Path(__file__).parent
def grp(pre):
    return {Path(f).stem:json.load(open(f)) for f in glob.glob(str(H/'align'/f'{pre}*.json'))}
out=[]
def P(*a): out.append(' '.join(str(x) for x in a))
sets={'real':grp('R'),'gen96':{k:v for k,v in grp('G').items() if 107<=int(k[1:])<=115},'gen98':{k:v for k,v in grp('G').items() if 125<=int(k[1:])<=133}}
for name,D in sets.items():
    if not D: continue
    S=[s for v in D.values() for s in v['sentences']]
    In=[s for s in S if s.get('op')!='원문외']
    P(f'## {name} 지문 {len(D)} 문장 {len(S)} (원문외 {sum(s.get("op")=="원문외" for s in S)/len(S):.2f})')
    c=Counter(s.get('op') for s in In); P('- op:',{k:round(v/len(In),2) for k,v in c.most_common()})
    P('- n_src 평균(원문 대응 문장):',round(st.mean([s.get('n_src') or 0 for s in In if (s.get('n_src') or 0)>0]),2))
    c=Counter(s.get('src_loc') for s in In); P('- src_loc:',{k:round(v/len(In),2) for k,v in c.most_common()})
    tk=sum(s.get('terms_kept') or 0 for s in In); tc=sum(s.get('terms_changed') or 0 for s in In); P('- 용어 보존율:',round(tk/max(1,tk+tc),2),'문장당 보존',round(tk/len(In),2),'변경',round(tc/len(In),2))
    J=[s for s in In if s.get('junction') and s['junction']!=['없음']]
    P('- 이음 문장 비율:',round(len(J)/len(In),2),'수단:',dict(Counter(j for s in J for j in s['junction']).most_common()))
    P('- 첫머리 연결어 비율:',round(sum(bool(s.get('marker')) for s in In)/len(In),2),'예:',Counter(s.get('marker') for s in In if s.get('marker')).most_common(12))
    P('- 덧붙인 절:',dict(Counter(s.get('clause_insert') for s in In).most_common()))
    P('- stitch 예:',[v.get('stitch_note','')[:140] for v in list(D.values())[:4]])
(H/'align_report.md').write_text('\n'.join(out)); print('\n'.join(out))
