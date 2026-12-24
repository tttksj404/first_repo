import sys; sys.path.insert(0,'orig52'); from sem76 import *
PR='''- 논문이 개념·원리·학설을 풀어 주거나 사건·제도·학설의 변화를 서술하는 절을 중심으로 삼는다. 그 가운데 서로 맞서거나 이어지는 입장·개념·단계가 가장 많은 절이 첫째다.
- 중심 절과 그에 이어지는 한두 절에서 재료의 대부분을 얻는다. 특정 사례나 국내법에 대입한 절은 중심 논의가 이어질 때만 조금 쓴다.
- 필자의 제안, 전망, 요약, 맺음말은 거의 쓰지 않는다. 연구사와 문헌 소개도 버린다. 도입에 필요한 배경만 한두 조각 쓴다.
- 앞이냐 뒤냐로 고르지 않는다. 고른 조각은 논문의 차례를 지킨다.
- 끝은 맺음말이 아니라 마지막으로 다룬 입장, 비판, 사례에서 맺는다.'''
def pick(k):
    f=f'orig52/pk77_{k}.json'; C=chunks(paper(SETS[k])); n=len(C)
    for _ in range(3):
        if os.path.exists(f) and isinstance(json.load(open(f)).get('c'),list): break
        y=lab.extract_obj(lab.run_coder('너는 LEET 언어이해 출제위원이다. 논문에서 지문 재료로 쓸 조각을 고른다. 도구를 쓰지 않는다. 이 논문으로 만든 시험 지문을 기억해도 고려하지 않는다.\n'+PR+'\n조각 15~20개. 같은 물음에 이어지는 조각끼리 고른다. JSON만: {"line":"지문의 줄기 한 문장","c":[조각번호]}\n\n'+'\n\n'.join(f'[{i}] {c}' for i,c in enumerate(C)),'claude-opus-5-5',lite=True,effort='high',once=True))
        if isinstance(y,dict) and isinstance(y.get('c'),list) and y.get('line'): json.dump(y,open(f,'w'),ensure_ascii=False)
    y=json.load(open(f)); return k,sorted({int(i) for i in y['c'] if 0<=int(i)<n}),y['line'],n
def used(k): return sorted({i for r in sem(k)[1] for i in r[1]})
if __name__=='__main__':
    with ThreadPoolExecutor(7) as e: P=list(e.map(pick,SETS))
    F1=lambda a,b:2*len(set(a)&set(b))/(len(set(a))+len(set(b))); M=[[],[],[]]
    for k,c,l,n in P:
        g=used(k); o=sel(k)[1] if k in T else None; v=(F1(c,g),F1(o,g) if o else float('nan'),2*len(c)*len(g)/n/(len(c)+len(g))); [a.append(b) for a,b in zip(M,v) if b==b]; print(k,'원리 %.2f 옛 %.2f 무작위 %.2f'%v,'기출',len(g),'고름',len(c))
    print('평균 원리/옛/무작위',[(round(st.mean(a),2),len(a)) for a in M],flush=True)
    K_='R2017_33-35'; _,c,l,_=pick(K_); C=chunks(paper(SETS[K_])); src=open('orig52/para70.py').read(); R=src[src.index("R='''")+5:src.index("'''\n",src.index("R='''")+5)]; i=R.index('- 물음:'); j=R.index('쓴다 (공백')
    exp=lambda k:'[원문 조각]\n'+'\n…\n'.join(chunks(paper(SETS[k]))[a] for a in used(k))[:11000]+'\n\n[실제 지문]\n'+Lb.LIB[k]['text']
    q=R[:i]+PR+f'\n- 줄기: {l}\n- 문장의 절반 남짓은 원문 한 곳을 자기 말로 옮기거나 줄여 만들고, 첫 문단은 떨어진 내용을 묶고 전제를 풀어 연다.\n'+R[j:]+''.join(f'\n\n<짝 {a}>\n{exp(x)}\n</짝 {a}>' for a,x in enumerate(EXS[K_],1))+'\n\n<새 원문 조각>\n'+'\n…\n'.join(C[a] for a in c)+'\n</새 원문 조각>'
    y=lab.extract_obj(lab.run_coder(q,'claude-opus-5-5',lite=True,effort='high',once=True)); p=y['passage'].strip(); open(O+'g17.txt','w').write(p+'\n'); a=re.sub(r'\W','',p); b=re.sub(r'\W','',Lb.LIB[K_]['text']); L=0
    for s in range(len(a)):
        while s+L<len(a) and a[s:s+L+1] in b: L+=1
    print('줄기',l,'| 글자',z(p),'기출과 최장 겹침',L,'본보기',EXS[K_])
