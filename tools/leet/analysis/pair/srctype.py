import sys,json,re,random,statistics as st,time
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts'); from leet_option_profile import run_coder,extract_obj; import leet_structure_gate as sg
C=Path.home()/'.cache/leet_work'; O=C/'srctype'; O.mkdir(exist_ok=True)
P='''아래는 학술 문헌의 앞부분과 중간 일부다. 글의 성격만 분류한다. JSON 하나만 출력:
{"type":"개관|독자논증|실증연구|교과서|원전","claims_own":true/false,"specificity":1~5,"concrete":1~5,"jargon":1~5,"why":"한 줄"}
- 개관: 리뷰 논문, 백과 항목, 강연, 기존 연구나 자기 이론 전체를 두루 정리하는 글
- 독자논증: 좁은 쟁점 하나를 놓고 저자가 문헌·사료·판례·개념을 직접 다투며 논증하는 글
- 실증연구: 데이터·실험·회귀·모형 추정 결과를 보고하는 글
- 교과서: 개념과 원리를 가르치려고 설명하는 글
- 원전: 사상가의 저작 자체
specificity: 쟁점이 좁고 구체적인 정도. concrete: 사료·판례·작품 구절·사고실험 같은 구체적 재료가 풍부한 정도. jargon: 풀이 없이 쓰인 약호·고유 전문용어의 밀도.

'''
F=sorted((C/'sources').iterdir())
def one(f):
    d=re.search(r'Day(\d+)',f.name).group(1); o=O/f'{d}.json'
    if not o.exists():
        t=sg.source_body(f.read_text()); r=extract_obj(run_coder(P+t[:5000]+'\n[중략]\n'+t[len(t)//2:len(t)//2+3000],'claude-opus-5-5'))
        if r and 'type' in r: o.write_text(json.dumps(r,ensure_ascii=False))
t=time.time()
with ThreadPoolExecutor(12) as ex: list(ex.map(one,F))
T={int(o.stem):json.load(open(o)) for o in O.glob('*.json')}; print(len(T),round(time.time()-t),'s')
S=defaultdict(list)
for n in('pair1','pair2'):
    for f in (C/n/'jdg').glob('*_A_*.json'): S[int(f.stem.split('_')[0])].append(json.load(open(f))['p_real'])
new={d:st.mean(v) for d,v in S.items()}
old=defaultdict(list); R=[]
for o,e in json.load(open(C/'cohesion/all_scores.json')).items():
    m=re.search(r'Day(\d+)_',o)
    if m and int(m.group(1)) in T: R.append((e['batch'],int(m.group(1)),e['score']))
bm={b:st.mean(s for q,_,s in R if q==b) for b in {r[0] for r in R}}; old={d:s-bm[b] for b,d,s in R}
for name,X in(('pair A 29(절대점수)',new),('이전 63(회차 보정, pair 원문 포함)',old),('이전 중 pair에 없는 원문',{d:v for d,v in old.items() if d not in new})):
    g=defaultdict(list)
    for d,v in X.items(): g[T[d]['type']].append(v)
    print(name,{k:(len(v),round(st.mean(v),1)) for k,v in sorted(g.items(),key=lambda x:-st.mean(x[1]))})
    for k in('specificity','concrete','jargon'):
        x=[T[d][k] for d in X]; y=list(X.values()); c=st.correlation(x,y); rnd=random.Random(0); yy=y[:]; n=0
        for _ in range(3000): rnd.shuffle(yy); n+=abs(st.correlation(x,yy))>=abs(c)
        print('   ',k,'r',round(c,2),'p',round((n+1)/3001,3),end='')
    print()
