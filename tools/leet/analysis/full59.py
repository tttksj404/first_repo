"""full59: 내 지문에 문항 세 벌을 만들고, 오답은 넉넉히 써서 약한 모델이 실제로 끌린 것만 남긴 뒤, 한쪽 판정으로 고르고 다른 판정으로 확인한다."""
import os,sys,time,random; os.environ['PSGT']='../pair47/one p47'; NM_=sys.argv[1]; sys.argv=['x','../pair47/tpl.json']
from set48 import *
sys.path.insert(0,'../jb'); import lib as Lb
setup(); HD=H.parent/'pair47/hand'; t0=time.time(); P=re.sub(r'[㉠-㉭] ?','',(HD/f'{NM_}.txt').read_text()).strip()
EX='\n\n'.join(f"{q['stem']}\n"+'\n'.join(q['ch']) for k in ('R2024_1-3','R2023_4-6','R2021_7-9','R2020_1-3') for q in Lb.LIB[k]['items'][:3] if not q['box'])[:5000]
KD={'일치':'지문 전체에서 일치하는 것, 또는 일치하지 않는 것을 묻는다.','추론':'떨어진 두 대목을 이어 추론한 것으로 적절한 것, 또는 적절하지 않은 것을 묻는다.','비교':'지문의 두 대상에 ㉠, ㉡을 달고 둘에 관한 설명을 묻는다. 선지마다 다른 축(목표, 근거, 수단, 처지, 다른 인물과의 관계)을 건드린다.','관점':'한 인물이나 집단의 생각으로 적절한 것, 또는 적절하지 않은 것을 묻는다.','구실':'지문의 한 구절에 ㉠을 달고 그 까닭이나 구실을 묻는다.'}
SETS_={'가':['일치','추론','비교'],'나':['일치','구실','관점'],'다':['일치','관점','비교']}
PR='''너는 LEET 언어이해 출제위원이다. 지문은 고치지 않고 문항 셋을 낸다. 도구를 쓰지 않는다. 기억하는 기출 문항이 있으면 쓰지 않는다.
갈래: %s
- 선지는 한 가지 판단만 담는다. 25~45자. 지문의 사실을 한 단계 일반적인 말로 바꾼다. 지문 문장을 옮기거나 뒤집지 않는다. 숫자와 연도를 쓰지 않는다.
- 문항마다 정답 1개와 나머지 후보 8개를 쓴다. '적절하지 않은 것'을 묻는 문항이면 정답은 틀린 진술이고 후보 8개는 모두 맞는 진술이다. 후보는 지문을 급히 읽은 사람이 실제로 정답으로 고를 만해야 한다. 틀린 진술은 범위, 주체, 까닭과 결과, 정도 가운데 하나만 어긋나며 지문으로 틀렸음이 확정된다. 맞는 진술은 지문의 떨어진 곳을 이어야 맞음을 알 수 있다.
- 꾸민 말, 비유, 평을 쓰지 않는다. 시험지의 건조한 말로 쓴다. 세 문항이 묻는 곳은 겹치지 않는다. 세 문항 중 하나 이상은 적절하지 않은 것을 묻는다.
다음은 다른 해 실제 문항의 말투이다. 내용은 가져오지 않는다.
%s

<지문>
%s
</지문>
JSON 하나로만 답한다. marks는 기호를 달 구절이 지문에 나오는 그대로이며 지문에 나온 차례대로 적는다.
{"marks":[["㉠","구절"]],"questions":[{"stem":"","answer_text":"","others":["8개"],"why":""}]}'''
def attract(T,q,opts):
    def f(j):
        o=opts[:]; random.Random(j).shuffle(o)
        try:
            y=lab.extract_obj(lab.run_coder(f'다음 지문을 읽고 문항에 답한다. 선지마다 정답일 확률을 0~100으로 적는다. 합은 100이다. 도구를 쓰지 않는다. JSON만: {{"p":[{len(o)}개]}}\n\n{T}\n\n{q}\n'+'\n'.join(f'({i}) {x}' for i,x in enumerate(o,1)),'claude-haiku-5-5',lite=True,effort='low',once=True)); return dict(zip(o,(num(v) for v in y['p']))) if len(y['p'])==len(o) else None
        except Exception: return None
    with ThreadPoolExecutor(6) as e: r=[x for x in e.map(f,range(6)) if x]
    return {o:st.mean(x[o] for x in r) for o in opts}
