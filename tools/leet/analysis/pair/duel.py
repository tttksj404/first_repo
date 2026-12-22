"""python3 duel.py <지문폴더> <변형> [시작 끝] : 기출 8편과 나란히 비교. 이미 있는 판정은 건너뛴다."""
import sys,json,re,random,collections,statistics as st,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os
H=Path(os.environ.get('DUELDIR',Path(__file__).parent)); C=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(C/'pair3')]
import run as p3
b=p3.R['pair2']; ex=b.extract_obj
key=json.load(open(C/'judge/verify101_psg/key.json'))
CL=lambda t:re.sub(r'([㉠-㉭ⓐ-ⓩ])\s+',r'\1',re.sub(r'』 \(','』(',re.sub(r'^\s*\[지문\]\s*','',t)))   # 기출에만 있던 머리말·추출 흔적 제거
norm=lambda t:'\n\n'.join(re.sub(r'\s+',' ',x).strip() for x in re.split(r'\n\s*\n|\n',CL(t.split('\n문항 1.')[0])) if x.strip())
REAL={i:norm((C/'judge/verify101_psg/items'/f'{i}.txt').read_text()) for i,m in key.items() if m['batch']=='real27' and i!='Q09'}   # Q09는 소설 발췌라 장르만으로 구별된다
P='''아래 두 지문 가운데 하나는 실제 LEET 언어이해 기출 지문이고, 다른 하나는 기출을 본떠 만든 지문이다. 어느 쪽이 실제 기출인지 고른다. 소재의 분야나 친숙함이 아니라 글을 짠 방식으로 판단한다. 도구를 쓰지 않는다.

[지문 1]
%s

[지문 2]
%s

JSON 하나로만 답한다:
{"real": 1 또는 2, "confidence": 50~100, "reasons": [{"aspect": "논리|문단|문장|어휘|원문처리|표지", "fake_quote": "본뜬 쪽이라고 본 지문의 해당 구절 25자 이내", "why": "기출이라면 어떻게 달랐을지 한 문장"}]}
reasons는 결정에 실제로 쓴 것만 1~4개.'''
def one(a):
    k,t,i,o=a; f=H/'duel'/f'{k}__{i}.json'
    if f.exists(): return
    x,y=(REAL[i],t) if o==1 else (t,REAL[i])
    for _ in range(2):
        r=ex(b.run_coder(P%(x,y),b.M,lite=True))
        if r and r.get('real') in (1,2,'1','2'):
            r['hit']=int(int(r['real'])==o); r['order']=o; f.write_text(json.dumps(r,ensure_ascii=False)); return
def main(folder,v,lo=0,hi=999):
    G={p.stem:norm(p.read_text()) for p in sorted(Path(folder).glob(f'*_{v}.txt')) if lo<=int(p.stem.split('_')[0])<=hi}
    jobs=[]
    for k,t in G.items():
        o=[1]*4+[2]*4; random.Random(k).shuffle(o); o=o[:len(REAL)]; jobs+=[(k,t,i,q) for i,q in zip(sorted(REAL),o)]
    t0=time.time()
    with ThreadPoolExecutor(16) as e: list(e.map(one,jobs))
    D={(k,i):json.load(open(H/'duel'/f'{k}__{i}.json')) for k,_,i,_ in jobs if (H/'duel'/f'{k}__{i}.json').exists()}
    ks=sorted(G); R=sorted(REAL); rnd=random.Random(0)
    def bs():
        a=rnd.choices(ks,k=len(ks)); c=rnd.choices(R,k=len(R)); return st.mean(D[x,y]['hit'] for x in a for y in c if (x,y) in D)
    B=sorted(bs() for _ in range(2000)); acc=st.mean(d['hit'] for d in D.values())
    print(v,'지문',len(G),'판정',len(D),'누락',len(jobs)-len(D),'정답률',round(acc,3),(round(B[50],2),round(B[1950],2)),'통과',acc<=.6 and len(D)==len(jobs),round((time.time()-t0)/60,1),'min')
    print('1번을 고른 비율',round(st.mean(int(d['real'])==1 for d in D.values()),2))
    print('기출별',{key[i]['origin'][5:]:round(st.mean(D[k,i]['hit'] for k in ks if (k,i) in D),2) for i in R})
    print('지문별',{k:round(st.mean(D[k,i]['hit'] for i in R if (k,i) in D),2) for k in ks})
    print('맞힌 판정의 근거',collections.Counter(x.get('aspect') for d in D.values() if d['hit'] for x in d.get('reasons',[])).most_common())
if __name__=='__main__': main(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:5]))
