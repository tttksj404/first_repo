"""선지 겉모양만 재서 진짜와 우리 것의 차이를 본다(모델 호출 없음)."""
from lab4 import *
import statistics as st,re,json,glob
n=lambda s:len(re.sub(r'\s','',s))
def F(q,P):
    c=q['choices']; L=[n(x) for x in c]; bi=lambda s:{re.sub(r'\s','',s)[i:i+2] for i in range(n(s)-1)}; pb=bi(P)
    end=[x.rstrip('.')[-4:] for x in c]; w=[x.split() for x in c]
    return dict(길이=st.mean(L),길이편차=st.pstdev(L)/st.mean(L),길이최대최소=max(L)/min(L),쉼표=st.mean(x.count(',') for x in c),따옴=st.mean(len(re.findall("['‘“]",x)) for x in c),끝같음=5-len(set(end)),첫어절같음=5-len({x[0] for x in w}),
      겹침=st.mean(len(bi(x)&pb)/len(bi(x)) for x in c),서로겹침=st.mean(len(bi(a)&bi(b))/len(bi(a)|bi(b)) for i,a in enumerate(c) for b in c[:i]),점에서=st.mean('점에서' in x for x in c),데=st.mean(bool(re.search('데에는|데 있다|데서',x)) for x in c),발문=n(q['stem']),보기=n(q['bogi'] or ''))
ty=lambda q:'ㄱㄴㄷ' if max(map(n,q['choices']))<12 else ('보기' if q['bogi'] else '일반')
if __name__=='__main__':
    R=[(ty(q),F(q,'\n'.join(ALL[k]['paragraphs']))) for k in ALL if k not in HOLD for q in ALL[k]['questions'] if len(q['choices'])==5 and ty(q)!='ㄱㄴㄷ']
    for v in ('C11','C51','C52','D1','HARD1'):
        O=[]
        for k in D7:
            qs=json.load(open(f'q/{k}_{v}.json'))['questions']
            for a,b in zip(qs,ALL[k]['questions']): 
                q=dict(b,choices=a['choices']) if v!='D1' else dict(stem=a['stem'],bogi=a.get('bogi') or '',choices=a['choices']); ty(q)!='ㄱㄴㄷ' and O.append((ty(q),F(q,'\n'.join(ALL[k]['paragraphs']))))
        for t in ('일반','보기'):
            r=[f for a,f in R if a==t]; o=[f for a,f in O if a==t]
            if o: print(v,t,len(r),len(o),{x:(round(st.mean(f[x] for f in r),2),round(st.mean(f[x] for f in o),2)) for x in r[0]} if v in('C11',) else {x:round(st.mean(f[x] for f in o),2) for x in r[0]})
