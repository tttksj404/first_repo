"""mis36: 글의 중심을 놓친 독자의 생각을 끌리는 오답으로 쓴다."""
import sys; A36=sys.argv[1:]; sys.argv=['x','../pair32/psg','p32']
import kill26 as B6; from kill26 import *
import logic35 as G
def lgR():
    o=[]
    for s,z,i,a,d,x in G.J:
        v=[json.load(open(p)) for p in (H/'lg').glob(f'{z}_{i}_*.json')]
        if s=='R' and i>0 and L.AN(z) and len(v)==2 and all(y['decoy']=='중심오해' for y in v): o.append((z,i))
    return o
EX=lgR()
MP='''위는 실제 기출 문항들이다. 사람들이 가장 많이 고른 오답을 보라. 문장 하나를 비튼 말이 아니라, 글이 바로잡으려는 생각이나 글의 중심 구분을 놓친 사람이 스스로 품을 생각이다.

아래 지문으로 문항 셋을 만든다.
1) 먼저 이 글을 대강 읽은 사람이 품을 생각 넷을 적는다. 글이 바로잡는 통념, 두 입장이나 개념의 차이를 놓친 생각, 한 입장의 주장을 다른 데까지 넓힌 생각 따위다. 넷은 서로 다른 데서 나와야 한다.
2) 첫 문항은 글 전체의 이해를 묻는다. 둘째와 셋째 문항은 추론하거나 새 경우, 자료, 다른 입장에 옮기게 한다. 둘 가운데 하나는 <보기>를 둔다.
3) 둘째와 셋째 문항에는 1)의 생각 하나씩을 그 물음에 맞는 말로 옮겨 오답으로 둔다. 그 생각을 가진 사람에게는 당연해 보여야 하고, 글의 중심을 이해한 사람은 왜 아닌지 바로 말할 수 있어야 한다.
4) 정답은 글의 중심 구분을 그 경우에 옮겼을 때 나오는 말이다. 지문 문장을 바꿔 쓴 것이 아니다. 나머지 오답도 같은 물음에 대한 다른 대답이어야 한다.
- 문장 꼴과 길이는 기출을 따르고 내용과 표현은 가져오지 않는다. 선지는 소재에 관한 말이지 글을 해설하는 말이 아니다. 다툴 수 있는 문항은 실패다.
- 표시(㉠ 따위)와 비율 표시는 쓰지 않는다. 도구를 쓰지 않는다.

[지문]
%s

출력 JSON에는 "misreadings":["","","",""]를 맨 앞에 넣는다.
'''
def wr(a):
    k,b=a; f=H/'q'/f'{k}_MI{b}.json'; w=f.with_suffix('.raw'); c=EX[:]; random.Random(f'mi{k}').shuffle(c); Z=(c+c)[b*4:b*4+4]
    sh='[실제 기출]\n'+'\n\n'.join(f'<문항 {i+1}>\n{kshow(*x)}\n</문항 {i+1}>' for i,x in enumerate(Z))
    for _ in range(3):
        if f.exists(): break
        try: w.exists() or w.write_text(lab.run_coder(MP%lab.PSG[k]+lab.OUT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); x['marks']=[]; x['questions']=[dict(q,answer=cv(q['answer'])) for q in x['questions']]; assert len(x['questions'])==3 and all(len(q['choices'])==5 for q in x['questions']) and '고른 비율' not in str(x); text(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,b,type(e).__name__,str(e)[:70],flush=True)
    return k,(meas(k,f'MI{b}',json.load(open(f))) if f.exists() else [])
def pk(k,src,i,a):
    P=[json.load(open(p))['p'] for p in (H/'pp').glob(f'{k}_{src}_[0-9].json')]; m=[st.mean(num(p[i][c]) for p in P) for c in range(5)]; return max((c for c in range(5) if c+1!=a),key=lambda c:m[c])+1
def cls(t):
    """끌리는 오답이 두 번 모두 중심오해인가. 후보 세트 안에서의 문항 번호를 찾아 분류한다."""
    k,src=t['k'],t['src']; x=json.load(open(H/'q'/f'{k}_{src}1.json')); i=next(j for j,q in enumerate(x['questions']) if q['choices']==t['q']['choices']); a=int(cv(t['q']['answer'])); return [G.go(((f'O',f'{k}_{src}',i,a,pk(k,src,i,a),text(k,x)),j))[3] for j in(0,1)]
def ap(t): return typ(t['q'])=='보기' or bool(re.search('추론|평가|문제를 제기|입장|관점|사례|적용',t['q']['stem']))
def bun(k,I):
    C=[t for t in I if t['p']>=25 and t['d']>=8]; F=[t for t in C if typ(t['q'])=='전체' and t['d']>=60]; K_=[t for t in C if ap(t) and t.get('core')]; o=None
    for f_ in F:
        for u in K_:
            for w in C:
                if w is u or w is f_ or typ(w['q'])=='전체' or u['d']>min(w['d'],f_['d']) or st.mean([f_['d'],u['d'],w['d']])>68: continue
                if typ(w['q'])==typ(u['q'])=='표지' or max(sim(a['q'],b['q']) for a,b in itertools.combinations((f_,u,w),2))>.5: continue
                s=f_['p']+u['p']+w['p']
                if o and s<=o[0]: continue
                T=[f_]+sorted((u,w),key=lambda t:ORD[typ(t['q'])]); x=valid(k,T)
                if x: o=(s,x,T)
    return o
if __name__=='__main__':
    t0=time.time(); K=setup(); print('본보기',len(EX),'지문',len(K),flush=True)
    if 'dry' in A36: print(len(MP%lab.PSG[K[0]]),[len(kshow(*x)) for x in EX]); sys.exit()
    with ThreadPoolExecutor(8) as e: R=list(e.map(wr,[(k,b) for k in K for b in(0,1)]))
    N=[dict(t,k=k) for k,r in R for t in r]; print('답 일치',len(N),'/',3*len(R),'정답 확률',round(st.mean(t['d'] for t in N)),'50 이하',sum(t['d']<=50 for t in N),'단독 점수',round(st.mean(t['p'] for t in N)),flush=True)
    with ThreadPoolExecutor(12) as e:
        for t,c in zip(N,e.map(cls,N)): t['c']=c; t['core']=all(y and y['decoy']=='중심오해' for y in c)
    V=[y for t in N if typ(t['q'])!='전체' for y in t['c'] if y]; print('새 추론·적용 문항 중심오해',round(100*sum(y['decoy']=='중심오해' for y in V)/len(V)),'옮김',round(100*sum(int(y['transfer']) for y in V)/len(V)),'| 중심오해 문항 정답 확률',round(st.mean([t['d'] for t in N if t['core']] or [0])),flush=True)
    T={}; ds=[]; (H/'sets36').mkdir(exist_ok=True)
    for k in K:
        O=[dict(t,src=f"K3c{t['c']}",k=k) for t in load(k)]
        for t in O:
            if ap(t) and t['d']<=62 and t['p']>=25 and (H/'pp').exists():
                try: t['core']=all(y and y['decoy']=='중심오해' for y in cls(t))
                except Exception as e: t['core']=False; print('분류 못 함',k,t['src'],type(e).__name__)
        b=bun(k,[t for t in N if t['k']==k]+O)
        if not b: print(k,'묶음 없음',flush=True); continue
        s,x,S=b; T[k]=text(k,x); ds.append([t['d'] for t in S]); (H/'q'/f'{k}_F361.json').write_text(json.dumps(x,ensure_ascii=False)); (H/'sets36'/f'{k}.txt').write_text(T[k]); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in S],flush=True)
    print('세트',len(T),'위치별 정답 확률',[round(st.mean(d[i] for d in ds)) for i in range(3)] if ds else '',flush=True)
    if T: duel(T,'F36','duel36')
    print('DONE',round((time.time()-t0)/60,1),'분')
