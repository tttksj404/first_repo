"""log39: 옮겨 심기 + 중심오해 오답 + 선지 관문."""
import sys; A39=sys.argv[1:]; sys.argv=['x','../pair32/psg','p32']
import mis36 as M6; from mis36 import *
import nat28 as N8, gate39 as g
E3=[z for z in dict.fromkeys(z for z,_ in EX) if len(L.SET[z]['items'])==3]; OT=[z for z in N8.KS if z not in E3]
ADD=N8.A7.HOOK+'''
- 둘째와 셋째 문항에서 가장 끌리는 오답은 글의 중심 구분을 놓친 독자가 스스로 품을 생각이다. 글이 바로잡는 통념이나 두 입장의 차이를 놓친 생각을 그 물음에 맞는 말로 옮긴다. 문장 하나의 낱말만 비튼 오답으로 채우지 않는다.
- 정답을 더 자세하거나 조심스럽게 쓰지 않는다. 다섯 선지는 길이와 말투, 단정하는 정도가 비슷해야 하고 정답이 가장 길어서는 안 된다. 왜 그런지를 선지 안에 달지 않는다.
- 표시(㉠ 따위) 대신 대상의 이름을 부른다.'''
FX='''아래 문항들의 선지 꼴만 고친다. 옳고 그름, 묻는 내용, 정답 번호는 그대로 둔다.
- 지적된 문항에서 정답에 붙은 군말과 까닭을 덜고, 다섯 선지의 길이와 말투를 고르게 한다. 정답이 혼자 가장 길거나 짧으면 안 된다. 오답에만 '모두, 반드시, 전혀' 같은 말이 있으면 없앤다.
- 줄이다가 옳고 그름이 흐려지면 안 된다. 지적되지 않은 문항은 그대로 옮긴다. 도구를 쓰지 않는다.
[지적]
%s

[지문]
%s

[문항]
%s
'''
nz=lambda x:dict(x,marks=[],questions=[dict(q,answer=cv(q['answer'])) for q in x['questions']])
def fl(x): return [g.item(q,q['answer']) for q in x['questions']]
def wr(a):
    k,c=a; f=H/'q'/f'{k}_LG{c}.json'; r=random.Random(f'lg{k}{c}'); Z=r.sample(E3,min(1,len(E3)))+r.sample(OT,2); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    def call(p,w,**kw):
        w.exists() or w.write_text(lab.run_coder(p,M,lite=True,**kw)); x=nz(lab.extract_obj(w.read_text())); assert len(x['questions'])==3 and all(len(q['choices'])==5 for q in x['questions']); text(k,x); return x
    for _ in range(3):
        if f.exists(): break
        w=f.with_suffix('.raw'); w2=f.with_suffix('.fix')
        try:
            x=call(ASK%(' 세트들의',ADD,lab.PSG[k])+lab.OUT,w,shared=sh); b=fl(x)
            if any(b):
                try: y=call(FX%('\n'.join(f'{i+1}번: {", ".join(v)}' for i,v in enumerate(b) if v),lab.PSG[k],json.dumps(dict(questions=x['questions']),ensure_ascii=False))+lab.OUT,w2); x=y if [q['answer'] for q in y['questions']]==[q['answer'] for q in x['questions']] else x
                except Exception as e: print('고치기 실패',k,c,type(e).__name__,flush=True)
            f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,c,type(e).__name__,str(e)[:70],flush=True)
    return k,(meas(k,f'LG{c}',json.load(open(f))) if f.exists() else [])
def spread(D):
    """정답 번호를 고르게. ㄱㄴ 조합이나 짧은 이름 선지는 두고 나머지만 자리를 바꾼다."""
    n=collections.Counter(); r=random.Random(39)
    fixed=lambda q:any(re.match('[ㄱ-ㅎ]',c.strip()) for c in q['choices'])
    for x in D.values(): n.update(cv(q['answer']) for q in x['questions'] if fixed(q))
    for x in D.values():
        for q in x['questions']:
            a=cv(q['answer'])
            if fixed(q): continue
            t=min(range(1,6),key=lambda j:(n[j],r.random())); o=[c for i,c in enumerate(q['choices']) if i!=a-1]; r.shuffle(o); o.insert(t-1,q['choices'][a-1]); q['choices']=o; q['answer']=t; q['explain']=''; n[t]+=1
    return n
