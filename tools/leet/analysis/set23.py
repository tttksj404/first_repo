"""set23: 두 검토가 함께 짚은 약한 선지만 다시 쓴다."""
import sys; sys.argv=['x','../pair32/psg','p32']
import set22 as V; from set22 import *
RV='''너는 LEET 언어이해 출제 검토위원이다. 아래 세트의 문항만 검토한다. 칭찬이나 총평은 하지 않는다. 실제 시험에 낼 수 없을 만큼 뚜렷한 문제만 적고, 없으면 빈 배열로 둔다.
- easy: 지문을 대강 읽어도 바로 지워지는 오답, 또는 지문 문장을 그대로 뒤집은 오답
- off: 지문이 다루지 않은 것을 말해 판단할 근거가 없는 선지, 말이 억지로 얽힌 선지
- copy: 지문 한 문장을 거의 그대로 옮겨 바로 드러나는 정답
- dup: 두 문항이 같은 것을 묻거나 한 문항이 다른 문항의 답을 알려 줌 (choice는 0)
JSON만 낸다: {"flags":[{"item":1~3,"choice":0~5,"kind":"easy|off|copy|dup","why":"한 문장"}]}

'''
FX='''아래는 LEET 언어이해 세트다. 검토에서 걸린 곳만 고친다. 걸리지 않은 발문, 보기, 선지는 글자 그대로 둔다.

[걸린 곳]
%s

[고치는 법]
- 옳은 선지는 옳게, 틀린 선지는 틀리게 두고 정답 번호를 바꾸지 않는다.
- 오답은 지문을 성실히 읽었지만 한 군데를 덜 살핀 사람이 고를 만하게 쓴다. 지문이 실제로 견준 것을 다루되 조건, 범위, 주체, 순서 가운데 하나만 어긋나게 한다. 꼼꼼히 확인하면 틀림이 분명해야 한다.
- 정답은 떨어진 두 대목을 이어야 확인되게 쓴다.
- dup에 걸린 문항은 뒤쪽 문항이 지문의 다른 대목을 묻도록 발문과 선지를 새로 쓴다.
- 같은 문항의 다른 선지와 문장 꼴, 길이를 맞춘다. 근거를 덧붙이거나 해설하는 말투를 쓰지 않는다.
도구를 쓰지 않는다. 고치지 않은 것까지 문항 셋을 모두 적는다.

[지문]
%s

[문항]
%s

'''
def rv(a):
    n,t,j=a; p=H/'rv'/f'{n}_{j}.json'; p.parent.mkdir(exist_ok=True)
    for _ in range(3):
        if p.exists(): return a[0],json.load(open(p))['flags']
        try: y=lab.extract_obj(lab.run_coder(RV+t,M,lite=True,once=True)); [(int(b['item']),int(b['choice']),b['kind']) for b in y['flags']]; p.write_text(json.dumps(y,ensure_ascii=False))
        except Exception: pass
    return a[0],None
def both(F):
    A,B=F; s={(int(b['item']),int(b['choice'])) for b in B}; return [b for b in A if (int(b['item']),int(b['choice'])) in s or (b['kind']=='dup' and any(c['kind']=='dup' for c in B))]
def fix(k):
    x=json.load(open(H/'q'/f'{k}_S21.json')); B=both(FL[k]); f=H/'q'/f'{k}_S31.json'; w=f.with_suffix('.raw')
    if not B: return k,x,0,'고칠 곳 없음'
    for r in range(2):
        try:
            if not f.exists():
                w.exists() or w.write_text(lab.run_coder(FX%('\n'.join(f"- {b['item']}번 문항 {'전체' if int(b['choice'])==0 else '선지 '+str(b['choice'])} ({b['kind']}): {b['why']}" for b in B),clean(k,x),json.dumps(x['questions'],ensure_ascii=False))+lab.OUT,M,lite=True)); y=lab.extract_obj(w.read_text()); y['marks']=x['marks']; y['questions']=[dict(q,answer=cv(q['answer'])) for q in y['questions']]
                assert len(y['questions'])==3; text(k,y); f.write_text(json.dumps(y,ensure_ascii=False))
            y=json.load(open(f)); S=[h.solve(f'{k}_S3',text(k,y),M,j,ef='medium') for j in range(2)]
            if all(s and [cv(a) for a in s['answers']]==[q['answer'] for q in y['questions']] for s in S): return k,y,len(B),'고침'
            return k,x,len(B),'답이 흔들려 되돌림'
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); er=f'{type(e).__name__} {e}'[:80]
    return k,x,len(B),'실패 '+er
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel23'; (g.H/'duel').mkdir(parents=True,exist_ok=True); lab.REALT.update(RT); TXT=U.TXT={p.stem:p.read_text().strip() for p in sorted(U.DIR.glob('*.txt'))}; U.SUB={k:U.subj(k) for k in TXT}; K=[U.prep(k)[0] for k in TXT]
    A=[(k,(H/'sets'/f'{k}.txt').read_text(),j) for k in K for j in(0,1)]+[('R_'+k,RT[k],j) for k in Y7 for j in(0,1)]; FL={}
    with ThreadPoolExecutor(18) as e: [FL.setdefault(n,[]).append(y or []) for n,y in e.map(rv,A)]
    for nm,G in(('우리',K),('진짜',['R_'+k for k in Y7])): print(nm,'걸린 곳 평균(한 번/둘 다)',round(st.mean(len(y) for k in G for y in FL[k]),1),round(st.mean(len(both(FL[k])) for k in G),1),collections.Counter(b['kind'] for k in G for b in both(FL[k])),flush=True)
    with ThreadPoolExecutor(10) as e: R=list(e.map(fix,K))
    T={}
    for k,x,n,m in R: print(k,n,m,flush=True); T[k]=text(k,x); (H/'sets3').mkdir(exist_ok=True); (H/'sets3'/f'{k}.txt').write_text(T[k]); (H/'q'/f'{k}_S3f1.json').write_text(json.dumps(x,ensure_ascii=False))
    W=[(f'{k}_S3',t,y,RT[y],1+i%2,'') for k,t in T.items() for i,y in enumerate(random.Random(f'S{k}').sample(Y7,6))]
    with ThreadPoolExecutor(20) as e: Z=[(w[0],r) for w,(n,r) in zip(W,e.map(g.duel,W)) if r]
    hh={k:st.mean(r['hit'] for n,r in Z if n==f'{k}_S3') for k in T}; b=[]; rr=random.Random(1); v=list(hh.values())
    for _ in range(4000): b.append(st.mean(rr.choices(v,k=len(v))))
    b.sort(); print('세트 전체 들킨 비율',round(st.mean(v),3),(round(b[100],2),round(b[-100],2)),{k:round(x,2) for k,x in hh.items()},collections.Counter(x['aspect'] for n,r in Z if r['hit'] for x in r['reasons']).most_common(6),'누락',len(W)-len(Z)); print('DONE',round((time.time()-t0)/60,1),'분')
