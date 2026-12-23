from lab4 import *
has=lambda z:(H/'ann'/f'{z}.json').exists()
CP3='''너는 LEET 언어이해 출제위원이다. 지문과 발문, <보기>는 정해져 있다. 문항마다 선지 다섯 개를 새로 쓴다. 정답은 발문에 맞는 것 하나뿐이고, 나머지 넷은 지문과 <보기>만으로 확정할 수 있어야 한다. 도구를 쓰지 않는다.

[실제 기출과 선지 해설]
%s

%s

[지문]
%s

[정해진 발문과 <보기>]
%s

완성된 선지와 정답 번호만 JSON으로 답한다: {"questions":[{"choices":["번호 없이 다섯 개"],"answer":1}]}'''
def C5(k,j):
    f=H/'q'/f'{k}_C5{j}.json'; rq=ALL[k]['questions']; pool=[z for z in sorted(ALL) if z!=k and z not in HOLD and has(z)]; K=random.Random(f'c5{k}').sample(pool,3)
    for _ in range(2):
        if f.exists(): break
        x=extract_obj(run_coder(CP3%('\n\n'.join(f'<기출 세트 {i+1}>\n{aset(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(K)),RC,'\n\n'.join(ALL[k]['paragraphs']),json.dumps([dict(stem=q['stem'],bogi=q['bogi']) for q in rq],ensure_ascii=False)),M,lite=True))
        if x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions']): f.write_text(json.dumps(x,ensure_ascii=False))
    return ov(k,[dict(b,choices=a['choices']) for a,b in zip(json.load(open(f))['questions'],rq)]) if f.exists() else None
if __name__=='__main__':
    t0=time.time(); A=[(k,j) for j in(1,2,3) for k in D7]
    with ThreadPoolExecutor(14) as e: T=dict(zip(A,e.map(lambda a:C5(*a),A)))
    print('작성',sum(bool(x) for x in T.values()),'/',len(A),round((time.time()-t0)/60,1),'분',flush=True)
    judge({(k,f'C5{j}'):t for (k,j),t in T.items()},['C51','C52','C53']); print('DONE',round((time.time()-t0)/60,1),'분')
