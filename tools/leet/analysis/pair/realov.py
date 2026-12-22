"""기출이 자기 원문 논문의 문장을 얼마나 살렸는지, v10과 같은 자로 잰다."""
import sys,re,json,statistics as st
from pathlib import Path
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair6')]; import duel
Zs=lambda x:re.sub(r'[^가-힣A-Za-z0-9]','',x); S=lambda t:[x.strip() for x in re.split(r'(?<=[다까]\.)\s*',re.sub(r'\n+',' ',t)) if len(x)>8]
N={p.stem:duel.norm(p.read_text()) for p in (C/'pair9/real').glob('*.txt')}
O=json.loads((C/'ocr/real_ocr.json').read_text()); O=O if isinstance(O,dict) else {}
for k,v in O.items():
    v=v if isinstance(v,str) else (v.get('text') if isinstance(v,dict) else None)
    if v: N.setdefault(k if k[0]=='R' else 'R'+k,v)
def m(t,s):
    s=Zs(s); G={s[i:i+7] for i in range(len(s)-6)}; z=Zs(t); a=st.mean(z[i:i+7] in G for i in range(len(z)-6)); r=[]
    for x in S(t): w=Zs(x); r.append(st.mean(w[i:i+7] in G for i in range(max(1,len(w)-6))))
    return a,st.mean(x>=.4 for x in r),st.mean(x<.05 for x in r)
R=[]; no=[]
for f in sorted((C/'trace').glob('*_source.md')):
    k=f.name[:-10]; s=f.read_text(); h=len(re.findall('[가-힣]',s))/max(1,len(Zs(s)))
    if k not in N: no.append((k,len(s))); continue
    a=m(N[k],s); R.append((k,len(s),round(h,2),*(round(x,2) for x in a)))
print('지문 본문 없음',no); [print(*r) for r in sorted(R,key=lambda r:-r[1])]
X=[r[3:] for r in R if r[1]>8000 and r[2]>.5]; print('긴 한국어 원문 기출',len(X),[round(st.mean(c),2) for c in zip(*X)] if X else '')
