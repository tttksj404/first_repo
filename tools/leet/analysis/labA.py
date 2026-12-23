"""labA.py R P I ... : 다른 기출 세트와 비교. R이 기준선."""
from lab import *
D7=[k for k in DEV if k!='R2022_28-30']; g.H=H/'duelA'; (g.H/'duel').mkdir(exist_ok=True,parents=True)
def text(k,v,j=1):
    if v=='R': return REALT[k]
    x=json.load(open(H/'q'/f'{k}_{v}{j}.json'))
    if v[0]=='P': return I.fix(I.render_verbal_set(ALL[k]['paragraphs'],[dict(b,**a) for a,b in zip(x['questions'],ALL[k]['questions'])]))
    return I.merge(k,x)
OPP=[z for z in ALL if z not in HOLD and z!='R2022_28-30' and '[그림' not in REALT[z]]
def opp(k,n=4): return random.Random(f'A{k}').sample([z for z in sorted(OPP) if z!=k],n)
def run(V,D=D7,n=4,show=True):
    W=[(f'{k}_{v}',text(k,v),y,REALT[y],1+i%2,'') for v in V for k in D for i,y in enumerate(opp(k,n))]
    with ThreadPoolExecutor(18) as e: R=list(e.map(g.duel,W))
    for v in V:
        z=[(n[1:-len(v)-1],r) for n,r in R if n.split('_',2)[2]==v and r]; h={k[1:]:st.mean(r['hit'] for n,r in z if n==k[1:]) for k in D}
        print(v,len(z),'들킨 비율',round(st.mean(h.values()),3),{k:round(x,2) for k,x in h.items()},collections.Counter(x['aspect'] for n,r in z if r['hit'] for x in r['reasons']).most_common(4),flush=True)
    return R
if __name__=='__main__': t0=time.time(); run(sys.argv[1:]); print('DONE',round((time.time()-t0)/60,1),'분')
