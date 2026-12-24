"""sem76: 기출 문장마다 논문의 출처를 뜻으로 찾고(원문 인용을 검사), 고른 자리의 원리를 센다."""
import sys; sys.path.insert(0,'orig52'); from role75 import *
OP=['옮김','압축','합침','풀이','없음']
def sem(k):
    f=f'orig52/sem_{k}.json'; C,o,n=trace(k)
    if not os.path.exists(f):
        y=lab.extract_obj(lab.run_coder('아래 [논문]은 [지문]의 원본이다. 지문의 문장마다 그 내용이 나온 논문 조각을 찾는다. 낱말이 달라도 뜻이 같으면 찾은 것이다. 도구를 쓰지 않는다. 억지로 맞추지 않는다.\n방식: 옮김=한 곳의 내용을 거의 그대로, 압축=한 조각의 여러 문장을 줄임, 합침=떨어진 두 조각 이상을 묶음, 풀이=논문이 전제한 것을 풀어 주거나 논문 내용에서 이끌어 냄, 없음=논문에 근거가 없음.\nJSON만: {"s":[[문장번호,[조각번호],"방식","가장 가까운 원문을 글자 그대로 12~30자"]]} 없음이면 조각은 [], 인용은 "". 모든 문장을 적는다.\n\n[논문]\n'+'\n\n'.join(f'[{i}] {c}' for i,c in enumerate(C))+'\n\n[지문]\n'+'\n'.join(f'({j}) {x[5]}' for j,x in enumerate(o)),'claude-opus-5-5',lite=True,effort='medium',once=True))['s']; json.dump(y,open(f,'w'),ensure_ascii=False)
    y={int(a[0]):a for a in json.load(open(f))}; R=[]
    for j,x in enumerate(o):
        a=y.get(j) or [j,[],'없음','']; q=N(a[3] or ''); ids=[int(i) for i in a[1] if 0<=int(i)<n]; ok=len(q)>=8 and any(q in N(''.join(C[max(0,i-1):i+2])) for i in ids); R.append((x[0],ids if ok else [],a[2] if ok or a[2] in('없음','풀이') else '인용실패',x[5]))
    return k,R,n
if __name__=='__main__':
    with ThreadPoolExecutor(7) as e: Q=list(e.map(sem,SETS))
    A=collections.Counter(); U=collections.Counter(); W=collections.Counter(); ops=collections.defaultdict(collections.Counter); inv=tot=0; ns=f=0
    for k,R,n in Q:
        _,y=role(k); Y={int(c[0]):c for c in y}; used={i for r in R for i in r[1]}; L=max(r[0] for r in R); sec=collections.Counter(); size=collections.Counter(); ps=collections.defaultdict(collections.Counter)
        for i in range(n):
            if i in Y and Y[i][2]!='서지·각주': A[Y[i][2]]+=1; U[Y[i][2]]+=i in used; size[Y[i][1]]+=1
        for p,ids,op,s in R:
            ns+=1; f+=bool(ids); ops['첫' if p==1 else '끝' if p==L else '가운데'][op]+=1
            for i in ids[:1]:
                if i in Y: sec[Y[i][1]]+=1; ps[p][Y[i][1]]+=1; W[('첫' if p==1 else '끝' if p==L else '가운데',Y[i][2])]+=1
        a=[r[1][0] for r in R if r[1]]; inv+=sum(b<c for c,b in zip(a,a[1:])); tot+=len(a)-1
        print(k,'찾음',f'{sum(bool(r[1]) for r in R)}/{len(R)}','조각',f'{len(used)}/{n}','사분위',[sum(1 for i in a if q<=i/n<q+.25) for q in(0,.25,.5,.75)],'절별 문장(절 크기)',{s:f'{sec[s]}({size[s]})' for s in sorted(size)},'문단→절',{p:dict(v) for p,v in ps.items()})
    print('전체 찾음',f,'/',ns,'역행',f'{inv}/{tot}'); print('구실별',{r:f'{U[r]}/{A[r]}={U[r]/A[r]:.0%}' for r in sorted(A,key=lambda r:-U[r]/A[r])}); print('방식',{p:dict(c) for p,c in ops.items()})
    for z_ in('첫','끝'): print(z_,'문단 재료',collections.Counter({r:c for (a,r),c in W.items() if a==z_}).most_common(6))
