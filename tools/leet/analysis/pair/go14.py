import sys,json,re,random,shutil,collections,time,glob,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair11'),str(C/'pair10'),str(C/'pair8'),str(C/'item1'),str(C/'pair6')]
import go11 as y, go10 as g, go8, duel, leet_option_profile as lop, leet_passage_make as pm
M='claude-opus-5-5'; FAKE=None
def call(p,shared='',once=False): return FAKE(p,shared) if FAKE else lop.run_coder(p,M,lite=True,shared=shared,once=once)
y.run_coder=lambda p,m,lite=True: call(p,once=True); pm.run_coder=lambda p,m,lite=True,**k: call(p)
SRC=lambda d: go8.SRC[d][1](d)[:90000]
R7={'R2027_'+duel.key[i]['origin'][5:]:t for i,t in duel.REAL.items()}
for x in json.load(open(Path.home()/'.claude/skills/leet-verbal-generate/references/official_2027/verbal_2027.json'))['sets']:
    if x['range']!='22-24': R7.setdefault('R2027_'+x['range'],duel.norm('\n\n'.join(x['paragraphs'])))
y.N.update(R7)
EXT=['R2023_19-21','R2023_28-30','R2025_4-6','R2026_13-15']
SHEX='[실제 기출 지문]\n'+'\n\n'.join(f'<기출 {i+1}>\n{g.N[k]}\n</기출 {i+1}>' for i,k in enumerate(EXT))
def js(f,p,ok,shared='',once=False):
    f=H/'js'/f
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        x=pm.extract_obj(call(p,shared,once))
        try:
            if x and ok(x): f.write_text(json.dumps(x,ensure_ascii=False)); return x
        except Exception: pass
    raise RuntimeError('호출 실패 '+f.name)
FIT='''아래 논문 발췌로 LEET 언어이해 지문을 쓰려 한다. 글의 중심이 '작동하는 이론'인지 0~10으로 매긴다.
10: 전제와 원리가 있어 조건을 바꾸면 결과가 어떻게 달라지는지 독자가 스스로 따져 볼 수 있고, 맞서는 이론이나 반론이 있다.
0: 연구 정리, 사료 고증, 작품 감상, 사실 나열이 중심이다.
JSON만 낸다: {"fit": 정수, "theory": "중심 이론 한 줄"}

'''
SHEET='''위 원문에서 지문의 뼈대가 될 이론 하나를 골라 설계표를 만든다. 원문을 요약하지 않는다. 그 이론을 처음 보는 사람에게 이해시키는 데 필요한 것만 고르고, 연구사·출처·부수적 사실은 버린다. 모든 항목은 원문의 주장과 맞아야 하며, 누구의 주장인지 정확히 적는다.
JSON만 낸다: {"question":"이 이론이 풀려는 물음","why":"기존 생각으로는 왜 풀리지 않는가","concepts":[{"term":"","meaning":""}],"principles":["전제에서 결론까지 이어지는 원리를 한 단계씩"],"conditions":[{"if":"조건","then":"결과","because":"이유"}],"rival":{"who":"","claim":"","difference":"같은 경우를 다르게 판단하는 지점"},"objection":{"claim":"","reply":"답이 없으면 빈칸"},"limits":["원문이 단 한정이나 예외"]}'''
WRITE='''너는 LEET 언어이해 출제위원이다. 아래 설계표의 이론을 그 분야를 모르는 수험생에게 이해시키는 지문 한 편을 쓴다. 문항은 쓰지 않는다.

[설계표]
%s

위 기출들이 이론을 설명하는 방식을 따른다. 물음이 왜 생기는지 보이고, 개념을 쓰이는 자리에서 풀고, 원리를 전제에서 결론까지 단계로 밟아 가며, 조건이 바뀌면 결과가 어떻게 달라지는지 구체적인 경우에 적용해 보인다. 경쟁 이론이나 반론은 앞에서 설명한 원리의 어느 지점을 겨누는지 드러나게 쓴다.
설계표의 항목을 차례로 옮겨 적지 않는다. 다 쓰지 않아도 된다. 이해를 돕는 가상의 경우는 새로 만들어도 되지만, 실제 연구 결과·사건·수치·인물의 말은 지어내지 않는다. 문단 길이와 문장 길이의 들쭉날쭉함, 글을 닫는 방식도 기출을 따른다. 기출의 내용과 문장은 가져오지 않는다. ㉠, ㉡ 표지는 필요할 때만 붙인다.
지문은 공백 제외 1,400~1,600자다. 완성된 지문만 <passage>와 </passage> 사이에 적는다.'''
AUD='''위 원문을 바탕으로 이론을 설명한 지문이다. 지문은 요약이 아니므로 원문에 없는 풀이와 가상의 경우는 문제가 아니다. 다음만 찾는다.
contradict: 원문의 이론과 어긋나는 설명이나 잘못된 추론. attribution: 주장의 주체가 틀림. fabricated: 실제인 것처럼 쓴 연구 결과·사건·수치·인물의 말이 원문에 없음. overclaim: 원문이 단 한정을 없애 뜻이 달라짐. broken: 글 안에서 앞뒤가 맞지 않거나 문법이 틀림.
각 문제에 그 문장을 그대로 옮기고, 그 문장만 바꾸는 고친 문장을 준다. 문제가 없으면 빈 배열이다.
JSON만 낸다: {"problems":[{"type":"","sentence":"지문의 문장 그대로","why":"","fixed":"고친 문장"}]}

[지문]
'''
def draft(d,i,sheet):
    o=H/'psg'/f'{d}_T{i}.txt'
    for _ in range(3):
        if o.exists(): return
        m=re.findall(r'<passage>(.*?)</passage>',call(WRITE%json.dumps(sheet,ensure_ascii=False,indent=1),SHEX),re.S)
        if m and 1150<len(re.sub(r'\s','',m[-1]))<1900: o.write_text(m[-1].strip())
    if not o.exists(): raise RuntimeError(f'초고 실패 {d} {i}')
