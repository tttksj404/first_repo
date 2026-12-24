import sys; sys.path.insert(0,'orig52'); from sem76 import *
def one(k):
    k,R,n=sem(k); _,y=role(k); C=chunks(paper(SETS[k])); Y={int(c[0]):c for c in y}; S_=collections.defaultdict(list); [S_[Y[i][1]].append(i) for i in range(n) if i in Y]
    cnt=collections.Counter(Y[r[1][0]][1] for r in R if r[1] and r[1][0] in Y)
    q='논문의 절마다 아래를 답한다. 도구를 쓰지 않는다. 이 논문으로 만든 시험 지문을 기억해도 고려하지 않는다.\n1 갈래: 배경(논의의 준비), 이론(개념·원리·학설을 풀어 줌), 전개(사건·제도·학설이 바뀐 과정), 적용(특정 사례·작품·국내법에 대입), 평가(필자의 제안·전망·맺음)\n2 자족: 이 절만 읽고도 하나의 완결된 설명이 되는 정도 1~5\n3 관계: 이 절에서 서로 맞서거나 이어지는 개념·입장·단계의 수\n4 물음: 논문 제목이 내건 주제의 중심 물음에 직접 답하는 정도 1~5\nJSON만: {"s":[[절번호,"갈래",자족,관계수,중심]]}\n\n'+'\n\n'.join(f'<절 {s}>\n'+'\n'.join(C[i] for i in v)+'\n</절>' for s,v in sorted(S_.items()))
    f=f'orig52/sec_{k}.json'
    if not os.path.exists(f): json.dump(lab.extract_obj(lab.run_coder(q,'claude-opus-5-5',lite=True,effort='medium',once=True))['s'],open(f,'w'),ensure_ascii=False)
    T=sum(cnt.values()); return k,[(a[0],a[1],a[2],a[3],a[4],f'{cnt[int(a[0])]/T:.0%}') for a in json.load(open(f))]
if __name__=='__main__':
    with ThreadPoolExecutor(7) as e: Q=list(e.map(one,SETS))
    G=collections.defaultdict(list); hit=collections.Counter()
    for k,v in Q:
        print(k,*[f'{a}{b} 자족{c} 관계{d} 중심{e_} →{u}' for a,b,c,d,e_,u in v],sep=' | '); m=max(int(x[5][:-1]) for x in v)
        for nm,ix in(('자족',2),('관계',3),('중심',4)): t=max(x[ix] for x in v); w=[x for x in v if x[ix]==t]; hit[nm]+=sum(int(x[5][:-1])==m for x in w)/len(w)
        hit['무작위']+=1/len(v)
        for x in v: G[x[1]].append(int(x[5][:-1]))
    print('갈래별 평균 몫',{a:(round(st.mean(b)),len(b)) for a,b in G.items()}); print('최다 절을 맞힌 수(7편)',{a:round(b,1) for a,b in hit.items()})
