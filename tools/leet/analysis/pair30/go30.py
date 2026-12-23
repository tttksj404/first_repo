"""pair30: 논문의 제재·논증에 맞는 기출 세 편을 골라 초고마다 하나씩 본보기로 쓰고, 글 통계도 그 기출 것으로 맞춘다."""
import sys,json,re,random,time,statistics as st; ARG=sys.argv[1:]
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair27'),str(C/'jb')]
import go27b as z
from lib import LIB,J
y,p,v,q,X,norm=z.y,z.p,z.v,z.q,z.X,z.norm; MD='claude-opus-5-5'; N=p.sty.N; OLD,R7=z.OLD,z.R7; n=p.size
G={'law':'LS','society':'SEH','humanities':'PAH','art':'AP','science':'NT'}
AN={f.stem:json.load(open(f)) for f in (J/'ann1').glob('*.json')}; POOL={k:LIB[k] for k in LIB if k in AN and LIB[k]['clean'] and 2016<=LIB[k]['year']<=2026}
WD=list(json.loads(v.PROFILES.read_text())[0]['words'])
def prof(t):
    P=[]
    for x in t.split('\n\n'):
        if x.strip(): P[-1:]=[P[-1]+' '+x] if P and (n(P[-1])<120 or n(x)<60) else P[-1:]+[x]
    S=[n(x) for x in re.split(r'(?<=[.?!])\s+',t.replace('\n\n',' ')) if n(x)>3]
    return dict(paragraphs=[n(x) for x in P],sentences=len(S),mean=round(st.mean(S)),longest=max(S),shortest=min(S),ida=len(re.findall('이다[.]',t)),paren=t.count('('),words={w:t.count(w) for w in WD})
MATCH='''위 원문으로 LEET 언어이해 지문을 만들려 한다. 아래는 실제 기출 지문들의 형식 목록이다. 원문의 소재와 논증이 실제로 어떻게 짜였는지 보고, 그 내용을 담기에 자연스러운 형식을 세 개 고른다. 세 개는 서로 다른 전개여야 한다. 원문에 없는 대립이나 반론을 지어내야만 채울 수 있는 형식은 고르지 않는다.
JSON만 낸다: {"picks":[{"id":"목록의 번호","issue":"이 형식에 담을 원문의 쟁점 한 문장","fit":"왜 맞는지 한 문장"}]}

[형식 목록]
'''
def line(k): a=AN[k]; return f"{k} | {a['form']} | 여는 방식 {a['open']} | 닫는 방식 {a['close']} | "+' → '.join(o['role'] for o in a['outline'])
def ask(k,x):
    a=v.draft_prompt('@@원문@@',y.fld(k)); i=a.index('[같은 분야 2027'); j=a.index('[원문]\n'); e=x['id']; o=AN[e]['outline']
    ex=f"""[본보기 기출: 이 글과 소재가 가깝고 전개가 맞는 실제 지문이다. 전개와 서술 밀도, 문체를 따르고 내용·문장은 가져오지 않는다]
{POOL[e]['text']}

[이번 지문의 전개]
쟁점: {x['issue']}
여는 방식: {AN[e]['open']} / 닫는 방식: {AN[e]['close']}
"""+'\n'.join(f"{m+1}문단: {b['role']}" for m,b in enumerate(o))+"\n원문 내용에 맞지 않는 칸은 억지로 채우지 말고 원문의 논증을 따른다.\n\n"
    return a[:i]+ex+a[j:].replace('[원문]\n@@원문@@','원문은 맨 위 [원문]이다.')
