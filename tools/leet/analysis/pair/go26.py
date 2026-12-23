import sys,json,random,re,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.argv=['x']; sys.path[:0]=[str(C/'pair25')]
import go25 as a, go23 as b
v=a.v; MD='claude-opus-5-5'; FO='71 73 78 83 85 87 130 140 155'.split(); L=Path.home()/'.cache/leet_make11'
field=lambda k:b.g.FL[k]
hum=['g01_0','g05_0','g07_0','g13_0','g18_0','g19_0','g03_0']; soc=['g17_0','g00_0','g12_0','g06_0','g22_0']; law=['g09_0','g11_0','g16_0','g21_0']
def donor(k):
    f=field(k); r=random.Random(f'26{k}'); o=[]
    P=a.SCI if f=='science' else {'humanities':hum,'art':hum,'society':soc,'law':law}[f]
    for d in r.sample(P,2):
        t=a.ssrc(d) if f=='science' else (C/'gn/src'/f'{d}.md').read_text(); s=re.sub(r'\s*\n\s*',' ',t); i=int(len(s)*.35); o.append(s[i:i+3000])
    return o
def base(k):
    for w in (L/f'p22_{k}',L/f'p21_{k}'):
        if (w/'translation.txt').exists(): return (w/'translation.txt').read_text()
def old(k): 
    w=next(w for w in (L/f'p22_{k}',L/f'p21_{k}') if (w/'draft2_v2.json').exists()); return [st.mean(json.loads((w/f'draft{i}_v{j}.json').read_text())['p_real'] for j in range(3)) for i in range(3)]
def work(k):
    W=H/'js'/k; W.mkdir(exist_ok=True); D=donor(k); p=v.draft_prompt(base(k),field(k))+'\n\n[문장 재료]\n아래는 같은 분야의 한국 학자가 한국어로 쓴 논문의 일부다. 내용과 사례는 쓰지 않는다. 문장이 이어지는 방식, 서술어, 연결 표현, 개념을 소개하고 되받는 말투를 빌려, 원문의 내용을 이 학자가 처음부터 한국어로 쓴 것처럼 적는다. 번역한 바탕글의 문장 구조는 따르지 않는다.\n\n'+'\n\n---\n\n'.join(D)
    one=lambda i:v.text_call(W/f'draft{i}.txt','passage',1100,p,MD,effort='medium')
    T=[one(0)]
    with ThreadPoolExecutor(2) as e: T+=e.map(one,(1,2))
    S=[v.v10.score(f'draft{i}',T[i],MD,W) for i in range(3)]; z=lambda s:re.sub(r'[^가-힣]','',s); g=z(' '.join(D)); lk=max(sum(z(t)[i:i+12] in g for i in range(len(z(t))-11)) for t in T); return k,[round(x) for x in old(k)],[round(x) for x in S],lk
if __name__=='__main__':
    t0=time.time(); R=[]
    with ThreadPoolExecutor(9) as e:
        for x in e.map(work,FO): print(*x,flush=True); R.append(x)
    print('최고점 평균',round(st.mean(max(x[1]) for x in R),1),'→',round(st.mean(max(x[2]) for x in R),1),'전체 평균',round(st.mean(sum((x[1] for x in R),[])),1),'→',round(st.mean(sum((x[2] for x in R),[])),1),'84점 이상',sum(max(x[2])>=84 for x in R),'/ 9 DONE',round((time.time()-t0)/60,1),'분')
