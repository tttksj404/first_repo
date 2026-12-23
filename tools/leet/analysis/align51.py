"""기출 문장마다 원본 논문에서 가장 가까운 문장을 찾아 자리·겹침을 잰다."""
import sys,re; sys.path.insert(0,'jb'); import lib as Lb
Z=lambda t:re.sub(r'[^가-힣A-Za-z0-9]','',t); G=lambda t,n=3:{t[i:i+n] for i in range(len(t)-n+1)}
def S(t): return [s.strip() for s in re.split(r'(?<=[다까요]\.)\s*|(?<=[.?!])\s+',re.sub(r'\s+',' ',t)) if len(Z(s))>12]
def lcs(a,b):
    m=0;p=[0]*(len(b)+1)
    for x in a:
        c=[0]*(len(b)+1)
        for j,y in enumerate(b):
            if x==y: c[j+1]=p[j]+1; m=max(m,c[j+1])
        p=c
    return m
def align(text,src):
    so=S(src); g=[G(Z(s)) for s in so]; L=len(so); r=[]
    for pi,p in enumerate([p for p in text.split('\n') if len(p)>20]):
        for s in S(p):
            q=G(Z(s)); best=sorted(range(L),key=lambda i:-len(q&g[i])/max(1,len(q)))[:3]; i=best[0]
            r.append((pi+1,s,round(len(q&g[i])/max(1,len(q)),2),round(i/L*100),lcs(Z(s),Z(so[i])),so[i]))
    return r,L
if __name__=='__main__':
    for k,f in(('R2021_7-9','gn/txt/g06_0.txt'),('R2019_4-6','gn/txt/g02_0.txt'),('R2020_1-3','gn/txt/g21_0.txt'),('R2022_4-6','gn/raw/g20_0.txt')):
        t=Lb.LIB[k]['text']; r,L=align(t,open(f,errors='ignore').read()); print('##',k,'원문 문장',L,'지문 문장',len(r),'글자',len(Z(t)))
        P={}
        for x in r: P.setdefault(x[0],[]).append(x)
        for p,v in P.items(): print(p,'문단 자리%:',[x[3] for x in v],'겹침:',[x[2] for x in v],'최장연속:',[x[4] for x in v])
