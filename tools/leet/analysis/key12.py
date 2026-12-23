"""공식 정답으로 진짜 문항의 정답 일치율(Opus)과 난이도(Haiku), 우리 문항은 자기 정답으로."""
from lab9 import *
import hard as h
K=json.load(open(h.Path.home()/'Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet/answer_keys_official.json'))['keys']['언어']
def ok(k): y,r=k[1:].split('_'); a,b=map(int,r.split('-')); return K[y][a-1:b]
HK='claude-haiku-5-5'; old=[k for k in sorted(RT) if '2027' not in k and k not in lab.HOLD and '[그림' not in RT[k]]
A=[('진짜',k,RT[k],ok(k),m,j) for k in old for m,c in((HK,3),(lab.M,1)) for j in range(c)]
for v in('I','W1'):
    for k in Y7:
        t=sq(text(k,'I')) if v=='I' else W(k,1); key=[q['answer'] for q in json.load(open(H/'q'/f'{k}_{"I1" if v=="I" else v}.json'))['questions']]; A+=[(v,k,t,key,m,j) for m,c in((HK,3),(lab.M,1)) for j in range(c)]
with ThreadPoolExecutor(10) as e: Z=list(e.map(lambda a:(a,h.solve(f'{a[1]}_K{a[0]}',a[2],a[4],a[5])),A))
cv=lambda s:int(re.sub(r'\D','',str(s).translate(str.maketrans('①②③④⑤','12345'))) or 0)
for v in('진짜','I','W1'):
    for m in(HK,lab.M):
        r=[cv(x['answers'][i])==cv(a[3][i]) for a,x in Z if x and a[0]==v and a[4]==m for i in range(3)]; print(v,m[7:12],round(st.mean(r),3),len(r))
bad=collections.Counter((a[1],i+1) for a,x in Z if x and a[0]=='진짜' and a[4]==lab.M for i in range(3) if cv(x['answers'][i])!=cv(a[3][i])); print('Opus가 공식 정답과 다른 문항',list(bad))
