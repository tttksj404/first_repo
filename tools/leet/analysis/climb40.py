"""climb40: 고른 비율을 돌려주며 문항 하나를 세 바퀴 고친다."""
import sys; A40=sys.argv[1:]; sys.argv=['x','../pair32/psg','p32']
import log39 as Z9; from log39 import *
CP='''위는 정답률이 낮았던 실제 기출 문항과 수험생이 고른 비율이다. 어떻게 어려워졌는지 보라.
- 정답은 지문에 그대로 없는 귀결이다. 떨어진 두 대목을 합쳐야 나오고, 처음 보면 낯설거나 지나친 말 같다.
- 끌리는 오답은 지문의 두 말을 이은 것이라 절반은 맞다. 이음새(언제, 누가, 어느 범위, 무엇이 먼저인지)가 지문이 세운 구분과 어긋난다. 한 입장을 정면으로 뒤집은 말은 아무도 고르지 않는다.
- 답은 하나로 정해진다. 말을 흐려서 어렵게 하지 않았다.

아래 문항은 정답을 너무 쉽게 골랐다. 같은 지문, 같은 발문의 방향으로 고친 안 셋을 만든다. 셋은 지문의 서로 다른 대목에 기대야 한다. 정답과 끌리는 오답 둘은 새로 쓰고, 나머지는 필요하면 손본다. '적절하지 않은 것'을 묻는 문항이면 정답이 절반은 맞는 말이고, 끌리는 오답은 옳지만 낯선 귀결이다.
- 다섯 선지는 길이, 말투, 단정하는 정도가 고르고 정답이 가장 길지 않다. 까닭을 선지 안에 달지 않는다. 소재에 관한 말이지 글을 해설하는 말이 아니다.
- <보기>가 있으면 그대로 두거나 조금만 고친다. 표시(㉠ 따위)는 쓰지 않는다. 기출의 소재나 낱말을 가져오지 않는다. 도구를 쓰지 않는다.
JSON만 낸다: {"variants":[{"stem":"","bogi":"","choices":[5개],"answer":1~5,"explain":"정답이 기대는 두 대목과 끌리는 오답이 어긋나는 대목"} 3개]}

[지문]
%s

[고칠 문항과 고른 비율]
%s
'''
HX=[(z,i) for z,i in LIBK if i>0 and not re.search('[㉠-㉭]|그림|표 ',L.SET[z]['items'][i]['stem']) ]
def show1(q,m): return q['stem']+'\n'+(f"<보기> {q['bogi']}\n" if q.get('bogi') else '')+'\n'.join('①②③④⑤'[c]+f' {t} [{m[c]:.0f}%]' for c,t in enumerate(q['choices']))+f"\n(정답 {q['answer']})"
def hk1(k,nm,x,n):
    t=text(k,x); o=[]
    for j in range(n):
        p=H/'pp'/f'{k}_{nm}_{j}.json'
        for _ in range(3):
            if p.exists(): break
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%t,'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        if p.exists(): o.append(json.load(open(p))['p'])
    return [[st.mean(num(p[i][c]) for p in o) for c in range(5)] for i in range(3)] if o else None
def wv(k,s,n,q,m):
    f=H/'q'/f'{k}_CL{s}{n}.json'; w=f.with_suffix('.raw'); r=random.Random(f'cl{k}{s}{n}'); E=r.sample(HX,3); sh='[실제 기출]\n'+'\n\n'.join(f'<문항 {i+1}>\n{kshow(*x)}\n</문항 {i+1}>' for i,x in enumerate(E))
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try: w.exists() or w.write_text(lab.run_coder(sh+'\n\n'+CP%(lab.PSG[k],show1(q,m)),M,lite=True)); v=[dict(u,answer=cv(u['answer'])) for u in lab.extract_obj(w.read_text())['variants']]; assert len(v)==3 and all(len(u['choices'])==5 and u['answer'] for u in v); f.write_text(json.dumps(v,ensure_ascii=False)); return v
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,s,n,type(e).__name__,str(e)[:60],flush=True)
    return []
