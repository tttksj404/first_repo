"""fix58: (가) 띄어쓰기 오류를 지운 기출 대조 (나) 3번 문항을 갈래별로 여럿 만들어 한쪽 판정으로 고르고 다른 판정으로 확인."""
import os,sys,time; os.environ['PSGT']='../pair47/one p47'; sys.argv=['x','../pair47/tpl.json']
from set48 import *
sys.path.insert(0,'../jb'); import lib as Lb
setup(); HD=H.parent/'pair47/hand'; t0=time.time(); L=lambda n:json.load(open(HD/f'{n}.json'))['questions']; P=(HD/'r26.txt').read_text().strip(); R=L('r26')
FX=[('의견이 었다','의견이었다'),('선호 하였다','선호하였다'),('실현 하려','실현하려'),('국민 주권을','국민주권을'),('입헌군주제 와는','입헌군주제와는'),('쟁취 하고자','쟁취하고자')]
def c(s):
    for a,b in FX: s=s.replace(a,b)
    return s
R=[{**q,'choices':[c(x) for x in q['choices']]} for q in R]; NM=re.sub(r'[㉠㉡] ?','',P)
def duel(n,p,q,zs):
    lab.PSG[n]=p; T=text(n,{'marks':[],'questions':q}); return T,play([(f'{n}_D',T,R7(o),K25.RT[R7(o)],z,'') for o in SEL+CON for z in zs])
def bt(G): return round(float(B46.bt([('u',o,h_) for _,o,h_,_ in G],BT)['u']),2)
EX=[]
for k in ('R2024_1-3','R2023_4-6','R2022_7-9','R2021_7-9','R2020_1-3','R2019_4-6'):
    try: q=Lb.LIB[k]['items'][2]; EX.append(f"{q['stem']}\n{q['box'] or ''}\n"+'\n'.join(q['ch']))
    except Exception: pass
K={'비교':'지문의 두 대상에 ㉠, ㉡을 달고 둘에 관한 설명을 묻는다. 다섯 선지는 서로 다른 축(목표, 근거, 수단, 처지, 다른 인물과의 관계)을 하나씩 건드린다.','구실':'지문의 한 구절에 ㉠을 달고 그 까닭이나 구실을 묻는다. 오답은 그럴듯한 다른 목적과 까닭이다.','관점':'한 인물이나 집단의 생각으로 적절한 것, 또는 적절하지 않은 것을 묻는다. 기호는 달지 않는다.','구절':'지문의 다섯 구절에 ㉠~㉤을 차례로 달고 각 구절의 뜻을 푼 것이 적절한지 묻는다.','추론':'지문 여러 곳을 이어 추론한 내용을 묻는다. 기호와 <보기>는 쓰지 않는다.','사료':'<보기>에 그 시기의 자료 하나를 이어지는 글로 싣고(2~4문장, 대화나 갑·을·병 금지) 지문의 관점에서 읽게 한다.'}
PR='''너는 LEET 언어이해 출제위원이다. 지문과 1, 2번 문항은 이미 정해졌고 3번 하나만 낸다. 도구를 쓰지 않는다. 기억하는 기출 문항이 있으면 쓰지 않는다.
갈래: %s
- 선지는 한 가지 판단만 담는다. 25~45자. 지문의 사실을 한 단계 일반적인 말로 바꾼다. 지문 문장을 옮기거나 뒤집지 않는다.
- 오답은 지문의 어느 문장에서 실제로 떠올릴 수 있는 오해여야 하고, 범위, 주체, 까닭과 결과, 정도 가운데 하나만 어긋난다. 지문에 없는 말을 지어내지 않는다. 한눈에 틀린 선지를 두지 않는다.
- 'A한 까닭을 B에서 찾는 …의 판단은', '…는 점에서 …와 맞닿는다' 같은 꾸민 말, 비유, 평을 쓰지 않는다. 시험지의 건조한 말로 쓴다.
- 정답은 지문의 떨어진 두 곳을 이어야 확정된다. 1, 2번과 묻는 곳이 겹치지 않는다.
다음은 다른 해 실제 문항의 말투이다. 내용은 가져오지 않는다.
%s

<지문>
%s
</지문>
<1, 2번>
%s
</1, 2번>
JSON 하나로만 답한다. marks는 기호를 달 구절이 지문에 나오는 그대로이며 차례대로 적는다(없으면 빈 배열).
{"marks":[["㉠","구절"]],"stem":"","bogi":"","choices":["","","","",""],"answer":1,"why":""}'''
def mk(k):
    f=HD/f'c58_{k}.json'
    if f.exists(): return json.load(open(f))
    for _ in range(2):
        try:
            y=lab.extract_obj(lab.run_coder(PR%(K[k],'\n\n'.join(EX[i] for i in range(len(EX)) )[:4500],NM,json.dumps([{a:q[a] for a in('stem','choices')} for q in R[:2]],ensure_ascii=False)),'claude-opus-5-5',lite=True,effort='high',once=True)); p=NM
            for m,w in y['marks']: assert p.count(w)>=1; p=p.replace(w,f'{m}{w}',1)
            assert len(y['choices'])==5; y['p']=p; json.dump(y,open(f,'w'),ensure_ascii=False,indent=1); return y
        except Exception as x: e_=x
    print(k,'실패',repr(e_)[:100])
def hard(k,p,q):
    lab.PSG[k]=p; T=text(k,{'marks':[],'questions':q}); r=[]
    def f(j):
        try: return lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True))['p'][2]
        except Exception: return None
    with ThreadPoolExecutor(6) as e: a=[x for x in e.map(f,range(6)) if x]
    return [round(st.mean(num(x[i]) for x in a)) for i in range(5)]
def cand(k):
    y=mk(k)
    if not y: return
    q=R[:2]+[{a:y.get(a,'') for a in('stem','bogi','choices','answer')}]
    T,G=duel(f'c58{k}',y['p'],q,(1,)); return k,y,q,G,hard(f'c58{k}',y['p'],q),T
with ThreadPoolExecutor(7) as e:
    ct=e.submit(duel,'r26c',P,R,(1,2)); C=[x for x in e.map(cand,K) if x]; G=ct.result()[1]
print('대조(띄어쓰기 고친 기출)',sum(x[2] for x in G),'/',len(G),bt(G),flush=True)
C.sort(key=lambda x:sum(g[2] for g in x[3]))
for k,y,q,G,W,T in C: print(k,'고르기',sum(g[2] for g in G),'/',len(G),bt(G),'정답확률',W[y['answer']-1],W,flush=True)
def conf(x):
    k,y,q,G,W,T=x; _,g=duel(f'c58{k}',y['p'],q,(2,))
    with ThreadPoolExecutor(3) as e: s=[v and v['answers'] for v in e.map(lambda j:h.solve(f'c58{k}_H',T,M,j,ef='medium'),range(3))]
    return k,'확인',sum(z[2] for z in g),'/',len(g),bt(g),'풀이',s,'답',y['answer']
with ThreadPoolExecutor(3) as e:
    for o in e.map(conf,C[:3]): print(*o,flush=True)
print(round(time.time()-t0),'초')
