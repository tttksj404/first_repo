from lab10 import *
CP='''LEET 언어이해 세트 하나를 풀고, 선지마다 아래 항목을 분류한다. 도구를 쓰지 않는다.

%s

항목
- t: 지문(과 <보기>)에 비추어 맞는 진술이면 1, 틀리면 0
- d: 판정에 필요한 근거의 거리. 1=지문 한 문장에 거의 그대로 있음, 2=한 문단 안에서 묶어야 함, 3=떨어진 두 문단 이상을 묶어야 함, 4=지문에 없는 귀결을 추론해야 함, 5=<보기>에 적용해야 함
- e: 틀린 진술이면 틀린 까닭. "뒤집음"(지문이 말한 것을 정면으로 반대로), "바꿔치기"(주체·대상·개념을 다른 것으로), "인과"(원인·이유·조건을 잘못 이음), "넘침"(범위·정도를 넓힘), "근거없음"(지문이 말하지 않은 것을 단정), "적용오류"(<보기>에 원리를 잘못 적용), "무관"(말 자체는 맞지만 물음에 맞지 않음). 맞는 진술이면 ""
- p: 지문을 한 번 읽은 수험생이 반대로 판정할 가능성 1~5
- k: 이 선지가 건드리는 지문의 대목이 글의 중심 논지면 1, 주변 정보면 0
- x: 지문에 나온 낱말만으로 되어 있으면 0, 지문에 없는 새 개념어로 바꿔 말했으면 1
문항마다
- s: 다섯 선지의 주어·문장 틀이 얼마나 같은가 1~5
- o: 다섯 선지가 모두 한 쟁점을 두고 갈리면 1, 서로 다른 대목을 건드리면 0

JSON 하나로만 답한다: {"q":[{"a":정답 번호,"s":1,"o":0,"c":[{"t":1,"d":1,"e":"","p":1,"k":1,"x":0}]}]}  (문항 3개, 선지 5개씩. ㄱㄴㄷ 문항이면 c에 ㄱ, ㄴ, ㄷ 진술을 적는다)'''
def cod(nm,t):
    f=H/'cod'/f'{nm}.json'
    for _ in range(3):
        if f.exists(): break
        x=lab.extract_obj(lab.run_coder(CP%t,M,lite=True,effort='medium'))
        if x and len(x.get('q',[]))==3: f.write_text(json.dumps(x,ensure_ascii=False))
    return json.load(open(f)) if f.exists() else None
if __name__=='__main__':
    t0=time.time(); A=[(f'{k}_R',RT[k]) for k in sorted(RT) if k not in lab.HOLD and '[그림' not in RT[k]]
    A+=[(f'{k}_{v}',{'I':lambda:sq(text(k,'I')),'W1':lambda:W(k,1),'LZ':lambda:LZ(k)}[v]()) for k in Y7 for v in('I','W1','LZ')]
    with ThreadPoolExecutor(20) as e: Z=dict(zip([a[0] for a in A],e.map(lambda a:cod(*a),A)))
    G={'진짜 옛':[z for a,z in Z.items() if a.endswith('_R') and '2027' not in a],'진짜 2027':[z for a,z in Z.items() if a.endswith('_R') and '2027' in a]}|{v:[z for a,z in Z.items() if a.endswith('_'+v)] for v in('I','W1','LZ')}
    for nm,L in G.items():
        L=[z for z in L if z]; Q=[q for z in L for q in z['q']]; C=[c for q in Q for c in q['c']]; F=[c for c in C if not c['t']]; T=[c for c in C if c['t']]; m=lambda L,k:round(st.mean(c[k] for c in L),2)
        key=[q['c'][q['a']-1] for q in Q if len(q['c'])==5 and 1<=q['a']<=5]
        print(nm,len(L),'맞음비율',m(C,'t'),'거리',{i:round(sum(c['d']==i for c in C)/len(C),2) for i in range(1,6)},'오류',{e:round(n_/len(F),2) for e,n_ in collections.Counter(c['e'] for c in F).most_common()},'혼동 틀린/맞는/정답',m(F,'p'),m(T,'p'),m(key,'p'),'중심',m(C,'k'),'새말',m(C,'x'),'틀',m(Q,'s'),'한쟁점',m(Q,'o'))
    print('DONE',round((time.time()-t0)/60,1),'분')