def chain(k):
    B=[(c,nz(json.load(open(H/'q'/f'{k}_LG{c}1.json')))) for c in range(4) if (H/'q'/f'{k}_LG{c}1.json').exists()]; I=[]
    for c,x in B:
        P=[json.load(open(p))['p'] for p in (H/'pp').glob(f'{k}_LG{c}_[0-9].json')]; J=[json.load(open(p)) for p in ()]
        for i in(1,2):
            q=x['questions'][i]
            if g.item(q,q['answer']) or not P: continue
            t=next((t for t in meas(k,f'LG{c}',x) if t['q']['choices']==q['choices']),None)
            if t: I.append((i,t['p'],q,[st.mean(num(p[i][e]) for p in P) for e in range(5)]))
    base=B[0][1]; S={}
    for i in(1,2):
        u=max((t for t in I if t[0]==i),key=lambda t:t[1],default=None)
        if u: S[i]=[u[2],u[3]]
    H_={i:[round(v[1][v[0]['answer']-1])] for i,v in S.items()}
    for n in range(3):
        with ThreadPoolExecutor(2) as e: V=dict(zip(S,e.map(lambda i:wv(k,i,n,*S[i]),list(S))))
        def tr(j):
            Q=list(base['questions'])
            for i in S:
                if j<len(V[i]): Q[i]=V[i][j]
            try: return j,hk1(k,f'CL{n}{j}',dict(marks=[],questions=Q),3)
            except Exception as e: print('재기 실패',k,n,j,type(e).__name__,flush=True); return j,None
        with ThreadPoolExecutor(3) as e: R=[r for r in e.map(tr,range(3)) if r[1]]
        for i in S:
            c=[(m[i][V[i][j]['answer']-1],V[i][j],m[i]) for j,m in R if j<len(V[i]) and not g.item(V[i][j],V[i][j]['answer'])]; c=[t for t in c if t[0]>=10]
            if c:
                d,q,m=min(c,key=lambda t:t[0])
                if d<S[i][1][S[i][0]['answer']-1]: S[i]=[q,m]
            H_[i].append(round(S[i][1][S[i][0]['answer']-1]))
    Q=list(base['questions'])
    for i in S: Q[i]=S[i][0]
    f=meas(k,'CLF',dict(marks=[],questions=Q)); return k,H_,[dict(t,k=k) for t in f if any(t['q']['choices']==S[i][0]['choices'] for i in S)],len(S)
def bn(k,I):
    C=[t for t in I if t['p']>=25 and t['d']>=8 and not g.item(t['q'],cv(t['q']['answer']))]; o=None
    for f_ in (t for t in C if typ(t['q'])=='전체' and t['d']>=60 and not re.search('추론',t['q']['stem'])):
        R=[t for t in C if t is not f_ and (ap(t) or typ(t['q'])!='전체')]
        for u,w in itertools.combinations(R,2):
            h_=min((u,w),key=lambda t:t['d'])
            if not ap(h_) or h_['d']>=f_['d'] or st.mean([f_['d'],u['d'],w['d']])>68 or typ(u['q'])==typ(w['q'])=='표지': continue
            if max(sim(a['q'],b['q']) for a,b in itertools.combinations((f_,u,w),2))>.5: continue
            s=f_['p']+u['p']+w['p']
            if o and s<=o[0]: continue
            T=[f_]+sorted((u,w),key=lambda t:ORD[typ(t['q'])]); x=valid(k,T)
            if x: o=(s,x,T)
    return o
