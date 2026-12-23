"""set22: 안 쓰는 표시를 지우고 보기 문항을 여섯 개 더 만들어 고른다. set22.py <지문 폴더> <이름표>"""
import sys; ARG2=sys.argv[1:]; sys.argv=['x','../pair32/psg','p32'] if not ARG2 else ['x']+ARG2
import set21 as U; from set21 import *
BO='''위 기출 세트들에서 <보기>가 있는 문항만 골라 아래 지문으로 옮겨 심는다. 서로 다른 문항 셋을 만든다.
- <보기>는 지문 밖의 독립된 자료다. 다른 학자의 견해, 사료, 실험 결과, 판례, 실제 있었던 일처럼 그 자체로 말이 되는 글이어야 한다. 지문의 요소를 갑·을이나 X국·Y국에 하나씩 대응시킨 사례는 쓰지 않는다. 지문의 용어를 보기에서 쓰지 않고, 어느 개념에 해당하는지 말해 주지 않는다.
- 선지는 그 자료와 지문을 함께 놓아야 판단되는 말이다. 자료만 보거나 지문만 보아서는 풀리지 않는다. 틀린 선지도 자료의 내용을 제대로 짚으면서 지문과의 관계에서 어긋나게 한다. 지문 문장을 뒤집은 말이나 자료와 동떨어진 말은 쓰지 않는다.
- 문장 꼴, 길이, 보기의 형식은 기출 문항을 따르고 내용과 소재는 가져오지 않는다. 답은 하나로 정해져야 한다. 표시(㉠ 따위)는 쓰지 않는다. 도구를 쓰지 않는다.

[지문]
%s

'''
def boxed(k):
    return [z for z in pick(k,30) if any(q['box'] and len(q['box'])>60 for q in L.SET[z]['items'])][:6]
def mk(a):
    k,b=a; f=H/'q'/f'{k}_BO{b}.json'; w=f.with_suffix('.raw'); Z=boxed(k)[b*3:b*3+3]; sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    for _ in range(3):
        if f.exists(): return json.load(open(f))['questions']
        try:
            w.exists() or w.write_text(lab.run_coder(BO%lab.PSG[k]+lab.OUT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); assert len(x['questions'])==3 and all(len(q['choices'])==5 and q.get('bogi') and cv(q['answer']) for q in x['questions']); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,b,type(e).__name__,str(e)[:80],flush=True)
    return []
def clean(k,x):
    s=' '.join(q['stem']+(q.get('bogi') or '')+' '.join(q['choices']) for q in x['questions']); own={m['mark'] for m in x['marks']}; t=lab.PSG[k]
    for m in set(re.findall('[㉠-㉭]',t)):
        if m not in s and m not in own: t=t.replace(m,'')
    return t
def text(k,x):
    o=lab.PSG[k]; lab.PSG[k]=clean(k,x)
    try: return sq(lab.I.merge(k,x))
    finally: lab.PSG[k]=o
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel22'; (g.H/'duel').mkdir(parents=True,exist_ok=True); lab.REALT.update(RT); U.TXT=TXT={p.stem:p.read_text().strip() for p in sorted(U.DIR.glob('*.txt'))}; U.SUB=SUB={k:U.subj(k) for k in TXT}; K=[U.prep(k)[0] for k in TXT]; OLD={k:json.load(open(H/'q'/f'{k}_K41.json')) for k in K if (H/'q'/f'{k}_K41.json').exists()}; K=list(OLD)
    if 'dry' in ARG2: print({k:boxed(k) for k in K[:3]}); print([(k,re.findall('[㉠-㉭]',lab.PSG[k]),re.findall('[㉠-㉭]',clean(k,OLD[k]))) for k in K]); sys.exit()
    with ThreadPoolExecutor(12) as e: N=dict(zip([(k,b) for k in K for b in(0,1)],e.map(mk,[(k,b) for k in K for b in(0,1)])))
    C={}
    for k in K:
        for n,q in enumerate([OLD[k]['questions'][2]]+N[k,0]+N[k,1]):
            x=dict(OLD[k],questions=OLD[k]['questions'][:2]+[dict(q,answer=cv(q['answer']))]); 
            if n: s=' '.join(z['stem']+(z.get('bogi') or '')+' '.join(z['choices']) for z in x['questions']); x['marks']=[m for m in x['marks'] if m['mark'] in s]
            try: C[k,n]=(x,text(k,x))
            except Exception as e: print('합치기 실패',k,n,str(e)[:60])
    print('보기 후보',len(C),round((time.time()-t0)/60,1),'분',flush=True); P={}; S={}
    with ThreadPoolExecutor(20) as e:
        a=[e.submit(ij,(k,f'B{n}',C[k,n][1],j)) for k,n in C for j in range(3)]; b={(k,n,j):e.submit(h.solve,f'{k}_B{n}',C[k,n][1],M,j,ef='medium') for k,n in C for j in range(2)}
        for u in a:
            (k,v),y=u.result()
            if y: P.setdefault((k,int(v[1:])),[]).append(num(y[2]))
        S={c:u.result() for c,u in b.items()}
    T={}
    for k in K:
        ok=[n for n in range(7) if (k,n) in C and (k,n) in P and all(S[k,n,j] and cv(S[k,n,j]['answers'][2])==C[k,n][0]['questions'][2]['answer'] for j in range(2))]
        if not ok: print(k,'쓸 보기 없음'); continue
        b=max(ok,key=lambda n:st.mean(P[k,n])); T[(k,'S2')]=C[k,b][1]; (H/'q'/f'{k}_S21.json').write_text(json.dumps(C[k,b][0],ensure_ascii=False)); (H/'sets').mkdir(exist_ok=True); (H/'sets'/f'{k}.txt').write_text(C[k,b][1]); print(k,'고른 보기',b,{n:round(st.mean(P[k,n])) for n in ok},flush=True)
    W=[(f'{k}_{v}',t,y,RT[y],1+i%2,'') for (k,v),t in T.items() for i,y in enumerate(random.Random(f'S{k}').sample(Y7,6))]
    with ThreadPoolExecutor(20) as e: Z=[(w[0],r) for w,(n,r) in zip(W,e.map(g.duel,W)) if r]
    hh={k:st.mean(r['hit'] for n,r in Z if n==f'{k}_S2') for k,_ in T}; b=[]; rr=random.Random(1); v=list(hh.values())
    for _ in range(4000): b.append(st.mean(rr.choices(v,k=len(v))))
    b.sort(); print('세트 전체 들킨 비율',round(st.mean(v),3),(round(b[100],2),round(b[-100],2)),{k:round(x,2) for k,x in hh.items()},collections.Counter(x['aspect'] for n,r in Z if r['hit'] for x in r['reasons']).most_common(6),'누락',len(W)-len(Z)); print('DONE',round((time.time()-t0)/60,1),'분')
