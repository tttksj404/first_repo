"""where75: 기출 지문의 문장마다 원본 논문의 자리(%)와 절을 찾는다(호출 없음)."""
import sys; sys.argv=['x']; sys.path.insert(0,'orig52'); from write55 import *
HD_=re.compile(r'(?:^|\n|\s)((?:[ⅠⅡⅢⅣⅤⅥⅦIVX]{1,4}\s*[.．]|[1-9]\s*[.．]|[가-하]\s*[.．]|제\s*\d\s*[장절])\s*[가-힣‘“][^\n.]{2,28})')
g3=lambda t:{t[i:i+3] for i in range(len(t)-2)}; N=lambda t:re.sub(r'\W','',t)
import math,collections
def trace(k):
    C=chunks(paper(SETS[k])); G=[g3(N(c)) for c in C]; df=collections.Counter(x for g in G for x in g); n=len(C); w=lambda x:math.log((n+1)/(df[x]+.5))
    out=[]; paras=[p for p in re.split(r'\n\s*\n',Lb.LIB[k]['text']) if len(N(p))>40]
    for p in paras:
        for s in [x for x in re.split(r'(?<=[다까]\.)\s*',p) if len(N(x))>12]:
            a=g3(N(s)); W=sum(w(x) for x in a if x in df) + sum(math.log(2*n) for x in a if x not in df)
            sc=sorted(((sum(w(x) for x in a&G[i])/max(W,1e-9),i) for i in range(n)),reverse=True); out.append((paras.index(p)+1,sc[0][0],sc[0][1],sc[1][0],sc[1][1],s))
    return C,out,n
if __name__=='__main__':
    for k in SETS:
        C,o,n=trace(k); by=collections.defaultdict(list)
        for p,s,i,_,_,_ in o: by[p].append(round(100*i/n) if s>=.22 else '-')
        hit=[i for _,s,i,_,_,_ in o if s>=.22]; q=[sum(1 for i in hit if a<=i/n<a+.25) for a in(0,.25,.5,.75)]; inv=sum(b<a for a,b in zip(hit,hit[1:]))
        print(k,'조각',n,'문장',len(o),'찾음',len(hit),'쓴 조각',len(set(hit)),'사분위',q,'되돌아감',inv,'/',max(1,len(hit)-1)); print('   ',' | '.join(f'{p}문단 {v}' for p,v in by.items()))
