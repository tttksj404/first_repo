import os,sys,re,json
k=sys.argv[1]; os.environ['PSGT']='../pair47/psg p47'; sys.argv=['x','../pair47/tpl.json']
from set48 import *; from why37 import bg
src=G2.y.src(k); n=lambda s:re.sub(r'\s','',s); S=[x.strip() for x in re.split(r'(?<=[다까]\.)\s*|\n+',src) if len(x.strip())>15]; P=(H.parent/'pair47/psg'/f'{k}.txt').read_text().split('\n\n')
def lcs(a,b):
    m=0; d=[0]*(len(b)+1)
    for x in a:
        p=0
        for j,y in enumerate(b,1): t=d[j]; d[j]=p+1 if x==y else 0; p=t; m=max(m,d[j])
    return m
print('원문 문장',len(S),'글자',len(n(src)),'지문 글자',len(n(''.join(P)))); I=[]; Lc=[]
for a,p in enumerate(P):
    print(f'== {a+1}문단',len(n(p)))
    for s in re.split(r'(?<=[다까]\.)\s*',p):
        if len(s)<8: continue
        B=bg(n(s)); o=sorted(range(len(S)),key=lambda i:-len(B&bg(n(S[i])))/len(B))[:2]; i=o[0]; c=len(B&bg(n(S[i])))/len(B); l=lcs(n(s),n(S[i])); I.append(i); Lc.append(l/len(n(s))); print(f'{s[:46]} → {round(100*o[0]/len(S))}%/{round(100*o[1]/len(S))}% 자리, 겹침 {c:.2f}, 그대로 이어진 글자 {l}/{len(n(s))}')
print('순서대로인 비율',round(st.mean(b>=a for a,b in zip(I,I[1:])),2),'연속 일치 평균',round(st.mean(Lc),2))
