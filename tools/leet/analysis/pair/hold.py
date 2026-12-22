"""새 논문 확인. hold.py ko (한국어 12편) | hold.py fo (외국어). 있는 결과는 건너뛴다."""
import sys,json,random,time,io,contextlib,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'exam'),str(C/'pair14'),str(Path.home()/'first_repo/scripts')]
import exam as X, go14 as q, leet_passage_v11 as v
from duel import norm
F=dict(zip('s210 97 88 91 94 90 115 157 117 152 s214 112 105 s202 146 147 s307 81 127 s318 118 76 104 82'.split(),'society art humanities society humanities law humanities humanities law law science humanities science law society society society law society art society art science society'.split()))
F.update(zip('100 101 102 103 106 154 74 75 84 92 96 98 99'.split(),'society society humanities humanities art society humanities law humanities society science law society'.split()))
import re as _re
_a=q.y.N['R2023_19-21']; _b=_re.sub(r'무질서로 인한 사회적 비용 사적 질서.*?독재로 인한 사회적 비용 제도가능곡선 ','',_a,flags=_re.S); assert len(_a)-len(_b)>40 and '국유화 45°' not in _b; q.y.N['R2023_19-21']=_b
SAME={'law':'R2027_1-3','society':'R2027_4-6','humanities':'R2027_13-15','science':'R2027_10-12'}
def run(p):
    o=H/'psg'/f"{p['id']}_H.txt"; m=H/'js'/f"{p['id']}_make.json"
    if not m.exists():
        for _ in range(2):
            src=Path(p['path']).read_text(errors='ignore'); w=Path.home()/'.cache/leet_make11'/f"hold_{p['id']}"; w.mkdir(parents=True,exist_ok=True)
            import re; z=re.search(r'\n#+ [^\n]*(연산표|대응표)',src); src=src[:z.start()] if z else src
            try: c,t,l=v.make(src,F[p['id']],'claude-opus-5-5',w)
            except v.v10.CallError as e: c,t,l=2,'',str(e); continue
            m.write_text(json.dumps([c,l],ensure_ascii=False)); 
            if c==0: o.write_text(t)
            break
        else: return p['id'],2,l
    c,l=json.loads(m.read_text()); return p['id'],c,l
def main(stage):
    t0=time.time(); P=[p for p in json.loads((H/'pick.json').read_text()) if p['lang'] in stage.split(',')]; q.y.H=H
    with ThreadPoolExecutor(8) as e:
        R=[]
        for r in e.map(run,P): R.append(r); print(*r,flush=True)
    K=[p for p in P if (H/'psg'/f"{p['id']}_H.txt").exists()]; r=random.Random(1224); T={p['id']:norm((H/'psg'/f"{p['id']}_H.txt").read_text()) for p in K}
    old=[k for k in sorted(q.y.N) if '2027' not in k]; new=[k for k in sorted(q.y.N) if '2027' in k]; r.shuffle(old); r.shuffle(new); J=[]; allp=[p['id'] for p in json.loads((H/'pick.json').read_text())]
    for p in K:   # 상대는 뽑힌 순서로 고정해 1·2단계에서 같다
        i=allp.index(p['id']); nn=[k for k in new if k!=SAME.get(F[p['id']])]; J+=[(p['id'],k,1+(i+j)%2) for j,k in enumerate([old[(6*i+j)%len(old)] for j in range(6)]+[nn[(2*i+j)%len(nn)] for j in range(2)])]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(T[a[0]],a[1],a[2],H/'duel'/f'{a[0]}_H__{a[1]}.json')),J))
    print('비교',len(Z),'누락',sum(z is None for _,z in Z)); w=9/36; h={k:w*st.mean(z['hit'] for a,z in Z if a[0]==k and z and '2027' in a[1])+(1-w)*st.mean(z['hit'] for a,z in Z if a[0]==k and z and '2027' not in a[1]) for k in T}; ci=lambda z:(lambda B:(round(st.mean(z),3),round(B[100],2),round(B[3900],2)))(sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)))
    print('들킨 비율 전체',ci(list(h.values())),h)
    for n in('ko','ko2','fo'): z=[h[p['id']] for p in K if p['lang']==n]; print({'ko':'한국어 1차','ko2':'한국어 2차','fo':'외국어'}[n],'완성',len(z),'/',sum(p['lang']==n for p in P),ci(z) if z else '')
    for f in sorted(set(F.values())): z=[h[p['id']] for p in K if F[p['id']]==f]; print(' ',f,len(z),round(st.mean(z),2) if z else '')
    with ThreadPoolExecutor(12) as e: E=dict(zip(T,e.map(lambda k:X.look(f'hold_{k}',T[k]),T)))
    ok=[k for k,x in E.items() if x and v.passes(x)]; print('새 출제위원 검토 합격',len(ok),'/',len(E),'미달',[k for k in E if k not in ok],'| 기출 32/36'); print('결함 평균',{d:round(st.mean(len(x[d]) for x in E.values() if x),2) for d in X.D}); print('글자',sorted(v.size(t) for t in T.values()))
    print('DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main(sys.argv[1])
