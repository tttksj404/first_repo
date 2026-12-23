"""sit44: 한 상황 보기를 새로 쓰고 고른 비율을 돌려주며 고친다. 비교는 2027년 세트 전부와."""
import sys; A44=sys.argv[1:]; sys.argv=(['x']+__import__('os').environ.get('PSGT','../pair32/psg p32').split())
import climb40 as C4; from climb40 import *
import kill25 as K25
one_=lambda b:len(set(re.findall(r'(?:^|\s|\n)([ㄱ-ㅁ])\s*[.．]',b or '')))<2 and len(set(re.findall(r'\b([A-F가-하]국|[A-E](?=[는은이가의를와과 ,:)\]])|\((?:가|나|다|라)\)|사례\s*\d)',b or '')))<2
BX=[(z,i) for z,s in L.SET.items() if int(s['year'][:4])>=2020 and s['year'][:4]!='2027' for i,q in enumerate(s['items']) if q['box'] and one_(q['box']) and len(q['ch'])==5 and 100<len(q['box'])<700 and not re.search('그림|그래프|표 ',q['box']+q['stem']) and not re.match(r'\s*[ㄱ-ㅁ]',q['ch'][1]) and not re.search('[㉠-㉭]',q['stem'])]
kyx=lambda z,i:KL.ky(z)[i]
def bshow(z,i):
    s=L.SET[z]; q=s['items'][i]; return '\n\n'.join(s['para'])+f"\n\n{q['stem']}\n<보기> {q['box']}\n"+'\n'.join('①②③④⑤'[c]+' '+c_(t) for c,t in enumerate(q['ch']))+f'\n(정답 {kyx(z,i)})'
from why37 import c_
RULE='''- <보기>는 한 가지 상황이나 자료 하나다. 지문에 없던 새 상황이고, 그 안에 지문의 구분 둘 이상이 한꺼번에 걸려 있다. 지문의 개념을 사례 하나씩에 나눠 맡기지 않는다. X국과 Y국, A와 B, ㄱㄴㄷ처럼 나란히 늘어놓지 않는다. 어느 개념에 해당하는지 보기 안에서 말해 주지 않고, 상황을 정리하거나 평가하는 말로 맺지 않는다.
'''
WP='''위 기출들의 <보기> 문항을 본보기로, 아래 지문의 마지막 문항이 될 <보기> 문항의 안 셋을 만든다. 셋은 상황도, 기대는 대목도 서로 달라야 한다.
'''+RULE+'''- 정답은 지문의 떨어진 두 대목을 합쳐 이 상황에 옮겼을 때 나오는 귀결이고, 지문에 그대로 없다. 끌리는 오답은 지문의 두 말을 이은 것이라 절반은 맞지만 이음새가 지문의 구분과 어긋난다. 한 입장을 정면으로 뒤집은 말은 쓰지 않는다. 답은 하나로 정해져야 한다.
- 다섯 선지는 길이, 말투, 단정하는 정도가 고르고 정답이 가장 길지 않다. 까닭을 선지 안에 달지 않는다. 발문의 꼴과 보기의 길이는 기출을 따르고, 소재와 낱말은 가져오지 않는다. 표시(㉠ 따위)는 쓰지 않는다. 도구를 쓰지 않는다.
JSON만 낸다: {"variants":[{"stem":"","bogi":"","choices":[5개],"answer":1~5,"explain":"정답이 기대는 두 대목과 끌리는 오답이 어긋나는 대목"} 3개]}

[지문]
%s
'''
def ask3(k,n,p,sh):
    f=H/'q'/f'{k}_SI{n}.json'; w=f.with_suffix('.raw')
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try: w.exists() or w.write_text(lab.run_coder(sh+'\n\n'+p,M,lite=True)); v=[dict(u,answer=cv(u['answer'])) for u in lab.extract_obj(w.read_text())['variants']]; assert len(v)==3 and all(len(u['choices'])==5 and u['answer'] and u.get('bogi') for u in v); f.write_text(json.dumps(v,ensure_ascii=False)); return v
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,n,type(e).__name__,str(e)[:60],flush=True)
    return []
