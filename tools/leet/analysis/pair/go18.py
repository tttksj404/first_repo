import sys,json,re,glob,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'hold')]
import hold as h; v=h.v; q=h.q; MD='claude-opus-5-5'; IDS='94 97 152 96 98 84 154'.split(); GATE=84
P={p['id']:p for p in json.loads((C/'hold/pick.json').read_text())}
def work(k):
    w=Path.home()/'.cache/leet_make11'/f'hold_{k}'; src=(w/'source.txt').read_text() if (w/'source.txt').exists() else Path(P[k]['path']).read_text(errors='ignore')
    z=re.search(r'\n#+ [^\n]*(연산표|대응표)',src); src=src[:z.start()] if z else src; W=H/'js'/k; W.mkdir(exist_ok=True); shared='[원문]\n'+src[:90000]; p=v.draft_prompt(src,h.F[k])
    one=lambda i:v.text_call(W/f'draft{i}.txt','passage',1100,p,MD,effort='medium'); T={3:one(3)}
    with ThreadPoolExecutor(2) as e: T.update(zip((4,5),e.map(one,(4,5))))
    S={i:v.v10.score(f'draft{i}',T[i],MD,W) for i in T}; o=[i for i in sorted(S,key=lambda i:-S[i]) if S[i]>=GATE]; line='추가 초고 '+'/'.join(f'{S[i]:.0f}' for i in (3,4,5))
    for i in o[:2]:
        t,ok=v.check(f'd{i}',v.polish(f'd{i}',T[i],shared,MD,W),shared,MD,W)
        if ok and v.passes(v.review(W/f'd{i}_final.json',t,MD)): (H/'psg'/f'{k}_M.txt').write_text(t); return k,True,line
    return k,False,line
if __name__=='__main__':
    t0=time.time()
    with ThreadPoolExecutor(7) as e: R=list(e.map(work,IDS))
    for r in R: print(*r)
    K=[k for k,ok,_ in R if ok]; J=[(k,Path(f).stem.split('__')[1],1+i%2) for k in K for i,f in enumerate(sorted(glob.glob(str(C/f'hold/duel/{k}_H__*.json'))))]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(h.norm((H/'psg'/f'{a[0]}_M.txt').read_text()),a[1],a[2],H/'duel'/f'{a[0]}_M__{a[1]}.json')),J))
    m={k:st.mean(z['hit'] for a,z in Z if a[0]==k and z) for k in K}; b={k:st.mean(json.load(open(f))['hit'] for f in glob.glob(str(C/f'hold/duel/{k}_H__*.json'))) for k in IDS}
    print('넘은 편',len(K),'/ 7 | 누락',sum(z is None for _,z in Z)); print('M',{k:round(x,2) for k,x in m.items()},'같은 논문 H',{k:round(b[k],2) for k in IDS})
    if K: print('평균 M',round(st.mean(m.values()),3),'H',round(st.mean(b[k] for k in K),3),'차이',round(st.mean(m[k]-b[k] for k in K),3))
    print('DONE',round((time.time()-t0)/60,1),'분')
