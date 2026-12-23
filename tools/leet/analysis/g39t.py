import sys; from why37 import *; import gate39 as g, collections as C; setup()
R=[g.item(dict(choices=L.SET[z]['items'][i]['ch']),KL.ky(z)[i]) for z,i,_,_ in Rr]; print('기출 통과',round(100*st.mean(not x for x in R)),len(R),C.Counter(re.sub(' [0-9.]+$','',y) for x in R for y in x))
n=[0,0,0]; N=C.Counter()
for f in sorted((H/'sets9').glob('*.txt')):
    k=f.stem; Q=json.load(open(H/'q'/f"{k}_{'K91' if k in('p32_h06','p32_h60') else 'K81'}.json"))['questions']; b=[g.item(q,int(cv(q['answer']))) for q in Q]; n[0]+=3; n[1]+=sum(not x for x in b); n[2]+=not any(b); N.update(int(cv(q['answer'])) for q in Q)
print('nat28 문항',n[0],'통과',n[1],'세트 통과',n[2],'/ 8 정답 번호',dict(N))
for t in('MI','NA','K3c','KI'):
    v=[g.item(q,int(cv(q['answer']))) for f in (H/'q').glob(f'p32_*_{t}[0-9]1.json') for q in json.load(open(f))['questions']]; print(t,'통과',round(100*st.mean(not x for x in v)),len(v))