if __name__=='__main__':
    t0=time.time(); K=setup(); print('본보기',len(E3),len(OT),'지문',len(K),flush=True)
    if 'dry' in A39: x=json.load(open(H/'q'/f'{K[0]}_MI0.json')); print(fl(nz(x)),len(ASK%(' 세트들의',ADD,lab.PSG[K[0]])),spread({K[0]:nz(x)}),bool(FX%('','',''))); sys.exit()
    with ThreadPoolExecutor(8) as e: R=list(e.map(wr,[(k,c) for k in K for c in range(4)]))
    N=[dict(t,k=k) for k,r in R for t in r]
    if len(N)<60: print('측정이 모자람',len(N),'- 한도나 오류를 보고 다시 돌린다'); sys.exit(1)
    for t in N: t['g']=not g.item(t['q'],cv(t['q']['answer']))
    print('답 일치',len(N),'/',3*len(R),'관문 통과',round(100*st.mean(t['g'] for t in N)),'정답 확률',round(st.mean(t['d'] for t in N)),'50 이하',sum(t['d']<=50 for t in N),'단독 점수',round(st.mean(t['p'] for t in N)),round((time.time()-t0)/60,1),'분',flush=True)
    P={k:[t for t in N if t['k']==k and t['g']] for k in K}
    for k in K:
        for nm in ['MI0','MI1']+[f'NA{c}' for c in range(6)]:
            f=H/'q'/f'{k}_{nm}1.json'
            if f.exists(): P[k]+=[dict(t,k=k) for t in meas(k,nm,nz(json.load(open(f)))) if not g.item(t['q'],cv(t['q']['answer']))]
        P[k]+=[dict(t,src=f"K3c{t['c']}",k=k) for t in load(k) if not g.item(t['q'],cv(t['q']['answer']))]
    C_=[t for k in K for t in P[k] if ap(t) and t['p']>=25 and t['d']<=64]
    def core(t):
        try: return all(y and y['decoy']=='중심오해' for y in cls(t))
        except Exception as e: print('분류 못 함',t['k'],t['src'],type(e).__name__,flush=True); return False
    with ThreadPoolExecutor(10) as e:
        for t,v in zip(C_,e.map(core,C_)): t['core']=v
    print('어려운 추론·적용 후보',len(C_),'중심오해',sum(t['core'] for t in C_),flush=True); D={}
    for k in K:
        b=bun(k,P[k])
        if b: D[k]=nz(json.loads(json.dumps(b[1]))); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in b[2]],flush=True)
        else: print(k,'묶음 없음',len(P[k]),flush=True)
    print('세트',len(D),'정답 번호',dict(spread(D)),flush=True); T={k:text(k,x) for k,x in D.items()}; A={k:[q['answer'] for q in x['questions']] for k,x in D.items()}; (H/'sets39').mkdir(exist_ok=True); [((H/'sets39'/f'{k}.txt').write_text(T[k]),(H/'q'/f'{k}_F391.json').write_text(json.dumps(D[k],ensure_ascii=False))) for k in T]
    def hq(a):
        k,j=a; p=H/'re'/f'{k}_39_{j}.json'
        for _ in range(3):
            if p.exists(): return k,json.load(open(p))['p']
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%T[k],'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        return k,None
    with ThreadPoolExecutor(18) as e: a=[e.submit(hq,(k,j)) for k in T for j in range(8)]; s=[(k,e.submit(h.solve,f'{k}_F39',T[k],M,j,ef='medium')) for k in T for j in range(3)]; Q={}; [Q.setdefault(k,[]).append(p) for k,p in (u.result() for u in a) if p]; S=[(k,u.result()) for k,u in s]
    W={k:[round(st.mean(num(p[i][A[k][i]-1]) for p in v)) for i in range(3)] for k,v in Q.items()}; bad={k for k,x in S if not x or [cv(c) for c in x['answers']]!=A[k]}; G_=[k for k in T if k not in bad]; print('새로 잰 난이도',W,'결함',sorted(bad),'위치별',[round(st.mean(W[k][i] for k in G_)) for i in range(3)] if G_ else '','평균',round(st.mean(b for k in G_ for b in W[k])) if G_ else '',flush=True)
    if G_: duel({k:T[k] for k in G_},'F39','duel39')
    print('DONE',round((time.time()-t0)/60,1),'분')
