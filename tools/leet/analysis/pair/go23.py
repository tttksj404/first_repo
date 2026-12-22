import sys,json,re,glob,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair22')]
import go22 as g2
g=g2.g; v,q,h=g.v,g.q,g.h; MD=g.MD; GATE=84
FO='71 73 78 83 85 87 130 140 155'.split(); KO='94 97 152 96 98 84 154'.split(); PK={p['id']:p for p in json.loads((C/'hold/pick.json').read_text())}
ISS='''위 원문에서 LEET 언어이해 지문 한 편씩의 중심이 될 쟁점을 서로 다르게 셋 고른다. 아래 [앞 지문]이 다룬 쟁점은 피한다.
좋은 쟁점의 조건: 둘 이상의 견해나 설명이 맞서거나 한 견해가 반론을 받아 고쳐지고, 그 차이가 어떤 전제나 조건에서 생기는지 원문에 드러난다. 배경지식 없이 개념 두세 개만 정의하면 따라갈 수 있다. 필자가 자기 주장을 내세우는 대목보다 여러 견해를 견주어 살피는 대목이 낫다. 원문에 근거가 1,500자 분량의 지문을 채울 만큼 있어야 한다.
JSON만 낸다: {"issues":[{"issue":"한 문장","concepts":["개념"],"where":"원문의 어느 부분인지 한 문장"}]}

[앞 지문]
'''
def src(k):
    if k in FO: return g2.src(k)
    w=Path.home()/'.cache/leet_make11'/f'hold_{k}'/'source.txt'; s=w.read_text() if w.exists() else Path(PK[k]['path']).read_text(errors='ignore'); z=re.search(r'\n#+ [^\n]*(연산표|대응표)',s); return s[:z.start()] if z else s
def prev(k):
    for f in (C/f'pair22/psg/{k}_M.txt',C/f'hold/psg/{k}_H.txt',Path.home()/f'.cache/leet_make11/p22_{k}/draft0.txt'):
        if f.exists(): return f.read_text()
def field(k): return g.FL[k] if k in FO else h.F[k]
def work(k):
    W=H/'js'/k; W.mkdir(parents=True,exist_ok=True); s=src(k); sh='[원문]\n'+s[:90000]
    x=v.json_call(W/'issues.json',ISS+prev(k),MD,lambda x:len(x['issues'])>=3 and all(i.get('issue') for i in x['issues']),shared=sh,effort='medium')['issues'][:3]
    note=lambda i:f'\n\n[이번 지문의 쟁점]\n{x[i]["issue"]} (개념: {", ".join(x[i].get("concepts") or [])}. 원문 위치: {x[i].get("where","")})\n이 쟁점을 중심으로 필요한 대목만 고른다. 다른 쟁점은 끌어들이지 않는다.'
    def one(i):
        b=s if v.is_korean(s) else v.text_call(W/f'tr{i}.txt','tr',min(3500,int(len(s)*.25)) if len(s)<15000 else 2500,v.TRANSLATE+note(i),MD,shared=sh,effort='low')
        return v.text_call(W/f'draft{i}.txt','passage',1100,v.draft_prompt(b,field(k))+note(i),MD,effort='medium')
    T={0:one(0)}
    with ThreadPoolExecutor(2) as e: T.update(zip((1,2),e.map(one,(1,2))))
    S={i:v.v10.score(f'draft{i}',T[i],MD,W) for i in T}; line='/'.join(f'{S[i]:.0f}' for i in(0,1,2))
    for i in [i for i in sorted(S,key=lambda i:-S[i]) if S[i]>=GATE][:2]:
        t,ok=v.check(f'd{i}',v.polish(f'd{i}',T[i],sh,MD,W),sh,MD,W)
        if ok and v.passes(v.review(W/f'd{i}_final.json',t,MD)): (H/'psg'/f'{k}_P.txt').write_text(t); return k,True,line
    return k,False,line
def safe(k):
    try: return work(k)
    except Exception as x: return k,None,f'{type(x).__name__} {x}'[:200]
def main():
    t0=time.time()
    with ThreadPoolExecutor(8) as e: R=list(e.map(safe,FO+KO))
    for z in R: print(*z,flush=True)
    N=[int(a) for _,o,l in R if o is not None for a in l.split('/')]; K=[k for k,o,_ in R if o]; print('초고',len(N),'84점 이상',sum(a>=GATE for a in N),'평균',round(st.mean(N),1) if N else '-','| 완성',len(K),'/ 16 오류',sum(o is None for _,o,_ in R),flush=True)
    r=random.Random(23); J=[]; old={}
    for k in FO+KO:
        a=sorted(glob.glob(str(C/(f'pair22/duel/{k}_M__*.json' if k in FO else f'hold/duel/{k}_H__*.json')))); ks=[Path(f).stem.split('__')[1] for f in a] or r.sample(sorted(x for x in q.y.N if '2027' not in x),6)+r.sample(sorted(x for x in q.y.N if '2027' in x),2)
        if a: old[k]=st.mean(json.load(open(f))['hit'] for f in a)
        if k in K: J+=[(k,x,1+i%2) for i,x in enumerate(ks)]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda a:(a,q.y.vs(h.norm((H/'psg'/f'{a[0]}_P.txt').read_text()),a[1],a[2],H/'duel'/f'{a[0]}_P__{a[1]}.json')),J))
    m={k:st.mean(z['hit'] for a,z in Z if a[0]==k and z) for k in K}; print('비교',len(J),'누락',sum(z is None for _,z in Z))
    if m: w=list(m.values()); B=sorted(st.mean(r.choices(w,k=len(w))) for _ in range(4000)); print('들킨 비율',round(st.mean(w),3),(round(B[100],2),round(B[3900],2)),{k:round(x,2) for k,x in m.items()},'같은 논문 앞 지문',{k:round(old[k],2) for k in m if k in old})
    print('DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
