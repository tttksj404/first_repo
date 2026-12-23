"""lab15: 진술을 많이 만들어 예비시험으로 고른다. J1 G1 발문 유지, J2 발문 종류를 맞는 기출 세트에서 따온다."""
import sys; ARG=sys.argv[1:]
from lab9 import *
import lab14 as L, hard as h, re, random, statistics as st
cv=lambda s:int(re.sub(r'\D','',str(s).translate(str.maketrans('①②③④⑤','12345'))) or 0)
POOL='''"right"에는 이 물음에 비추어 옳은 진술 8개, "wrong"에는 옳지 않은 진술 10개를 쓴다. 진술 하나하나가 그대로 선지가 될 문장이다. 한 문항의 진술은 모두 같은 물음에 대한 대답이어야 하고 길이는 20자에서 60자까지 고르지 않게 한다.
- wrong은 글을 성실히 읽은 사람 셋 가운데 하나가 옳다고 여길 만해야 한다. 지문 문장의 술어 하나를 반대로 바꾼 말은 쓰지 않는다. 글의 말로 자연스럽게 이어지지만 조건, 주체, 범위, 순서, 비교의 기준 가운데 하나가 글과 맞지 않게 한다. 그래도 꼼꼼히 확인하면 틀림이 분명해야 한다.
- right는 처음 보면 글과 어긋나 보이거나 글에 없는 말처럼 보이지만, 떨어진 두 곳을 이으면 분명히 옳은 진술이다. 지문 문장을 바꿔 쓴 말은 둘까지만 쓴다.
'''
FMT='JSON만 낸다: {"marks":[{"mark":"㉠","phrase":"지문에 그대로 있는 구절"}],"questions":[{"stem":"발문","bogi":"보기 글 또는 빈 문자열","ask":"옳은 것을 고르는 발문이면 right, 옳지 않은 것을 고르는 발문이면 wrong","right":[8개],"wrong":[10개]} 3개]}'
def pool(k,v):
    f=H/'pool15'/f'{k}_{v}.json'; f.parent.mkdir(exist_ok=True); Z=L.pick(k); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{L.show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    if v=='J1':
        b=json.load(open(H/'q'/f'{k}_G11.json')); ask='아래 지문과 발문 셋을 그대로 두고 발문마다 선지 후보를 쓴다. 발문, 보기, 표시는 글자까지 그대로 옮긴다.\n\n[발문]\n'+json.dumps(dict(marks=b.get('marks',[]),questions=[dict(stem=q['stem'],bogi=q.get('bogi','')) for q in b['questions']]),ensure_ascii=False)
    else:
        z=Z[random.Random(f'h{k}').randrange(3)]; n=Z.index(z)+1; ask=f'아래 지문에 붙일 문항 3개의 발문과 선지 후보를 쓴다. 세 발문은 기출 세트 {n}의 발문 셋과 물음의 종류, 순서, 겨누는 방식을 같게 한다. 그 세트가 특정 대상을 두고 물으면 이 지문에서 같은 구실을 하는 대상을 골라 묻고, 표시(㉠ 따위)나 <보기>는 그 세트가 쓴 자리에만 쓴다. <보기>는 지문의 조건을 하나씩 대응시킨 사례가 아니라 그 세트의 보기처럼 제 나름의 맥락이 있는 자료나 상황 하나로 쓴다. 내용과 문장은 가져오지 않는다.'
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try:
            w=f.with_suffix('.raw'); w.exists() or w.write_text(lab.run_coder(L.RULE+'\n'+ask+'\n\n'+POOL+f'\n도구를 쓰지 않는다.\n\n[지문]\n{lab.PSG[k]}\n\n'+FMT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); Q=x['questions']; assert len(Q)==3 and all(len(q['right'])>=6 and len(q['wrong'])>=7 and q['ask'] in('right','wrong') for q in Q)
            if v=='J1':
                for q,o in zip(Q,b['questions']): q['stem'],q['bogi']=o['stem'],o.get('bogi','')
                x['marks']=b.get('marks',[])
            lab.I.merge(k,dict(x,questions=[dict(q,choices=q['right'][:5],answer=1,explain='') for q in Q])); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,v,type(e).__name__,str(e)[:90],flush=True)
RATE='''다음은 LEET 언어이해 지문과 발문, 그리고 진술들이다. 진술마다 윗글(과 보기)에 비추어 옳은 진술일 가능성을 0~100으로 매긴다. 도구를 쓰지 않는다.

[지문]
%s

[발문] %s
%s
[진술]
%s

JSON 하나로만 답한다: {"p":[진술 순서대로 %d개의 숫자]}'''
def rate(a):
    k,v,i,m,j=a; f=H/'rate15'/f'{k}_{v}_{i}_{m.split("-")[1]}{j}.json'; f.parent.mkdir(exist_ok=True); q=pool(k,v)['questions'][i]; S=q['right']+q['wrong']; o=list(range(len(S))); random.Random(f'{k}{v}{i}{j}').shuffle(o)
    for _ in range(3):
        if f.exists(): return a,json.load(open(f))
        try:
            mk=lab.PSG[k]
            for t in pool(k,v).get('marks',[]): mk=mk.replace(t['phrase'],t['mark']+t['phrase'],1)
            x=lab.extract_obj(lab.run_coder(RATE%(mk,q['stem'],'<보기> '+q['bogi'] if q['bogi'] else '','\n'.join(f'{n+1}. {S[c]}' for n,c in enumerate(o)),len(S)),m,lite=True,effort='low' if 'haiku' in m else 'medium',once=True)); p=[float(re.sub(r'[^0-9.]','',str(c)) or 0) for c in x['p']]; assert len(p)==len(S)
            r=[0]*len(S)
            for n,c in enumerate(o): r[c]=p[n]
            f.write_text(json.dumps(r))
        except Exception as e: pass
    return a,None
bi=lambda s:{s[i:i+2] for i in range(len(s)-1)}; near=lambda a,b:len(bi(a)&bi(b))/max(1,min(len(bi(a)),len(bi(b))))
def choose(q,hp,op):
    nr=len(q['right']); S=q['right']+q['wrong']; R=[c for c in range(nr) if op[c]>=80]; W=[c for c in range(nr,len(S)) if op[c]<=20]; R.sort(key=lambda c:hp[c]); W.sort(key=lambda c:-hp[c])
    a,b=(R,W) if q['ask']=='right' else (W,R)
    if not a: return None
    s=[a[0]]
    for lim in(.55,1.1):
        for c in b:
            if len(s)<5 and c not in s and all(near(S[c],S[d])<lim for d in s): s.append(c)
    if len(s)<5: return None
    s.sort(key=lambda c:len(S[c])); return dict(stem=q['stem'],bogi=q['bogi'],choices=[S[c] for c in s],answer=s.index(a[0])+1,explain='')
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); VV=[a for a in ARG if a[0]=='J'] or ['J1','J2']; A=[(k,v) for v in VV for k in Y7]
    with ThreadPoolExecutor(16) as e: P={a:x for a,x in zip(A,e.map(lambda a:pool(*a),A)) if x}
    print('후보',len(P),'/',len(A),round((time.time()-t0)/60,1),'분',flush=True); J=[(k,v,i,m,j) for k,v in P for i in range(3) for m,n in(('claude-haiku-5-5',4),(M,1)) for j in range(n)]
    with ThreadPoolExecutor(20) as e: r=dict(e.map(rate,J))
    print('채점',sum(x is not None for x in r.values()),'/',len(J),round((time.time()-t0)/60,1),'분',flush=True); T={}
    for (k,v),x in P.items():
        Q=[]
        for i,q in enumerate(x['questions']):
            hs=[r[(k,v,i,'claude-haiku-5-5',j)] for j in range(4) if r.get((k,v,i,'claude-haiku-5-5',j))]; op=r.get((k,v,i,M,0)); Q.append(choose(q,[st.mean(c) for c in zip(*hs)],op) if hs and op else None)
        if None in Q: print('고르기 실패',k,v,[q is not None for q in Q]); continue
        y=dict(marks=x.get('marks',[]),questions=Q); (H/'q'/f'{k}_{v}1.json').write_text(json.dumps(y,ensure_ascii=False)); T[(k,v)]=sq(lab.I.merge(k,y))
    print('완성',len(T),'/',len(A),flush=True)
    with ThreadPoolExecutor(2) as e:
        z=e.submit(score,T,VV,B=False)
        with ThreadPoolExecutor(10) as e2: O=list(e2.map(lambda a:(a,h.solve(f'{a[0]}_K{a[1]}',T[a[:2]],M,a[2],ef='medium')),[(*a,j) for a in T for j in range(2)]))
        z.result()
    for v in VV: print(v,'Opus 답 일치',round(st.mean(cv(x['answers'][i])==cv(json.load(open(H/'q'/f'{a[0]}_{v}1.json'))['questions'][i]['answer']) for a,x in O if x and a[1]==v for i in range(3)),3))
    print('DONE',round((time.time()-t0)/60,1),'분')
