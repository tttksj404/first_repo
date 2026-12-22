"""생각의 양(effort)을 줄여도 지문 품질이 같은가. 같은 논문·같은 프롬프트, 기본값 초고(pair15 E0~E2)와 견준다."""
import sys,re,json,statistics as st,random,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair15')]; import go15 as m
from leet_option_profile import run_coder
q=m.q; D=[107,108,111,125,143,156,203,209,217]; PR={d:m.k13.prompts(d)['W']+m.EXC for d in D}; L=['low','medium']
def w(a):
    d,e=a; o=H/'psg'/f'{d}_{e}.txt'
    for _ in range(2):
        if o.exists(): break
        x=re.findall(r'<passage>(.*?)</passage>',run_coder(PR[d],q.M,lite=True,effort=e),re.S)
        if x and 1100<m.n(x[-1])<2000: o.write_text(x[-1].strip())
    if not o.exists(): return d,e,None
    t=o.read_text(); return d,e,(q.pm.score(f'{d}_{e}',t,q.M,H/'sel'),m.ov(t,q.SRC(d)),m.n(t))
with ThreadPoolExecutor(9) as ex: Z=list(ex.map(w,[(d,e) for d in D for e in L]))
R={(d,e):v for d,e,v in Z if v}; B={}
for _ in range(40):
    F=[f for d in D for i in range(3) for j in range(3) for f in [C/f'pair15/sel/{d}_E{i}_v{j}.json']]
    if all(f.exists() for f in F): break
    time.sleep(6)
for d in D:
    v=[st.mean(float(json.loads((C/f'pair15/sel/{d}_E{i}_v{j}.json').read_text())['p_real']) for j in range(3)) for i in range(3) if (C/f'pair15/sel/{d}_E{i}_v2.json').exists()]
    if v: B[d]=(st.mean(v),st.mean(m.ov((C/f'pair15/psg/{d}_E{i}.txt').read_text(),q.SRC(d)) for i in range(3)))
r=random.Random(1); print('기본값 초고 평균',round(st.mean(b[0] for b in B.values()),1),'겹침',round(st.mean(b[1] for b in B.values()),2))
for e in L:
    X=[d for d in D if (d,e) in R and d in B]; z=[R[d,e][0]-B[d][0] for d in X]; bb=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(3000)); print(e,len(X),'점수',round(st.mean(R[d,e][0] for d in X),1),'기본값과 차이',round(st.mean(z),1),(round(bb[75],1),round(bb[2925],1)),'겹침',round(st.mean(R[d,e][1] for d in X),2),'글자',round(st.mean(R[d,e][2] for d in X)))
U=[json.loads(l) for l in open(Path.home()/'.cache/leet_usage.jsonl')]
for e in L: u=[x for x in U if x['job']=='eff' and x['effort']==e]; print(e,'호출',len(u),'출력',round(st.mean(x['out'] for x in u)),'생각',round(st.mean(x['think'] or 0 for x in u)),'$',round(st.mean(x['usd'] for x in u),3))
