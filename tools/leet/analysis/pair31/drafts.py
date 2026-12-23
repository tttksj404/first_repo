"""초고 세 편을 각각 세 번 검토해, 결함 수가 초고마다 다른지(고를 여지) 본다."""
import go31 as z, json, re, statistics as st, time
from concurrent.futures import ThreadPoolExecutor
v,w=z.v,z.w; D=z.H/'dr'; D.mkdir(exist_ok=True); A=[]
for k in w.S1:
    r=json.load(open(w.H/'js'/f'{k}.json'))
    if r[0]==0:
        b='b_' if '||' in r[2] else ''; m=json.load(open(w.H/'js'/k/('match2.json' if b else 'match.json')))['picks']; A+=[(k,i,m[i]['id'],(w.H/'js'/k/f'{b}draft{i}.txt').read_text()) for i in range(3)]
s=lambda x:(sum(len(x[a]) for a in v.DEFECTS),sum(float(x[a]) for a in v.ITEMS))
t=time.time()
with ThreadPoolExecutor(14) as e: R=list(e.map(lambda a:(a[0][0],a[0][1],a[0][2],s(v.review(D/f'{a[0][0]}_{a[0][1]}_{a[1]}.json',a[0][3],z.MD))),[(a,j) for a in A for j in range(3)]))
M={}
for k,i,f,x in R: M.setdefault((k,i,f),[]).append(x)
wi=st.mean(st.variance([a for a,_ in x]) for x in M.values()); P={}
for (k,i,f),x in M.items(): P.setdefault(k,[]).append((round(st.mean(a for a,_ in x),1),round(st.mean(b for _,b in x),1),f,w.AN[f]['form']))
bw=st.mean(st.variance([a[0] for a in x]) for x in P.values())
for k,x in P.items(): print(k,x)
print('같은 글 검토 사이 분산',round(wi,2),'같은 논문 초고 평균의 분산',round(bw,2),'잡음 몫',round(wi/3,2),'논문 평균 분산',round(st.variance(st.mean(a[0] for a in x) for x in P.values()),2)); print('무작위 초고 평균',round(st.mean(a[0] for x in P.values() for a in x),1),'가장 적은 초고 평균',round(st.mean(min(a[0] for a in x) for x in P.values()),1),round(time.time()-t),'초')
