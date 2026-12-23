import sys,re,glob,collections
sys.path.insert(0,'jb'); import lib as Lb
Z=lambda t:re.sub(r'[^가-힣A-Za-z0-9]','',t)
R={k:Z(v['text']) for k,v in Lb.LIB.items()}
n=9; idx=collections.defaultdict(set)
for k,t in R.items():
    for i in range(len(t)-n+1): idx[t[i:i+n]].add(k)
idx={g:s for g,s in idx.items() if len(s)==1}
F=[f for p in('gn/raw/*.txt','gn/txt/*.txt','gn2/raw/*.txt','gn2/txt/*.txt','new3/src/*','new3/raw/*.txt','sources/*.md') for f in glob.glob(p)]
out=[]
docs={}
for f in F:
    try: docs[f]=Z(open(f,errors='ignore').read())
    except Exception: pass
df=collections.Counter(); hit=collections.defaultdict(set)
for f,t in docs.items():
    for g in {t[i:i+n] for i in range(len(t)-n+1)} & idx.keys(): hit[g].add(f); 
S=collections.defaultdict(int)
for g,fs in hit.items():
    if len(fs)<=3:
        for f in fs: S[(next(iter(idx[g])),f)]+=1
print(len(R),'기출',len(docs),'문서')
for (k,f),c in sorted(S.items(),key=lambda x:-x[1])[:24]: print(k,c,round(c/len(R[k])*100,1),f,re.sub(r'\s+',' ',open(f,errors='ignore').read()[:400]).replace('<<COLUMN 0>>','')[:60])
