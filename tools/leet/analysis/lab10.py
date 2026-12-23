from lab9 import *
PP='''아래 지문에 딸린 세 문항의 문장을 다시 쓴다. 각 발문, <보기>, 선지가 말하는 내용, 맞고 틀림, 순서는 그대로 두고 낱말과 문장 구조만 바꾼다. 길이는 비슷하게 둔다. ㄱㄴㄷ 조합 선지는 그대로 둔다. 도구를 쓰지 않는다.

%s

JSON 하나로만 답한다: {"questions":[{"stem":"","bogi":"없으면 빈 문자열","choices":["번호 없이 다섯 개"]}]}'''
def render(k,qs): return sq(lab.I.real(dict(lab.ALL[k],questions=[dict(b,**a) for a,b in zip(qs,lab.ALL[k]['questions'])])))
def jcall(f,p,**kw):
    for _ in range(3):
        if f.exists(): break
        x=lab.extract_obj(lab.run_coder(p,M,lite=True,**kw))
        if x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions']): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(f))['questions'] if f.exists() else None
def PZ(k): 
    q=jcall(H/'q'/f'{k}_PZ1.json',PP%RT[k]); return q and render(k,[{x:a.get(x,'') for x in('stem','bogi','choices')} for a in q])
LP='''너는 LEET 언어이해 출제위원이다. 지문, 발문, <보기>는 정해져 있다. 문항마다 선지 다섯 개를 쓴다. 다섯 선지는 한 물음에 대한 다섯 대답이다. 지문의 낱말로 짧고 평이하게 쓰고 한 선지에 판단 하나만 담는다. 정답은 하나뿐이다. 발문이 ㄱㄴㄷ 조합을 물으면 조합 선지를 쓴다. 도구를 쓰지 않는다.

%s

[지문]
%s

%s

JSON 하나로만 답한다: {"questions":[{"choices":["번호 없이 다섯 개"],"answer":1}]}'''
def LZ(k):
    q=jcall(H/'q'/f'{k}_LZ1.json',LP%('[실제 기출]\n'+'\n\n'.join(RT[tset(k,j)] for j in(1,2,3)),'\n\n'.join(lab.ALL[k]['paragraphs']),'\n\n'.join(f"문항 {i+1}. {b['stem']}\n"+(f"<보기>\n{b['bogi']}" if b['bogi'] else '')+f"\n선지 목표 글자 수 {[n(c) for c in b['choices']]}" for i,b in enumerate(lab.ALL[k]['questions']))))
    return q and render(k,[dict(choices=a['choices']) for a in q])
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT)
    with ThreadPoolExecutor(16) as e: a=e.map(PZ,Y7); b=e.map(LZ,Y7); T={(k,'PZ'):t for k,t in zip(Y7,a)}|{(k,'LZ'):t for k,t in zip(Y7,b)}
    T={a:t for a,t in T.items() if t}|{(k,'R'):RT[k] for k in Y7}; print(len(T),round((time.time()-t0)/60,1),'분',flush=True); score(T,['R','PZ','LZ']); print('DONE',round((time.time()-t0)/60,1),'분')
