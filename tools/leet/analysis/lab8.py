from lab7 import *
OK_=json.load(open(Path.home()/'Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet/answer_keys_official.json'))['keys']['언어']
HK='claude-haiku-5-5'
def okey(k): y,r=k[1:].split('_'); a,b=map(int,r.split('-')); return OK_[y][a-1:b]
MP='''너는 LEET 언어이해를 푸는 수험생이다. 아래 지문을 한 번 읽고, 문항에 대해 스스로 이해한 바를 적는다. 도구를 쓰지 않는다.
- 지문에 그대로 적힌 문장을 옮기지 말고, 읽고 나서 스스로 끌어낸 이해나 추론을 적는다. 서로 다른 대목에서 고르게 뽑는다.
- 하나에 한 가지 판단만 담는다. 공백을 빼고 %d자 안팎의 평서문이며 끝맺음은 "%s"와 같은 꼴이다.

[지문]
%s

[문항] %s
[<보기>] %s

JSON 하나로만 답한다: {"s":["여덟 개"]}'''
JP='''아래 지문과 <보기>에 비추어 진술마다 판정한다. 도구를 쓰지 않는다.
2=맞다고 확정됨, 0=틀렸다고 확정됨, 1=확정할 수 없거나 표현이 모호함.

[지문]
%s

[<보기>] %s
[문항] %s

[진술]
%s

JSON 하나로만 답한다: {"v":[%d개]}'''
def call(f,p,m,ef,good):
    f=H/'mine'/f
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(p,m,lite=True,effort=ef))
        if x and good(x): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(f)) if f.exists() else None
def mine(k,i,j):
    q=ALL[k]['questions'][i]; L,_=tmpl(k,i); e=re.sub(r'.*\s','',q['choices'][0])
    return call(f'{k}_{i}_s{j}.json',MP%(round(st.mean(L))+j%3*4-4,'~'+e[-6:],'\n\n'.join(ALL[k]['paragraphs']),q['stem'].replace('않은','은').replace('않는','는') if 0 else q['stem'],q['bogi'] or '없음'),HK,'low',lambda x:len(x.get('s',[]))>=6)
def rate8(k,i,S,m,j): 
    q=ALL[k]['questions'][i]; return call(f'{k}_{i}_{m.split("-")[1]}{j}.json',JP%('\n\n'.join(ALL[k]['paragraphs']),q['bogi'] or '없음',q['stem'],'\n'.join(f'{a+1}. {s}' for a,s in enumerate(S)),len(S)),m,'low' if m==HK else 'medium',lambda x:len(x.get('v',[]))==len(S))
