"""ctl46: 2027년 기출끼리 전부 붙여 세트별 세기를 재고, 우리 세트를 같은 자에 올린다(브래들리-테리)."""
import sys; sys.argv=(['x']+__import__('os').environ.get('PSGT','../pair32/psg p32').split())
from sit44 import *
import numpy as np, kill25 as K25
def allreal():
    setup(); GG=K25.g; GG.H=H/'duel46'; (GG.H/'duel').mkdir(parents=True,exist_ok=True); Y=sorted(K25.Y7); W=[(f'{a}_RR',RT_(a),b,RT_(b),1+o,'') for i,a in enumerate(Y) for b in Y[i+1:] for o in(0,1)]
    with ThreadPoolExecutor(20) as e: return [(w[0][:-3],w[2],r['hit']) for w,(n,r) in zip(W,e.map(GG.duel,W)) if r]
RT_=lambda k:K25.RT[k]
def bt(G,fix=None,lam=.15):
    """G: (a,b,b가 이김). 세기 s. fix가 있으면 그 값은 고정."""
    N=sorted({x for a,b,_ in G for x in(a,b)}); s={n:(fix or {}).get(n,0.) for n in N}; F=[n for n in N if n not in (fix or {})]
    for _ in range(3000):
        gr={n:-lam*s[n] for n in F}
        for a,b,h in G:
            p=1/(1+np.exp(s[a]-s[b])); d=h-p
            if b in gr: gr[b]+=d
            if a in gr: gr[a]-=d
        for n in F: s[n]+=.05*gr[n]
    return s
if __name__=='__main__':
    t0=time.time(); G=allreal(); s=bt(G); print('판정',len(G),'기출 2027 세기',{k[6:]:round(v,2) for k,v in sorted(s.items(),key=lambda t:-t[1])}); wr={y:round(st.mean([1-h for a,b,h in G if a==y]+[h for a,b,h in G if b==y]),2) for y in s}; print('기출끼리 이긴 비율',{k[6:]:v for k,v in wr.items()}); json.dump(s,open('bt46.json','w'))
    by=collections.defaultdict(list)
    for f in glob_ if (glob_:=list(H.glob('duel*/duel/p32_h*.json'))) else []:
        m=re.match(r'(p32_h\d+)_(.+?)__(R2027_[\d-]+)_\d',f.stem)
        if m and m[3] in s: by[f'{f.parent.parent.name}|{m[1]}'].append((m[1],m[3],json.load(open(f))['hit']))
    r=collections.defaultdict(dict)
    for k,g_ in by.items(): d,p=k.split('|'); r[d][p[4:]]=round(bt(g_,s)[p],2)
    ex=lambda x:st.mean(1/(1+np.exp(x-v)) for v in s.values())
    for d,v in sorted(r.items()): print(d,'평균 세기',round(st.mean(v.values()),2),'→ 고르게 붙였을 때 들킨 비율',round(st.mean(ex(x) for x in v.values()),2),v)
    print('기출 범위',round(min(s.values()),2),round(max(s.values()),2),round((time.time()-t0)/60,1),'분')
