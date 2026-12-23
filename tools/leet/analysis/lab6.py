from hard import *
WP='''너는 LEET 언어이해 출제위원이다. 정해진 발문 하나에 쓸 선지 후보를 많이 만든다. 후보는 '지문과 <보기>에 비추어 맞는 진술' 8개와 '틀린 진술' 12개다. 도구를 쓰지 않는다.
- 스무 개 모두 이 발문의 선지로 바로 쓸 수 있는 같은 문장 틀과 비슷한 길이로 쓴다.
- 틀린 진술은 지문과 <보기>만으로 틀렸다고 확정할 수 있어야 하지만, 지문을 한 번 읽은 수험생 상당수가 맞다고 여길 만해야 한다.
- 맞는 진술은 지문에서 확정되지만, 표현이 지문과 달라 수험생 상당수가 틀렸다고 의심할 만해야 한다.

%s

[실제 기출 본보기]
%s

[지문]
%s

[발문] %s
[<보기>] %s

JSON 하나로만 답한다: {"true":["8개"],"false":["12개"]}'''
VP='''아래 지문과 <보기>를 읽고, 진술마다 지문과 <보기>에 비추어 맞으면 1, 틀리면 0을 매긴다. 도구를 쓰지 않는다.

[지문]
%s

[<보기>] %s
[문항] %s

[진술]
%s

JSON 하나로만 답한다: {"v":[%d개의 0 또는 1]}'''
def pool(k,i):
    f=H/'pool'/f'{k}_{i}.json'; q=ALL[k]['questions'][i]; P='\n\n'.join(ALL[k]['paragraphs'])
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(WP%(RC,'\n\n'.join(REALT[z] for z in ex(k,2,'W')),P,q['stem'],q['bogi'] or '없음'),M,lite=True))
        if x and len(x.get('true',[]))>=6 and len(x.get('false',[]))>=9: f.write_text(json.dumps(x,ensure_ascii=False))
    x=json.load(open(f)); S=[(s,1) for s in x['true']]+[(s,0) for s in x['false']]; random.Random(f'{k}{i}').shuffle(S); return S
def rate(k,i,S,m,j):
    f=H/'pool'/f'{k}_{i}_{m.split("-")[1]}{j}.json'; q=ALL[k]['questions'][i]
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(VP%('\n\n'.join(ALL[k]['paragraphs']),q['bogi'] or '없음',q['stem'],'\n'.join(f'{n+1}. {s}' for n,(s,_) in enumerate(S)),len(S)),m,lite=True,effort='low' if 'haiku' in m else 'medium'))
        if x and len(x.get('v',[]))==len(S): f.write_text(json.dumps(x))
    return json.load(open(f))['v'] if f.exists() else None
def build(tag='H1'):
    t0=time.time(); A=[(k,i) for k in D7 for i in range(3) if 'ㄱ' not in ''.join(ALL[k]['questions'][i]['choices'])]
    with ThreadPoolExecutor(16) as e: PL=dict(zip(A,e.map(lambda a:pool(*a),A)))
    print('후보',len(PL),round((time.time()-t0)/60,1),'분',flush=True); B=[(k,i,m,j) for k,i in A for m,n in(('claude-haiku-5-5',6),(M,2)) for j in range(n)]
    with ThreadPoolExecutor(20) as e: V=dict(zip(B,e.map(lambda b:rate(b[0],b[1],PL[b[:2]],b[2],b[3]),B)))
    Q={}; st_=[]
    for k,i in A:
        S=PL[k,i]; o=[V[k,i,M,j] for j in(0,1)]; h=[v for j in range(6) if (v:=V[k,i,'claude-haiku-5-5',j])]
        good=[n for n in range(len(S)) if all(v and int(v[n])==S[n][1] for v in o)]; err={n:st.mean(int(v[n])!=S[n][1] for v in h) for n in good}; st_.append((len(good)/len(S),st.mean(err.values())))
        neg='않은' in ALL[k]['questions'][i]['stem']; T=sorted([n for n in good if S[n][1]],key=lambda n:-err[n]); F_=sorted([n for n in good if not S[n][1]],key=lambda n:-err[n])
        c=(F_[:1]+T[:4]) if neg else (T[:1]+F_[:4]); a=c[0]
        if len(c)<5: print('모자람',k,i,len(T),len(F_)); continue
        random.Random(f'o{k}{i}').shuffle(c); Q[k,i]=dict(choices=[S[n][0] for n in c],answer=c.index(a)+1,err=[err[n] for n in c])
    print('Opus 일치',round(st.mean(x for x,_ in st_),2),'Haiku 오류(남은 후보)',round(st.mean(x for _,x in st_),3),'고른 선지',round(st.mean(e for q in Q.values() for e in q['err']),3))
    for k in D7:
        c=json.load(open(H/'q'/f'{k}_C51.json'))['questions']; json.dump(dict(questions=[Q.get((k,i),c[i]) for i in range(3)]),open(H/'q'/f'{k}_{tag}.json','w'),ensure_ascii=False)
    T={k:ov(k,[dict(b,choices=a['choices']) for a,b in zip(json.load(open(H/'q'/f'{k}_{tag}.json'))['questions'],ALL[k]['questions'])]) for k in D7}
    A2=[(k,j) for k in D7 for j in range(4)]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a[0],solve(f'{a[0]}_{tag}',T[a[0]],'claude-haiku-5-5',a[1])),A2))
    print('Haiku 정답률',round(st.mean(int(x['answers'][i])==keys(k,tag)[i] for k,x in Z if x for i in range(3)),2),flush=True); judge({(k,tag):T[k] for k in D7},[tag]); print('DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': build()
