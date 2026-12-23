import sys; sys.argv=['x']; import lab17 as a
from lab17 import *
X={k:json.load(open(H/'q'/f'{k}_K41.json')) for k in Y7}
with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda b:(b[0],h.solve(f'{b[0]}_K4set',sq(lab.I.merge(b[0],X[b[0]])),M,b[1],ef='medium')),[(k,j) for k in Y7 for j in range(2)]))
bad=[(k[6:],i+1) for k,s in Z for i in range(3) if not s or cv(s['answers'][i])!=cv(X[k]['questions'][i]['answer'])]; print('Opus 답 어긋남',bad,'/ 48')
print('정답 번호',collections.Counter(cv(q['answer']) for x in X.values() for q in x['questions']))
q=X['R2027_16-18']['questions']; [print(z['stem'],'|',(z.get('bogi') or '')[:200],'|',z['answer'],*('\n  - '+c for c in z['choices'])) for z in q]
