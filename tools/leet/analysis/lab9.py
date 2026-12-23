from labZ import *
import re, itertools, feat7
n=feat7.n; M=lab.M; sq=lambda t:re.sub(r'(?<=\S)[ \u00a0]{2,}(?=\S)',' ',t); RT={k:sq(t) for k,t in REALT.items()}
def tset(k,j):
    P=[z for z in sorted(lab.ALL) if '2027' not in z and z not in lab.HOLD and '[그림' not in REALT[z] and '[트리' not in REALT[z]]; return random.Random(f'w{k}').sample(P,3)[j-1]
WR='''[할 일] 위 [본뜰 기출]의 문항 1, 2, 3을 하나씩 꼴째 본떠 아래 지문의 문항 1, 2, 3을 쓴다. 내용은 모두 아래 지문에서 새로 만든다.
- 발문: 본뜰 발문과 같은 꼴로 묻는다. 긍정·부정, 누구의 관점인지, 밑줄(㉠ 등)을 쓰는지 여부와 개수, ㄱㄴㄷ 조합인지까지 같게 한다.
- 선지: 다섯 선지는 한 물음에 대한 다섯 가지 대답이다. 본뜰 문항이 선지들의 주어, 문장 틀, 맺음말을 나눠 쓰는 만큼 똑같이 나눠 쓴다. 지문의 문단을 하나씩 요약한 다섯 문장이 되면 안 된다.
- 말: 지문의 낱말을 그대로 써서 짧고 평이하게 쓴다. 한 선지에 판단 하나만 담는다. 공백을 뺀 글자 수를 목표에 맞춘다(오차 4자 이내).
- <보기>: 본뜰 <보기>와 같은 종류의 자료를 같은 분량으로 쓴다(학자의 견해면 학자의 견해, 작품이면 작품, 수치면 수치, 사건이면 사건). 본뜰 <보기>에 갑·을·병이 없으면 쓰지 않는다. 자료의 어느 부분이 지문의 무엇인지 알려 주지 않는다.
- 정답은 하나뿐이고 나머지 넷은 지문과 <보기>만으로 확정된다. 오답은 지문을 대충 읽은 사람이 그렇게 기억할 만한 말이다.
'''
def wp(k,j):
    z=tset(k,j); L='\n'.join(f"문항 {i+1} 선지 목표 글자 수: {[n(c) for c in q['choices']]}" for i,q in enumerate(lab.ALL[z]['questions'])); return lab.HEAD+f'[본뜰 기출]\n{RT[z]}\n\n'+WR+L+f'\n\n[지문]\n{lab.PSG[k]}\n\n'+lab.OUT
def W(k,j):
    f=H/'q'/f'{k}_W{j}.json'
    for _ in range(3):
        if f.exists(): break
        x=lab.extract_obj(lab.run_coder(wp(k,j),M,lite=True))
        try: lab.I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: print('다시',k,j,type(e).__name__,str(e)[:60],flush=True)
    return sq(lab.I.merge(k,json.load(open(f)))) if f.exists() else None
def best(T,k,V):   # 후보끼리만 겨룬다
    J=[(f'{k}_{a}',T[k,a],b,T[k,b],o,lab.NOTE) for a,b in itertools.combinations([v for v in V if T.get((k,v))],2) for o in(1,2)]; w=collections.Counter({v:0 for v in V if T.get((k,v))})
    with ThreadPoolExecutor(6) as e:
        for j,(nm,r) in zip(J,e.map(g.duel,J)):
            if r: w[j[2] if r['hit'] else nm.split('_',2)[2]]+=r['confidence']
    return max(sorted(w),key=lambda v:w[v]),dict(w)
def full(V,sel,extra={}):
    t0=time.time(); g.H=H/'duel9'; (g.H/'duel').mkdir(exist_ok=True,parents=True); lab.REALT.update(RT)
    A=[(k,v) for v in V for k in Y7]
    with ThreadPoolExecutor(16) as e: T=dict(zip(A,e.map(lambda a:W(a[0],int(a[1][1:])),A)))
    T.update({(k,v):t for v,fn in extra.items() for k in Y7 if (t:=fn(k))}); print('작성',sum(map(bool,T.values())),'/',len(T),round((time.time()-t0)/60,1),'분',flush=True); T={a:t for a,t in T.items() if t}
    with ThreadPoolExecutor(5) as e: B=dict(zip(Y7,e.map(lambda k:best(T,k,V),Y7))); print('고른 것',{k[6:]:B[k][0] for k in Y7},flush=True)
    Z=score(T,V+list(extra)); 
    a=[st.mean(r['hit'] for nm,y,r in Z if nm==f'{k}_{B[k][0]}' and y!=k) for k in Y7]; b=[r['hit'] for nm,y,r in Z for k in Y7 if nm==f'{k}_{B[k][0]}' and y==k]; print(sel,'Z',round(st.mean(a),3),'같은 지문',round(st.mean(b),3),'DONE',round((time.time()-t0)/60,1),'분'); return T,B
if __name__=='__main__': full(['W1','W2','W3'],'WT',{'If':lambda k:sq(text(k,'I'))})
