"""선지 단위 난이도: Haiku에게 각 선지가 답일 확률을 매기게 한다. 진짜 2027 대 G1·G2."""
import sys; ARG=sys.argv[1:]
from lab9 import *
import hard as h, re, random, collections, statistics as st
OUTP='''다음 LEET 언어이해 문항을 푼다. 도구를 쓰지 않는다.

%s

문항마다 다섯 선지가 정답일 가능성을 0~100으로 매긴다. JSON 하나로만 답한다: {"p":[[①,②,③,④,⑤],[…],[…]]}'''
cv=lambda s:int(re.sub(r'\D','',str(s).translate(str.maketrans('①②③④⑤','12345'))) or 0)
def key(k,v):
    if v=='R': return [cv(a) for a in h.keys(k,'R')] if h.keys(k,'R') else None
    return [cv(q['answer']) for q in json.load(open(H/'q'/f'{k}_{v}1.json'))['questions']]
def txt(k,v): return RT[k] if v=='R' else sq(lab.I.merge(k,json.load(open(H/'q'/f'{k}_{v}1.json'))))
(H/'pp').mkdir(exist_ok=True)
def one(a):
    k,v,j=a; f=H/'pp'/f'{k}_{v}_{j}.json'
    for _ in range(3):
        if f.exists(): return a,json.load(open(f))
        try:
            x=lab.extract_obj(lab.run_coder(OUTP%txt(k,v),'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(p) for p in x['p']]==[5]*3; f.write_text(json.dumps(x))
        except Exception as e: pass
    return a,None
if __name__=='__main__':
    V=ARG or ['R','G1','G2']; A=[(k,v,j) for v in V for k in Y7 for j in range(5)]
    with ThreadPoolExecutor(18) as e: Z=[(a,[[float(re.sub(r"[^0-9.]","",str(c)) or 0) for c in q] for q in x["p"]]) for a,x in e.map(one,A) if x]
    for v in V:
        M=[]; Q=[]
        for k in Y7:
            K=key(k,v); z=[p for a,p in Z if a[0]==k and a[1]==v]
            if not K or not z: print('열쇠 없음',k,v); continue
            for i in range(3):
                m=[st.mean(p[i][c] for p in z) for c in range(5)]; w=sorted((m[c] for c in range(5) if c+1!=K[i]),reverse=True)
                M.append((m[K[i]-1],w[0],w[1],sum(x>=15 for x in w))); Q.append((k[6:],i+1,round(m[K[i]-1]),[round(x) for x in w]))
        print(v,'문항',len(M),'정답 확률',round(st.mean(a for a,*_ in M)),'가장 센 오답',round(st.mean(b for _,b,*_ in M)),'둘째',round(st.mean(c for _,_,c,_ in M)),'15 이상 오답 수',round(st.mean(d for *_,d in M),2)); print('  ',sorted(Q,key=lambda q:q[2])[:7])