def mk(s):
    n=f'f59_{NM_}_{s}'; f=HD/f'{n}.json'
    if not f.exists():
        for _ in range(2):
            try:
                y=lab.extract_obj(lab.run_coder(PR%(' / '.join(f'{i}번 {k}: {KD[k]}' for i,k in enumerate(SETS_[s],1)),EX,P),'claude-opus-5-5',lite=True,effort='high',once=True)); p=P
                for m,w in y['marks']: assert w in p; p=p.replace(w,m+w,1)
                ks=re.findall('[㉠-㉭]',p); assert ks==sorted(ks) and len(y['questions'])==3; break
            except Exception as x: y=None; er=x
        if not y: print(s,'실패',repr(er)[:90]); return
        Q=[]; rg=random.Random(n); pos=rg.sample(range(5),3)
        for q,a in zip(y['questions'],pos):
            w=attract(p,q['stem'],[q['answer_text']]+q['others']); top=sorted(q['others'],key=lambda o:-w[o])[:4]; rg.shuffle(top); top.insert(a,q['answer_text']); Q.append(dict(stem=q['stem'],bogi='',choices=top,answer=a+1))
        (HD/f'{n}.txt').write_text(p+'\n'); f.write_text(json.dumps({'marks':[],'questions':Q},ensure_ascii=False))
    p=(HD/f'{n}.txt').read_text().strip(); x=json.load(open(f)); lab.PSG[n]=p; T=text(n,x); A=[q['answer'] for q in x['questions']]
    def hq(j):
        try: return lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True))['p']
        except Exception: return None
    with ThreadPoolExecutor(9) as e: a=[e.submit(hq,j) for j in range(6)]; v=[e.submit(h.solve,f'{n}_H',T,M,j,ef='medium') for j in range(3)]; W=[z.result() for z in a if z.result()]; S=[z.result() for z in v]
    D=[round(st.mean(num(w[i][A[i]-1]) for w in W)) for i in range(3)]; ok=sum(bool(z) and z['answers']==A for z in S); return n,T,D,ok,A,[z and z['answers'] for z in S]
bt=lambda G:round(float(B46.bt([('u',o,h_) for _,o,h_,_ in G],BT)['u']),2)
def pl(n,T,z): return play([(f'{n}_D',T,R7(o),K25.RT[R7(o)],z,'') for o in SEL+CON])
with ThreadPoolExecutor(3) as e: C=[x for x in e.map(mk,SETS_) if x]
for n,T,D,ok,A,S in C: print(n,'정답확률',D,round(st.mean(D)),'풀이',ok,'/3',S if ok<3 else '',flush=True)
C=[x for x in C if x[3]==3]
with ThreadPoolExecutor(3) as e: G=list(e.map(lambda x:pl(x[0],x[1],1),C))
Z_=sorted(zip(C,G),key=lambda x:sum(g[2] for g in x[1]))
for x,g in Z_: print(x[0],'고르기',sum(i[2] for i in g),'/',len(g),bt(g),collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:20]) for _,_,h_,d in g if h_ for r in d['reasons']).most_common(3),flush=True)
if Z_: x=Z_[0][0]; g=pl(x[0],x[1],2); print(x[0],'확인',sum(i[2] for i in g),'/',len(g),bt(g),collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:20]) for _,_,h_,d in g if h_ for r in d['reasons']).most_common(4))
print(round(time.time()-t0),'초')
