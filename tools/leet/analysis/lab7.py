from hard import *
import re, feat7 as feat
n=feat.n; ty=feat.ty; NEG='않은|않는|아닌|어려운|없는 것'; neg=lambda q:bool(re.search(NEG,q['stem']))
def tmpl(k,i):
    q=ALL[k]['questions'][i]; bad={k,*opp(k,4)}
    P=[(z,j) for z in sorted(ALL) if z not in HOLD and z not in bad for j,b in enumerate(ALL[z]['questions']) if len(b['choices'])==5 and ty(b)==ty(q)]
    P=[a for a in P if neg(ALL[a[0]]['questions'][a[1]])==neg(q)] or P
    z,j=random.Random(f'l7{k}{i}').choice(P); c=ALL[z]['questions'][j]['choices']; return [n(x) for x in c],[x.count(',') for x in c]
COM='''- 선지 하나는 한 가지 판단만 담은 짧고 평이한 문장이다. 지문의 핵심 용어를 그대로 쓴다. 이유와 결론, 두 조건, 두 인물을 한 문장에 겹쳐 넣지 않는다(목표 길이가 길 때만 허용).
- 공백을 뺀 글자 수를 문항마다 적힌 목표에 맞춘다(오차 4자 이내). 쉼표 개수도 맞춘다.'''
P1='''아래 LEET 문항의 선지를 다듬는다. 정답 번호와 각 선지의 맞고 틀림은 그대로 둔다. 도구를 쓰지 않는다.
%s

[지문]
%s

[문항과 목표]
%s

JSON 하나로만 답한다: {"questions":[{"choices":["번호 없이 다섯 개"],"answer":1}]}'''
P2='''너는 LEET 언어이해 출제위원이다. 지문과 발문, <보기>는 정해져 있다. 실제 기출 세트들의 선지처럼 문항마다 선지 다섯 개를 쓴다. 정답은 발문에 맞는 것 하나뿐이고 나머지는 지문과 <보기>만으로 확정할 수 있어야 한다. 도구를 쓰지 않는다.
%s

[실제 기출]
%s

[지문]
%s

[문항과 목표]
%s

JSON 하나로만 답한다: {"questions":[{"choices":["번호 없이 다섯 개"],"answer":1}]}'''
def spec(k,qs):
    o=[]
    for i,q in enumerate(qs):
        if ty(ALL[k]['questions'][i])=='ㄱㄴㄷ': o.append(f"문항 {i+1}. {q['stem']}\n<보기> {q['bogi']}\n선지는 진술의 조합이다. 다듬지 않고 그대로 둔다: {json.dumps(q['choices'],ensure_ascii=False)}"); continue
        L,C=tmpl(k,i); o.append(f"문항 {i+1}. {q['stem']}"+(f"\n<보기> {q['bogi']}" if q['bogi'] else '')+(f"\n지금 선지: {json.dumps(q['choices'],ensure_ascii=False)} (정답 {q['answer']})" if q.get('answer') else '')+f"\n목표 글자 수: {L} / 쉼표: {C}")
    return '\n\n'.join(o)
def off(k,x):
    b=[]
    for i,q in enumerate(x['questions']):
        if ty(ALL[k]['questions'][i])=='ㄱㄴㄷ': continue
        L,_=tmpl(k,i); b+=[abs(n(c)-l) for c,l in zip(q['choices'],L)]
    return st.mean(b)
def L7(k,v,j=1):
    f=H/'q'/f'{k}_{v}{j}.json'; rq=ALL[k]['questions']; P='\n\n'.join(ALL[k]['paragraphs']); good=lambda x:x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions'])
    if not f.exists():
        old=json.load(open(H/'q'/f'{k}_C51.json'))['questions']; O=[dict(stem=b['stem'],bogi=b['bogi'],choices=a['choices'],answer=a['answer']) for a,b in zip(old,rq)]
        pr=P1%(COM,P,spec(k,O)) if v=='L1' else P2%(COM,sets(ex(k,4,'S')),P,spec(k,[dict(stem=q['stem'],bogi=q['bogi'],choices=q['choices'] if ty(q)=='ㄱㄴㄷ' else []) for q in rq]))
        x=None
        for _ in range(3):
            x=extract_obj(run_coder(pr,M,lite=True))
            if good(x): break
        if not good(x): return None
        if off(k,x)>5:
            y=extract_obj(run_coder(P1%(COM,P,spec(k,[dict(stem=b['stem'],bogi=b['bogi'],choices=a['choices'],answer=a['answer']) for a,b in zip(x['questions'],rq)])),M,lite=True)); x=y if good(y) and off(k,y)<off(k,x) else x
        for i,q in enumerate(rq):
            if ty(q)=='ㄱㄴㄷ': x['questions'][i]=old[i]
        f.write_text(json.dumps(x,ensure_ascii=False))
    x=json.load(open(f)); return ov(k,[dict(b,choices=a['choices']) for a,b in zip(x['questions'],rq)])
def run(V):
    t0=time.time(); A=[(k,v) for v in V for k in D7]
    with ThreadPoolExecutor(14) as e: T=dict(zip(A,e.map(lambda a:L7(*a),A)))
    print('작성',sum(map(bool,T.values())),'목표와 차이',{v:round(st.mean(off(k,json.load(open(H/'q'/f'{k}_{v}1.json'))) for k in D7),1) for v in V},round((time.time()-t0)/60,1),'분',flush=True)
    with ThreadPoolExecutor(2) as e:
        def hv(_):
            B=[(k,v,j) for k,v in A for j in range(3)]
            with ThreadPoolExecutor(12) as e2: Z=list(e2.map(lambda b:(b,solve(f'{b[0]}_{b[1]}',T[b[0],b[1]],'claude-haiku-5-5',b[2])),B))
            print('Haiku',{v:round(st.mean(int(x['answers'][i])==int(keys(b[0],v+'1')[i]) for b,x in Z if x and b[1]==v for i in range(3)),2) for v in V},flush=True)
        a=e.submit(hv,0); judge(T,V); a.result()
    print('DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': run(['L1','L2'])
