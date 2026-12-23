"""기출 지문 묶음: 2009~2021·2024·2026은 PDF, 2022·2023·2025·2027은 전사본. 제재 표시 포함."""
import json,re
from pathlib import Path
J=Path(__file__).resolve().parent
M={'R2022_1-3':'L','R2022_10-12':'N','R2022_13-15':'S','R2022_22-24':'S','R2022_25-27':'P','R2022_4-6':'P','R2022_7-9':'A','R2023_10-12':'H','R2023_13-15':'S','R2023_19-21':'E','R2023_22-24':'P','R2023_28-30':'L','R2023_4-6':'P','R2023_7-9':'N','R2027_1-3':'L','R2027_10-12':'N','R2027_13-15':'P','R2027_16-18':'E','R2027_19-21':'P','R2027_25-27':'T','R2027_28-30':'S','R2027_4-6':'S','R2027_7-9':'H'}
N=json.load(open(J/'N.json')); LIB={}
for s in json.load(open(J/'sets2.json')):
    if s['sub'] in 'WG' or s['year']=='2009예': continue
    k='R'+s['id']; t=N.get(k) or '\n\n'.join(s['para']); LIB[k]=dict(sub=s['sub'],year=int(s['year']),text=re.sub(r'\s+([.,)’”])',r'\1',t),clean=k in N or s['year'] not in('2024','2025'),items=s['items'])
for k,u in M.items():
    if k in N: LIB[k]=dict(sub=u,year=int(k[1:5]),text=N[k],clean=True,items=[])
if __name__=='__main__':
    import collections; print(len(LIB),collections.Counter(v['sub'] for v in LIB.values()),collections.Counter(v['year'] for v in LIB.values()))
