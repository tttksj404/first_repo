"""conf34 2단계: 새 지문에 고정한 방법으로 문항을 붙이고 세트 전체를 비교한다."""
import sys; DRY='dry' in sys.argv; sys.argv=['x','../pair34/psg' if not DRY else '../pair32/psg','n34' if not DRY else 'p32','K4']
import kill26 as B6; from kill26 import *
import nat28 as N8
def ok(I): return [t for t in I if t['p']>=25 and not (re.search('[㉠-㉭]',t['q']['stem']+(t['q'].get('bogi') or '')+' '.join(t['q']['choices'])) and not t['marks'])]
def build(k):
    try:
        with ThreadPoolExecutor(8) as e: R=[r for r in e.map(cand,[(k,c) for c in range(8)]) if r]
        with ThreadPoolExecutor(12) as e: list(e.map(ij,[(k,f'K3c{c}',sq(lab.I.merge(k,json.load(open(H/'q'/f'{k}_K3c{c}1.json')))),j) for c in range(8) if (H/'q'/f'{k}_K3c{c}1.json').exists() for j in range(3)]))
        x,s=best(k,hard=False)
        if not x: return k,None,'K4 묶기 실패'
        (H/'q'/f'{k}_K41.json').write_text(json.dumps(x,ensure_ascii=False)); I=[dict(t,src=f"K3c{t['c']}") for t in load(k)]+one(k)[1]; b=bundle(k,ok(I))
        if not b:
            with ThreadPoolExecutor(6) as e: I+=[t for _,r in e.map(N8.nat,[(k,c) for c in range(6)]) for t in r]
            b=bundle(k,ok(I))
        return k,b,f'후보 {len(I)}'
    except Exception as e: return k,None,f'{type(e).__name__} {e}'[:120]
if __name__=='__main__':
    t0=time.time(); K=setup(); print('지문',len(K),flush=True)
    if DRY: I=[dict(t,src='o') for t in load(K[0])]; print(len(ok(I)),bool(bundle(K[0],ok(I)))); sys.exit()
    T={}; A={}; (H/'sets34').mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as e:
        for k,b,m in e.map(build,K):
            print(k,m,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in b[2]] if b else '묶음 없음',round((time.time()-t0)/60,1),'분',flush=True)
            if b: T[k]=text(k,b[1]); A[k]=[q['answer'] for q in b[1]['questions']]; (H/'sets34'/f'{k}.txt').write_text(T[k]); (H/'q'/f'{k}_F341.json').write_text(json.dumps(b[1],ensure_ascii=False))
    (H/'re').mkdir(exist_ok=True)
    def hq(a):
        k,j=a; p=H/'re'/f'{k}_{j}.json'
        for _ in range(3):
            if p.exists(): return k,json.load(open(p))['p']
            try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%T[k],'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; p.write_text(json.dumps(y))
            except Exception: pass
        return k,None
    with ThreadPoolExecutor(18) as e: a=[e.submit(hq,(k,j)) for k in T for j in range(8)]; s=[(k,e.submit(h.solve,f'{k}_FIN',T[k],M,j,ef='medium')) for k in T for j in range(3)]; R={}; [R.setdefault(k,[]).append(p) for k,p in (u.result() for u in a) if p]; S=[(k,u.result()) for k,u in s]
    D={k:[round(st.mean(num(p[i][A[k][i]-1]) for p in P)) for i in range(3)] for k,P in R.items()}; bad={k for k,x in S if not x or [cv(c) for c in x['answers']]!=A[k]}; G=[k for k in T if k not in bad]; print('새로 잰 난이도',D,'평균',round(st.mean(b for k in G for b in D[k])) if G else '','답 결함 세트',sorted(bad),flush=True)
    if G: duel({k:T[k] for k in G},'F34','duel34')
    print('DONE',round((time.time()-t0)/60,1),'분')
