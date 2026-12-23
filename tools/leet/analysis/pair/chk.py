import json,glob,re,math,random,collections,statistics as st
from pathlib import Path
src=open('/Users/tttksj/.cache/leet_work/tok/bt.py').read().split("print('기출끼리")[0].replace("('hold','H')","('hold','H'),").replace("s=fit(X)","""
for f in glob.glob(str(C/'pair24/duel/*.json')): a,k=Path(f).stem.split('__'); X.append((f'P:{a}',k,1-json.load(open(f))['hit'],'P'))
s=fit(X)""")
exec(src); print('기출끼리',round(exp_hit(s,real),3))
for v in 'EGHP':
    ks=[k for k in s if k.startswith(v+':')]
    if not ks: continue
    r=random.Random(1); h={k:exp_hit(s,[k]) for k in ks}; w=list(h.values()); B=sorted(st.mean(r.choices(w,k=len(w))) for _ in range(3000)); print(v,len(ks),'세기 보정',round(st.mean(w),3),round(B[75],2),round(B[2925],2),'상대 세기',round(st.mean(s[b] for a,b,y,q in X if q==v)-m,2))
F=[Path(f) for f in glob.glob('pair24/duel/*.json')]; print(list(json.load(open(F[0])).items())[:8].__str__()[:900])
d=[(f.stem,json.load(open(f))) for f in F]; print('2027 상대',st.mean(z['hit'] for n,z in d if '2027' in n),'그 외',st.mean(z['hit'] for n,z in d if '2027' not in n))
import sys; sys.argv=['x']; sys.path[:0]=['pair24']; import go24 as g
z=lambda s:re.sub('[^가-힣]','',s); gr=lambda t,n:{t[i:i+n] for i in range(len(t)-n)}
N={k:gr(z(t),10) for k,t in g.q.y.N.items()}
for k in g.FL:
    p=g.H/'psg'/f'{k}.txt'
    if p.exists(): t=z(p.read_text()); a=gr(t,10); sr=gr(z((g.C/'gn/src'/f'{k}.md').read_text()),10); b=max((len(a&v),n) for n,v in N.items()); print(k,'글자',len(p.read_text()),'기출겹침',b,'원문겹침',round(len(a&sr)/len(a),2))
