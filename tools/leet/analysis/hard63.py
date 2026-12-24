import sys; s_=open('fix62.py').read(); exec(open('diag60.py').read().split("tag=lambda")[0]); exec(s_[s_.index('def go('):s_.index('with ThreadPoolExecutor(3) as e: R=')])
Q=json.load(open(HD/'f62_k26.json'))['questions']; p=(HD/'f62_k26.txt').read_text().strip(); f=HD/'h63.raw.json'
RU='''너는 LEET 언어이해 출제위원이다. 지문은 정해졌다. %s 서로 다른 안 다섯 개를 낸다. 도구를 쓰지 않는다. 안마다 정답 1개와 다른 후보 8개를 쓴다(정답이 틀린 진술이면 후보는 모두 맞는 진술, 정답이 맞는 진술이면 후보는 모두 틀린 진술).
- 정답은 지문의 떨어진 두세 곳을 이어야만 확정되고, 지문에 쓰인 낱말을 되도록 쓰지 않아 얼핏 맞는지 알기 어렵다.
- 틀린 진술은 대부분이 지문과 맞고 한 군데만 어긋난다. 한 대상에는 맞지만 다른 대상에는 맞지 않는 말, 둘 다에 맞는데 한쪽만 그렇다고 한 말, 지문에 나온 일의 까닭이나 앞뒤 시기나 주체를 바꾼 말처럼, 두 곳을 다 확인해야 걸러진다. 지문 한 문장을 그대로 뒤집지 않는다. 틀렸음은 지문으로 확정된다.
- 선지는 25~45자, 판단 하나. 숫자, 꾸민 말, 비유를 쓰지 않는다. 다른 문항과 묻는 곳이 겹치지 않는다.

<지문>
'''+p+'''
</지문>
<함께 실릴 다른 문항>
%s
</함께 실릴 다른 문항>
JSON 하나로만: {"items":[{"stem":"","answer_text":"","others":["8개"],"why":"지문 근거"}]}'''
def wr(i):
    t={0:'1번 문항으로, 지문 전체에서 일치하는 것 또는 일치하지 않는 것을 묻는',2:'3번 문항으로, 지문에 이미 달린 ㉠과 ㉡에 관한 설명을 묻는'}[i]
    return lab.extract_obj(lab.run_coder(RU%(t,json.dumps([Q[j] for j in range(3) if j!=i],ensure_ascii=False)),'claude-opus-5-5',lite=True,effort='high',once=True))['items']
if not f.exists():
    with ThreadPoolExecutor(2) as e: a,b=e.map(wr,(0,2))
    json.dump({'0':a,'2':b},open(f,'w'),ensure_ascii=False,indent=1)
Y=json.load(open(f))
def one(z):
    i,k=z; q=Y[str(i)][k]; w=attract(p,q['stem'],[q['answer_text']]+q['others']); r=random.Random(f'{i}{k}'); t=sorted(q['others'],key=lambda o:-w[o])[:4]; r.shuffle(t); a={0:4,2:2}[i]; t.insert(a,q['answer_text']); it=dict(stem=q['stem'],bogi='',choices=t,answer=a+1); qs=[it if j==i else Q[j] for j in range(3)]; N=f'h63_{i}{k}'; lab.PSG[N]=p; T=text(N,{'marks':[],'questions':qs})
    def hq(j):
        try: return num(lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True))['p'][i][a])
        except Exception: return None
    with ThreadPoolExecutor(5) as e: d=[x for x in e.map(hq,range(8)) if x is not None]
    return i,k,round(st.mean(d)),it,T
with ThreadPoolExecutor(5) as e: C=list(e.map(one,[(i,k) for i in (0,2) for k in range(len(Y[str(i)]))]))
print({i:[c[2] for c in C if c[0]==i] for i in (0,2)},flush=True); B=Q[:]
for i in (0,2):
    for c in sorted((c for c in C if c[0]==i),key=lambda c:c[2])[:3]:
        N=f'h63_{i}{c[1]}'
        with ThreadPoolExecutor(2) as e: s=[v and v['answers'][i] for v in e.map(lambda j:h.solve(f'{N}_H',c[4],M,j,ef='medium'),range(2))]
        print(i,c[1],c[2],s,c[3]['answer'],flush=True)
        if s==[c[3]['answer']]*2: B[i]=c[3]; break
json.dump({'marks':[],'questions':B},open(HD/'h63_k26.json','w'),ensure_ascii=False); (HD/'h63_k26.txt').write_text(p+'\n'); go('h63c',B,(1,2))
for q in B: print(q['stem'],q['answer'],q['choices'])
print(round(time.time()-t0),'초')
