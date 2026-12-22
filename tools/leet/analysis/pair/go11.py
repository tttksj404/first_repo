import sys,json,re,random,time,os,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair10')]
import go10 as g
from go10 import N,EX,b,ex,DP,run_coder,norm,HEAD,TAIL
BREATH='''문장의 호흡도 기출을 따른다. 기출은 조건·이유·대조·한정을 종속절로 겹쳐 한 문장에 두세 명제를 담은 긴 문장(80자 이상)이 다섯에 하나쯤이고, 35자가 안 되는 짧은 문장도 다섯에 하나쯤이다. 대부분은 45~75자다. 짧은 단정문을 이어 붙여 논증을 끌고 가지 않는다. 앞 문장의 결론이 다음 문장의 조건이나 이유가 되게 엮는다.
개념은 처음 나올 때 풀어 주고, 원문이 한 줄로 지나간 추론은 단계를 나누어 설명한다. 이런 풀이 문장은 새로 써도 된다. 대신 원문의 세부를 다 담으려 하지 않는다.'''
def prompt(d,src):
    e='\n\n'.join(f'<기출 {i+1}>\n{N[k]}\n</기출 {i+1}>' for i,k in enumerate(random.Random(d).sample(EX,5)))
    return HEAD+f"[실제 기출 지문]\n{e}\n\n[원문]\n{src}\n\n위 기출들이 문제를 세우고, 개념을 풀고, 사례를 쓰고, 문단을 나누고 잇고, 글을 닫는 방식을 그대로 따른다. 문단 길이의 들쭉날쭉함도 기출을 따른다. 기출의 내용·문장은 가져오지 않는다.\n{BREATH}\n원문에서 쟁점 하나를 골라 그 분야를 모르는 수험생이 글만 읽고 따라올 수 있게 다시 짠다. 원문에 없는 사실·주장·수치를 더하지 않고, 원문의 논거와 주체를 바꾸지 않는다. ㉠, ㉡ 표지는 필요할 때만 나오는 순서대로 한 번씩 붙인다.\n"+TAIL
def write(p,o):
    for _ in range(3):
        if o.exists(): return
        m=re.findall(r'<passage>(.*?)</passage>',run_coder(p,b.M,lite=True),re.S)
        if m and len(re.sub(r'\s','',m[-1]))>900: o.write_text(m[-1].strip())
def vs(t,k,o,f):   # 진짜 k와 비교. hit=1이면 진짜를 맞힘
    for _ in range(3):
        if f.exists(): break
        r=ex(run_coder(DP%((N[k],t) if o==1 else (t,N[k])),b.M,lite=True))
        if r and str(r.get('real')) in '12': r['hit']=int(int(r['real'])==o); f.write_text(json.dumps(r,ensure_ascii=False))
    return json.load(open(f)) if f.exists() else None
def make(d,src,K=4):
    p=prompt(d,src); P=[H/'psg'/f'{d}_Y{i}.txt' for i in range(K)]; write(p,P[0])   # 첫 초고가 끝난 뒤 나머지를 돌려 같은 입력은 캐시로 읽는다
    with ThreadPoolExecutor(3) as e: list(e.map(lambda o:write(p,o),P[1:]))
    A=random.Random(d*7).sample(EX,4); J=[(i,k,1+(i+j)%2) for i in range(K) for j,k in enumerate(A)]
    with ThreadPoolExecutor(6) as e: R=list(e.map(lambda a:(a[0],vs(norm(P[a[0]].read_text()),a[1],a[2],H/'sel'/f'{d}_Y{a[0]}__{a[1]}.json')),J))
    s={i:(sum(1-r['hit'] for q,r in R if q==i),sum((r['confidence'] if not r['hit'] else 100-r['confidence']) for q,r in R if q==i)) for i in range(K)}
    m=max(s,key=s.get); (H/'psg'/f'{d}_YS.txt').write_text(P[m].read_text()); return d,m,{i:s[i][0] for i in s}
def report(D,V,pairs,base=None):
    J=[(d,v,k,1+(i+(d%2))%2) for d in D for v in V for i,k in enumerate(pairs[d])]
    with ThreadPoolExecutor(20) as e: Z=list(e.map(lambda a:(a,vs(norm((H/'psg'/f'{a[0]}_{a[1]}.txt').read_text()),a[2],a[3],H/'duel'/f'{a[0]}_{a[1]}__{a[2]}.json')),J))
    print('판정 누락',sum(r is None for _,r in Z),'/',len(Z)); r=random.Random(0); n=lambda x:len(re.sub(r'\s','',x)); ho={}
    for v in V:
        X=[(a[0],a[2],q['hit']) for a,q in Z if a[1]==v and q]; h={d:st.mean(x[2] for x in X if x[0]==d) for d in D}; ks=sorted({x[1] for x in X}); ho[v]=h
        def bs():
            import collections; w=collections.Counter(r.choices(D,k=len(D))); u=collections.Counter(r.choices(ks,k=len(ks))); W=[(w[a]*u[c],x) for a,c,x in X]; s=sum(q for q,_ in W); return sum(q*x for q,x in W)/s if s else .5
        B=sorted(bs() for _ in range(2000)); T=[norm((H/'psg'/f'{d}_{v}.txt').read_text()) for d in D]; L=[[n(s) for s in re.split(r'(?<=[다까]\.)\s+|(?<=\?)\s+',re.sub(r'\n+',' ',t)) if len(s)>4] for t in T]
        print(v,'정답률',round(st.mean(h.values()),3),(round(B[50],2),round(B[1949],2)),'글자',round(st.mean(map(n,T))),'문장',round(st.mean(st.mean(l) for l in L)),'문단SD',round(st.mean(st.pstdev([n(q) for q in t.split('\n\n')]) for t in T)),{d:round(x,1) for d,x in h.items()})
    return ho
if __name__=='__main__':
    t0=time.time(); D=g.D; pairs={d:sorted(f.stem.split('__')[1] for f in (C/'pair10/duel').glob(f'{d}_X__*.json')) for d in D}
    with ThreadPoolExecutor(6) as e:
        for r in e.map(lambda d:make(d,g.src(d)),D): print(*r,flush=True)
    for d in D: (H/'psg'/f'{d}_Y.txt').write_text((H/'psg'/f'{d}_Y0.txt').read_text())
    report(D,['Y','YS'],pairs); print('DONE',round((time.time()-t0)/60,1),'min')
