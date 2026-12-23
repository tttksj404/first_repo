from lab5 import *
SP='''다음 LEET 언어이해 문항을 푼다. 도구를 쓰지 않는다.

%s

JSON 하나로만 답한다: {"answers":[1번 답, 2번 답, 3번 답],"sure":[1번 확신 0~100, 2번, 3번]}'''
def solve(name,t,m,j,ef='low'):
    f=H/'solve'/f'{name}_{m.split("-")[1]}{j}.json'
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(SP%t,m,lite=True,effort=ef,once=True))
        if x and len(x.get('answers',[]))==3: f.write_text(json.dumps(x))
    return json.load(open(f)) if f.exists() else None
def keys(k,v):
    if v=='R': return [q['answer'] for q in ann(k)['questions']] if has(k) else None
    return [q['answer'] for q in json.load(open(H/'q'/f'{k}_{v}.json'))['questions']]
if __name__=='__main__':
    t0=time.time(); MM=['claude-haiku-5-5']; A=[]
    for k in D7:
        for v in('R','C1','C51','C52','S1','D1'):
            key=keys(k,'C11' if v=='C1' else v)
            if key is None: continue
            t=REALT[k] if v=='R' else (I.merge(k,json.load(open(H/'q'/f'{k}_{v}.json'))) if v in('S1','D1') else ov(k,[dict(b,choices=a['choices']) for a,b in zip(json.load(open(H/'q'/f'{k}_{"C11" if v=="C1" else v}.json'))['questions'],ALL[k]['questions'])]))
            A+=[(v,k,key,t,m,j) for m in MM for j in range(4)]
    with ThreadPoolExecutor(18) as e: Z=list(e.map(lambda a:(a,solve(f'{a[1]}_{a[0]}',a[3],a[4],a[5])),A))
    for v in('R','C1','C51','C52','S1','D1'):
        z=[(a,x) for a,x in Z if a[0]==v and x]; ok=[int(x['answers'][i])==int(a[2][i]) for a,x in z for i in range(3)]; print(v,'풀이',len(z),'정답률',round(st.mean(ok),2),'확신',round(st.mean(s for a,x in z for s in x['sure']),1),{a[1:]:round(st.mean(int(x['answers'][i])==int(b[2][i]) for b,x in z if b[1]==a for i in range(3)),2) for a in D7 if any(b[1]==a for b,_ in z)})
    print('DONE',round((time.time()-t0)/60,1),'분')
