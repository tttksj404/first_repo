from lab import *
PP='''아래는 LEET 언어이해 지문과 문항 3개다. 문항마다 묻는 내용, 정답, 선지별 맞고 틀린 까닭, <보기>의 내용은 그대로 두고 문장만 네 말로 새로 쓴다. 발문은 그대로 둔다. 선지와 <보기>의 길이도 거의 같게 한다. ㉠ 같은 표지는 그대로 쓴다. 도구를 쓰지 않는다.

%s

JSON 하나로만 답한다: {"questions":[{"stem":"","bogi":"","choices":["번호 없이 다섯 개"]}]}'''
def rend(k,q): return I.fix(I.render_verbal_set(ALL[k]['paragraphs'],q))
def para(k):
    f=H/'q'/f'{k}_P1.json'
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(PP%REALT[k],M,lite=True))
        if x and len(x.get('questions',[]))==3 and all(len(q['choices'])==5 for q in x['questions']): f.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(f))['questions']
with ThreadPoolExecutor(8) as e: PQ=dict(zip(DEV,e.map(para,DEV)))
W=[]; use={}
for k in DEV:
    rq=ALL[k]['questions']; W+=[(f'{k}_P1',rend(k,[dict(b,**a) for a,b in zip(PQ[k],rq)]),k,REALT[k],o,NOTE) for o in(1,2)]
    x=json.load(open(H/'q'/f'{k}_E1.json')); 
    if x.get('marks'): mk_={m['mark'] for m in x['marks']}
    else: mk_=set()
    for tag,want in(('B1',True),('N1',False)):
        r=[i for i,q in enumerate(rq) if bool(q['bogi'])==want]; o_=[q for q in x['questions'] if bool(q.get('bogi'))==want and not (set(re.findall('[㉠-㉭]',q['stem']+(q.get('bogi') or '')+''.join(q['choices'])))&mk_)]
        if not r or not o_: continue
        i=r[-1]; n=[dict(q) for q in rq]; n[i]=dict(n[i],stem=o_[0]['stem'],bogi=o_[0].get('bogi') or '',choices=o_[0]['choices']); W+=[(f'{k}_{tag}',rend(k,n),k,REALT[k],o,NOTE) for o in(1,2)]
with ThreadPoolExecutor(18) as e: R=list(e.map(g.duel,W))
for v in('P1','B1','N1'):
    z=[(n[1:11],r) for n,r in R if n.endswith('_'+v) and r]; print(v,len(z),'들킨 비율',round(st.mean(r['hit'] for _,r in z),3),'확신',round(st.mean(r['confidence'] for _,r in z)),collections.Counter(n for n,r in z if r['hit']))
    for n,r in [x for x in z if x[1]['hit']][:5]: print('   ',n,r['reasons'][0]['aspect'],r['reasons'][0]['fake_quote'][:26],'|',r['reasons'][0]['why'][:110])
q=PQ[DEV[2]][0]; print(q['choices'][:2],ALL[DEV[2]]['questions'][0]['choices'][:2])
