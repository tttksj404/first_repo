from lab9 import *
OLD=[z for z in sorted(lab.ALL) if '2027' not in z and '[그림' not in REALT[z]]
def X(k,v):
    f=H/'q'/f'{k}_{v}1.json'
    for _ in range(3):
        if f.exists(): break
        if v=='X1': x=lab.extract_obj(lab.run_coder(lab.prompt(k,'I'),M,lite=True,effort='max'))
        else: x=lab.extract_obj(lab.run_coder(lab.CORE+f'\n\n위 실제 기출 세트들과 섞어 놓아도 가려낼 수 없는 문항 3개를 아래 지문에 붙인다. 도구를 쓰지 않는다.\n\n[지문]\n{lab.PSG[k]}\n\n'+lab.OUT,M,lite=True,shared='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{RT[z]}\n</기출 세트 {i+1}>' for i,z in enumerate(OLD[:18])),effort='max' if v=='X2' else ''))
        try: lab.I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: print('다시',k,v,type(e).__name__,str(e)[:60],flush=True)
    return sq(lab.I.merge(k,json.load(open(f)))) if f.exists() else None
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); VV=['X1','X2','X3']; A=[(k,v) for v in VV for k in Y7]
    with ThreadPoolExecutor(12) as e: T={a:t for a,t in zip(A,e.map(lambda a:X(*a),A)) if t}
    print('본보기',len(OLD[:18]),'작성',len(T),'/',len(A),round((time.time()-t0)/60,1),'분',flush=True); score(T,VV,B=False)
    import hard as h; cv=lambda s:int(re.sub(r'\D','',str(s).translate(str.maketrans('①②③④⑤','12345'))) or 0)
    with ThreadPoolExecutor(12) as e: Z=list(e.map(lambda a:(a[:2],h.solve(f'{a[0]}_K{a[1]}',T[a[:2]],'claude-haiku-5-5',a[2])),[(*a,j) for a in T for j in range(3)]))
    for v in VV: print(v,'Haiku',round(st.mean(cv(x['answers'][i])==cv(json.load(open(H/'q'/f'{a[0]}_{v}1.json'))['questions'][i]['answer']) for a,x in Z if x and a[1]==v for i in range(3)),3))
    print('DONE',round((time.time()-t0)/60,1),'분')
