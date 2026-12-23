"""set47: 본뜬 기출의 문항 옮겨 심기 → 비율 되돌리며 난이도 → 관문 → 세트끼리 붙여 고르기 → 따로 둔 상대로 판정.
PSGT='지문폴더 꼬리표' python3 set47.py 틀파일"""
import sys,os; TAG=os.environ['PSGT'].split()[1]; A47=sys.argv[1:]
from sit44 import *
import ctl46 as B46, set21 as U_
TPL=json.load(open(A47[0])); SEL=['1-3','10-12','19-21','13-15']; CON=['16-18','7-9','25-27','28-30']; BT=json.load(open(H/'bt46.json')); FLOOR=min(BT.values())
R7=lambda s:f'R2027_{s}'
def tp(a):
    """본뜬 기출 세트를 맨 앞 본보기로 두고 옮겨 심는다."""
    k,c=a; e=TPL.get(k.split('_')[1]); f=H/'q'/f'{k}_TP{c}.json'; r=random.Random(f'tp{k}{c}'); own=[e] if e in L.SET and L.SET[e]['items'] else []; Z=own+r.sample([z for z in E3+OT if z!=e],(2 if own and len(L.SET[e]['items'])==3 else 3)-len(own)); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    x0='\n- 아래 지문은 기출 세트 1의 전개를 본떠 쓴 것이다. 그 세트의 문항이 지문의 어느 자리를 왜 겨누는지 보고, 같은 자리를 같은 까닭으로 겨눈다. 모자라거나 옮길 수 없는 문항만 다른 세트에서 가져온다.' if own else ''
    def call(p,w,**kw):
        w.exists() or w.write_text(lab.run_coder(p,M,lite=True,**kw)); x=nz(lab.extract_obj(w.read_text())); assert len(x['questions'])==3 and all(len(q['choices'])==5 and q['answer'] for q in x['questions']); text(k,x); return x
    for _ in range(3):
        if f.exists(): break
        w=f.with_suffix('.raw'); w2=f.with_suffix('.fix')
        try:
            x=call(ASK%(' 세트들의',ADD+x0+'\n- 첫 문항은 글 전체의 이해를, 둘째는 <보기> 없이 추론이나 특정 대상을, 셋째는 <보기>로 적용을 묻는다. 세 발문은 서로 다르다.\n'+RULE.strip(),lab.PSG[k])+lab.OUT,w,shared=sh); b=fl(x)
            if any(b):
                try: y=call(FX%('\n'.join(f'{i+1}번: {", ".join(v)}' for i,v in enumerate(b) if v),lab.PSG[k],json.dumps(dict(questions=x['questions']),ensure_ascii=False))+lab.OUT,w2); x=y if [q['answer'] for q in y['questions']]==[q['answer'] for q in x['questions']] else x
                except Exception as e_: print('고치기 실패',k,c,type(e_).__name__,flush=True)
            f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e_: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,c,type(e_).__name__,str(e_)[:70],flush=True)
    return meas(k,f'TP{c}',json.load(open(f))) if f.exists() else []
