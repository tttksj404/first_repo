"""출제위원 검토. 사용: exam.py <폴더:변형> ... 예) exam.py pair15:E pair15:F"""
import sys,json,re,random,glob,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair14')]
import go14 as q
from duel import norm
from leet_option_profile import run_coder
D=['undefined','order','dangling','gap','attribution','redundant']; A=['infer','contrast','apply']
P='''너는 LEET 언어이해 출제 검토위원이다. 아래 지문을 배경지식 없는 수험생이 처음부터 차례로 읽는다고 보고 검토한다. 칭찬이나 총평은 하지 않는다. 읽는 데 실제로 걸리는 것만 센다. 취향이나 문체는 결함이 아니다.

결함 (해당 구절을 지문 그대로 짧게 옮긴다. 없으면 빈 배열):
- undefined: 뜻을 모르면 논의를 따라갈 수 없는 개념을 끝까지 풀어 주지 않음
- order: 뒤에 가서야 설명되는 내용을 이미 안다고 놓고 앞에서 논증에 씀
- dangling: 꺼내 놓고 이후 논의에 쓰지도, 답하지도 않은 논점
- gap: 전제에서 결론으로 가는 데 꼭 필요한 단계가 빠짐
- attribution: 누구의 주장인지 가릴 수 없음
- redundant: 새 내용 없이 앞의 말을 되풀이함

문항성 (0~10, 지문에 있는 정보만으로 정답이 하나로 정해지는 문항을 낼 수 있는 정도):
- infer: 둘 이상의 문장을 엮어야 풀리는 추론 문항
- contrast: 서로 다른 입장이나 개념이 같은 경우를 다르게 판단하는지 묻는 문항
- apply: 지문의 원리를 새 상황(<보기>)에 적용하는 문항

JSON만 낸다: {"undefined":[],"order":[],"dangling":[],"gap":[],"attribution":[],"redundant":[],"infer":0,"contrast":0,"apply":0,"weakest":"출제에 쓰려면 가장 먼저 고칠 곳 한 문장"}

[지문]
'''
def look(name,t):
    f=H/'js'/f'{name}.json'
    for _ in range(3):
        if f.exists(): break
        x=q.pm.extract_obj(run_coder(P+t,q.M,lite=True,once=True))
        if x and all(isinstance(x.get(k),list) for k in D) and all(0<=float(x[k])<=10 for k in A): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.loads(f.read_text()) if f.exists() else None
def feats(x): r={k:len(x[k]) for k in D}; r.update({k:float(x[k]) for k in A}); r['결함합']=sum(r[k] for k in D); r['문항성합']=sum(r[k] for k in A); return r
def main(args):
    S={'기출':{k:t for k,t in q.y.N.items() if not k.endswith('22-24') or '2027' not in k}}
    for a in args: p,v=a.split(':'); S[a]={f'{p}_{f.stem}':norm(f.read_text()) for f in sorted((C/p/'psg').glob(f'*_{v}.txt'))}
    J=[(s,k,t) for s,X in S.items() for k,t in X.items()]; random.Random(5).shuffle(J)
    with ThreadPoolExecutor(14) as e: R=list(e.map(lambda j:(j[0],j[1],look(j[1],j[2])),J))
    G={s:{k:feats(x) for a,k,x in R if a==s and x} for s in S}; print('편수',{s:len(v) for s,v in G.items()},'누락',sum(x is None for *_,x in R)); r=random.Random(0); B=list(G['기출'].values())
    for k in D+A+['결함합','문항성합']:
        o=[k,'기출',round(st.mean(b[k] for b in B),2)]
        for s in list(S)[1:]:
            g=list(G[s].values()); au=lambda g,b:st.mean((x[k]>y[k])+.5*(x[k]==y[k]) for x in g for y in b); z=sorted(au(r.choices(g,k=len(g)),r.choices(B,k=len(B))) for _ in range(500)); o+=['|',s,round(st.mean(x[k] for x in g),2),'AUC',round(au(g,B),2),(round(z[12],2),round(z[487],2)),'***' if z[12]>.5 or z[487]<.5 else '']
        print(*o)
    d=sorted(b['결함합'] for b in B); m=sorted(b['문항성합'] for b in B); hi=d[int(.9*(len(d)-1))]; lo=m[int(.1*(len(m)-1))+(1 if False else 0)]; ok=lambda x:x['결함합']<=hi and x['문항성합']>=lo
    print('합격선 결함',hi,'이하 문항성',lo,'이상 | 통과율',{s:f'{sum(map(ok,v.values()))}/{len(v)}' for s,v in G.items()}); return R,ok,feats
if __name__=='__main__':
    R,ok,_=main(sys.argv[1:])
    for s,k,x in R:
        if s!='기출' and s.endswith(':E') and x: print(k,'통과' if ok(feats(x)) else '미달',x['weakest'][:120])
