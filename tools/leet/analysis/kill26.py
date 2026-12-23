"""kill26: 진짜처럼 보이는 문항의 뼈대를 두고 정답·핵심 오답 한 쌍만 재서 갈아 끼운다."""
import sys; A26=sys.argv[1:]; sys.argv=['x']+(A26[:2] or ['../pair32/psg','p32'])
import kill25 as B5; from kill25 import *
BASE=A26[2] if len(A26)>2 else 'S2'
AL='''아래 LEET 언어이해 세트의 문항마다, 그 문항의 선지 자리에 그대로 끼워 넣을 후보를 쓴다. 문항 셋 각각 "right" 6개(그 발문과 보기에 비추어 옳은 진술)와 "wrong" 8개(옳지 않은 진술)다.

- 이미 있는 다섯 선지와 문장 꼴, 길이, 말투, 다루는 대상을 맞춘다. 섞어 놓으면 원래 선지와 구별되지 않아야 한다. 이미 있는 선지와 같은 내용은 쓰지 않는다.
- wrong은 지문의 큰 흐름과 맞고 그 입장이라면 당연히 할 법한 말로 들리지만, 지문의 한 대목과 분명히 어긋난다. 후보마다 어긋나는 대목을 다르게 한다.
- right는 지문이 그대로 말한 적이 없어 틀린 말로 보이기 쉽지만, 떨어진 두 대목을 이으면 반드시 옳다. 후보마다 잇는 대목을 다르게 한다.
- 지문에 근거가 없어 다툴 수 있는 진술은 쓰지 않는다. 지문을 해설하는 말투를 쓰지 않는다. 도구를 쓰지 않는다.
JSON만 낸다: {"items":[{"right":[6개],"wrong":[8개]} 3개]}

[세트]
'''
NEG=re.compile('않은|아닌|없는 것|틀린|거리가 먼')
def alts(k,x):
    f=H/'q'/f'{k}_AL{BASE}.json'
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try: y=lab.extract_obj(lab.run_coder(AL+text(k,x),M,lite=True))['items']; assert len(y)==3 and all(len(a['right'])>=5 and len(a['wrong'])>=6 for a in y); f.write_text(json.dumps(y,ensure_ascii=False)); return y
        except Exception as e: print('다시',k,type(e).__name__,str(e)[:60],flush=True)
def put(q,a,r,w,drop):
    """r: 옳은 후보 번호, w: 틀린 후보 번호. 정답과 오답 하나만 바꾼다."""
    neg=bool(NEG.search(q['stem'])); key,dec=(a['wrong'][w],a['right'][r]) if neg else (a['right'][r],a['wrong'][w]); c=list(q['choices']); c[q['answer']-1]=key; c[drop]=dec; return dict(q,choices=c)
def hk(k,name,x,n):
    t=text(k,x); o=[]
    for j in range(n):
        p=H/'pp'/f'{k}_{name}_{j}.json'
        for _ in range(3):
            if p.exists(): break
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%t,'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        if p.exists(): o.append(json.load(open(p))['p'])
    return [st.mean(num(z[i][x['questions'][i]['answer']-1]) for z in o) for i in range(3)] if o else [100]*3
def one(k):
    x=json.load(open(H/'q'/f'{k}_{BASE}1.json')); x['questions']=[dict(q,answer=cv(q['answer'])) for q in x['questions']]; a=alts(k,x)
    if not a: return k,[]
    Q=x['questions']; r=random.Random(f'26{k}'); drop=[r.choice([c for c in range(5) if c!=q['answer']-1]) for q in Q]; sc=[{} for _ in range(3)]
    C=[[(n%len(a[i]['right']),(n*3+i)%len(a[i]['wrong'])) for n in range(8)] for i in range(3)]
    def run(n,P,tag):
        y=dict(x,questions=[put(Q[i],a[i],*P[i],drop[i]) for i in range(3)]); return P,hk(k,f'P{BASE}{tag}{n}',y,3)
    with ThreadPoolExecutor(8) as e:
        for P,d in e.map(lambda n:run(n,[C[i][n] for i in range(3)],'a'),range(8)): [sc[i].__setitem__(P[i],d[i]) for i in range(3)]
        G=[]
        for i in range(3):
            m=lambda ax:sorted({c[ax] for c in sc[i]},key=lambda v:st.mean(d for c,d in sc[i].items() if c[ax]==v)); R_,W_=m(0)[:2],m(1)[:3]; z=[(b,c) for b in R_ for c in W_ if (b,c) not in sc[i]]; z=(z+[c for c in itertools.product(range(len(a[i]['right'])),range(len(a[i]['wrong']))) if c not in sc[i] and c not in z])[:4]; G.append(z)
        for P,d in e.map(lambda n:run(n,[G[i][n] for i in range(3)],'b'),range(4)): [sc[i].__setitem__(P[i],d[i]) for i in range(3)]
    top=[sorted(sc[i].items(),key=lambda t:t[1])[:3] for i in range(3)]; O=[]
    for n in range(3): O+=[dict(t,src=f'{t["src"]}') for t in meas(k,f'P{BASE}c{n}',dict(x,questions=[put(Q[i],a[i],*top[i][n][0],drop[i]) for i in range(3)]))]
    O+=meas(k,f'{BASE}m',x); return k,O
if __name__=='__main__':
    t0=time.time(); K=[k for k in setup() if (H/'q'/f'{k}_{BASE}1.json').exists()]; T={}; ds=[]; AA=[]; [lab.PSG.__setitem__(f'{U.TAG}_{p.stem}',p.read_text().strip()) for p in U.DIR.glob('*.txt')]
    with ThreadPoolExecutor(4) as e:
        for k,I in e.map(one,K):
            AA+=I; b=bundle(k,I); lo=sorted(round(t['d']) for t in I)[:4]
            if not b: print(k,'조건을 채우는 묶음 없음',len(I),lo,flush=True); continue
            s,x,S=b; T[k]=sq(lab.I.merge(k,x)) if not re.search('[㉠-㉭]',lab.PSG[k]) else text(k,x); ds+=[t['d'] for t in S]; (H/'q'/f'{k}_K81.json').write_text(json.dumps(x,ensure_ascii=False)); (H/'sets8').mkdir(exist_ok=True); (H/'sets8'/f'{k}.txt').write_text(T[k]); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in S],round((time.time()-t0)/60,1),'분',flush=True)
    v=[t for t in AA if 'c' in t['src']]; print('갈아 끼운 문항(답 일치)',len(v),'정답 확률',round(st.mean(t['d'] for t in v)),'50 이하',sum(t['d']<=50 for t in v),'단독 점수',round(st.mean(t['p'] for t in v)),'| 원래',round(st.mean(t['d'] for t in AA if t['src'].endswith('m'))),round(st.mean(t['p'] for t in AA if t['src'].endswith('m'))),flush=True)
    print('세트',len(T),'정답 확률',round(st.mean(ds)) if ds else '',flush=True)
    if T and 'nod' not in A26: duel(T,'K8','duel26')
    print('DONE',round((time.time()-t0)/60,1),'분')