sys.path[:0]=[str(H.parent/'pair32')]
import go32 as G2
MKK={tuple(p.stem.rsplit('_',2)[:2]):json.load(open(p))['kind'] for p in (H/'mk').glob('R20*_B.json')}; BR=[(z,i) for z,i in BX if MKK.get((z,str(i))) in('실제','자료')]; BR+=[x for x in BX if x not in BR and MKK.get((x[0],str(x[1])))!='설정']
SRC='''- <보기>의 재료는 맨 위 [원문]에서 아래 지문이 쓰지 않은 것 가운데 고른다. 실제 사례, 작품, 판례, 연구나 실험, 수치, 다른 학자의 견해다. 셋 가운데 적어도 둘은 이런 재료여야 하고, 원문에 정말 없을 때만 갑과 을의 사안을 쓴다. 사실을 지어내거나 원문과 다르게 옮기지 않는다. 지문의 개념어나 단계를 보기 안에 그대로 옮겨 넣지 않는다.
'''
dist=lambda k,nm,i:[st.mean(num(p[i][c]) for p in P) for c in range(5)] if (P:=[json.load(open(p))['p'] for p in (H/'pp').glob(f'{k}_{nm}_[0-9].json')]) else None
def climb(k,base,i,S,rounds=3,stop=55):
    """S=[문항, 고른 비율]. 55 이하가 되면 멈춘다."""
    h_=[round(S[1][S[0]['answer']-1])]
    for n in range(rounds):
        if h_[-1]<=stop: break
        E=random.Random(f'x{k}{i}{n}').sample(HX,3); sh='[실제 기출]\n'+'\n\n'.join(f'<문항 {j+1}>\n{kshow(*x)}\n</문항 {j+1}>' for j,x in enumerate(E)); p=CP%(lab.PSG[k],show1(*S))
        p=p.replace("- <보기>가 있으면 그대로 두거나 조금만 고친다.",(RULE+'- <보기>의 상황은 이어 가되 정답을 위해 필요하면 고친다.') if i==2 else '- <보기>를 두지 않는다.')
        f=H/'q'/f'{k}_Y{i}{n}.json'; w=f.with_suffix('.raw'); V=[]
        for _ in range(3):
            if f.exists(): V=json.load(open(f)); break
            try: w.exists() or w.write_text(lab.run_coder(sh+'\n\n'+p,M,lite=True)); v=[dict(u,answer=cv(u['answer'])) for u in lab.extract_obj(w.read_text())['variants']]; assert len(v)==3 and all(len(u['choices'])==5 and u['answer'] and bool(u.get('bogi'))==(i==2) for u in v); f.write_text(json.dumps(v,ensure_ascii=False))
            except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,i,n,type(e).__name__,str(e)[:60],flush=True)
        def tr(j):
            Q=list(base); Q[i]=V[j]
            try: return j,hk1(k,f'Y{i}{n}{j}',dict(marks=[],questions=Q),3)
            except Exception as e: print('재기 실패',k,i,n,j,type(e).__name__,flush=True); return j,None
        with ThreadPoolExecutor(3) as e: R=[t for t in e.map(tr,range(len(V))) if t[1]]
        c=[(m[i][V[j]['answer']-1],V[j],m[i]) for j,m in R if not g.item(V[j],V[j]['answer']) and (i==1 or one_(V[j]['bogi']))]; c=[t for t in c if t[0]>=15]
        if c:
            ok=[t for t in c if 35<=t[0]<=stop]; d,q,m=max(ok,key=lambda t:t[0]) if ok else min(c,key=lambda t:t[0])
            if d<S[1][S[0]['answer']-1]: S=[q,m]
        h_.append(round(S[1][S[0]['answer']-1]))
    return S,h_
def good(k,I):
    """논리 관문을 통과한 묶음을 모두 찾아 서로 다른 셋까지 고른다."""
    C=[t for t in I if t['d']>=12 and not g.item(t['q'],cv(t['q']['answer']))]; F=[t for t in C if typ(t['q'])=='전체' and t['d']>=60 and not t['q'].get('bogi') and '추론' not in t['q']['stem']]; X=[t for t in C if not t['q'].get('bogi') and typ(t['q'])!='전체']; B=[t for t in C if t['q'].get('bogi') and one_(t['q']['bogi'])]; B=[t for t in B if t['src']=='YF' or t['src'][:2]=='SI'] or B; o=[]
    for f_,u,w in itertools.product(F,X,B):
        d=[t['d'] for t in(f_,u,w)]; h_=min((u,w),key=lambda t:t['d'])
        if not ap(h_) or f_['d']<max(d[1:]) and f_['d']<75 or h_['d']>=f_['d'] or not 45<=st.mean(d)<=66 or len({ns(t['q']['stem']) for t in(f_,u,w)})<3 or max(sim(a['q'],b['q']) for a,b in itertools.combinations((f_,u,w),2))>.5: continue
        o.append((sum(t['src'].startswith('TP') or t['src']=='YF' for t in(f_,u,w)),sum(t['p'] for t in(f_,u,w)),(f_,u,w)))
    o.sort(key=lambda t:(-t[0],-t[1])); P=[]
    for n,s,T in o+sorted(o,key=lambda t:-t[1]):
        ids=[t['q']['choices'][0] for t in T]
        if all(sum(a==b for a,b in zip(ids,z[0]))<=1 for z in P) and (x:=valid(k,list(T))): P.append((ids,nz(json.loads(json.dumps(x))),T))
        if len(P)==3: break
    return P,len(o)
