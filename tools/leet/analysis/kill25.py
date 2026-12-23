"""kill25: 실제 킬러 문항을 쏠림 수치와 함께 본보기로 주어 옮겨 심고, 기출의 난이도 모양으로 묶는다."""
import sys; ARG3=sys.argv[1:]; sys.argv=['x']+(ARG3[:2] or ['../pair32/psg','p32'])
import itertools, set22 as V; from set22 import *
import kill24 as KL
KT=json.load(open(H/'kill.json')); LIBK=[(z,i) for z,v in KT.items() for i in range(3) if v[i]<=52 and z in L.LIB and L.AN(z)]
def pull(z,i): P=[json.load(open(f))['p'] for f in (H/'kl').glob(f'{z}_*.json')]; return [round(st.mean(num(x[i][c]) for x in P)) for c in range(5)]
def kshow(z,i):
    s=L.SET[z]; q=s['items'][i]; m=pull(z,i); a=KL.ky(z)[i]; d=max((c for c in range(5) if c+1!=a),key=lambda c:m[c])
    return '\n\n'.join(s['para'])+f"\n\n{q['stem']}\n"+(f"<보기> {q['box']}\n" if q['box'] else '')+'\n'.join('①②③④⑤'[c]+' '+re.sub(r'\s*\d*\s*언어\s*(이해)?\s*(\d+)?$','',t)+f' [고른 비율 {m[c]}%]' for c,t in enumerate(q['ch']))+f"\n(정답 {'①②③④⑤'[a-1]}. 많은 사람이 {'①②③④⑤'[d]}에 끌리고 정답을 지나친다)"
KP='''위는 실제 기출에서 정답률이 가장 낮았던 문항들이다. 이 가운데 아래 지문에 어울리는 것을 골라 옮겨 심는다. 서로 다른 문항 셋을 만든다.

[어려움이 생기는 방식]
- 문항마다 짝이 하나 있다. 끌리는 오답 하나와 지나치기 쉬운 정답 하나다. 나머지 셋은 보통 난이도로 둔다.
- 끌리는 오답: 그 입장이나 원리라면 당연히 할 법한 말로 들린다. 지문의 큰 흐름과 맞고 말투도 자연스럽다. 그러나 지문의 한 대목(조건, 범위, 누구의 생각인지, 어느 단계의 일인지)과 분명히 어긋난다.
- 지나치기 쉬운 정답: 지문이 그대로 말한 적이 없어 낯설다. 그 입장이 받아들이지 않을 것, 따로 문제 삼지 않을 것, 어떤 조건에서는 달라질 것을 말한다. 떨어진 두 대목을 이으면 반드시 옳다. 옳지 않은 것을 고르는 문항이면 정답이 그럴듯한 틀린 말이고, 옳은 선지 하나가 틀려 보인다.
- 어려움은 표현을 꼬거나 문장을 길게 해서 만들지 않는다. 지문에 근거가 없어 다툴 수 있는 문항은 실패다. 꼼꼼히 확인한 사람은 누구나 같은 답에 이르러야 한다.
- 문장 꼴과 길이는 기출 문항을 따르고 내용과 소재는 가져오지 않는다. 선지는 소재에 관한 말이지 글을 해설하는 말이 아니다. 비율 표시는 적지 않는다.
- 표시(㉠ 따위)는 쓰지 않는다. 대상은 이름으로 부른다. 도구를 쓰지 않는다.

[지문]
%s

'''
def kl(a):
    k,b=a; f=H/'q'/f'{k}_KI{b}.json'; w=f.with_suffix('.raw'); r=random.Random(f'ki{k}'); c=LIBK[:]; r.shuffle(c); c.sort(key=lambda zi:-2*(L.AN(zi[0])['form']==L.AN(k)['form'])-(L.LIB[zi[0]]['sub']==L.LIB[k]['sub'])-(L.LIB[zi[0]]['sub'] in 'PLSEHA')); Z=c[b*4:b*4+4]
    sh='[실제 기출의 어려운 문항]\n'+'\n\n'.join(f'<문항 {i+1}>\n{kshow(*x)}\n</문항 {i+1}>' for i,x in enumerate(Z))
    for _ in range(3):
        if f.exists(): return json.load(open(f))['questions']
        try:
            w.exists() or w.write_text(lab.run_coder(KP%lab.PSG[k]+lab.OUT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); assert len(x['questions'])==3 and all(len(q['choices'])==5 and cv(q['answer']) and not re.search('고른 비율',str(q)) for q in x['questions']); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,b,type(e).__name__,str(e)[:80],flush=True)
    return []
