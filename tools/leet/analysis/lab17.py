"""lab17: 본보기 묶음을 달리해 네 벌 옮겨 심고, 단독 판정과 난이도로 고른다."""
import sys; ARG=sys.argv[1:]
import lab16 as K; from lab16 import *
import random
JUDGE='''아래는 LEET 언어이해 한 세트(지문과 문항)다. 지문은 실제 기출이다. 문항은 실제 기출 문항일 수도 있고 누가 새로 만든 문항일 수도 있다. 섞여 있다. 문항만 보고 판단해 JSON 하나만 출력한다. 도구를 쓰지 않는다.
{"p_real": 0~100 정수, "summary": "한 줄"}

'''
HOOK='\n- 지문이 공들여 세운 장치(식, 그림, 숫자, 거듭 견준 사례, 끝까지 끌고 간 구분)를 적어도 한 문항이 겨눈다. 장치를 꺼내 놓은 이유가 문항에서 드러나야 한다.\n- 정답이 지문 한 문장을 옮긴 말이 되지 않게 하고, 틀린 선지도 지문이 실제로 다룬 것에 관해 말하게 한다.\n- 세 세트의 문항 가운데 이 지문으로 가장 자연스럽게 옮겨지는 셋을 고른다. 셋은 물음의 종류가 서로 달라야 하고, 기출 세트에서 놓이는 차례(전체 내용이 앞, 적용이 뒤)를 지킨다.'
TRI=[(0,1,2),(0,3,4),(1,5,6),(2,3,7)]
def cand(a):
    k,c=a; f=H/'q'/f'{k}_K3c{c}1.json'; P=pick(k,8); Z=[P[i] for i in TRI[c]]; w=f.with_suffix('.raw'); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    for _ in range(3):
        if f.exists(): break
        try:
            w.exists() or w.write_text(lab.run_coder(ASK%(' 세트들의',HOOK,lab.PSG[k])+lab.OUT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); assert len(x['questions'])==3; lab.I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,c,type(e).__name__,str(e)[:80],flush=True)
    if not f.exists(): return None
    x=json.load(open(f)); t=sq(lab.I.merge(k,x)); A=[cv(q['answer']) for q in x['questions']]
    def jd(j):
        p=H/'pr'/f'{k}_K3c{c}_{j}.json'; p.parent.mkdir(exist_ok=True)
        for _ in range(3):
            if p.exists(): break
            y=lab.extract_obj(lab.run_coder(JUDGE+t,M,lite=True,once=True)); y and 'p_real' in y and p.write_text(json.dumps(y,ensure_ascii=False))
        return float(json.load(open(p))['p_real']) if p.exists() else None
    with ThreadPoolExecutor(8) as e:
        s=[e.submit(h.solve,f'{k}_K3c{c}',t,M,j,ef='medium') for j in range(2)]; p=[e.submit(jd,j) for j in range(3)]; d=[e.submit(D.one,(k,f'K3c{c}',j)) for j in range(3)]
        S=[u.result() for u in s]; PR=[u.result() for u in p]; DD=[u.result()[1] for u in d]
    ok=all(y and [cv(b) for b in y['answers']]==A for y in S); num=lambda s:float(re.sub(r'[^0-9.]','',str(s)) or 0)
    dif=st.mean(num(y['p'][i][A[i]-1]) for y in DD if y for i in range(3)) if any(DD) else 100
    return dict(ok=ok,pr=st.mean(q for q in PR if q is not None) if any(q is not None for q in PR) else 0,dif=dif,text=t,x=x)
_a=sys.argv; sys.argv=['x']; import diff15 as D; sys.argv=_a
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); A=[(k,c) for k in Y7 for c in range(4)]
    with ThreadPoolExecutor(8) as e: R={a:x for a,x in zip(A,e.map(cand,A)) if x}
    print('후보',len(R),'/ 32',round((time.time()-t0)/60,1),'분',flush=True); T={}
    for k in Y7:
        C=[c for c in range(4) if (k,c) in R]; print(k[6:],[(c,'O' if R[k,c]['ok'] else 'X',round(R[k,c]['pr']),round(R[k,c]['dif'])) for c in C],flush=True); G=[c for c in C if R[k,c]['ok']]
        if not G: continue
        b=min(G,key=lambda c:(sorted(G,key=lambda i:-R[k,i]['pr']).index(c)+sorted(G,key=lambda i:R[k,i]['dif']).index(c),-R[k,c]['pr'])); T[(k,'K3')]=R[k,b]['text']; (H/'q'/f'{k}_K31.json').write_text(json.dumps(R[k,b]['x'],ensure_ascii=False)); O=[c for c in G if c!=b]
        if O: T[(k,'K3r')]=R[k,random.Random(f'r{k}').choice(O)]['text']
        print('  고른 것',b,flush=True)
    score(T,['K3','K3r'],B=False); print('DONE',round((time.time()-t0)/60,1),'분')
