import sys,json,re,glob,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair17')]
import go17 as g
m,q,lop,n=g.m,g.q,g.lop,g.n; SRC0=q.SRC
ALL=sorted(int(Path(f).stem[:-2]) for f in glob.glob(str(C/'pair15/psg/*_E.txt'))); D=sorted(random.Random(20).sample(ALL,6))
EN='''[번역 작업]
위 한국어 논문을 영어 학술지 논문의 문체로 충실히 옮긴다. 요약하거나 빼지 않는다. 각주, 참고문헌, 초록은 뺀다. 본문이 길면 서론부터 차례로 옮기되 논지가 끊기지 않게 한다. 영어 번역문만 <en>과 </en> 사이에 적는다.'''
def en(d):
    f=H/'js'/f'{d}_en.txt'
    for _ in range(2):
        if f.exists(): break
        x=re.findall(r'<en>(.*?)</en>',g.call(EN,'[원문]\n'+SRC0(d)[:24000]),re.S)
        if x and len(x[-1])>12000 and len(re.findall('[가-힣]',x[-1]))<len(x[-1])*.03: f.write_text(x[-1].strip())
    if not f.exists(): raise RuntimeError(f'영역 실패 {d}')
    return f.read_text()
def safe(fn,*a):
    try: return fn(*a)
    except Exception as x: print(a[0],'오류',type(x).__name__,str(x)[:140],flush=True)
def main():
    t0=time.time(); g.H=m.H=q.H=q.y.H=H; print('논문',D)
    with ThreadPoolExecutor(6) as e: E={d:t for d,t in zip(D,e.map(lambda d:safe(en,d),D)) if t}
    print('영어 글자',{d:len(t) for d,t in E.items()},flush=True); q.SRC=lambda d:E[d]
    with ThreadPoolExecutor(6) as e: X={d:t for d,t in zip(E,e.map(lambda d:safe(g.tr,d),E)) if t}
    old=m.k13.g.src; m.k13.g.src=lambda d:X[d]; PR={d:m.k13.prompts(d)['W']+m.EXC for d in X}; m.k13.g.src=old
    assert all(m.Zs(X[d])[500:600] in m.Zs(PR[d]) for d in X)
    with ThreadPoolExecutor(6) as e: R=list(e.map(lambda d:safe(g.work,d,PR[d]),X))
    for r in R:
        if r: print(*r,flush=True)
    K=[d for d in X if (H/f'psg/{d}_E.txt').exists()]; J=[(d,Path(f).stem.split('__')[1],1+i%2,json.load(open(f))['hit']) for d in K for i,f in enumerate(sorted(glob.glob(str(C/f'pair15/duel/{d}_E__*.json'))))]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:q.y.vs(q.y.norm((H/f'psg/{a[0]}_E.txt').read_text()) if hasattr(q.y,'norm') else __import__('duel').norm((H/f'psg/{a[0]}_E.txt').read_text()),a[1],a[2],H/f'duel/{a[0]}_B__{a[1]}.json'),J))
    P={d:[(z['hit'],a[3]) for a,z in zip(J,Z) if a[0]==d and z] for d in K}; b={d:st.mean(x for x,_ in v) for d,v in P.items()}; o={d:st.mean(x for _,x in v) for d,v in P.items()}; r=random.Random(0); z=[b[d]-o[d] for d in P]; S=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000))
    print('비교',len(J),'누락',sum(x is None for x in Z)); print('B',{d:round(x,2) for d,x in b.items()},'E',{d:round(x,2) for d,x in o.items()})
    print('B',round(st.mean(b.values()),3),'E',round(st.mean(o.values()),3),'B-E',round(st.mean(z),3),(round(S[100],2),round(S[3900],2))); print('DONE' if len(K)==6 else '미완성',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
