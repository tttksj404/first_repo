"""기출 지문의 형식이 제재에 따라 다른가(설명비 = 제재가 설명하는 분산 몫, p = 제재 이름을 섞은 순열검정)."""
import json,re,statistics as S,random,numpy as np
A=json.load(open('sets2.json')); n=lambda s:len(re.sub(r'\s','',s))
def f(para):
    P=' '.join(para); q=[n(x) for x in re.split(r'(?<=다\.)\s|(?<=[?])\s',P) if n(x)>5]; k=n(P)/1000; c=lambda r:len(re.findall(r,P))/k
    return dict(문단=len(para),문장=len(q),평균=S.mean(q),흔들림=S.pstdev(q)/S.mean(q),최장=max(q),괄호=c(r'\('),따옴표=c("[‘“]"),물음=c(r'\?'),예컨대=c('예컨대|예를 들|가령'),대비=c('반면|그러나|하지만|달리'),인과=c('따라서|그러므로|때문'),조건=c('경우|만약|만일'),입장=c('본다|보았다|주장|따르면'),것이다=c('것이다'),수있=c('수 있'),숫자=c(r'\d'))
if __name__=='__main__':
    R=[(s['sub'],int(s['year'][:4]),f(s['para'])) for s in A if s.get('sub') and s['sub'] not in 'WG' and len(s['para'])<=12]; sub='L P H S E N T A'.split()
    print(len(R),*[f'{u}({sum(r[0]==u for r in R)})' for u in sub],'설명비 p | 시기(2009-15 → 2016-23 → 24-26)'); random.seed(1)
    for k in R[0][2]:
        v=np.array([r[2][k] for r in R]); g=np.array([r[0] for r in R]); T=((v-v.mean())**2).sum(); e=lambda g:float(sum((g==u).sum()*(v[g==u].mean()-v.mean())**2 for u in sub)/T); o=e(g); rg=np.random.default_rng(1); p=float(np.mean([e(rg.permutation(g))>=o for _ in range(1000)]))
        yr=np.array([r[1] for r in R]); print(k.ljust(5),*[f"{v[g==u].mean():6.2f}" for u in sub],f' {o:.2f} {p:.3f} |',*[f'{v[(yr>=a)&(yr<=b)].mean():.2f}' for a,b in((2009,2015),(2016,2023),(2024,2026))])
