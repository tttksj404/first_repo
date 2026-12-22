import sys,json,re,time,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
C=Path(__file__).parent.parent; sys.path[:0]=[str(C/'pair3')]
import runN,run as p3
r=p3.R['pair2']; H=Path(__file__).parent; r.H=H
for x in('psg','jdg','sel'): (H/x).mkdir(exist_ok=True)
SL=[('law','법·정치'),('law','법·정치'),('society','경제·사회'),('society','경제·사회'),('humanities','역사'),('humanities','철학·윤리'),('science','과학'),('science','기술'),('art','예술·문학')]
r.SRC={d:SL[(d-201)//2][0] for d in range(201,219) if (C/'new/src'/f'{d}.md').exists()}
r.source=lambda d: runN.sg.__dict__.get('source_body',lambda t:t[:90000])((C/'new/src'/f'{d}.md').read_text())
_as=runN.assign
def assign(d,f):
    g=SL[(d-201)//2][1]; c=[k for k in runN.pool if k['group']==g]; import random; s=random.Random(f'N{d}').choice(c); return s['author_voice'],s['ending'],s['id']
runN.assign=assign; p3.R={'p':r}
V=os.environ.get('VARS','AN')
def W(d,v):
    if v=='A': r.write(d,'A')
    else: runN.N('p',d)
    return d,v
if __name__=='__main__':
    t0=time.time(); J=[]
    print({d:assign(d,'') for d in r.SRC},flush=True)
    with ThreadPoolExecutor(20) as ex, ThreadPoolExecutor(10) as jx:
        key=json.load(open(C/'judge/verify101_psg/key.json'))
        for iid,m in key.items():
            if m['batch']=='real27':
                t=(C/'judge/verify101_psg/items'/f'{iid}.txt').read_text().split('\n문항 1.')[0]; J+=[jx.submit(r.judge,'real'+iid,t,j) for j in range(3)]
        for f in as_completed([ex.submit(W,d,v) for d in r.SRC for v in V]):
            d,v=f.result(); p=H/'psg'/f'{d}_{v}.txt'
            if p.exists(): J+=[jx.submit(r.judge,f'{d}_{v}',p.read_text(),j) for j in range(5)]
        [j.result() for j in J]
    print('DONE',round((time.time()-t0)/60,1),'min')
