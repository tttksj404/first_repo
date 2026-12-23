import sys,json,re,random,time,collections,math,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.argv=['x']; sys.path[:0]=[str(C/'pair24')]
import go24 as g, io, contextlib
with contextlib.redirect_stdout(io.StringIO()): import sty
v,q,X=g.v,g.q,g.X; MD='claude-opus-5-5'; size=v.size; W='또한 즉 하지만 그러나 그런데 반면 따라서 통해 위해'.split()
K=sorted(sty.G); RN=sorted(sty.N); random.Random(28).shuffle(RN); PAIR=dict(zip(K,RN))
def prof(t):
    P=[size(p) for p in t.split('\n\n') if p.strip()]; S=[size(x) for x in re.split(r'(?<=[.?!])\s+',t) if len(x)>3]; return P,round(st.mean(S)),len(S),{w:t.count(w) for w in W}
PR='''아래 LEET 언어이해 지문의 내용, 논증 순서, 용어, 사례는 그대로 두고 글의 겉모양만 목표에 맞게 고친다. 새 정보를 넣거나 빼지 않는다. 도구를 쓰지 않는다.

[목표]
- 문단 수 %d개, 문단 길이(공백 제외 글자 수)는 차례로 대략 %s. 논의가 갈리는 자리에서 나누되 길이가 고르지 않아도 된다.
- 문장 수 %d개 안팎, 문장 평균 %d자. 긴 문장은 나누고 짧은 문장은 잇는다. 길이는 들쭉날쭉하게 둔다.
- 표지어 횟수: %s. 많으면 다른 연결로 바꾸거나 없애고, 적으면 자연스러운 자리에만 쓴다.

[지문]
%s

고친 지문만 <passage>와 </passage> 사이에 적는다.'''
def one(k):
    P,ml,n,w=prof(sty.N[PAIR[k]]); t=(C/'pair24/psg'/f'{k}.txt').read_text(); r=size(t)/sum(P); Wd=H/'js'/k; Wd.mkdir(exist_ok=True)
    x=v.text_call(Wd/'sty.txt','passage',1100,PR%(len(P),', '.join(str(round(p*r)) for p in P),round(n*r),ml,', '.join(f"'{a}' {b}번" for a,b in w.items()),t),MD,effort='medium')
    try: y,ok=v.check('s',x,'[원문]\n'+(C/'gn/src'/f'{k}.md').read_text()[:90000],MD,Wd)
    except v.v10.CallError: return k,x,False
    (H/'psg'/f'{k}.txt').write_text(y); return k,y,ok
def ng(A,B):   # 글자 2개 빈도 나이브 베이즈, 한 편씩 빼고
    G=lambda t:collections.Counter(re.sub(r'\s+',' ',t)[i:i+2] for i in range(len(re.sub(r'\s+',' ',t))-1)); fn=lambda c:{x:n for x,n in c.items() if not re.search('[가-힣]{2}',x) or x in FW}; D=[(fn(G(t)),1) for t in A]+[(fn(G(t)),0) for t in B]; o=[]
    for i in range(len(D)):
        c={0:collections.Counter(),1:collections.Counter()}; [c[y].update(d) for j,(d,y) in enumerate(D) if j!=i]; V=len(set(c[0])|set(c[1])); T={y:sum(c[y].values()) for y in c}; o.append(sum(n*(math.log((c[1][x]+.5)/(T[1]+.5*V))-math.log((c[0][x]+.5)/(T[0]+.5*V))) for x,n in D[i][0].items())/sum(D[i][0].values()))
    a=o[:len(A)]; b=o[len(A):]; return st.mean((x>y)+.5*(x==y) for x in a for y in b)
FW=set('으로 에서 에게 하는 하고 하여 하며 지만 는데 므로 면서 려고 라고 라는 다는 다고 이나 거나 부터 까지 처럼 보다 만을 것은 것이 것을 있는 있다 없는 없다 않는 않다 되는 된다 한다 했다 였다 이다 인데 이며 이고'.split())
def main():
    t0=time.time()
    with ThreadPoolExecutor(7) as e: R=list(e.map(one,K))
    T={k:g.norm(t) for k,t,ok in R}; print('고침',len(R),'감사 통과',sum(ok for *_,ok in R),'글자',[size(t) for t in T.values()],flush=True); N=list(sty.N.values()); O=[sty.G[k] for k in K]; S=list(T.values())
    print('표면 분류기 AUC',round(sty.auc(O,N),3),'→',round(sty.auc(S,N),3)); r=random.Random(3); b=[]
    for _ in range(12): z=N[:]; r.shuffle(z); b.append(round(ng(z[:14],z[14:]),2))
    print('글자쌍 분류기 AUC',round(ng(O,N),3),'→',round(ng(S,N),3),'기출끼리',sorted(b),flush=True)
    q.y.H=H; TE=sorted(k for k in N_ if '2027' not in k); R7=sorted(k for k in N_ if '2027' in k); J=[]
    for k in K: rr=random.Random(f'240{k}'); J+=[(k,x,1+i%2) for i,x in enumerate(rr.sample(TE,6)+rr.sample(R7,2))]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(T[a[0]],a[1],a[2],H/'duel'/f'{a[0]}__{a[1]}.json')),J))
    h={k:st.mean([z['hit'] for a,z in Z if a[0]==k and z]) for k in K}; print('들킨 비율 26.8% →',g.ci(list(h.values()),r),{k:round(x,2) for k,x in h.items()})
    with ThreadPoolExecutor(12) as e: E=dict(zip(K,e.map(lambda k:X.look(f'p28_{k}',T[k]),K)))
    print('출제위원 11/14 →',sum(bool(E[k] and v.passes(E[k])) for k in K),'/',len(K),'누락',sum(z is None for _,z in Z),'DONE',round((time.time()-t0)/60,1),'분')
N_=sty.N
if __name__=='__main__': main()