def ch3(k):
    base=nz(json.load(open(H/'q'/f'{k}_CLF1.json'))); r=random.Random(f'si{k}'); S=None; h_=[]
    for n in range(4):
        E=r.sample(BX,3); sh='[실제 기출]\n'+'\n\n'.join(f'<문항 {i+1}>\n{bshow(*x) if n==0 else kshow(*x)}\n</문항 {i+1}>' for i,x in enumerate(E if n==0 else r.sample(HX,3)))
        p=WP%lab.PSG[k] if n==0 else (CP%(lab.PSG[k],show1(*S))).replace("- <보기>가 있으면 그대로 두거나 조금만 고친다.",RULE+'- <보기>의 상황은 이어 가되 정답을 위해 필요하면 고친다.')
        V=ask3(k,n,p,sh)
        def tr(j):
            Q=list(base['questions']); Q[2]=V[j]
            try: return j,hk1(k,f'SI{n}{j}',dict(marks=[],questions=Q),3)
            except Exception as e: print('재기 실패',k,n,j,type(e).__name__,str(e)[:50],flush=True); return j,None
        with ThreadPoolExecutor(3) as e: R=[t for t in e.map(tr,range(len(V))) if t[1]]
        c=[(m[2][V[j]['answer']-1],V[j],m[2]) for j,m in R if one_(V[j]['bogi']) and not g.item(V[j],V[j]['answer'])]; c=[t for t in c if t[0]>=10]
        if c:
            d,q,m=min(c,key=lambda t:t[0])
            if S is None or d<S[1][S[0]['answer']-1]: S=[q,m]
        if S is None:
            if n==0 and V and R: j,m=R[0]; S=[V[j],m[2]]
            else: return k,h_,[]
        h_.append(round(S[1][S[0]['answer']-1]))
        if h_[-1]<=45: break
    Q=list(base['questions']); Q[2]=S[0]; f=meas(k,'SIF',dict(marks=[],questions=Q)); return k,h_,[dict(t,k=k) for t in f if t['q']['choices']==S[0]['choices']]
ns=lambda s:re.sub(r'\s|[<>＜＞]','',s)
def b44(k,I):
    C=[t for t in I if t['p']>=25 and t['d']>=8 and not g.item(t['q'],cv(t['q']['answer']))]; o=None
    F=[t for t in C if typ(t['q'])=='전체' and t['d']>=60 and not t['q'].get('bogi') and '추론' not in t['q']['stem']]; X=[t for t in C if not t['q'].get('bogi') and typ(t['q'])!='전체']; B=[t for t in C if t['q'].get('bogi') and one_(t['q']['bogi'])]
    for f_,u,w in itertools.product(F,X,B):
        d=[t['d'] for t in(f_,u,w)]; h_=min((u,w),key=lambda t:t['d'])
        if not ap(h_) or h_['d']>=f_['d'] or st.mean(d)>68 or len({ns(t['q']['stem']) for t in(f_,u,w)})<3 or max(sim(a['q'],b['q']) for a,b in itertools.combinations((f_,u,w),2))>.5: continue
        s=(w['src']=='SIF')*3-abs(st.mean(d)-62)
        if o and s<=o[0]: continue
        x=valid(k,[f_,u,w])
        if x: o=(s,x,[f_,u,w])
    return o
def duel8(T,V_,dirn):
    K25.random=type('R',(),dict(Random=lambda s=None:type('Q',(),dict(sample=lambda self,a,n:list(a),choices=lambda self,v,k:random.choices(v,k=k)))())); 
    try: return K25.duel(T,V_,dirn)
    finally: K25.random=random
