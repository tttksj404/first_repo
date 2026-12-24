import sys; sys.path.insert(0,'orig52'); from role75 import *
from math import comb
CORE={'입장의 근거','단계 변화','남의 입장','입장의 비판','개념 정의'}; inv=tot=0; cu=ca=ou=oa=0; span=[]; un=collections.Counter(); al=collections.Counter(); rk=[]
for k in SETS:
    _,y=role(k); C,o,n=trace(k); Y={int(c[0]):c for c in y}; H=[(p,i) for p,s,i,_,_,_ in o if s>=.22]; used={i for _,i in H}
    a=[i for _,i in H]; inv+=sum(b<c for c,b in zip(a,a[1:])); tot+=len(a)-1
    for p in {p for p,_ in H}: q=[i for pp,i in H if pp==p]; span.append(max(q)-min(q)+1)
    last=max(p for p,*_ in o)
    for p,s,*_ in o: z_='첫 문단' if p==1 else '끝 문단' if p==last else '가운데'; al[z_]+=1; un[z_]+=s<.22
    S_=collections.defaultdict(lambda:[0,0,0])
    for i in range(n):
        if i not in Y or Y[i][2]=='서지·각주': continue
        c=Y[i][2] in CORE; u=i in used; cu+=c and u; ca+=c; ou+=(not c) and u; oa+=not c; v=S_[Y[i][1]]; v[0]+=c; v[1]+=u; v[2]+=1
    big=[s for s in S_ if S_[s][2]>=3]; top=max(big,key=lambda s:S_[s][1]); r=sorted(big,key=lambda s:-S_[s][0]/S_[s][2]); r2=sorted(big,key=lambda s:-S_[s][0]); two=sum(sorted((v[1] for v in S_.values()),reverse=True)[:2])/sum(v[1] for v in S_.values())
    rk.append((k,'가장 많이 쓴 절',top,'핵심구실 비율 순위',r.index(top)+1,'개수 순위',r2.index(top)+1,'/',len(big),'상위 두 절 비중',f'{two:.0%}'))
print('순서 역행',inv,'/',tot,f'{inv/tot:.0%}','| 핵심 구실',f'{cu}/{ca}={cu/ca:.0%}','그 밖',f'{ou}/{oa}={ou/oa:.0%}','| 문단이 걸친 조각 수',sorted(span))
N_=ca+oa; K=cu+ou; print('우연일 확률',sum(comb(ca,x)*comb(oa,K-x) for x in range(cu,min(ca,K)+1))/comb(N_,K)); print('원문에서 못 찾은 문장',{z_:f'{un[z_]}/{al[z_]}' for z_ in al}); [print(*r) for r in rk]
