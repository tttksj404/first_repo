"""nat28: 킬러가 든 기출 세트를 본보기로 자연스럽게 옮기고, 재서 고른다."""
import sys; sys.argv=['x','../pair32/psg','p32']
import kill26 as B6; from kill26 import *
import lab17 as A7
KS=sorted({z for z,i in LIBK if len(L.SET[z]['items'])==3})
BAD=['p32_h06','p32_h37','p32_h56','p32_h60']
def nat(a):
    k,c=a; f=H/'q'/f'{k}_NA{c}.json'; w=f.with_suffix('.raw'); Z=random.Random(f'na{k}{c}').sample(KS,3); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    for _ in range(3):
        if f.exists(): break
        try: w.exists() or w.write_text(lab.run_coder(ASK%(' 세트들의',A7.HOOK+'\n- 표시(㉠ 따위) 대신 대상의 이름을 부른다.',lab.PSG[k])+lab.OUT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); x['marks']=[]; x['questions']=[dict(q,answer=cv(q['answer'])) for q in x['questions']]; assert len(x['questions'])==3; text(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,c,type(e).__name__,str(e)[:60],flush=True)
    return k,(meas(k,f'NA{c}',json.load(open(f))) if f.exists() else [])
if __name__=='__main__':
    t0=time.time(); K=setup(); print('킬러가 든 세트',len(KS),flush=True)
    with ThreadPoolExecutor(8) as e: R=list(e.map(nat,[(k,c) for k in BAD for c in range(6)]))
    I={k:[t for a,r in R if a==k for t in r] for k in BAD}; v=[t for r in I.values() for t in r]; print('답 일치',len(v),'/ 72 정답 확률',round(st.mean(t['d'] for t in v)),'50 이하',sum(t['d']<=50 for t in v),'단독 점수',round(st.mean(t['p'] for t in v)),round((time.time()-t0)/60,1),'분',flush=True); T={}; ds=[]
    for k in K:
        f=H/'sets8'/f'{k}.txt'
        if k not in BAD:
            if f.exists(): T[k]=f.read_text()
            continue
        P=I[k]+[dict(t,src=f"K3c{t['c']}") for t in load(k)]
        x0=json.load(open(H/'q'/f'{k}_S21.json'))
        for nm in('PS2c0','PS2c1','PS2c2','S2m'):
            g_=H/'q'/f'{k}_{nm}1.json'
            if g_.exists(): lab.PSG[k]=(U.DIR/f'{k[4:]}.txt').read_text().strip(); P+=meas(k,nm,json.load(open(g_))); lab.PSG[k]=re.sub('[㉠-㉭]','',lab.PSG[k])
        P=[t for t in P if t['p']>=25 and not re.search('[㉠-㉭]',t['q']['stem']+(t['q'].get('bogi') or '')+' '.join(t['q']['choices']))]; b=bundle(k,P)
        if not b: print(k,'묶음 없음',len(P),sorted(round(t['d']) for t in P)[:5],flush=True); continue
        s,x,S=b; T[k]=text(k,x); ds+=[t['d'] for t in S]; (H/'q'/f'{k}_K91.json').write_text(json.dumps(x,ensure_ascii=False)); print(k,[(t['src'],round(t['p']),round(t['d']),typ(t['q'])) for t in S],flush=True)
    (H/'sets9').mkdir(exist_ok=True); [(H/'sets9'/f'{k}.txt').write_text(t) for k,t in T.items()]; print('세트',len(T),flush=True); duel(T,'K9','duel28'); print('DONE',round((time.time()-t0)/60,1),'분')
