"""lab20: 문항 점수가 충분한 후보 가운데 어려운 것을 고른다. 다른 지문에도 쓰도록 함수로 둔다."""
import sys; ARG=sys.argv[1:]; sys.argv=['x']
import lab18 as B; from lab18 import *
num=lambda s:float(re.sub(r'[^0-9.]','',str(s)) or 0)
def load(k,cs=range(8)):
    I=[]
    for c in cs:
        f=H/'q'/f'{k}_K3c{c}1.json'
        if not f.exists(): continue
        x=json.load(open(f)); A=[cv(q['answer']) for q in x['questions']]; S=[json.load(open(p)) for p in (H/'solve').glob(f'{k}_K3c{c}_opus*.json')]
        P=[json.load(open(p))['p'] for p in (H/'pi').glob(f'{k}_K3c{c}_*.json')]; D=[json.load(open(p))['p'] for p in (H/'pp').glob(f'{k}_K3c{c}_*.json')]
        for i in range(3):
            if P and D and S and all(cv(s['answers'][i])==A[i] for s in S): I.append(dict(i=i,c=c,q=x['questions'][i],marks=x.get('marks',[]),p=st.mean(num(p[i]) for p in P),d=st.mean(num(d[i][A[i]-1]) for d in D)))
    return I
def valid(k,T):
    if len({typ(t['q']) for t in T if typ(t['q'])!='보기'})<sum(typ(t['q'])!='보기' for t in T): return None
    mk={}
    for t in T:
        s=t['q']['stem']+(t['q'].get('bogi') or '')+' '.join(t['q']['choices'])
        for a in t['marks']:
            if a['mark'] in s:
                if mk.get(a['mark'],a['phrase'])!=a['phrase']: return None
                mk[a['mark']]=a['phrase']
    x=dict(marks=[dict(mark=a,phrase=b) for a,b in sorted(mk.items())],questions=[t['q'] for t in T])
    try: lab.I.merge(k,x); return x
    except Exception: return None
def best(k,hard=True,cs=range(8)):
    import itertools
    I=load(k,cs); S=[]
    for i in range(3):
        a=sorted((t for t in I if t['i']==i),key=lambda t:-t['p']); b=[t for t in a if t['p']>=55] if hard else a; S.append(b if len(b)>=3 else a[:3])
    key=(lambda T:sum(t['d'] for t in T)) if hard else (lambda T:-sum(t['p'] for t in T))
    for T in sorted(itertools.product(*S),key=key):
        x=valid(k,T)
        if x: return x,T
    return None,None
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); T={}; ds=[]
    for k in Y7:
        x,s=best(k)
        if not x: print(k,'묶지 못함'); continue
        T[(k,'K5')]=sq(lab.I.merge(k,x)); (H/'q'/f'{k}_K51.json').write_text(json.dumps(x,ensure_ascii=False)); ds+=[t['d'] for t in s]; print(k[6:],[(t['c'],round(t['p']),round(t['d']),typ(t['q'])) for t in s],flush=True)
    print('고를 때 정답 확률',round(st.mean(ds)))
    if 'dry' not in ARG: score(T,['K5'],B=False); print('DONE',round((time.time()-t0)/60,1),'분')
