from lab3 import *
AN='''아래는 실제 LEET 언어이해 기출 한 세트다. 문항을 풀고, 출제위원이 선지를 어떻게 만들었는지 선지마다 밝힌다. 도구를 쓰지 않는다.

%s

JSON 하나로만 답한다: {"questions":[{"answer":1~5,"choices":[{"from":"지문(또는 <보기>)의 근거 대목 요지, 30자 이내. 두 곳이면 둘 다","recast":"지문의 말을 어떤 말로 바꾸거나 묶었는지, 40자 이내","twist":"틀린 진술이면 어긋난 고리 하나와 그것이 문장의 어디에 숨었는지, 맞는 진술이면 빈 문자열"}],"frame":"다섯 선지가 함께 쓰는 문장 틀과 겨냥한 층위, 40자 이내"}]}'''
def ann(k):
    f=H/'ann'/f'{k}.json'
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(AN%REALT[k],M,lite=True,effort='medium'))
        if x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions']): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(f)) if f.exists() else None
def aset(k):
    a=ann(k)['questions']; o=['[지문]\n'+'\n\n'.join(ALL[k]['paragraphs'])]
    for i,(q,b) in enumerate(zip(ALL[k]['questions'],a)):
        o.append(f"문항 {i+1}. {q['stem']}"+(f"\n<보기>\n{q['bogi']}" if q['bogi'] else '')+f"\n(선지의 틀: {b['frame']} / 정답 {b['answer']})\n"+'\n'.join(f"{j+1}) {c}\n   ← 근거: {z['from']} / 바꾼 말: {z['recast']}"+(f" / 어긋남: {z['twist']}" if z['twist'] else '') for j,(c,z) in enumerate(zip(q['choices'],b['choices']))))
    return '\n\n'.join(o)
RC='''[기출 선지의 생김새] 진짜 선지와 본뜬 선지를 같은 발문에서 나란히 읽고 얻은 차이다. 이대로 쓴다.
- 지문의 문장을 옮기지 않는다. 지문이 여러 문장으로 말한 내용을 지문에 없는 상위 개념어나 압축된 명사구로 다시 묶는다. 지문과 같은 낱말은 핵심 용어와 이름 정도만 남긴다.
- 지문의 중심 주장만 겨냥하지 않는다. 배경 서술, 삽입구, 부차적인 이유처럼 눈에 덜 띄는 대목도 선지로 만든다.
- 인물이나 개념이 둘 이상이면 한 선지에서 둘을 견준다('~와 마찬가지로', '~와 달리', '~은 A에서 찾겠지만 ~은 B에서 찾겠군').
- 한 문항의 다섯 선지는 같은 문장 틀과 비슷한 추상 수준을 나눠 쓴다. 틀은 문항마다 다르다.
- 틀린 선지는 서술어를 뒤집어 만들지 않는다. 앞뒤가 그럴듯한 문장의 관형구나 명사구 안에서 고리 하나(근거, 주체, 귀속, 범위)만 바꾼다. 읽는 사람이 지문으로 돌아가 확인해야 틀린 줄 안다.
- 정답인 선지도 지문에 그대로 적힌 말이 아니라 지문에서 한 걸음 묶어 낸 말이다.'''
CP2='''너는 LEET 언어이해 출제위원이다. 지문과 발문, <보기>는 정해져 있다. 문항마다 선지 다섯 개를 새로 쓴다. 정답은 발문에 맞는 것 하나뿐이고, 나머지 넷은 지문과 <보기>만으로 확정할 수 있어야 한다. 도구를 쓰지 않는다.

%s

[지문]
%s

[정해진 발문과 <보기>]
%s

%sJSON 하나로만 답한다: {"questions":[{"work":[{"from":"근거 대목","recast":"바꾼 말","twist":"어긋난 고리 또는 빈 문자열"}],"choices":["번호 없이 다섯 개"],"answer":1}]}'''
def CX(k,v):
    f=H/'q'/f'{k}_{v}1.json'; rq=ALL[k]['questions']; K=ex(k,3,'C3')
    G={'C1':sets(ex(k,4,'S'))+'\n\n'+RC,'C3':'[실제 기출과 선지 해설]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{aset(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(K)) if v!='C1' else ''}
    G['C4']=G['C3']+'\n\n'+RC
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(CP2%(G[v],'\n\n'.join(ALL[k]['paragraphs']),json.dumps([dict(stem=q['stem'],bogi=q['bogi']) for q in rq],ensure_ascii=False),'본보기 해설처럼 선지마다 근거 대목과 바꾼 말, 어긋난 고리를 "work"에 먼저 정하고 쓴다.\n' if v!='C1' else ''),M,lite=True))
        if x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions']): f.write_text(json.dumps(x,ensure_ascii=False))
    return ov(k,[dict(b,choices=a['choices']) for a,b in zip(json.load(open(f))['questions'],rq)])
def judge(T,V):
    W=[(f'{k}_{v}',t,y,REALT[y],1+i%2,'') for (k,v),t in T.items() if t for i,y in enumerate(opp(k,4))]
    with ThreadPoolExecutor(20) as e: Z=list(e.map(g.duel,W))
    for v in V:
        h={k:st.mean([r['hit'] for n,r in Z if n==f'{k}_{v}' and r]) for k in D7 if T.get((k,v))}; cf=st.mean([r['confidence'] if r['hit'] else 100-r['confidence'] for n,r in Z if n.endswith('_'+v) and r])
        print(v,'세트',len(h),'들킨 비율',round(st.mean(h.values()),3),'확신',round(cf,1),'진짜',round(json_base(h),3),{k[1:]:x for k,x in h.items()},collections.Counter(x['aspect'] for n,r in Z if n.endswith('_'+v) and r and r['hit'] for x in r['reasons']).most_common(4),flush=True)
if __name__=='__main__':
    t0=time.time(); V=sys.argv[1:]; need=sorted({z for k in D7 for z in ex(k,3,'C3')})
    with ThreadPoolExecutor(16) as e: print('해설',sum(bool(x) for x in e.map(ann,need)),'/',len(need),round((time.time()-t0)/60,1),'분',flush=True)
    A=[(k,v) for v in V for k in D7]
    with ThreadPoolExecutor(16) as e: T=dict(zip(A,e.map(lambda a:CX(*a),A)))
    print('작성',round((time.time()-t0)/60,1),'분',flush=True); judge(T,V); print('DONE',round((time.time()-t0)/60,1),'분')
