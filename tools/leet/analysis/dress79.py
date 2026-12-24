import sys; sys.path.insert(0,'orig52'); from pick77 import *
RL=['규정','구별','까닭','조건·예외','귀결','견해','반론','사실','사례','평가']; LK=['까닭·결과','조건','대비','구체화','되받아 심화','나란히 더함','새 화제']
REAL={k:Lb.LIB[k]['text'] for k in SETS}; MINE={n:open(O+n+'.txt').read() for n in ('u17a','u17b','u21a','g17','p68_n17a','p68_n21a')}
def lab79(a):
    n,t=a; f=f'orig52/dr_{n}.json'; S_=[(i,s) for i,p in enumerate([p for p in re.split(r'\n\s*\n',t) if len(N(p))>40]) for s in re.split(r'(?<=[다까]\.)\s*',p) if len(N(s))>8]
    if not os.path.exists(f):
        y=lab.extract_obj(lab.run_coder('글의 문장마다 세 가지를 매긴다. 도구를 쓰지 않는다. 글의 출처는 따지지 않는다.\n중심: 그 문장이 설명하는 대상을 짧은 명사구로. 같은 대상이면 반드시 같은 말로 적는다.\n구실: '+', '.join(RL)+'\n이음(바로 앞 문장과의 관계): '+', '.join(LK)+'\nJSON만: {"s":[[번호,"중심","구실","이음"]]} 모든 문장.\n\n'+'\n'.join(f'({j}) {s}' for j,(_,s) in enumerate(S_)),'claude-opus-5-5',lite=True,effort='medium',once=True))['s']; json.dump(y,open(f,'w'),ensure_ascii=False)
    y=[a for a in json.load(open(f)) if len(a)>=4]; T=[a[1] for a in y]; m=len(y); run=b=1
    for u,v in zip(T,T[1:]): b=b+1 if u==v else 1; run=max(run,b)
    c=collections.Counter(T); r=collections.Counter(a[2] for a in y); l=collections.Counter(a[3] for a in y[1:]); d={'문장수':m,'대상 종류/문장':len(c)/m,'최다 대상 몫':c.most_common(1)[0][1]/m,'상위3 대상 몫':sum(v for _,v in c.most_common(3))/m,'한 대상 최장 연속':run}
    d.update({'구실 '+x:r[x]/m for x in RL}); d.update({'이음 '+x:l[x]/(m-1) for x in LK}); w=[z(s) for _,s in S_]; d['문장 길이']=st.mean(w); d['80자 이상']=sum(x>=80 for x in w)/len(w); return n,d
if __name__=='__main__':
    with ThreadPoolExecutor(7) as e: D=dict(e.map(lab79,[*REAL.items(),*MINE.items()]))
    out=[]
    for q in D['u17a']:
        a=[D[k][q] for k in REAL]; b=[D[k][q] for k in MINE]; auc=sum((x<y)+.5*(x==y) for x in a for y in b)/len(a)/len(b); out.append((abs(auc-.5),q,auc,a,b))
    for _,q,auc,a,b in sorted(out,reverse=True)[:13]: print(f'{q}: 기출 {st.mean(a):.2f} ({min(a):.2f}~{max(a):.2f}) 내 것 {st.mean(b):.2f} ({min(b):.2f}~{max(b):.2f}) AUC {auc:.2f} | 2017 {D["R2017_33-35"][q]:.2f} 대 {D["u17a"][q]:.2f},{D["u17b"][q]:.2f} | 2021 {D["R2021_7-9"][q]:.2f} 대 {D["u21a"][q]:.2f}')
