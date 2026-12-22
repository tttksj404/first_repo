import sys,json,re,random,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair14')]
import go14 as q
from duel import norm
from leet_option_profile import run_coder
K=['ref','promise','label','grammar']
P='''아래 지문을 처음부터 한 문장씩 읽으며, 이음새가 실제로 어긋난 곳만 찾는다. 내용의 타당성, 난도, 문체 취향은 보지 않는다. 앞뒤를 다시 읽어 뜻이 통하면 넣지 않는다.
- ref: '그 해답', '이러한 구분', '앞의 견해'처럼 가리키는 말의 대상이 지문 안에 없거나 엉뚱한 것을 가리킴. 앞에 나온 적 없는 것을 이미 나온 것처럼 말함.
- promise: 앞에서 둘 또는 셋을 다루겠다고 하거나 나누어 놓고 그 일부를 끝까지 다루지 않음.
- label: 기호, 번호, 표지, 사례의 이름이 건너뛰거나 정의 없이 나옴.
- grammar: 주어와 서술어가 맞지 않거나 필요한 문장 성분이 빠져 문장이 성립하지 않음.
각 항목은 {"quote":"지문 그대로 30자 이내","why":"한 줄"}이다. 없으면 빈 배열이다.
JSON만 낸다: {"ref":[],"promise":[],"label":[],"grammar":[]}

[지문]
'''
def clean(k,t):   # 본문에 섞인 도표 글자를 지운다
    if k=='R2023_19-21': t=re.sub(r'\s*무질서로 인한 사회적 비용 사적 질서 민사소송.*?(?=[가-힣 ,]*[다]\.|\n|$)','',t,flags=re.S)
    return t
def look(n,t):
    f=H/'js'/f'{n}.json'
    for _ in range(3):
        if f.exists(): break
        x=q.pm.extract_obj(run_coder(P+t,q.M,lite=True,once=True))
        if x and all(isinstance(x.get(k),list) for k in K): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.loads(f.read_text()) if f.exists() else None
if __name__=='__main__':
    S={'기출':dict(q.y.N),'G':{f'G_{f.stem[:-2]}':norm(f.read_text()) for f in (C/'pair16/psg').glob('*_G.txt')},'H':{f'H_{f.stem[:-2]}':norm(f.read_text()) for f in (C/'hold/psg').glob('*_H.txt')}}
    J=[(s,k,t) for s,X in S.items() for k,t in X.items()]; random.Random(7).shuffle(J)
    with ThreadPoolExecutor(16) as e: R=list(e.map(lambda j:(j[0],j[1],look(j[1],j[2])),J))
    N={s:[x for a,k,x in R if a==s and x] for s in S}; N['생성']=N['G']+N['H']; r=random.Random(0); print({s:len(v) for s,v in N.items()},'누락',sum(x is None for *_,x in R))
    for k in K+['합']:
        c=lambda x:len(x[k]) if k!='합' else sum(len(x[i]) for i in K); au=lambda a,b:st.mean((c(x)>c(y))+.5*(c(x)==c(y)) for x in a for y in b); B=sorted(au(r.choices(N['생성'],k=28),r.choices(N['기출'],k=36)) for _ in range(500))
        print(k,{s:round(st.mean(map(c,v)),2) for s,v in N.items()},'AUC',round(au(N['생성'],N['기출']),2),(round(B[12],2),round(B[487],2)),'***' if B[12]>.5 else '')
    h={f'H_{f.stem.split("_")[0]}':0 for f in (C/'hold/duel').glob('*')}
    for s,k,x in R:
        if s=='H' and x: print(k,*[f'{i}:{y.get("quote","")[:28]}' for i in K for y in x[i]][:4],sep=' | ')
