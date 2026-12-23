"""logic35: 어려운 문항이 왜 어려운지 출처를 가리고 분류한다."""
import sys; sys.argv=['x','../pair32/psg','p32']
from kill25 import *
P35='''아래는 언어이해 시험 한 세트다. %d번째 문항만 보고 그 성격을 분류한다. 정답은 %s번이고, 수험생이 가장 많이 끌린 오답은 %s번이다.

- where: 정답을 가르는 곳. "중심"(글의 중심 대립, 전환, 논지, 핵심 개념들의 관계) 또는 "세부"(그것과 떨어진 주변 문장의 정보)
- links: 정답을 정하려면 함께 보아야 하는, 서로 떨어진 대목의 수(1, 2, 3)
- decoy: 그 오답에 끌리는 까닭. "중심오해"(글이 하려는 말이나 핵심 구분을 놓침), "대목오독"(문장 하나의 낱말이나 조건을 놓침), "표현다툼"(선지의 말이 모호해 맞는지 다투게 됨) 가운데 하나
- transfer: 지문에 없던 경우, 자료, 입장에 옮겨 보아야 하면 1, 아니면 0
- dispute: 정답에 다툼의 여지가 있는 정도(1 없음 ~ 5 큼)
도구를 쓰지 않는다. JSON만 낸다: {"where":"","links":1,"decoy":"","transfer":0,"dispute":1}

%s'''
def setR(z):
    s=L.SET[z]; return '\n\n'.join(s['para'])+'\n\n'+'\n\n'.join(f"{i+1}. {q['stem']}\n"+(f"<보기>\n{q['box']}\n" if q['box'] else '')+'\n'.join('①②③④⑤'[c]+' '+t for c,t in enumerate(q['ch'])) for i,q in enumerate(s['items']))
J=[]
for z,v in json.load(open('kill.json')).items():
    for i,x in enumerate(v):
        if x<=50:
            m=pull(z,i); a=KL.ky(z)[i]; J.append(('R',z,i,a,max((c for c in range(5) if c+1!=a),key=lambda c:m[c])+1,setR(z)))
for f in sorted((H/'sets9').glob('*.txt')):
    k=f.stem; Q=json.load(open(H/'q'/f"{k}_{'K91' if k in('p32_h06','p32_h60') else 'K81'}.json"))['questions']; P=[json.load(open(p))['p'] for p in (H/'re').glob(f'{k}_*.json')]
    for i,q in enumerate(Q):
        m=[st.mean(num(p[i][c]) for p in P) for c in range(5)]; a=int(cv(q['answer']))
        if m[a-1]<=50: J.append(('O',k,i,a,max((c for c in range(5) if c+1!=a),key=lambda c:m[c])+1,f.read_text()))
(H/'lg').mkdir(exist_ok=True)
def go(t):
    (s,k,i,a,d,x),j=t; p=H/'lg'/f'{k}_{i}_{j}.json'
    for _ in range(2):
        if p.exists(): return s,k,i,json.load(open(p))
        try: y=lab.extract_obj(lab.run_coder(P35%(i+1,a,d,x),M,lite=True,effort='low',once=True)); assert y['where'] in('중심','세부') and y['decoy'] in('중심오해','대목오독','표현다툼'); p.write_text(json.dumps(y,ensure_ascii=False))
        except Exception as e: print('다시',k,i,type(e).__name__,str(e)[:80],flush=True)
    return s,k,i,None
if __name__=='__main__':
    t0=time.time(); print('기출',sum(t[0]=='R' for t in J),'우리',sum(t[0]=='O' for t in J),flush=True)
    with ThreadPoolExecutor(12) as e: R=[r for r in e.map(go,[(t,j) for t in J for j in range(2)])]
    for s,n in(('R','기출'),('O','우리')):
        v=[r[3] for r in R if r[0]==s and r[3]]; N=len(v); D=collections.Counter(y['decoy'] for y in v)
        print(n,N,'중심',round(100*sum(y['where']=='중심' for y in v)/N),'| 두 대목 이상',round(100*sum(int(y['links'])>1 for y in v)/N),'| 오답',{a:round(100*b/N) for a,b in D.items()},'| 옮김',round(100*sum(int(y['transfer']) for y in v)/N),'| 다툼',round(st.mean(float(y['dispute']) for y in v),2))
    g=collections.defaultdict(list); [g[r[:3]].append(r[3]) for r in R if r[3]]; print('두 판정 일치 where',round(st.mean(a[0]['where']==a[1]['where'] for a in g.values() if len(a)==2),2)); print([(k[1][4:],k[2]+1,[(y['where'],y['decoy'],y['dispute']) for y in v]) for k,v in g.items() if k[0]=='O'])
    print('DONE',round((time.time()-t0)/60,1),'분')
