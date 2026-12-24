import sys; sys.argv=['x']; s=open('kill24.py').read(); i=s.index('def body'); exec(s[:i])
import json; K=json.load(open('kill.json')); cnt=0
for z,v in K.items():
    t=L.SET.get(z)
    if not t: print(z,'SET 없음'); continue
    P=' '.join(t['para']); N=lambda x:re.sub(r'\W','',x); n3=lambda x:{x[a:a+3] for a in range(len(x)-2)}; g=n3(N(P)); c=n3(N(' '.join(' '.join(q['ch']) for q in t['items'])))
    ov=len(c&g)/max(1,len(c))
    if ov<.2 or min(v)<=30: print(z,'지문자수',len(N(P)),'겹침',round(ov,2),'확률',v,'정답',ky(z))
print('=== 풀이')
import time; t0=time.time(); from concurrent.futures import ThreadPoolExecutor
S=[z for z,v in K.items() if z in L.SET and (min(v)<=30)]+['R2026_28-30','R2020_22-24']
body=lambda z: re.sub(r'\(정답 .\)\n?','',show(z))
def sv(a):
    z,j=a
    try: return z,lab.extract_obj(lab.run_coder('시험 지문을 읽고 문항 셋을 푼다. 도구를 쓰지 않는다. 기억하는 정답표가 아니라 지문만으로 판단한다. JSON만: {"answers":[1,1,1],"sure":[0,0,0]} (sure는 0~100)\n\n'+body(z),'claude-opus-5-5',lite=True,effort='medium',once=True))
    except Exception as e: return z,None
import collections; R=collections.defaultdict(list)
with ThreadPoolExecutor(14) as e:
    for z,r in e.map(sv,[(z,j) for z in S for j in(0,1)]): R[z].append(r)
for z in S: print(z,'정답표',ky(z),'상위모델',[r and r['answers'] for r in R[z]],'확신',[r and r['sure'] for r in R[z]][:1],'Haiku',K[z])
print(round(time.time()-t0),'초')
