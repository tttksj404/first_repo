"""lab18: 여덟 벌에서 문항 단위로 골라 한 세트로 묶는다."""
import sys; ARG=sys.argv[1:]; sys.argv=['x']
import lab17 as A7; from lab17 import *
A7.TRI+= [(0,2,4),(1,3,5),(0,5,7),(2,4,6)]
JI='''아래는 LEET 언어이해 한 세트다. 지문은 실제 기출이다. 문항 셋은 저마다 실제 기출 문항일 수도 있고 새로 만든 문항일 수도 있다. 섞여 있다. 문항마다 따로 판단해 JSON 하나만 출력한다. 도구를 쓰지 않는다.
{"p":[문항 1이 진짜일 확률 0~100, 문항 2, 문항 3]}

'''
def ij(a):
    k,v,t,j=a; p=H/'pi'/f'{k}_{v}_{j}.json'; p.parent.mkdir(exist_ok=True)
    for _ in range(3):
        if p.exists(): return a[:2],json.load(open(p))['p']
        try: y=lab.extract_obj(lab.run_coder(JI+t,M,lite=True,once=True)); assert len([float(b) for b in y['p']])==3; p.write_text(json.dumps(y))
        except Exception: pass
    return a[:2],None
def typ(q):
    s=re.sub(r'\s','',q['stem']); return '보기' if q.get('bogi') else '표지' if re.search('[㉠-㉦ⓐ-ⓔ]',s) else '전체' if re.search('일치|윗글(에대한|의내용)',s) else '특정'
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); C=[(k,c) for k in Y7 for c in range(8)]
    with ThreadPoolExecutor(9) as e: R={a:x for a,x in zip(C,e.map(cand,C)) if x}
    print('후보',len(R),'/ 64',round((time.time()-t0)/60,1),'분',flush=True)
    J=[(k,f'K3c{c}',R[k,c]['text'],j) for k,c in R for j in range(3)]+[(k,'R',RT[k],j) for k in Y7 for j in range(3)]
    with ThreadPoolExecutor(20) as e: P={}; [P.setdefault(a,[]).append([float(b) for b in y]) for a,y in e.map(ij,J) if y]
    m={a:[st.mean(c) for c in zip(*y)] for a,y in P.items()}; print('진짜 문항 평균',round(st.mean(b for a,y in m.items() if a[1]=='R' for b in y)),'우리',round(st.mean(b for a,y in m.items() if a[1]!='R' for b in y)),flush=True); T={}
    for k in Y7:
        I=sorted(((m[k,f'K3c{c}'][i],c,i) for c in range(8) if (k,c) in R and R[k,c]['ok'] and (k,f'K3c{c}') in m for i in range(3)),reverse=True); S={}; mk={}
        def fits(c,i):
            q=R[k,c]['x']['questions'][i]; s=q['stem']+(q.get('bogi') or '')+' '.join(q['choices']); u={a['mark']:a['phrase'] for a in R[k,c]['x'].get('marks',[]) if a['mark'] in s}
            return None if any(mk.get(a,b)!=b for a,b in u.items()) or any(b in w or w in b for a,b in u.items() for d,w in mk.items() if a!=d) else u
        for p,c,i in I:
            q=R[k,c]['x']['questions'][i]
            if i in S or any(typ(q)==typ(z[0]) and typ(q)!='보기' for z in S.values()): continue
            u=fits(c,i)
            if u is None: continue
            S[i]=(q,p,c); mk.update(u)
            if len(S)==3: break
        if len(S)<3: print(k,'묶지 못함',len(S)); continue
        x=dict(marks=[dict(mark=a,phrase=b) for a,b in sorted(mk.items())],questions=[S[i][0] for i in range(3)])
        try: T[(k,'K4')]=sq(lab.I.merge(k,x)); (H/'q'/f'{k}_K41.json').write_text(json.dumps(x,ensure_ascii=False)); print(k[6:],[(S[i][2],round(S[i][1]),typ(S[i][0])) for i in range(3)],'진짜',[round(b) for b in m.get((k,'R'),[])],flush=True)
        except Exception as e: print(k,'합치기 실패',str(e)[:80])
    score(T,['K4'],B=False); print('DONE',round((time.time()-t0)/60,1),'분')
