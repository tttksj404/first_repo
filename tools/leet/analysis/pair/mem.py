import sys,re,json,statistics as st,collections
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair6'),'/Users/tttksj/first_repo/scripts']; import duel
from leet_option_profile import run_coder
A={p.stem:duel.norm(p.read_text()) for p in (C/'pair9/real').glob('*.txt')}; A.update({'R2027_'+duel.key[i]['origin'][5:]:t for i,t in duel.REAL.items()})
A.update({'G_'+p.stem[:3]:duel.norm(p.read_text()) for p in sorted((C/'pair8/psg').glob('*_F.txt'))[:12]})
S=lambda t:re.sub(r'[^가-힣A-Za-z0-9]','',t)
def f(a):
    k,t=a; s=[x for x in re.split(r'(?<=[다까]\.)\s+',t.replace('\n\n',' ')) if x]; R=[]
    for q in(.3,.6):
        i=int(len(s)*q); o=Path(f'{k}_{i}.txt')
        if not o.exists():
            r=run_coder('아래 글의 바로 다음에 올 두 문장을 이어 쓴다. 이 글을 본 적이 있으면 기억나는 대로, 없으면 가장 그럴듯하게 쓴다. 두 문장만 출력한다.\n\n'+' '.join(s[:i]),'claude-opus-5-5',lite=True).strip()
            if r: o.write_text(r)
        if o.exists():
            r=S(o.read_text()); v=S(' '.join(s[i:i+4])); g={v[j:j+6] for j in range(len(v)-5)}; h=[r[j:j+6] in g for j in range(max(1,len(r)-5))]
            m=c=0
            for x in h: c=c+1 if x else 0; m=max(m,c)
            R.append((sum(h)/len(h),m+5 if m else 0))
    return k,R
with ThreadPoolExecutor(20) as e: Z=dict(e.map(f,A.items()))
by=collections.defaultdict(list)
for k,R in Z.items(): by[k[1:5] if k[0]=='R' else '생성'].append((st.mean(x[0] for x in R),max(x[1] for x in R),k)) if R else print('없음',k)
for y in sorted(by): print(y,len(by[y]),'6글자 겹침',round(st.mean(x[0] for x in by[y]),3),'최장 일치 평균',round(st.mean(x[1] for x in by[y]),1),'최대',sorted(by[y],key=lambda x:-x[1])[:2])
w=collections.defaultdict(list)
for f_ in [*(C/'pair10/duel').glob('*.json'),*(C/'pair11/duel').glob('*.json'),*(C/'pair9/duel').glob('G__*.json')]:
    n=f_.stem.split('__'); w[n[1]].append(json.load(open(f_))['hit'])
x=[(st.mean(q[0] for q in Z[k]),st.mean(v)) for k,v in w.items() if Z.get(k)]; print('기출별 겹침과 정답률 상관',round(st.correlation(*zip(*x)),2),len(x))
r=[json.load(open(q)) for q in (C/'pair9/duel').glob('R__*.json')]; print('진짜 2027의 정답률(채점 기출을 고른 비율)',round(1-st.mean(q['hit'] for q in r),2),len(r))
