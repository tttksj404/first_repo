"""python3 items.py explore I E | confirm <방식> : 있는 결과는 건너뛴다."""
import sys,json,re,time,random,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=['/Users/tttksj/first_repo/scripts']
from leet_option_profile import run_coder,extract_obj
from leet_blind_eval import JUDGE_PROMPT,render_verbal_set
M='claude-opus-5-5'; REAL=[s for s in json.load(open(Path.home()/'.claude/skills/leet-verbal-generate/references/official_2027/verbal_2027.json'))['sets'] if s['range']!='22-24']
G8={**{d:f for d,f in zip(range(201,219),[x for x in('law','law','society','society','humanities','humanities','science','science','art') for _ in(0,1)])}}
import ast
for n in('pair1','pair2'): G8.update(ast.literal_eval(re.search(r'^SRC=(\{.*?\})',(C/n/'run.py').read_text(),re.M|re.S).group(1)))
P={int(p.stem[:3]):p.read_text().strip() for p in sorted((C/'pair8/psg').glob('*_F.txt'))}; ids=sorted(P); EXP=ids[::2][:10]; CON=[d for d in ids if d not in EXP]
sk=(Path.home()/'.claude/commands/generate-leet.md').read_text(); cut=lambda a,b:sk[sk.index(a):sk.index(b,sk.index(a))]
RULE=cut('#### 문항 규격 — 3문항','#### CBT 형식')
fix=lambda t:re.sub(r'』 \(','』(',re.sub(r'([㉠-㉭ⓐ-ⓩ])\s+',r'\1',t))
real=lambda s:fix(render_verbal_set(s['paragraphs'],s['questions']))
def pick(d,n):
    f=G8[d]; a=[s for s in REAL if s['field']==f] or REAL; r=random.Random(d); r.shuffle(a); o=[s for s in REAL if s not in a]; r.shuffle(o); return (a+o)[:n]
OUT='''JSON 하나로만 답한다(코드블록·설명 금지):
{"marks":[{"mark":"㉠","phrase":"표지를 붙일 지문 속 구절 그대로"}],"questions":[{"stem":"발문","bogi":"<보기> 내용. 없으면 빈 문자열","choices":["선지 다섯 개, 번호 없이"],"answer":1~5,"explain":"정답 근거와 오답마다 틀린 이유"}]}
marks는 문항이 가리킬 구절이 있을 때만 쓰고, 지문에 나오는 순서대로 ㉠부터 붙인다. 지문에 이미 표지가 있으면 그 표지를 그대로 쓰고 marks는 비운다. 그 밖에 지문은 한 글자도 바꾸지 않는다. 문항은 3개다.'''
CORE='''[꼭 지킬 것]
- 정답은 하나뿐이고, 나머지 넷은 지문과 <보기>만으로 틀렸다고 확정할 수 있어야 한다. 부정형 발문이면 반대로 나머지 넷이 모두 맞아야 한다.
- 지문 밖의 지식이 있어야 풀리는 선지는 쓰지 않는다.
- 세 문항이 묻는 것이 서로 달라야 하고, 문항의 종류와 <보기>의 쓰임은 이 지문의 논리가 요구하는 대로 정한다.
- 기출 세트의 내용·문장은 가져오지 않는다. 가져올 것은 문항이 지문의 어느 관계를 묻는지, 오답이 어떤 오해에서 나오는지, <보기>가 지문과 어떤 거리를 두는지다.'''
def prompt(d,v):
    n=1 if v=='I' else 3; ex='\n\n'.join(f'<기출 세트 {i+1}>\n{real(s)}</기출 세트 {i+1}>' for i,s in enumerate(pick(d,n)))
    return f'''너는 LEET 언어이해 출제위원이다. 완성된 지문에 문항 3개를 붙인다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[실제 2027학년도 기출]
{ex}

{"[문항 규칙]"+chr(10)+RULE if v=="I" else CORE}

[지문]
{P[d]}

{OUT}'''
def merge(d,x):
    t=P[d]
    for m in x.get('marks') or []:
        assert t.count(m['phrase'])>=1 and m['mark'] not in t; t=t.replace(m['phrase'],m['mark']+m['phrase'],1)
    q=x['questions']; assert len(q)==3 and all(len(z['choices'])==5 and int(z['answer']) in range(1,6) for z in q)
    ks=re.findall('[㉠-㉭]',t); assert ks==sorted(set(ks)) and all(k in t for z in q for k in re.findall('[㉠-㉭]',z['stem']))
    return fix(render_verbal_set(t.split('\n\n'),q))