def sr(k):
    f=H/'q'/f'{k}_SR0.json'; w=f.with_suffix('.raw'); sh='[원문]\n'+G2.y.src(k.split('_')[1])[:70000]; E=random.Random(f'sr{k}').sample(BR,3); p='[실제 기출]\n'+'\n\n'.join(f'<문항 {i+1}>\n{bshow(*x)}\n</문항 {i+1}>' for i,x in enumerate(E))+'\n\n'+(WP%lab.PSG[k]).replace('- 정답은 지문의',SRC+'- 정답은 지문의',1)
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try: w.exists() or w.write_text(lab.run_coder(p,M,lite=True,shared=sh)); v=[dict(u,answer=cv(u['answer'])) for u in lab.extract_obj(w.read_text())['variants']]; assert len(v)==3 and all(len(u['choices'])==5 and u['answer'] and u.get('bogi') for u in v); f.write_text(json.dumps(v,ensure_ascii=False)); return v
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,'SR',type(e).__name__,str(e)[:60],flush=True)
    return []
def items(k):
    with ThreadPoolExecutor(5) as e:
        a=[e.submit(tp,(k,c)) for c in(0,1)]; b=[e.submit(lambda c:Z9.wr((k,c))[1],c) for c in(0,1)]; s=e.submit(sr,k); I=[t for u in a+b for t in u.result()]; V=s.result()
    if not I: return k,[],[],'문항 없음'
    base=next(json.load(open(H/'q'/f'{k}_{n}1.json'))['questions'] for n in('TP0','TP1','LG0','LG1') if (H/'q'/f'{k}_{n}1.json').exists())
    if len(V)==3:
        for j,v in enumerate(V): Q=list(base); Q[2]=v; I+=[dict(t,src=f'SI{j}') for t in meas(k,f'SQ{j}',dict(marks=[],questions=Q)) if t['q']['choices']==v['choices']]
    fq=lambda c:[t for t in I if c(t) and not g.item(t['q'],cv(t['q']['answer'])) and t['d']>=15]; Q=list(base); H_={}
    def up(a_):
        i,c=a_
        z=fq(c) or [t for t in I if c(t)]
        if not z: return i,None,None
        t=min(z,key=lambda t:abs(t['d']-50)-(t['p']/10)); P=[json.load(open(p))['p'] for p in (H/'pp').glob(f"{k}_{t['src'] if t['src'][:2]!='SI' else 'SQ'+t['src'][2]}_[0-9].json")]; x=json.load(open(H/'q'/f"{k}_{t['src'] if t['src'][:2]!='SI' else 'SQ'+t['src'][2]}1.json"))['questions']; j=next(j for j,q in enumerate(x) if q['choices']==t['q']['choices']); m=[st.mean(num(p[j][c_]) for p in P) for c_ in range(5)]
        S,hh_=climb(k,base,i,[dict(t['q'],answer=cv(t['q']['answer'])),m]); return i,S[0],hh_
    with ThreadPoolExecutor(2) as e:
        for i,q_,hh_ in e.map(up,((1,lambda t:not t['q'].get('bogi') and typ(t['q'])!='전체' and ap(t)),(2,lambda t:t['src'][:2]=='SI'))):
            if q_: Q[i]=q_; H_[i+1]=hh_
    I+=meas(k,'YF',dict(marks=[],questions=Q)); I=[dict(t,k=k) for t in I]; P,n=good(k,I); return k,I,P,f'난이도 {H_} 문항 {len(I)} 묶음 {n}'
def play(W):
    GG=K25.g; GG.H=H/f'duel48{TAG}'; (GG.H/'duel').mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(20) as e: return [(w[0],w[2],r['hit'],r) for w,(n,r) in zip(W,e.map(GG.duel,W)) if r]
