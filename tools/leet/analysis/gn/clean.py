"""쪽 머리글·쪽번호·참고문헌·영문 초록을 기계적으로 지우고 겹침을 본다."""
import json,re,collections
from pathlib import Path
H=Path(__file__).resolve().parent; C=H.parent; (H/'src').mkdir(exist_ok=True); R=json.load(open(H/'list.json'))
z=lambda s:re.sub(r'[^가-힣]','',s); gram=lambda t,n=12:{t[i:i+n] for i in range(0,len(t)-n)}
def clean(t):
    P=[p.splitlines() for p in t.split('\f')]; cnt=collections.Counter(re.sub(r'[\d\s]','',l) for p in P for l in set(p[:4]+p[-3:]) if l.strip())
    out=[]
    for p in P:
        for i,l in enumerate(p):
            e=i<4 or i>=len(p)-3; key=re.sub(r'[\d\s]','',l)
            if e and (not key or cnt[key]>=3) : continue
            out.append(l)
    t='\n'.join(out); m=[x.start() for x in re.finditer(r'\n\s*[<\[［〈【]?\s*(참\s*고\s*문\s*헌|참\s*고\s*자\s*료|References|REFERENCES|Bibliography)\b[^\n]{0,12}\n',t) if x.start()>len(t)*.5]
    if m: t=t[:m[0]]
    return t.strip()
if __name__=='__main__':
    T={}
    for r in R:
        f=H/'raw'/f"{r['k']}.txt"
        if f.exists(): T[r['k']]=clean(f.read_text()); (H/'src'/f"{r['k']}.md").write_text(T[r['k']])
    G={k:gram(z(t)) for k,t in T.items()}; O={p.stem:gram(z(p.read_text(errors='ignore'))) for d in('sources','new/src') for p in (C/d).glob('*.md')}
    import sys; sys.path[:0]=[str(C/'pair21')]
    import go21 as g
    N={k:gram(z(v if isinstance(v,str) else str(v))) for k,v in g.q.y.N.items()}
    for r in R:
        k=r['k']; 
        if k not in T: print(k,'없음'); continue
        h=len(re.findall('[가-힣]',T[k])); b=lambda S:max(((len(G[k]&v)/max(1,min(len(v),len(G[k]))),n) for n,v in S.items() if n!=k),default=(0,''))
        a,c,d=b(O),b(G),b(N); print(k,len(T[k]),h,*(f'{l}{x[0]:.2f}:{x[1][:16]}' for l,x in(('기존',a),('서로',c),('기출',d)) if x[0]>.02),re.sub(r'\s+',' ',T[k])[:60] if r['n']==0 else '')
