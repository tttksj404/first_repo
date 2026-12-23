"""dens49: 개념을 얼마나 풀어 쓰는가. 기출과 우리 지문을 같은 셈으로 비교(호출 없음)."""
import os,sys,re,json,random,statistics as st,collections as C
from pathlib import Path
sys.argv=['x']; sys.path.insert(0,'../jb')
import lib as Lb
J=r'(으로써|으로서|에서는|에게는|이라는|으로는|에서|에게|으로|라는|이나|까지|부터|처럼|보다|하는|하여|한다|했다|하고|되는|된다|되어|적인|이다|은|는|이|가|을|를|의|에|와|과|도|로|만|인|적|들)$'
def stem(w):
    w=re.sub(r'[^가-힣]','',w)
    for _ in range(2):
        v=re.sub(J,'',w)
        if len(v)>=2: w=v
    return w
def f(t):
    P=[p for p in re.split(r'\n\s*\n|\n',t) if len(p)>30]; S=[s for s in re.split(r'(?<=[다까요]\.)\s*|(?<=\?)\s*',' '.join(P)) if len(s)>5]; w=[stem(x) for x in t.split()]; w=[x for x in w if len(x)>=2][:330]; c=C.Counter(w); n=len(re.sub(r'\s','',t)); seen=set(); nw=[]
    for s in S:
        q={stem(x) for x in s.split()}; q={x for x in q if len(x)>=2}; nw.append(len(q-seen)/max(1,len(q))); seen|=q
    pl=[len(re.sub(r'\s','',p)) for p in P]
    return dict(한번만나온낱말=100*sum(1 for x in c if c[x]==1)/len(w),세번이상되풀이=100*sum(v for v in c.values() if v>=3)/len(w),뒤쪽새낱말=100*st.mean(nw[len(nw)//2:]),예시=1000*len(re.findall('예를 들|가령|이를테면|예컨대',t))/n,풀이=1000*len(re.findall('다시 말해|곧 |즉 |즉,|란 |뜻한다|말한다|가리킨다|의미한다',t))/n,물음=1000*t.count('?')/n,문단수=len(pl),최장문단비=100*max(pl)/sum(pl),문장길이=st.mean(len(re.sub(r'\s','',s)) for s in S),적의=1000*len(re.findall('적 |적인 |적으로|성을|성의|화하|화되',t))/n)
R=[(k,f(v['text'])) for k,v in Lb.LIB.items() if str(v['year'])[:4]>='2018' and len(v['text'])>1000]
H=Path('..'); O=[(p.stem,f(p.read_text())) for p in sorted((H/'pair32/psg').glob('*.txt'))]+[(p.stem+'새',f(p.read_text())) for p in (H/'pair47/psg').glob('h[24][43].txt')]
r=random.Random(1)
for a in R[0][1]:
    x=[v[a] for _,v in R]; y=[v[a] for _,v in O]; d=st.mean(y)-st.mean(x); z=x+y; n=0
    for _ in range(3000): r.shuffle(z); n+=abs(st.mean(z[:len(y)])-st.mean(z[len(y):]))>=abs(d)
    print(f'{a}: 기출 {st.mean(x):.1f} (표준편차 {st.pstdev(x):.1f}) 우리 {st.mean(y):.1f} h38 {dict(O)["h38"][a]:.1f} p={n/3000:.3f}')
print(len(R),len(O))