def build8():
    t0=time.time(); A=[(k,i) for k in D7 for i in range(3) if ty(ALL[k]['questions'][i])!='ㄱㄴㄷ']
    with ThreadPoolExecutor(20) as e: m=list(e.map(lambda a:(a[:2],mine(*a)),[(k,i,j) for k,i in A for j in range(6)]))
    PL={a:list(dict.fromkeys(s for b,x in m if b==a and x for s in x['s'])) for a in A}; print('채집',round(st.mean(map(len,PL.values())),1),round((time.time()-t0)/60,1),'분',flush=True)
    B=[(k,i,mm,j) for k,i in A for mm,c in((M,2),(HK,3)) for j in range(c)]
    with ThreadPoolExecutor(20) as e: V=dict(zip(B,e.map(lambda b:rate8(b[0],b[1],PL[b[:2]],b[2],b[3]),B)))
    bi=lambda s:{re.sub(r'\s','',s)[a:a+2] for a in range(n(s)-1)}; sim=lambda a,b:len(bi(a)&bi(b))/len(bi(a)|bi(b)); Q={}; rep=[]
    for a in A:
        S=PL[a]; o=[V[(*a,M,j)]['v'] for j in(0,1)]; h=[V[(*a,HK,j)]['v'] for j in range(3) if V[(*a,HK,j)]]; T=[x for x in range(len(S)) if o[0][x]==o[1][x]==2]; W=[x for x in range(len(S)) if o[0][x]==o[1][x]==0]
        rep.append((len(T),len(W))); W.sort(key=lambda x:-sum(v[x]==2 for v in h)); T.sort(key=lambda x:-sum(v[x]!=2 for v in h))
        def take(X,c,z):
            for x in X:
                if len(z)>=c: break
                if x not in z and all(sim(S[x],S[y])<.35 for y in z): z.append(x)
            return z
        z=take(W,1,[]) if neg(ALL[a[0]]['questions'][a[1]]) else take(T,1,[]); 
        if not z: rep[-1]+=('정답 없음',a); continue
        key=z[0]; z=take(T if neg(ALL[a[0]]['questions'][a[1]]) else W,5,z)
        if len(z)<5: rep[-1]+=('모자람',a,len(z)); continue
        random.Random(str(a)).shuffle(z); Q[a]=dict(choices=[S[x] for x in z],answer=z.index(key)+1)
    print('맞음/틀림',rep,'완성',len(Q),'/',len(A),flush=True)
    for k in D7:
        c=json.load(open(H/'q'/f'{k}_C51.json'))['questions']; json.dump(dict(questions=[Q.get((k,i),c[i]) for i in range(3)]),open(H/'q'/f'{k}_N11.json','w'),ensure_ascii=False)
    return {k:[(k,i) in Q for i in range(3)] for k in D7}
def mk(k,qs): return ov(k,[dict(b,choices=a['choices']) for a,b in zip(qs,ALL[k]['questions'])])
def comp(k,v):
    a=json.load(open(H/'q'/f'{k}_C51.json'))['questions']; K=okey(k); o=[]
    for i,(x,b) in enumerate(zip(a,ALL[k]['questions'])):
        if ty(b)=='ㄱㄴㄷ': o.append(b); continue
        our=x['choices'][x['answer']-1]; od=[c for j,c in enumerate(x['choices']) if j!=x['answer']-1]; r=K[i]-1; c=[]
        for j in range(5): c.append((b['choices'][j] if v=='KA' else our) if j==r else (od.pop(0) if v=='KA' else b['choices'][j]))
        o.append(dict(choices=c))
    return mk(k,o)
def realhard():
    A=[(k,j) for k in sorted(ALL) if k not in HOLD for j in range(3)]
    with ThreadPoolExecutor(12) as e: Z=list(e.map(lambda a:(a[0],solve(f'{a[0]}_REAL',REALT[a[0]],HK,a[1])),A))
    r=[int(x['answers'][i])==okey(k)[i] for k,x in Z if x for i in range(3)]; d=[int(x['answers'][i])==okey(k)[i] for k,x in Z if x and k in D7 for i in range(3)]; print('진짜 Haiku 정답률(공식)',round(st.mean(r),3),len(r),'D7',round(st.mean(d),3),flush=True)
if __name__=='__main__':
    t0=time.time()
    with ThreadPoolExecutor(3) as e:
        a=e.submit(realhard); b=e.submit(lambda:judge({(k,v):comp(k,v) for k in D7 for v in('KA','KD')},['KA','KD'])); c=e.submit(build8); a.result(); b.result(); print(c.result())
    T={k:mk(k,json.load(open(H/'q'/f'{k}_N11.json'))['questions']) for k in D7}
    with ThreadPoolExecutor(2) as e:
        def hv():
            with ThreadPoolExecutor(12) as e2: Z=list(e2.map(lambda b:(b[0],solve(f'{b[0]}_N1',T[b[0]],HK,b[1])),[(k,j) for k in D7 for j in range(4)]))
            print('N1 Haiku',round(st.mean(int(x['answers'][i])==int(keys(k,'N11')[i]) for k,x in Z if x for i in range(3)),3),flush=True)
        a=e.submit(hv); judge({(k,'N1'):t for k,t in T.items()},['N1']); a.result()
    print('DONE',round((time.time()-t0)/60,1),'분')