if __name__=='__main__':
    t0=time.time(); K=setup(); print('한 상황 본보기',len(BX),'상대',len(K25.Y7),flush=True)
    if 'dry' in A44: print(len(WP),RULE in CP.replace("- <보기>가 있으면 그대로 두거나 조금만 고친다.",RULE),[z for z,_ in BX][:5]); sys.exit()
    N=[]
    with ThreadPoolExecutor(6) as e:
        for k,h_,f in e.map(ch3,K): N+=f; print(k,h_,[(round(t['d']),round(t['p'])) for t in f],flush=True)
    print('새 보기 문항',len(N),'/ 10 정답 확률',round(st.mean(t['d'] for t in N)),'단독 점수',round(st.mean(t['p'] for t in N)),round((time.time()-t0)/60,1),'분',flush=True); D={}; T={}; A={}; (H/'sets44').mkdir(exist_ok=True)
    def pool(k):
        P=[t for t in N if t['k']==k]
        for nm in ['CLF']+[f'LG{c}' for c in range(4)]+[f'NA{c}' for c in range(6)]:
            f=H/'q'/f'{k}_{nm}1.json'
            if f.exists(): P+=[dict(t,k=k) for t in meas(k,nm,nz(json.load(open(f))))]
        return k,P+[dict(t,src=f"K3c{t['c']}",k=k) for t in load(k) if not re.search('[㉠-㉭]',str(t['q']))]
    for k,P in map(pool,K):
        b=b44(k,P)
        if not b: print(k,'묶음 없음',flush=True); continue
        D[k]=nz(json.loads(json.dumps(b[1]))); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in b[2]],flush=True)
    print('세트',len(D),'정답 번호',dict(spread(D)),flush=True)
    for k,x in D.items(): T[k]=text(k,x); A[k]=[q['answer'] for q in x['questions']]; (H/'sets44'/f'{k}.txt').write_text(T[k]); (H/'q'/f'{k}_F441.json').write_text(json.dumps(x,ensure_ascii=False))
    def hq(a):
        k,j=a; p=H/'re'/f'{k}_44_{j}.json'
        for _ in range(3):
            if p.exists(): return k,json.load(open(p))['p']
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%T[k],'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        return k,None
    with ThreadPoolExecutor(18) as e: a=[e.submit(hq,(k,j)) for k in T for j in range(8)]; s=[(k,e.submit(h.solve,f'{k}_F44',T[k],M,j,ef='medium')) for k in T for j in range(3)]; Q={}; [Q.setdefault(k,[]).append(p) for k,p in (u.result() for u in a) if p]; S=[(k,u.result()) for k,u in s]
    W={k:[[st.mean(num(p[i][c]) for p in v) for c in range(5)] for i in range(3)] for k,v in Q.items()}; d_={k:[round(W[k][i][A[k][i]-1]) for i in range(3)] for k in W}; bad={k for k,x in S if not x or [cv(c) for c in x['answers']]!=A[k]}; G_=[k for k in T if k not in bad]
    print('새로 잰 난이도',d_,'결함',sorted(bad),'위치별',[round(st.mean(d_[k][i] for k in G_)) for i in range(3)] if G_ else '','평균',round(st.mean(b for k in G_ for b in d_[k])) if G_ else '',flush=True)
    if G_:
        J=[(('O',f'{k}_F44',i,A[k][i],max((c for c in range(5) if c+1!=A[k][i]),key=lambda c:W[k][i][c])+1,T[k]),j) for k in G_ for i in(1,2) for j in(0,1)]
        with ThreadPoolExecutor(12) as e: Y=[r[3] for r in e.map(G.go,J) if r[3]]
        print('고른 2·3번 중심오해',round(100*st.mean(y['decoy']=='중심오해' for y in Y)),'다툼',round(st.mean(float(y['dispute']) for y in Y),2),flush=True); duel8({k:T[k] for k in G_},'F44','duel44')
    print('DONE',round((time.time()-t0)/60,1),'분')
