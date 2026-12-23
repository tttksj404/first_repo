import sys,re,glob,json,math,collections
sys.path.insert(0,'jb'); import lib as Lb
from align51 import Z,G
D={}
for f in glob.glob('gn/raw/*.txt')+glob.glob('gn2/raw/*.txt'): D[f]=Z(open(f,errors='ignore').read())
N={x['k']:x['name'] for p in('gn/list.json','gn2/list.json') for x in json.load(open(p))}
R={k:Z(v['text']) for k,v in Lb.LIB.items()}
dg={f:G(t,4) for f,t in D.items()}; df=collections.Counter(g for s in dg.values() for g in s); rf=collections.Counter(g for t in R.values() for g in G(t,4))
w=lambda g: math.log(1+len(D)/(1+df[g]))*math.log(1+len(R)/rf[g])
o=[]
for k,t in R.items():
    q=G(t,4); tot=sum(w(g) for g in q); v=sorted(((sum(w(g) for g in q&s)/tot,f) for f,s in dg.items()),reverse=True); o.append((v[0][0]/v[2][0],v[0][0],k,v[0][1]))
for a in sorted(o,reverse=True)[:22]: print(round(a[0],2),round(a[1],3),a[2],a[3][-9:-4],N.get(a[3].split('/')[-1][:-4],'')[:44],'|',D[a[3]][:44])
