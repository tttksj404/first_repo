"""gate39: 기출 선지 분석에서 이미 알던 규칙을 문항마다 강제한다."""
from why37 import c_, feat
import re, statistics as st
def item(q,a):
    ch=[c_(x) for x in q['choices']]; L=[len(re.sub(r'\s','',x)) for x in ch]
    if max(L)<=12: return []
    w=[L[j] for j in range(5) if j!=a-1]; r=L[a-1]/st.mean(w); o=[]
    if not .8<=r<=1.2: o.append(f'정답 길이비 {r:.2f}')
    if L[a-1]==max(L) and L[a-1]>1.05*max(w): o.append('정답이 혼자 가장 김')
    if sum(bool(re.search('므로|때문|따라서|니까',x)) for x in ch)>=3: o.append('까닭을 단 선지 셋 이상')
    X=lambda x:bool(re.search('모두|만을|만이|언제나|반드시|전혀|일관되게|만으로',x))
    if sum(X(ch[j]) for j in range(5) if j!=a-1)>=2 and not X(ch[a-1]): o.append('오답에만 단정 표현')
    return o
