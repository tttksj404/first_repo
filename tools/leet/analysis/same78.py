import sys; sys.path.insert(0,'orig52'); from pick77 import *
def w78(a):
    nm,k,exs=a; f=O+nm+'.txt'
    if os.path.exists(f): return nm,'이미 있음'
    C=chunks(paper(SETS[k])); src=open('orig52/para70.py').read(); R=src[src.index("R='''")+5:src.index("'''\n",src.index("R='''")+5)]; i=R.index('- 물음:'); j=R.index('쓴다 (공백')
    exp=lambda x:'[원문 조각]\n'+'\n…\n'.join(chunks(paper(SETS[x]))[b] for b in used(x))[:11000]+'\n\n[실제 지문]\n'+Lb.LIB[x]['text']
    q=R[:i]+'- 재료는 이미 골라 놓았다. 준 조각의 내용을 고루 쓰고, 조각 안의 세부는 줄기에 필요한 것만 남긴다. 조각의 차례를 되도록 지킨다.\n- 이 조각들을 하나로 꿰는 개념이나 쟁점을 먼저 정하고 그것을 줄기로 삼는다.\n- 문장의 절반 남짓은 원문 한 곳을 자기 말로 옮기거나 줄여 만들고, 첫 문단은 떨어진 내용을 묶고 전제를 풀어 연다.\n- 이 논문으로 만든 시험 지문을 기억해도 가져오지 않는다.\n'+R[j:]+''.join(f'\n\n<짝 {n_}>\n{exp(x)}\n</짝 {n_}>' for n_,x in enumerate(exs,1))+'\n\n<새 원문 조각>\n'+'\n…\n'.join(C[b] for b in used(k))+'\n</새 원문 조각>'
    p=lab.extract_obj(lab.run_coder(q,'claude-opus-5-5',lite=True,effort='high',once=True))['passage'].strip(); open(f,'w').write(p+'\n'); x_=re.sub(r'\W','',p); y_=re.sub(r'\W','',Lb.LIB[k]['text']); L=0
    for s in range(len(x_)):
        while s+L<len(x_) and x_[s:s+L+1] in y_: L+=1
    return nm,z(p),'기출과 최장 겹침',L
if __name__=='__main__':
    import subprocess
    J=[('u17a','R2017_33-35',['R2020_1-3','R2021_7-9']),('u17b','R2017_33-35',['R2020_1-3','R2021_7-9']),('u21a','R2021_7-9',['R2020_1-3','R2017_33-35'])]
    def full(a):
        r=w78(a); s=subprocess.run([sys.executable,'diag60.py',a[0]],cwd='item3',capture_output=True,text=True); return r,'\n'.join(l for l in s.stdout.split('\n') if '재료' not in l) or s.stderr[-400:]
    with ThreadPoolExecutor(3) as e:
        for r,s in e.map(full,J): print(*r); print(s[:700],flush=True)