def meas(k,name,x,ns=3):
    """세 문항 묶음 하나를 재서 문항별 (단독 점수, 난이도, 답 일치)."""
    t=text(k,x); A=[cv(q['answer']) for q in x['questions']]; f=H/'q'/f'{k}_{name}1.json'; f.write_text(json.dumps(x,ensure_ascii=False))
    def hk(j):
        p=H/'pp'/f'{k}_{name}_{j}.json'
        for _ in range(3):
            if p.exists(): return json.load(open(p))['p']
            try: y=lab.extract_obj(lab.run_coder(V.D.OUTP%t if hasattr(V,'D') else KL.D.OUTP%t,'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
    with ThreadPoolExecutor(10) as e: a=[e.submit(ij,(k,name,t,j)) for j in range(3)]; b=[e.submit(h.solve,f'{k}_{name}',t,M,j,ef='medium') for j in range(ns)]; c=[e.submit(hk,j) for j in range(4)]; P=[u.result()[1] for u in a]; S=[u.result() for u in b]; D=[u.result() for u in c]
    P=[p for p in P if p]; D=[d for d in D if d]
    return [dict(q=dict(q,answer=A[i]),marks=x.get('marks',[]),p=st.mean(num(p[i]) for p in P),d=st.mean(num(d[i][A[i]-1]) for d in D),src=name) for i,q in enumerate(x['questions']) if P and D and all(s and cv(s['answers'][i])==A[i] for s in S)]
bi=lambda s:{s[i:i+2] for i in range(len(s)-1)}
def sim(a,b): x,y=[bi(re.sub(r'\s','',' '.join(q['choices']))) for q in(a,b)]; return len(x&y)/min(len(x),len(y))
ORD={'전체':0,'특정':1,'표지':1,'보기':2}
def bundle(k,I,cap=68,kill=50):
    best=None
    for T in itertools.combinations(I,3):
        ty=[typ(t['q']) for t in T]
        if ty.count('보기')>1 and ty.count('보기')==3 or ty.count('전체')>1 or ty.count('표지')>1: continue
        d=[t['d'] for t in T]
        if st.mean(d)>cap or min(d)>kill or min(d)<8: continue
        if max(sim(a['q'],b['q']) for a,b in itertools.combinations(T,2))>.5: continue
        s=sum(t['p'] for t in T)
        if best and s<=best[0]: continue
        T=sorted(T,key=lambda t:ORD[typ(t['q'])]); x=valid(k,T)
        if x: best=(s,x,T)
    return best
def duel(T,V_,dirn):
    g.H=H/dirn; (g.H/'duel').mkdir(parents=True,exist_ok=True); W=[(f'{k}_{V_}',t,y,RT[y],1+i%2,'') for k,t in T.items() for i,y in enumerate(random.Random(f'S{k}').sample(Y7,6))]
    with ThreadPoolExecutor(20) as e: Z=[(w[0],r) for w,(n,r) in zip(W,e.map(g.duel,W)) if r]
    hh={k:st.mean(r['hit'] for n,r in Z if n==f'{k}_{V_}') for k in T}; b=[]; rr=random.Random(1); v=list(hh.values())
    for _ in range(4000): b.append(st.mean(rr.choices(v,k=len(v))))
    b.sort(); print('세트 전체 들킨 비율',round(st.mean(v),3),(round(b[100],2),round(b[-100],2)),{k:round(x,2) for k,x in hh.items()},collections.Counter(x['aspect'] for n,r in Z if r['hit'] for x in r['reasons']).most_common(6),'누락',len(W)-len(Z),flush=True); return Z
def setup():
    lab.REALT.update(RT); U.TXT={p.stem:re.sub('[㉠-㉭]','',p.read_text()).strip() for p in sorted(U.DIR.glob('*.txt'))}; U.SUB={k:U.subj(k) for k in U.TXT}; return [U.prep(k)[0] for k in U.TXT]
if __name__=='__main__':
    t0=time.time(); K=setup(); print('킬러 본보기',len(LIBK),flush=True)
    if 'dry' in ARG3: print(kshow(*LIBK[0])[-600:]); sys.exit()
    with ThreadPoolExecutor(10) as e: N=dict(zip([(k,b) for k in K for b in(0,1)],e.map(kl,[(k,b) for k in K for b in(0,1)])))
    print('작성',sum(map(len,N.values())),'/',6*len(K),round((time.time()-t0)/60,1),'분',flush=True)
    with ThreadPoolExecutor(4) as e: Q=dict(zip(N,e.map(lambda a:meas(a[0],f'KI{a[1]}',dict(marks=[],questions=[dict(q,answer=cv(q['answer'])) for q in N[a]])) if N[a] else [],N)))
    nw=[t for v in Q.values() for t in v]; print('답 일치한 새 문항',len(nw),'/',sum(map(len,N.values())),'정답 확률',round(st.mean(t['d'] for t in nw)),'50 이하',sum(t['d']<=50 for t in nw),'단독 점수',round(st.mean(t['p'] for t in nw)),round((time.time()-t0)/60,1),'분',flush=True); T={}; ds=[]
    for k in K:
        o=[t for t in load(k) if not re.search('[㉠-㉭]',t['q']['stem']+(t['q'].get('bogi') or '')+' '.join(t['q']['choices'])) or t['marks']]; I=[t for b in(0,1) for t in Q[k,b]]+[dict(t,src=f"K3c{t['c']}") for t in o]; B=bundle(k,I)
        if not B: print(k,'난이도 조건을 채우는 묶음 없음',sorted(round(t['d']) for t in I)[:6],flush=True); continue
        s,x,S=B; T[k]=sq(lab.I.merge(k,x)); ds+=[t['d'] for t in S]; (H/'q'/f'{k}_K71.json').write_text(json.dumps(x,ensure_ascii=False)); (H/'sets7').mkdir(exist_ok=True); (H/'sets7'/f'{k}.txt').write_text(T[k]); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in S],flush=True)
    print('세트',len(T),'정답 확률',round(st.mean(ds)),flush=True); duel(T,'K7','duel25'); print('DONE',round((time.time()-t0)/60,1),'분')
