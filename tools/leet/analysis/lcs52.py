import sys,re,json,glob,collections; sys.argv=['x']; sys.path.insert(0,'.'); import find52 as F; from align51 import Z
ZT={k:Z(t) for k,t in F.TX.items()}
def blocks(a,b,m=9):
    i=0;o=[]
    while i<len(a)-m:
        if a[i:i+m] in b:
            j=i+m
            while j<len(a) and a[i:j+1] in b: j+=1
            o.append(a[i:j]); i=j
        else: i+=1
    return o
R=[]
for f in glob.glob('orig52/R*.json'):
    k=f[7:-5]
    if k.startswith('R2025'): continue
    for x in json.load(open(f))['top']:
        ab=F.detail(x[1])[1]; ab=ab[ab.find('버튼')+2:] if '버튼' in ab else ab
        b=[c for c in blocks(Z(ab),ZT[k]) if sum(c in t for t in ZT.values())<=(2 if k.startswith('R2024') else 1)]
        if b: R.append((sum(map(len,b)),k,x,b))
R.sort(key=lambda r:-r[0])
for s,k,x,b in R[:34]: print(k[1:],s,x[0],x[2],x[3][:44],x[1],sorted(b,key=len,reverse=True)[:3])
x=[y for y in json.load(open('orig52/R2023_1-3.json'))['top'] if '진솔' in y[3]][0]; s=F.get(F.U2+x[1]); print(x, re.findall(r'citation_(?:author|journal_title)"\s+content="([^"]*)"',s)); a=F.detail(x[1])[1]; print(re.sub(r'[A-Za-z ,.;:\'()-]{80,}',' … ',a)[:1300])
