import sys; exec(open('diag60.py').read().split("tag=lambda")[0]); n0='f59_k26_다'; x0=json.load(open(HD/f'{n0}.json')); p=(HD/f'{n0}.txt').read_text().strip(); Q0=x0['questions']
f=HD/'f62.raw.json'
if not f.exists():
    y=lab.extract_obj(lab.run_coder('''너는 LEET 언어이해 출제위원이다. 지문과 1번, 3번은 정해졌다. 2번 문항을 서로 다른 세 안으로 내고, 3번의 첫 선지를 대신할 틀린 선지 4개를 쓴다. 도구를 쓰지 않는다.
2번: 한 인물의 말을 되묻지 않는다. 지문에 나온 여러 인물이나 문서의 입장을 견주거나, 떨어진 두세 문단을 이어야 나오는 추론을 묻는다. 세 안은 발문과 묻는 곳이 다르고, 적어도 한 안은 적절하지 않은 것을 묻는다. 다섯 선지가 같은 말로 시작하지 않는다. 안마다 정답 1개와 다른 후보 8개(정답이 틀린 진술이면 후보는 모두 맞는 진술, 정답이 맞는 진술이면 후보는 모두 틀린 진술)를 쓴다.
모든 선지: 25~45자, 판단 하나. 지문 한 문장을 옮기거나 그대로 뒤집은 것은 안 된다. 틀린 진술은 두 곳을 견줘야 틀렸음이 드러나되 지문으로 확정된다. 숫자, 꾸민 말, 비유를 쓰지 않는다. 1번, 3번과 묻는 곳이 겹치지 않는다.
3번을 대신할 선지: ㉠과 ㉡ 둘을 함께 견줘야 걸러지는 틀린 진술.

<지문>
'''+p+'\n</지문>\n<1번, 3번>\n'+json.dumps([Q0[0],Q0[2]],ensure_ascii=False)+'\n</1번, 3번>\nJSON 하나로만: {"items":[{"stem":"","answer_text":"","others":["8개"],"why":""}],"alt3":["4개"]}','claude-opus-5-5',lite=True,effort='high',once=True)); assert len(y['items'])==3; json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
y=json.load(open(f)); q3=json.loads(json.dumps(Q0[2])); a3=q3['choices'][q3['answer']-1]
with ThreadPoolExecutor(4) as e:
    w3=e.submit(attract,p,q3['stem'],[a3]+y['alt3']); ws=list(e.map(lambda q:attract(p,q['stem'],[q['answer_text']]+q['others']),y['items']))
w3=w3.result(); q3['choices'][0]=max(y['alt3'],key=lambda o:w3[o]); V=[]
for i,(q,w) in enumerate(zip(y['items'],ws)):
    r=random.Random(i); t=sorted(q['others'],key=lambda o:-w[o])[:4]; r.shuffle(t); a=[0,1,3][i]; t.insert(a,q['answer_text']); V.append([Q0[0],dict(stem=q['stem'],bogi='',choices=t,answer=a+1),q3])
def go(N,qs,zs):
    lab.PSG[N]=p; x={'marks':[],'questions':qs}; T=text(N,x); A=[q['answer'] for q in qs]
    def hq(j):
        try: return lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True))['p']
        except Exception: return None
    with ThreadPoolExecutor(12) as e:
        a=[e.submit(hq,j) for j in range(8)]; v=[e.submit(h.solve,f'{N}_H',T,M,j,ef='medium') for j in range(3 if len(zs)>1 else 1)]; g=[e.submit(pl,N,T,z) for z in zs]; W=[u.result() for u in a if u.result()]; S=[u.result() for u in v]; G=sum((u.result() for u in g),[])
    D=[round(st.mean(num(w[i][A[i]-1]) for w in W)) for i in range(3)]; ok=all(z and z['answers']==A for z in S); k=sum(i[2] for i in G)
    print(N,'들킴',k,'/',len(G),bt(G),'정답확률',D,round(st.mean(D),1),'풀이',ok,[z and z['answers'] for z in S],collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:22]) for _,_,h_,d in G if h_ for r in d['reasons']).most_common(3),flush=True); return ok,k,st.mean(D)
with ThreadPoolExecutor(3) as e: R=list(e.map(lambda i:go(f'f62_{i}',V[i],(1,)),range(3)))
C=[i for i in range(3) if R[i][0]]
if C:
    b=min(C,key=lambda i:(R[i][1],R[i][2])); json.dump({'marks':[],'questions':V[b]},open(HD/'f62_k26.json','w'),ensure_ascii=False); (HD/'f62_k26.txt').write_text(p+'\n'); print('고른 안',b); go('f62c',V[b],(1,2))
for q in V[b][1:]: print(q['stem'],q['answer'],q['choices'])
print(round(time.time()-t0),'초')
