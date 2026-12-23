"""최종 8세트의 난이도와 정답을 고르기에 쓰지 않은 새 호출로 다시 잰다."""
import sys; sys.argv=['x','../pair32/psg','p32']
from kill26 import *
F={p.stem:p.read_text() for p in sorted((H/'sets9').glob('*.txt'))}; A={}
for k in F: A[k]=[q['answer'] for q in json.load(open(H/'q'/(f'{k}_K91.json' if k in('p32_h06','p32_h60') else f'{k}_K81.json')))['questions']]
(H/'re').mkdir(exist_ok=True)
def hq(a):
    k,j=a; p=H/'re'/f'{k}_{j}.json'
    for _ in range(3):
        if p.exists(): return k,json.load(open(p))['p']
        try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%F[k],'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
        except Exception: pass
    return k,None
with ThreadPoolExecutor(20) as e:
    a=[e.submit(hq,(k,j)) for k in F for j in range(8)]; b=[(k,e.submit(h.solve,f'{k}_FIN',F[k],M,j,ef='medium')) for k in F for j in range(3)]; R={}; [R.setdefault(k,[]).append(p) for k,p in (u.result() for u in a) if p]; S=[(k,u.result()) for k,u in b]
D={k:[round(st.mean(num(p[i][A[k][i]-1]) for p in P)) for i in range(3)] for k,P in R.items()}; print(D); V=list(D.values()); print('새로 잰 평균',round(st.mean(b for v in V for b in v)),'가장 어려운/중간/쉬운',[round(st.mean(sorted(v)[i] for v in V)) for i in range(3)],'50 이하 있는 세트',sum(min(v)<=50 for v in V),'/',len(V))
print('Opus 답 어긋남',[(k,i+1,s and s['answers'][i],A[k][i]) for k,s in S for i in range(3) if not s or cv(s['answers'][i])!=A[k][i]],'/',3*len(S)); print('정답 번호',collections.Counter(x for v in A.values() for x in v))
