"""기출이 논문의 어느 조각을 썼는지 표시한다(LLM 없음). 조각은 약 500자."""
import sys,re,json,collections; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); sys.path.insert(0,'.'); import find52 as F; from align51 import Z,G,S
SETS={'R2021_7-9':['gn/txt/g06_0.txt'],'R2019_4-6':['gn/txt/g02_0.txt'],'R2020_1-3':['gn/txt/g21_0.txt'],
 'R2026_28-30':['orig52/full/FI002282365.txt'],'R2021_13-15':['orig52/full/FI002088647.txt'],'R2017_33-35':['orig52/full/FI001992173.txt','orig52/full/FI001995051.txt'],'R2027_7-9':['orig52/full/FI002066350.txt']}
def paper(fs):
    s='\n'.join(open(f,errors='ignore').read() for f in fs)
    i=[m.start() for m in re.finditer(r'참\s*고\s*문\s*헌|<\s*국문\s*초록|\[국문초록|ABSTRACT|Abstract',s) if m.start()>len(s)*.6]
    return re.sub(r'\s+',' ',s) if len(fs)>1 or not i else re.sub(r'\s+',' ',s[:i[0]])
def chunks(s,n=500):
    o=[];c=''
    for x in S(s):
        c+=' '+x
        if len(Z(c))>=n: o.append(c.strip()); c=''
    return o+([c.strip()] if len(c)>80 else [])
def gold(k):
    C=chunks(paper(SETS[k])); g=[G(Z(c)) for c in C]; df=collections.Counter(t for a in g for t in a); r=[]
    import math; N=len(C); w=lambda t:math.log(1+N/df[t]) if t in df else 0
    for s in S(F.TX[k]):
        q=G(Z(s)); sc=sorted(((sum(w(t) for t in q&a)/sum(math.log(1+N/max(1,df.get(t,1))) for t in q),i) for i,a in enumerate(g)),reverse=True)
        r.append((sc[0][1],round(sc[0][0],2),round(sc[1][0],2),s))
    return C,r
if __name__=='__main__':
    for k in SETS:
        C,r=gold(k); A=[x for x in r if x[1]>=.22]; u=sorted({x[0] for x in A}); print('##',k,'조각',len(C),'지문문장',len(r),'짝지은 문장',len(A),'쓴 조각',len(u),f'{len(u)/len(C):.0%}'); print('   ',' '.join(f"{x[0]}{'' if x[1]>=.22 else '?'}" for x in r))
