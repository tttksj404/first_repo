"""leak64: 지문을 안 보여 주고 풀린 확률과, 보여 준 확률을 기출과 내 세트에서 견준다(Haiku만)."""
import sys; exec(open('diag60.py').read().split("tag=lambda")[0])
KEY={'r26':[4,1,2],'r17':[1,1,2]}; FX=[('의견이 었다','의견이었다'),('선호 하였다','선호하였다'),('실현 하려','실현하려'),('국민 주권을','국민주권을'),('입헌군주제 와는','입헌군주제와는'),('쟁취 하고자','쟁취하고자')]
def cl(s):
    for a,b in FX: s=s.replace(a,b)
    return s
def run(z):
    n,see,j=z; x=json.load(open(HD/f'{n}.json')); p=(HD/f'{n}.txt').read_text().strip() if see else '(지문은 주어지지 않았다. 문항과 선지만 보고 짐작한다.)'
    q='\n\n'.join(f"{i}. {q['stem']}\n{q['bogi']}\n"+'\n'.join(f'({k}) {cl(c)}' for k,c in enumerate(q['choices'],1)) for i,q in enumerate(x['questions'],1)); K_=KEY.get(n) or [q['answer'] for q in x['questions']]
    try: y=lab.extract_obj(lab.run_coder('시험 문항에 답한다. 선지마다 정답일 확률을 0~100으로 적는다. 문항마다 합은 100이다. 도구를 쓰지 않는다. JSON만: {"p":[[5개],[5개],[5개]]}\n\n'+p+'\n\n'+q,'claude-haiku-5-5',lite=True,effort='low',once=True))['p']; return [num(y[i][K_[i]-1]) for i in range(3)]
    except Exception: return None
W=[(n,see,j) for n in ('r26','r17','f62_k26','h63_k26','f59_k26_다','m26') for see in(0,1) for j in range(8)]
with ThreadPoolExecutor(16) as e: R=list(e.map(run,W))
d=collections.defaultdict(list); [d[w[0],w[1]].append(r) for w,r in zip(W,R) if r]
for k,v in d.items(): m=[round(st.mean(x[i] for x in v)) for i in range(3)]; print(k[0],'지문 있음' if k[1] else '지문 없음',m,round(st.mean(m)),len(v),'회')
print(round(time.time()-t0),'초')