ex=lambda x:st.mean(1/(1+np.exp(x-v)) for v in BT.values())
np=B46.np
if __name__=='__main__':
    t0=time.time(); K=setup(); tm=lambda:f'{(time.time()-t0)/60:.1f}분'; print('지문',len(K),{k:TPL.get(k.split("_")[1]) for k in K},flush=True)
    if 'dry' in A47: print([len(BT),round(FLOOR,2),len(HX),len(BX)]); sys.exit()
    ALL_=[]; BN={}
    def safe_(k):
        try: return items(k)
        except Exception as e: import traceback; return k,[],[],'오류 '+traceback.format_exc()[-260:].replace('\n',' ')
    with ThreadPoolExecutor(5) as e:
        for k,I,P,m in e.map(safe_,K): ALL_+=I; BN[k]=P; print(k,m,'→',len(P),[[(t['src'],round(t['d'])) for t in z[2]] for z in P],tm(),flush=True)
    c=collections.Counter()
    for k in K:
        for i,z in enumerate(BN[k]): spread({f'{k}{i}':z[1]})
    # 정답 번호는 세트마다 서로 다르게, 전체로 고르게 다시 놓는다
    allx={f'{k}|{i}':z[1] for k in K for i,z in enumerate(BN[k])}; spread(allx)
    TX={n:text(n.split('|')[0],x) for n,x in allx.items()}; G1=play([(n.replace('|','b')+'_T',t,R7(o),K25.RT[R7(o)],1+(i+j)%2,'') for j,(n,t) in enumerate(TX.items()) for i,o in enumerate(SEL)]); by=collections.defaultdict(list); [by[a[:-2]].append((a[:-2],o,h_)) for a,o,h_,_ in G1]
    ch={}
    for k in K:
        s={n:B46.bt(by[n.replace('|','b')],BT)[n.replace('|','b')] for n in TX if n.split('|')[0]==k and by[n.replace('|','b')]}
        if s: ch[k]=max(s,key=s.get); print(k,'고르기',{n[-1]:round(float(v),2) for n,v in s.items()},flush=True)
    (H/f'final48_{TAG}').mkdir(exist_ok=True); T={k:TX[n] for k,n in ch.items()}; D={k:allx[n] for k,n in ch.items()}; A={k:[q['answer'] for q in x['questions']] for k,x in D.items()}
    for k in T: (H/f'final48_{TAG}'/f'{k}.txt').write_text(T[k]); (H/f'final48_{TAG}'/f'{k}.json').write_text(json.dumps(D[k],ensure_ascii=False))
    print('완성',len(T),'/',len(K),'정답 번호',dict(collections.Counter(a for v in A.values() for a in v)),tm(),flush=True)
    def hq(a):
        k,j=a; p=H/'re'/f'{k}_48_{j}.json'
        for _ in range(3):
            if p.exists(): return k,json.load(open(p))['p']
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%T[k],'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        return k,None
    with ThreadPoolExecutor(18) as e: a=[e.submit(hq,(k,j)) for k in T for j in range(8)]; s=[(k,e.submit(h.solve,f'{k}_F48',T[k],M,j,ef='medium')) for k in T for j in range(3)]; Q={}; [Q.setdefault(k,[]).append(p) for k,p in (u.result() for u in a) if p]; S=[(k,u.result()) for k,u in s]
    W={k:[[st.mean(num(p[i][c]) for p in v) for c in range(5)] for i in range(3)] for k,v in Q.items()}; d_={k:[round(W[k][i][A[k][i]-1]) for i in range(3)] for k in W}; bad={k for k,x in S if not x or [cv(c) for c in x['answers']]!=A[k]}; G_=[k for k in T if k not in bad]
    print('새로 잰 난이도',d_,'결함',sorted(bad),flush=True); J=[(('O',f'{k}_F48',i,A[k][i],max((c for c in range(5) if c+1!=A[k][i]),key=lambda c:W[k][i][c])+1,T[k]),j) for k in G_ for i in(1,2) for j in(0,1)]
    with ThreadPoolExecutor(12) as e: Y=[r[3] for r in e.map(G.go,J) if r[3]]
    G2=play([(f'{k}_D',T[k],R7(o),K25.RT[R7(o)],z,'') for k in G_ for o in CON for z in(1,2)]); b2=collections.defaultdict(list); [b2[a[:-2]].append((a[:-2],o,h_)) for a,o,h_,_ in G2]; s2={k:round(float(B46.bt(b2[k],BT)[k]),2) for k in G_}
    mo=st.mean(y['decoy']=='중심오해' for y in Y); ds=st.mean(float(y['dispute']) for y in Y); ps=[round(st.mean(d_[k][i] for k in G_)) for i in range(3)]; av=st.mean(b for k in G_ for b in d_[k]); hit=st.mean(ex(v) for v in s2.values()); low=sum(v<FLOOR for v in s2.values())/len(s2)
    print('세기',s2,'들킨 이유',collections.Counter(x['aspect'] for _,_,h_,r in G2 if h_ for x in r['reasons']).most_common(6)); res=dict(완성=f'{len(G_)}/{len(K)}',난이도=round(av),위치별=ps,환산들킨비율=round(float(hit),3),날것=round(st.mean(h_ for _,_,h_,_ in G2),3),기출아래=round(low,2),중심오해=round(mo,2),다툼=round(ds,2))
    ok=dict(완성=len(G_)>=.7*len(K),난이도=av<=68,순서=ps[0]==max(ps),들킴=hit<=.6,기출범위=low<=.2,중심오해=mo>=.45,다툼=ds<=3); print('판정',res,ok,'통과' if all(ok.values()) else '불합격'); print('DONE',tm())
