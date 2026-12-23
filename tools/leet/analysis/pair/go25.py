import sys,json,random,re,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair24'),str(C/'pair23'),str(C/'gn')]; _a=sys.argv; sys.argv=['x']
import go24 as a, go23 as b; from clean import clean
v,q,X,norm=a.v,a.q,a.X,a.norm; S=C/'sci'
R=[r for r in json.load(open(S/'got.json')) if r[4]>=5000 and 'zenodo' not in r[3]]; random.Random(25).shuffle(R); SCI=[r[0] for r in R[:12]]
RES=[k for k in list(a.FL)[:26] if not (C/'pair24/psg'/f'{k}.txt').exists()]
import subprocess
def ssrc(k): return clean(subprocess.run(['pdftotext',str(S/'pdf'/f'{k}.pdf'),'-'],capture_output=True,text=True).stdout)
def sci(k):
    m=H/'js'/f'{k}.json'
    if not m.exists():
        try: c,t,l=v.make(ssrc(k),'science','claude-opus-5-5',Path.home()/'.cache/leet_make11'/f'p25_{k}')
        except Exception as e: return k,'오류',f'{type(e).__name__} {e}'[:160]
        m.write_text(json.dumps([c,l],ensure_ascii=False)); c==0 and (H/'psg'/f'{k}_P.txt').write_text(t)
    return (k,*json.loads(m.read_text()))
b.H=H; b.src=lambda k:(C/'gn/src'/f'{k}.md').read_text(); b.field=lambda k:a.FL[k]; b.prev=lambda k:(Path.home()/f'.cache/leet_make11/p24_{k}/draft0.txt').read_text()
def main():
    t0=time.time(); print('과학',len(SCI),'살리기',len(RES),flush=True)
    with ThreadPoolExecutor(8) as e:
        f=[e.submit(sci,k) for k in SCI]+[e.submit(b.safe,k) for k in RES]
        for x in f: print(*x.result(),flush=True)
    K=[p.stem[:-2] for p in sorted((H/'psg').glob('*_P.txt'))]; T={k:norm((H/'psg'/f'{k}_P.txt').read_text()) for k in K}; q.y.H=H
    TE=sorted(k for k in q.y.N if '2027' not in k); R7=sorted(k for k in q.y.N if '2027' in k); J=[]
    for k in K: r=random.Random(f'250{k}'); J+=[(k,x,1+i%2) for i,x in enumerate(r.sample(TE,6)+r.sample(R7,2))]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda z:(z,q.y.vs(T[z[0]],z[1],z[2],H/'duel'/f'{z[0]}__{z[1]}.json')),J))
    with ThreadPoolExecutor(12) as e: E=dict(zip(K,e.map(lambda k:X.look(f'p25_{k}',T[k]),K)))
    for n,G in(('과학',SCI),('살리기',RES)):
        h={k:st.mean([z['hit'] for y,z in Z if y[0]==k and z]) for k in K if k in G}
        if not h: print(n,'완성 0 /',len(G)); continue
        print(n,'완성',len(h),'/',len(G),'들킨 비율',a.ci(list(h.values()),random.Random(1)),{k:round(x,2) for k,x in h.items()},'출제위원',sum(bool(E[k] and v.passes(E[k])) for k in h),'/',len(h))
    print('누락',sum(z is None for _,z in Z),'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