def make(k):
    W=H/'js'/k; W.mkdir(exist_ok=True); sh='[원문]\n'+y.src(k)[:90000]; c=[a for a in POOL if POOL[a]['sub'] in G[y.fld(k)]]; random.Random(f'30{k}').shuffle(c); L=''
    P=v.json_call(W/'match.json',MATCH+'\n'.join(map(line,c)),MD,lambda r:len({a['id'] for a in r['picks']})>=3 and all(a['id'] in POOL for a in r['picks']),shared=sh,effort='medium')['picks'][:3]
    for pre in('','b_'):
        Q=P if not pre else v.json_call(W/'match2.json',MATCH+'\n'.join(map(line,c))+'\n\n[이미 쓴 쟁점. 이것과 다른 쟁점을 고른다]\n'+'\n'.join(a['issue'] for a in P),MD,lambda r:len({a['id'] for a in r['picks']})>=3 and all(a['id'] in POOL for a in r['picks']),shared=sh,effort='medium')['picks'][:3]
        D=[None]*3; one=lambda i:v.text_call(W/f'{pre}draft{i}.txt','passage',1100,ask(k,Q[i]),MD,shared=sh,effort='medium'); D[0]=one(0)
        with ThreadPoolExecutor(2) as e: D[1:]=list(e.map(one,(1,2)))
        code,t,l=v.settle(D,pre,sh,MD,W); L+=(' || ' if L else '')+l
        if code==0: break
    if code: return code,'',L,''
    w=int(re.findall(r'(\d)번 결함',l)[-1])-1; ids=[Q[w]['id']]+[Q[i]['id'] for i in range(3) if i!=w]
    for j,e in enumerate(ids[:2]):
        m=prof(POOL[e]['text']); r=n(t)/sum(m['paragraphs']); a=v.RESTYLE%(len(m['paragraphs']),', '.join(str(round(x*r)) for x in m['paragraphs']),round(m['sentences']*r),m['mean'],m['longest'],m['shortest'],round(m['ida']*r),round(m['paren']*r),', '.join(f"'{x}' {b}번" for x,b in m['words'].items()),t)
        x,ok=v.check(f'style{j}',v.text_call(W/f'style{j}.txt','passage',1100,a,MD,effort='medium'),sh,MD,W)
        if ok and v.passes(v.review(W/f'style{j}_final.json',x,MD)): return 0,x,L+f' | 본보기 {e} {AN[e]["form"]}',e
    return 4,'',L+' | 통계 뒤 탈락',''
def safe(k):
    m=H/'js'/f'{k}.json'
    for i in range(3):
        if m.exists(): break
        try: m.write_text(json.dumps(make(k),ensure_ascii=False))
        except Exception as e: print('다시',k,type(e).__name__,str(e)[:100],flush=True); time.sleep(20)
    return (k,*json.loads(m.read_text())) if m.exists() else (k,2,'','호출 실패','')
def run(S,tag):
    t0=time.time(); R=[]
    with ThreadPoolExecutor(9) as e:
        for x in e.map(safe,S): R.append(x); print(x[0],y.fld(x[0]),x[1],x[3][:230],flush=True)
    T={k:norm(t) for k,c,t,l,e in R if c==0}; [(H/'psg'/f'{k}.txt').write_text(t) for k,t in T.items()]; q.y.H=H; JJ=[]
    for k in T: r=random.Random(f'300{k}'); JJ+=[(k,x,1+i%2) for i,x in enumerate(r.sample(R7,6)+r.sample(OLD,2))]
    with ThreadPoolExecutor(18) as e:
        f=[e.submit(lambda j=j:(j,q.y.vs(T[j[0]],j[1],j[2],H/'duel'/f'{j[0]}__{j[1]}.json'))) for j in JJ]; b={k:e.submit(X.look,f'p30_{k}',T[k]) for k in T}; Z=[x.result() for x in f]; E={k:x.result() for k,x in b.items()}
    for nm,g in(('2027 상대',R7),('옛 기출 상대',OLD)):
        h={k:st.mean([a['hit'] for j,a in Z if a and j[0]==k and j[1] in g]) for k in T}; print(nm,'들킨 비율',y.a.ci(list(h.values()),random.Random(1)),{k:round(x,2) for k,x in h.items()})
    print(tag,'완성',len(T),'/',len(S),'pair27 같은 논문 완성',sum((C/'pair27/psg'/f'{k}_S.txt').exists() for k in S),'출제위원',sum(bool(E[k] and v.passes(E[k])) for k in T),'/',len(T),'표면 AUC',round(p.sty.auc(list(T.values()),list(N.values())),3),'누락',sum(a is None for _,a in Z),'본보기',sorted(x[4] for x in R if x[4]),'DONE',round((time.time()-t0)/60,1),'분')
S1=sorted(random.Random(30).sample(y.S,14))
if __name__=='__main__':
    if "dry" in ARG: a=ask(S1[0],dict(id=next(iter(POOL)),issue='x')); print(len(POOL),len(a),a[-700:]); print(line(next(iter(POOL)))[:300]); print(prof(POOL['R2018_13-15']['text']))
    else: run(S1,'개발')
