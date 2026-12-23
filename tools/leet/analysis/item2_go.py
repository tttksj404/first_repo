"""item2: go.py [방식=I]. 있는 결과는 건너뛴다."""
import sys,json,re,time,random,collections,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'item1')]
import items as I
from leet_option_profile import run_coder,extract_obj
FL=dict(zip([f'g{i:02d}_0' for i in range(26)],'society humanities humanities humanities humanities humanities humanities humanities humanities law law law law humanities law law law society humanities humanities humanities law law law law humanities'.split()))
R={'R'+s['range']:s for s in I.REAL}; P={p.stem:p.read_text().strip() for p in sorted((C/'pair24/psg').glob('*.txt'))}
A=list(P); B=list(R); strip=lambda t:re.sub('[㉠-㉭ⓐ-ⓩ]','',t)
for k,s in R.items(): P[k]=strip('\n\n'.join(s['paragraphs'])); FL[k]=s['field']
_fix=I.fix   # 기출 전산화 흔적(띄어쓰기 깨짐)만 고치고, <보기>의 A: B: 줄바꿈은 양쪽에 똑같이 적용한다
def fix(t):
    t=_fix(t)
    for a in('조건 으로','연루되었음 에도','유지 하는','안정화 한다','감행 했다','시장 에는'): t=t.replace(a,a.replace(' ',''))
    return re.sub(r'(?<=[.가-힣)]) (?=[B-E]: )','\n',t)
I.fix=fix
for k in P: P[k]=fix(P[k]) if k[0]=='R' else P[k]
I.P=P; I.H=H; I.G8=FL; _pick=I.pick
def pick(d,n):
    a=[s for s in I.REAL if s['field']==FL[d] and 'R'+s['range']!=d]; o=[s for s in I.REAL if s not in a and 'R'+s['range']!=d]; r=random.Random(f'i2{d}'); r.shuffle(a); r.shuffle(o); return (a+o)[:n]
I.pick=pick
DP='''아래 두 세트 가운데 하나는 실제 LEET 언어이해 기출이고, 다른 하나는 기출을 본떠 만든 것이다. 어느 쪽이 실제 기출인지 고른다. 소재의 분야나 친숙함이 아니라 글과 문항을 짠 방식으로 판단한다. %s도구를 쓰지 않는다.

[세트 1]
%s

[세트 2]
%s

JSON 하나로만 답한다:
{"real": 1 또는 2, "confidence": 50~100, "reasons": [{"aspect": "지문|발문|보기|정답선지|오답선지|문항구성", "fake_quote": "본뜬 쪽이라고 본 세트의 해당 구절 25자 이내", "why": "기출이라면 어떻게 달랐을지 한 문장"}]}
reasons는 결정에 실제로 쓴 것만 1~4개.'''
def duel(a):
    n,t,rn,rt,o,note=a; f=H/'duel'/f'{n}__{rn}_{o}.json'
    for _ in range(3):
        if f.exists(): break
        r=extract_obj(run_coder(DP%((note,rt,t) if o==1 else (note,t,rt)),I.M,lite=True))
        if r and str(r.get('real')) in '12': r['hit']=int(int(r['real'])==o); f.write_text(json.dumps(r,ensure_ascii=False))
    return n,(json.load(open(f)) if f.exists() else None)
def main(V='I'):
    t0=time.time(); D=A+B
    with ThreadPoolExecutor(15) as e: list(e.map(I.write,[(d,V,k) for d in D for k in(1,2,3)]))
    N=[(d,f'{d}_{V}{k}') for d in D for k in(1,2,3) if (H/'q'/f'{d}_{V}{k}.json').exists()]; T={n:I.merge(d,json.load(open(H/'q'/f'{n}.json'))) for d,n in N}; print('벌',len(T),'/',len(D)*3,flush=True)
    with ThreadPoolExecutor(20) as e: Z=list(e.map(lambda a:(a[0],I.judge(H/'sel'/f'{a[0]}_{a[1]}.json',T[a[0]])),[(n,j) for n in T for j in range(3)]))
    J={n:[z for m,z in Z if m==n and z] for n in T}; S={}
    for d in D:
        g={n:x[1] for k in(1,2,3) if (n:=f'{d}_{V}{k}') in T and len(J[n])==3 for x in [I.look(d,n,J[n])] if x[0]}
        if g: S[d]=max(g,key=g.get)
    z12=lambda s:re.sub(r'\W','',s); gr=lambda s:{s[i:i+12] for i in range(len(s)-11)}; mem=[]
    for d in B:
        if d in S:
            q=json.load(open(H/'q'/f'{S[d]}.json'))['questions']; o=set().union(*(gr(z12(c if isinstance(c,str) else str(c))) for x in R[d]['questions'] for c in x['choices'])); m=set().union(*(gr(z12(c)) for x in q for c in x['choices'])); src=gr(z12(P[d]))
            if (o&m)-src: mem.append(d); print('겹침',d,list((o&m)-src)[:3])
    print('유효한 벌 없음',[d for d in D if d not in S],flush=True); rng=random.Random(2); RT={k:I.real(s) for k,s in R.items()}; W=[]
    for d in A:
        if d in S: W+=[(S[d],T[S[d]],k,RT[k],1+i%2,'') for i,k in enumerate(random.Random(f'd{d}').sample(B,4))]
    for d in B:
        if d in S and d not in mem: W+=[(S[d],T[S[d]],d,RT[d],o,'지문은 두 세트가 같고 실제 기출 지문이다. 문항만 본다. ') for o in(1,2)]
    with ThreadPoolExecutor(16) as e: O=list(e.map(duel,W))
    with ThreadPoolExecutor(16) as e: Y=list(e.map(lambda a:(a[0],I.judge(H/'jdg'/f'{a[0]}_{a[1]}.json',T[a[0]])),[(S[d],j) for d in S for j in(0,1)]))
    for nm,DD in(('A 세트',A),('B 문항만',B)):
        h={d:st.mean([r['hit'] for n,r in O if n==S[d] and r]) for d in DD if d in S and d not in mem}; w=list(h.values()); b=sorted(st.mean(rng.choices(w,k=len(w))) for _ in range(4000)); print(nm,len(w),'들킨 비율',round(st.mean(w),3),(round(b[100],2),round(b[3900],2)),{k:round(x,2) for k,x in h.items()})
        sset={S[d] for d in h}; print('  까닭',collections.Counter(x['aspect'] for n,r in O if n in sset and r and r['hit'] for x in r['reasons']).most_common())
        key={n:[int(q['answer']) for q in json.load(open(H/'q'/f'{n}.json'))['questions']] for n in sset}; print('  풀이 일치',round(st.mean(int(z['answers'][i]['answer'])==key[n][i] for n,z in Y if n in sset and z for i in range(3)),3))
    print('누락',sum(r is None for _,r in O)+sum(z is None for _,z in Y),'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main(*sys.argv[1:])
