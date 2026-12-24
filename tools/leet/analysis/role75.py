"""role75: 논문 조각의 구실을 기출이 쓴 곳을 모른 채 매기고, 쓰인 조각과 버린 조각을 견준다."""
import sys; sys.path.insert(0,'orig52'); from where75 import *
RO=['연구사·목적','배경 사실','개념 정의','남의 입장','입장의 근거','입장의 비판','사례·판례','단계 변화','필자 해석','필자 제안','요약·결론','서지·각주']
AT={'갈림':'둘 이상의 입장·개념·시기가 서로 갈리는 지점이 드러난다','까닭':'왜 그런지(원인·근거)를 말한다','자립':'논문의 다른 곳을 읽지 않아도 뜻이 통한다','줄기':'이 조각을 빼면 논문의 중심 논의가 끊긴다','세부':'인명·수치·날짜·문헌 같은 세부가 대부분이다'}
def role(k):
    f=f'orig52/role_{k}.json'
    if os.path.exists(f): return k,json.load(open(f))
    C=chunks(paper(SETS[k]))
    y=lab.extract_obj(lab.run_coder('논문을 차례대로 자른 조각이다. 조각마다 논문 안에서 하는 구실 하나와 해당하는 성질을 매긴다. 절 제목을 따라 절 번호(1부터)도 적는다. 도구를 쓰지 않는다. 이 논문으로 만든 시험 지문을 기억하더라도 고려하지 않는다.\n구실: '+', '.join(RO)+'\n성질(해당하는 것 모두): '+'; '.join(f'{a}={b}' for a,b in AT.items())+f'\nJSON만: {{"c":[[조각번호,절번호,"구실",["성질"]]]}} 조각 {len(C)}개를 모두 적는다.\n\n'+'\n\n'.join(f'[{i}] {c}' for i,c in enumerate(C)),'claude-opus-5-5',lite=True,effort='medium',once=True))['c']; json.dump(y,open(f,'w'),ensure_ascii=False); return k,y
if __name__=='__main__':
    with ThreadPoolExecutor(7) as e: R=dict(e.map(role,SETS))
    U=collections.Counter(); A=collections.Counter(); UA=collections.Counter(); AA=collections.Counter(); nu=na=0; per={}
    for k,y in R.items():
        C,o,n=trace(k); used={i for _,s,i,_,_,_ in o if s>=.22}; Y={int(c[0]):c for c in y}; sec=collections.defaultdict(lambda:[0,0])
        for i in range(n):
            if i not in Y or Y[i][2]=='서지·각주': continue
            r=Y[i]; na+=1; A[r[2]]+=1; sec[r[1]][1]+=1; [AA.update([a]) for a in r[3]]
            if i in used: nu+=1; U[r[2]]+=1; sec[r[1]][0]+=1; [UA.update([a]) for a in r[3]]
        per[k]={s:f'{v[0]}/{v[1]}' for s,v in sorted(sec.items())}
    print('조각',na,'쓴 조각',nu,f'평균 {nu/na:.0%}')
    print('구실별 쓰인 비율',{r:f'{U[r]}/{A[r]}={U[r]/A[r]:.0%}' for r in sorted(A,key=lambda r:-U[r]/A[r])})
    print('성질별 (있음/없음)',{a:f'{UA[a]/max(1,AA[a]):.0%}/{(nu-UA[a])/max(1,na-AA[a]):.0%}' for a in AT})
    for k,v in per.items(): print(k,'절별 쓴/전체',v)
