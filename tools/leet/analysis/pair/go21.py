import sys,json,re,glob,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'hold'),str(C/'pair14')]
import hold as h
v,q=h.v,h.q; import go14
from leet_option_profile import run_coder
MD='claude-opus-5-5'; K=['맞섬','원리','풀이','지속']
P='''위 글은 대학 졸업자가 치르는 언어 능력 시험의 지문을 만들 바탕 후보이다. 수험생은 전공 지식 없이 지문만 읽고 추론해야 한다. 이 글이 바탕으로 얼마나 알맞은지 네 항목을 0~10점 정수로 매긴다. 글의 학문적 수준이나 문장의 품질은 보지 않는다. 언어가 무엇인지도 점수에 넣지 않는다.
- 맞섬: 한 쟁점을 두고 둘 이상의 견해, 이론, 설명이 맞서고, 그 차이가 어떤 전제나 조건에서 생기는지 드러난다.
- 원리: 개별 자료, 수치, 일화를 덜어 내도 개념과 원리만으로 논증이 선다.
- 풀이: 핵심 개념 두세 개를 1,500자 안에서 전공 지식 없이 이해되게 정의할 수 있다.
- 지속: 특정 시점, 사건, 자료에 묶이지 않는다.
JSON만 낸다: {"맞섬":0,"원리":0,"풀이":0,"지속":0}'''
FL={'110':'law','114':'science','116':'law','130':'humanities','134':'law','135':'society','136':'society','139':'humanities','140':'science','148':'law','149':'science','150':'science','153':'society','155':'society','158':'science','71':'humanities','72':'science','73':'society','78':'science','83':'society','85':'humanities','86':'science','87':'science','89':'law','93':'humanities','95':'science'}
def excerpt(t): return t if len(t)<=16000 else t[:10000]+'\n[중략]\n'+t[len(t)//2:len(t)//2+6000]
def fit(k,t):
    o=[]
    for i in (0,1):
        f=H/'fit'/f'{k}_{i}.json'
        for _ in range(3):
            if f.exists(): break
            x=q.pm.extract_obj(run_coder(P,MD,lite=True,shared='[원문]\n'+excerpt(t)+('' if i==0 else '\n'),once=True,effort='low'))
            if x and all(isinstance(x.get(a),int) for a in K): f.write_text(json.dumps(x,ensure_ascii=False))
        if f.exists(): o.append(json.loads(f.read_text()))
    return {a:st.mean(x[a] for x in o) for a in K} if o else None
def cor(z,r):
    if len({a for a,_ in z})<2: return None
    B=[]
    for _ in range(1500):
        b=r.choices(z,k=len(z))
        if len({a for a,_ in b})>1 and len({a for _,a in b})>1: B.append(st.correlation(*zip(*b)))
    B.sort(); return round(st.correlation(*zip(*z)),2),round(B[len(B)//40],2),round(B[-len(B)//40],2)
def main():
    t0=time.time(); r=random.Random(21); S={}
    pick={p['id']:p for p in json.loads((C/'hold/pick.json').read_text())}
    for p,a in(('pair16','G'),('hold','H')):
        for f in glob.glob(str(C/p/f'psg/*_{a}.txt')):
            k=Path(f).stem[:-2]; d=[json.load(open(x))['hit'] for x in glob.glob(str(C/p/f'duel/{k}_{a}__*.json'))]
            S[a+k]=(Path(pick[k]['path']).read_text(errors='ignore') if a=='H' else go14.SRC(int(k)),st.mean(d))
    print('1단계 논문',len(S),flush=True); assert len(S)==40
    with ThreadPoolExecutor(12) as e: X=dict(zip(S,e.map(lambda k:fit(k,S[k][0]),S)))
    X={k:x for k,x in X.items() if x}; tot=lambda x:sum(x.values()); c=cor([(tot(X[k]),S[k][1]) for k in X],r); print('채점',len(X),'적합도 합과 들킨 비율의 상관',c)
    for a in K: print('  ',a,'평균',round(st.mean(x[a] for x in X.values()),1),'상관',cor([(X[k][a],S[k][1]) for k in X],r))
    if not(len(X)==40 and c and c[0]<=-.3 and c[2]<0): print('1단계 미달: 2단계를 하지 않음'); print('DONE',round((time.time()-t0)/60,1),'분'); return
    T={k:next((C/'sources').glob(f'Day{k}_*.md')).read_text(errors='ignore') for k in FL}
    with ThreadPoolExecutor(12) as e: Y={k:x for k,x in zip(T,e.map(lambda k:fit('fo'+k,T[k]),T)) if x}
    o=sorted(Y,key=lambda k:(-tot(Y[k]),int(k))); U,L=o[:6],o[-6:]; print('외국어 적합도',{k:tot(Y[k]) for k in o}); print('위',U,'아래',L,flush=True)
    def work(k):
        f=H/'psg'/f'{k}_M.txt'
        if f.exists(): return k,0,'있음'
        try: c,t,l=v.make(T[k],FL[k],MD,Path.home()/'.cache/leet_make11'/f'p21_{k}')
        except Exception as x: return k,'오류',f'{type(x).__name__} {x}'[:160]
        if c==0: f.write_text(t)
        return k,c,l
    with ThreadPoolExecutor(6) as e:
        for z in e.map(work,U+L): print(*z,flush=True)
    TE=sorted(k for k in q.y.N if '2027' not in k); J=[]
    for k in U+L: J+=[(k,x,1+i%2) for i,x in enumerate(r.sample(TE,6)+r.sample(sorted(q.R7),2)) if (H/'psg'/f'{k}_M.txt').exists()]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(h.norm((H/'psg'/f'{a[0]}_M.txt').read_text()),a[1],a[2],H/'duel'/f'{a[0]}_M__{a[1]}.json')),J))
    m={}
    for k in U+L:
        z=[x['hit'] for a,x in Z if a[0]==k and x]
        if z: m[k]=st.mean(z)
    for n,g in(('위',U),('아래',L)): w=[m[k] for k in g if k in m]; print(n,'완성',len(w),'/ 6 들킨 비율',round(st.mean(w),3) if w else '-',{k:round(m[k],2) for k in g if k in m})
    print('누락',sum(x is None for _,x in Z)); print('DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
