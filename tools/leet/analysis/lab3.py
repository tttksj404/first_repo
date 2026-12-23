from lab2 import *
CP='''너는 LEET 언어이해 출제위원이다. 지문과 발문, <보기>는 정해져 있다. 문항마다 선지 다섯 개를 새로 쓴다. 정답은 발문에 맞는 것 하나뿐이어야 한다. 도구를 쓰지 않는다.

%s

%s

[지문]
%s

[정해진 발문과 <보기>]
%s

JSON 하나로만 답한다: {"questions":[{"choices":["번호 없이 다섯 개"],"answer":1}]}'''
ov=lambda k,q:I.fix(I.render_verbal_set(ALL[k]['paragraphs'],q))
def C(k):
    f=H/'q'/f'{k}_C1.json'; rq=ALL[k]['questions']
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(CP%(sets(ex(k,4,'S')),CORE+'\n\n'+SIM,'\n\n'.join(ALL[k]['paragraphs']),json.dumps([dict(stem=q['stem'],bogi=q['bogi']) for q in rq],ensure_ascii=False)),M,lite=True))
        if x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions']): f.write_text(json.dumps(x,ensure_ascii=False))
    return ov(k,[dict(b,choices=a['choices']) for a,b in zip(json.load(open(f))['questions'],rq)])
def mix(k,v):
    rq=ALL[k]['questions']; s=json.load(open(H/'q'/f'{k}_S1.json')); sq=s['questions']; ma=set(m['mark'] for m in s.get('marks') or []); free=lambda q:not re.findall('[㉠-㉭]',q['stem']+(q.get('bogi') or '').split('㉠')[0]+''.join(q['choices']))
    if v=='H1': c=[q for q in sq if not q.get('bogi') and free(q)]; i=next((i for i,q in enumerate(rq) if not q['bogi']),None)
    else: c=[q for q in sq if q.get('bogi') and free(q)]; i=next((i for i in(2,1,0) if rq[i]['bogi']),None)
    if v=='HQ':
        i2=next((j for j in(2,1,0) if sq[j].get('bogi')),None); r=rq[i] if i is not None else None
        if r is None or i2 is None or re.findall('[㉠-㉭]',r['stem']+''.join(r['choices'])): return None
        y=dict(s,questions=[dict(q) for q in sq]); y['questions'][i2]=dict(y['questions'][i2],stem=r['stem'],bogi=r['bogi'],choices=r['choices']); return I.merge(k,y)
    if not c or i is None: return None
    n=[dict(q) for q in rq]; n[i]=dict(n[i],stem=c[0]['stem'],bogi=c[0].get('bogi') or '',choices=c[0]['choices']); return ov(k,n)
def go():
    with ThreadPoolExecutor(7) as e: T={(k,'C'):t for k,t in zip(D7,e.map(C,D7))}
    for v in('H1','H3','HQ'): T.update({(k,v):mix(k,v) for k in D7})
    W=[(f'{k}_{v}',t,y,REALT[y],1+i%2,'') for (k,v),t in T.items() if t for i,y in enumerate(opp(k,4))]
    with ThreadPoolExecutor(20) as e: Z=list(e.map(g.duel,W))
    for v in('C','H1','H3','HQ'):
        h={k:st.mean([r['hit'] for n,r in Z if n==f'{k}_{v}' and r]) for k in D7 if T[k,v]}; base=json_base(h); print(v,'세트',len(h),'들킨 비율',round(st.mean(h.values()),3),'같은 세트의 진짜',round(base,3),{k[1:]:x for k,x in h.items()},collections.Counter(x['aspect'] for n,r in Z if n.endswith('_'+v) and r and r['hit'] for x in r['reasons']).most_common(4),flush=True)
def json_base(h):
    z=[]
    for k in h:
        z.append(st.mean(json.load(open(g.H/'duel'/f'{k}_R__{y}_{1+i%2}.json'))['hit'] for i,y in enumerate(opp(k,4))))
    return st.mean(z)
if __name__=='__main__': t0=time.time(); go(); print('DONE',round((time.time()-t0)/60,1),'분')
