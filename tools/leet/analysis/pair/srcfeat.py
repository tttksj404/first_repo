"""어떤 논문이 잘 안 되는가: 원문 특징과 들킨 비율(한국어 40편, 탐색용)."""
import json,glob,re,random,statistics as st
from pathlib import Path
C=Path.home()/'.cache/leet_work'; D=[]
def F(t):
    n=len(t); s=[x for x in re.split(r'(?<=[다까]\.)\s+',t) if len(x)>10]; k=len(re.findall('[가-힣]',t)) or 1; c=lambda p:len(re.findall(p,t))/k*1000
    return {'길이':n,'문장 길이':st.median(map(len,s)) if s else 0,'숫자':c(r'\d+'),'로마자':c('[A-Za-z]+'),'한자':c('[一-龥]+'),'각주·인용':c(r'\(\d{4}|\d{4}\)|쪽|pp?\.'),'그러나·반면':c('그러나|반면|하지만|이에 비해'),'비판·반론':c('비판|반론|반박|한계|문제점'),'왜냐·때문·따라서':c('때문|따라서|그러므로|왜냐'),'견해·이론':c('이론|견해|입장|관점|주장'),'본고·연구':c('본고|본 연구|이 글|선행연구|연구자')}
for p,v in(('pair16','G'),('hold','H')):
    for f in glob.glob(str(C/p/f'psg/*_{v}.txt')):
        k=Path(f).stem[:-2]; h=[json.load(open(x))['hit'] for x in glob.glob(str(C/p/f'duel/{k}_{v}__*.json'))]
        g=glob.glob(str(C/'sources'/(f'Day{k}_*.md' if k.isdigit() else f'*{k[1:]}*.md')))
        for q in json.loads((C/'hold/pick.json').read_text()):
            if q['id']==k and v=='H': g=[q['path']]
        if h and g: D.append((v,k,st.mean(h),F(Path(g[0]).read_text(errors='ignore'))))
print('논문',len(D)); r=random.Random(0)
for x in D[0][3]:
    o=[x]
    for v in('GH','H','G'):
        z=[(d[3][x],d[2]) for d in D if d[0] in v]
        if len(z)<5 or len({a for a,_ in z})<3: continue
        B=[]
        for _ in range(600):
            b=r.choices(z,k=len(z))
            if len({i for i,_ in b})>1 and len({i for _,i in b})>1: B.append(st.correlation(*zip(*b)))
        B.sort(); o+=[v,round(st.correlation(*zip(*z)),2),(round(B[len(B)//40],2),round(B[-len(B)//40],2))]
    print(*o)