if __name__=='__main__':
    t0=time.time(); K=setup(); print('본보기',len(HX),'지문',len(K),flush=True)
    if 'dry' in A40: print(len(CP),[z for z,_ in HX][:4]); sys.exit()
    N=[]
    with ThreadPoolExecutor(5) as e:
        for k,h_,f,n in e.map(chain,K): N+=f; print(k,'정답 확률',h_,'새로 잼',[(round(t['d']),round(t['p'])) for t in f],'답 어긋남',n-len(f),flush=True)
    print('끝난 문항',len(N),'/ 20 정답 확률',round(st.mean(t['d'] for t in N)),'50 이하',sum(t['d']<=50 for t in N),'단독 점수',round(st.mean(t['p'] for t in N)),round((time.time()-t0)/60,1),'분',flush=True)
    with ThreadPoolExecutor(12) as e:
        for t,c in zip(N,e.map(cls,N)): t['c']=[y for y in c if y]; t['dis']=st.mean(float(y['dispute']) for y in t['c']) if t['c'] else 9
    print('다툼',round(st.mean(t['dis'] for t in N),2),'3 넘음',sum(t['dis']>3 for t in N),'중심오해',round(100*st.mean(y['decoy']=='중심오해' for t in N for y in t['c'])),flush=True); T={}; A={}; D={}; (H/'sets40').mkdir(exist_ok=True)
    for k in K:
        P=[t for t in N if t['k']==k and t['dis']<=3]
        for nm in [f'LG{c}' for c in range(4)]+[f'NA{c}' for c in range(6)]:
            f=H/'q'/f'{k}_{nm}1.json'
            if f.exists(): P+=[dict(t,k=k) for t in meas(k,nm,nz(json.load(open(f))))]
        P+=[dict(t,src=f"K3c{t['c']}",k=k) for t in load(k) if not re.search('[㉠-㉭]',str(t['q']))]
        b=bn(k,P)
        if not b: print(k,'묶음 없음',flush=True); continue
        D[k]=nz(json.loads(json.dumps(b[1]))); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in b[2]],flush=True)
    print('세트',len(D),'정답 번호',dict(spread(D)),flush=True)
    for k,x in D.items(): T[k]=text(k,x); A[k]=[q['answer'] for q in x['questions']]; (H/'sets40'/f'{k}.txt').write_text(T[k]); (H/'q'/f'{k}_F401.json').write_text(json.dumps(x,ensure_ascii=False))
    def hq(a):
        k,j=a; p=H/'re'/f'{k}_40_{j}.json'
        for _ in range(3):
            if p.exists(): return k,json.load(open(p))['p']
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%T[k],'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        return k,None
    with ThreadPoolExecutor(18) as e: a=[e.submit(hq,(k,j)) for k in T for j in range(8)]; s=[(k,e.submit(h.solve,f'{k}_F40',T[k],M,j,ef='medium')) for k in T for j in range(3)]; Q={}; [Q.setdefault(k,[]).append(p) for k,p in (u.result() for u in a) if p]; S=[(k,u.result()) for k,u in s]
    W={k:[[st.mean(num(p[i][c]) for p in v) for c in range(5)] for i in range(3)] for k,v in Q.items()}; d_={k:[round(W[k][i][A[k][i]-1]) for i in range(3)] for k in W}; bad={k for k,x in S if not x or [cv(c) for c in x['answers']]!=A[k]}; G_=[k for k in T if k not in bad]
    print('새로 잰 난이도',d_,'결함',sorted(bad),'위치별',[round(st.mean(d_[k][i] for k in G_)) for i in range(3)] if G_ else '','평균',round(st.mean(b for k in G_ for b in d_[k])) if G_ else '',flush=True)
    if G_:
        J=[(('O',f'{k}_F40',i,A[k][i],max((c for c in range(5) if c+1!=A[k][i]),key=lambda c:W[k][i][c])+1,T[k]),j) for k in G_ for i in(1,2) for j in(0,1)]
        with ThreadPoolExecutor(12) as e: Y=[r[3] for r in e.map(G.go,J) if r[3]]
        print('고른 2·3번 중심오해',round(100*st.mean(y['decoy']=='중심오해' for y in Y)),'다툼',round(st.mean(float(y['dispute']) for y in Y),2),flush=True); duel({k:T[k] for k in G_},'F40','duel40')
    print('DONE',round((time.time()-t0)/60,1),'분')