def write(a):
    d,v,k=a; o=H/'q'/f'{d}_{v}{k}.json'
    for _ in range(3):
        if o.exists(): return
        x=extract_obj(run_coder(prompt(d,v),M,lite=True))
        try: merge(d,x); o.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: print('다시',d,v,k,type(e).__name__,str(e)[:60],flush=True)
def judge(o,t):
    for _ in range(3):
        if o.exists(): break
        x=extract_obj(run_coder(JUDGE_PROMPT.format(kind_ko='언어이해',text=t),M,lite=True))
        if x and 'p_real' in x and len(x.get('answers') or [])==3: o.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(o)) if o.exists() else None
def look(d,name,J):
    key=[int(z['answer']) for z in json.load(open(H/'q'/f'{name}.json'))['questions']]
    ok=[sum(int(j['answers'][i]['answer'])==key[i] for j in J)*2>len(J) and sum(bool(j['answers'][i].get('ambiguous')) for j in J)*2<len(J) for i in range(3)]
    return all(ok),st.mean(float(j['p_real']) for j in J),ok
def main():
    mode,VS=sys.argv[1],sys.argv[2:]; D=EXP if mode=='explore' else CON; t0=time.time()
    with ThreadPoolExecutor(15) as e: list(e.map(write,[(d,v,k) for d in D for v in VS for k in(1,2,3)]))
    N=[(d,f'{d}_{v}{k}') for d in D for v in VS for k in(1,2,3) if (H/'q'/f'{d}_{v}{k}.json').exists()]; T={n:merge(d,json.load(open(H/'q'/f'{n}.json'))) for d,n in N}
    with ThreadPoolExecutor(20) as e: Z=list(e.map(lambda a:(a[0],judge(H/'sel'/f'{a[0]}_{a[1]}.json',T[a[0]])),[(n,j) for n in T for j in range(3)]))
    J={n:[z for m,z in Z if m==n and z] for n in T}; S={}
    for v in VS:
        for d in D:
            c={n:look(d,n,J[n]) for k in(1,2,3) if (n:=f'{d}_{v}{k}') in T and len(J[n])==3}; good={n:x[1] for n,x in c.items() if x[0]}
            S[d,v+'1']=f'{d}_{v}1' if f'{d}_{v}1' in T else None; S[d,v+'3']=max(good,key=good.get) if good else None
        L=[look(0,n,J[n]) for n in T if f'_{v}' in n]; print(v,'벌',len(L),'유효',sum(x[0] for x in L),'문항별 통과',[round(st.mean(x[2][i] for x in L),2) for i in range(3)])
    E={**{'real'+s['range']:real(s) for s in REAL},**{n:T[n] for n in S.values() if n}}
    with ThreadPoolExecutor(20) as e: Z=list(e.map(lambda a:(a[0],judge(H/'jdg'/f'{a[0]}_{a[1]}.json',E[a[0]])),[(n,j) for n in E for j in range(3)]))
    K={n:[z for m,z in Z if m==n and z] for n in E}; miss=sum(3-len(x) for x in K.values()); p=lambda n:st.mean(float(z['p_real']) for z in K[n])
    R=[p(n) for n in E if n[:4]=='real']; sc=lambda ns,k:round(st.mean(z['scores'][k] for n in ns for z in K[n]),1); sk_=('passage_quality','question_validity','distractor_quality','reasoning_demand','leet_likeness')
    print('기출',len(R),round(st.mean(R),1),'>=50',round(st.mean(x>=50 for x in R),2),{k[:8]:sc([n for n in E if n[:4]=='real'],k) for k in sk_})
    for c in [v+k for v in VS for k in '13']:
        ns=[S[d,c] for d in D if S[d,c]]; g=[p(n) for n in ns]
        hit=[int(z['answers'][i]['answer'])==int(json.load(open(H/'q'/f'{n}.json'))['questions'][i]['answer']) for n in ns for z in K[n] for i in range(3)]
        print(c,f'{len(ns)}/{len(D)}',round(st.mean(g),1),'AUC',round(st.mean((x>y)+.5*(x==y) for x in R for y in g),3),'>=50',round(st.mean(x>=50 for x in g),2),'풀이일치',round(st.mean(hit),3),{k[:8]:sc(ns,k) for k in sk_})
    print('DONE' if not miss else '미완성','누락',miss,round((time.time()-t0)/60,1),'min')
if __name__=='__main__': main()
