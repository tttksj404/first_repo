from lab9 import *
import hard as h
HK='claude-haiku-5-5'; NEG=re.compile('않은|않는|아닌|어려운|없는 것'); neg=lambda q:bool(NEG.search(q['stem'])); gnd=lambda q:max(map(n,q['choices']))<12
WQ=lambda k:json.load(open(H/'q'/f'{k}_W1.json'))['questions']; PS=lambda k:W(k,1).split('문항 1.')[0].strip()
MP='''너는 LEET 언어이해를 푸는 수험생이다. 아래 지문을 한 번 읽고, 문항이 묻는 것에 대해 스스로 이해한 바를 적는다. 도구를 쓰지 않는다.
- 지문에 그대로 적힌 문장을 옮기지 말고, 읽고 나서 스스로 끌어낸 이해나 추론을 적는다. %s
- 하나에 한 가지 판단만 담는다. 공백을 빼고 %d자 안팎의 평서문으로 쓴다.

%s

[문항] %s
[<보기>] %s

JSON 하나로만 답한다: {"s":["여덟 개"]}'''
ANG=['서로 다른 대목에서 고르게 뽑는다.','견해나 개념 사이의 같고 다름을 주로 적는다.','까닭과 조건, 전제가 무엇인지를 주로 적는다.','지문이 말하지 않았지만 따라 나올 법한 결론을 주로 적는다.','눈에 덜 띄는 대목에서 뽑는다.','지문의 말을 자기 말로 묶어서 적는다.']
JP='''아래 지문과 <보기>에 비추어 진술마다 판정한다. 도구를 쓰지 않는다.
2=맞다고 확정됨, 0=틀렸다고 확정됨, 1=확정할 수 없거나 표현이 모호함.

%s

[문항] %s
[<보기>] %s

[진술]
%s

JSON 하나로만 답한다: {"v":[%d개]}'''
FP='''아래 다섯 선지를 한 문항의 선지답게 말투만 맞춘다. 맺음말과 부르는 이름을 고르게 하고 어색한 표현을 다듬는다. 각 선지가 말하는 내용, 맞고 틀림, 순서는 바꾸지 않는다. 설명이나 한정을 덧붙이지 않는다. 도구를 쓰지 않는다.
[발문] %s
[선지] %s
JSON 하나로만 답한다: {"choices":["번호 없이 다섯 개"]}'''
def call(f,p,m,ef,good):
    f=H/'mz'/f
    for _ in range(3):
        if f.exists(): break
        x=lab.extract_obj(lab.run_coder(p,m,lite=True,effort=ef))
        if x and good(x): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(f)) if f.exists() else None
bi=lambda s:{re.sub(r'\s','',s)[a:a+2] for a in range(n(s)-1)}; sim=lambda a,b:len(bi(a)&bi(b))/len(bi(a)|bi(b))
def item(k,i):
    q=WQ(k)[i]
    if gnd(q): return q,None
    P=PS(k); L=round(st.mean(n(c) for c in q['choices'])); b=q.get('bogi') or '없음'
    with ThreadPoolExecutor(6) as e: m=list(e.map(lambda j:call(f'{k}_{i}_s{j}.json',MP%(ANG[j],L,P,q['stem'],b),HK,'low',lambda x:len(x.get('s',[]))>=6),range(6)))
    S=list(dict.fromkeys(s for x in m if x for s in x['s'])); R=lambda mm,j:call(f'{k}_{i}_{mm.split("-")[1]}{j}.json',JP%(P,q['stem'],b,'\n'.join(f'{a+1}. {s}' for a,s in enumerate(S)),len(S)),mm,'low' if mm==HK else 'medium',lambda x:len(x.get('v',[]))==len(S))
    with ThreadPoolExecutor(5) as e: r=list(e.map(lambda a:R(*a),[(lab.M,0),(lab.M,1),(HK,0),(HK,1),(HK,2)]))
    if not(r[0] and r[1]): return q,(k,i,'판정 실패')
    o=[x['v'] for x in r[:2]]; hv=[x['v'] for x in r[2:] if x]; T=[x for x in range(len(S)) if o[0][x]==o[1][x]==2]; F=[x for x in range(len(S)) if o[0][x]==o[1][x]==0]; mis=lambda x,t:st.mean((v[x]==2)!=t for v in hv)
    T.sort(key=lambda x:-mis(x,True)); F.sort(key=lambda x:-mis(x,False)); a,c=(F,T) if neg(q) else (T,F)
    if not a: return q,(k,i,'정답 없음',len(T),len(F))
    z=[a[0]]
    for x in c:
        if len(z)<5 and all(sim(S[x],S[y])<.4 for y in z): z.append(x)
    if len(z)<5: return q,(k,i,'모자람',len(T),len(F))
    key=z[0]; random.Random(f'n{k}{i}').shuffle(z); y=call(f'{k}_{i}_fin.json',FP%(q['stem'],json.dumps([S[x] for x in z],ensure_ascii=False)),lab.M,'low',lambda x:len(x.get('choices',[]))==5)
    return dict(q,choices=y['choices'] if y else [S[x] for x in z],answer=z.index(key)+1),(k,i,'완성',len(T),len(F),round(st.mean(mis(x,x in T) for x in z),2))
def N(k):
    f=H/'q'/f'{k}_N1.json'
    with ThreadPoolExecutor(3) as e: r=list(e.map(lambda i:item(k,i),range(3)))
    x=json.load(open(H/'q'/f'{k}_W1.json')); x['questions']=[a for a,_ in r]; f.write_text(json.dumps(x,ensure_ascii=False)); return sq(lab.I.merge(k,x)),[b for _,b in r]
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT)
    with ThreadPoolExecutor(3) as e: R=dict(zip(Y7,e.map(N,Y7)))
    print('채집(맞음, 틀림, 약한 모델이 헷갈린 비율)',[b for _,l in R.values() for b in l if b],round((time.time()-t0)/60,1),'분',flush=True); T={(k,'N'):R[k][0] for k in Y7}
    with ThreadPoolExecutor(8) as e: Z=list(e.map(lambda a:(a[0],h.solve(f'{a[0]}_KN',R[a[0]][0],HK,a[1])),[(k,j) for k in Y7 for j in range(3)]))
    cv=lambda s:int(re.sub(r'\D','',str(s).translate(str.maketrans('①②③④⑤','12345'))) or 0)
    print('Haiku',round(st.mean(cv(x['answers'][i])==json.load(open(H/'q'/f'{k}_N1.json'))['questions'][i]['answer'] for k,x in Z if x for i in range(3)),3),flush=True); score(T,['N'],B=False); print('DONE',round((time.time()-t0)/60,1),'분')