def work(d):
    S='[원문]\n'+SRC(d); sh=js(f'{d}_sheet.json',SHEET,lambda x:x['principles'] and x['conditions'],S)
    with ThreadPoolExecutor(3) as e: list(e.map(lambda i:draft(d,i,sh),range(3)))
    s={i:pm.score(f'{d}_T{i}',(H/'psg'/f'{d}_T{i}.txt').read_text(),M,H/'sel') for i in range(3)}; b=max(s,key=s.get); t=(H/'psg'/f'{d}_T{b}.txt').read_text(); log=[]
    for r in range(3):
        P=js(f'{d}_audit{r}.json',AUD+t,lambda x:isinstance(x['problems'],list),S)['problems']; log.append([p.get('type') for p in P])
        if not P or r==2: break
        for p in P:
            if p.get('sentence') and t.count(p['sentence'])==1 and p.get('fixed'): t=t.replace(p['sentence'],p['fixed'])
    (H/'psg'/f'{d}_T.txt').write_text(t); shutil.copy(C/'pair8/psg'/f'{d}_F.txt',H/'psg'/f'{d}_F.txt')
    return d,b,[round(x) for x in s.values()],'통과' if not log[-1] else '남은 문제',log
def pick():
    A=[d for d in sorted(go8.SRC) if (C/'pair8/psg'/f'{d}_F.txt').exists()]
    with ThreadPoolExecutor(12) as e: X=dict(zip(A,e.map(lambda d:js(f'{d}_fit.json',FIT+SRC(d)[300:8300],lambda x:0<=int(x['fit'])<=10,once=True),A)))
    o=sorted(A,key=lambda d:(-int(X[d]['fit']),d)); print('적합도',[(d,X[d]['fit']) for d in o]); [print(' ',d,X[d]['theory'][:60]) for d in o[:8]]; return o[:8]
def main():
    t0=time.time(); D=pick(); err=0
    draft_warm=call('확인용이다. OK만 답한다.',SHEX)
    with ThreadPoolExecutor(8) as e:
        for d,f in [(d,e.submit(work,d)) for d in D]:
            try: print(*f.result(),flush=True)
            except Exception as x: err+=1; print(d,'오류',type(x).__name__,str(x)[:120],flush=True)
    K=[d for d in D if (H/'psg'/f'{d}_T.txt').exists()]; r=random.Random(14); pairs={}
    for d in K:
        old=[];new=[]
        for f in sorted(glob.glob(str(C/f'pair13/duel/{d}_F__*.json'))):
            k=Path(f).stem.split('__')[1]; (new if '2027' in k else old).append(k)
        old=(old or r.sample(g.TE,6))[:6]; new=(new or r.sample(sorted(R7),2))[:2]; pairs[d]=old+new
        for k in pairs[d]:
            f=C/f'pair13/duel/{d}_F__{k}.json'
            if f.exists(): shutil.copy(f,H/'duel')
    if len(K)<6: print('미완성: 원문',len(K),'편뿐이라 비교하지 않음'); return
    y.H=H; y.report(K,['T','F'],pairs); w=9/36; Q={}
    for v in 'TF':
        Q[v]={}
        for d in K:
            z={k:json.load(open(H/f'duel/{d}_{v}__{k}.json'))['hit'] for k in pairs[d] if (H/f'duel/{d}_{v}__{k}.json').exists()}
            Q[v][d]=w*st.mean(x for k,x in z.items() if '2027' in k)+(1-w)*st.mean(x for k,x in z.items() if '2027' not in k)
        print(v,'들킨 비율(가중)',round(st.mean(Q[v].values()),3),{d:round(x,2) for d,x in Q[v].items()})
    z=[Q['T'][d]-Q['F'][d] for d in K]; B=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)); print('T-F',round(st.mean(z),3),(round(B[100],2),round(B[3900],2)))
    print('미완성' if err else 'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
