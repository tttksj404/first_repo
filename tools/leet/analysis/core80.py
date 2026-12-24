import sys; sys.path.insert(0,'orig52'); from pick77 import *
import subprocess
K8='R2017_33-35'; EX8=['R2020_1-3','R2021_7-9']; CH8=chunks(paper(SETS[K8]))
def w80(nm):
    f=O+nm+'.txt'; fp=f'orig52/core_{nm}.json'; NM_='이 논문으로 만든 시험 지문을 기억해도 고려하지 않는다. 도구를 쓰지 않는다.'
    if not os.path.exists(fp):
        a=lab.extract_obj(lab.run_coder('너는 LEET 언어이해 출제위원이다. 논문 조각에서 지문의 뼈대를 세운다. '+NM_+'''
1. 조각을 명제로 하나씩 푼다. 한 명제에 한 내용만 담고, 까닭·조건·한정을 빼지 않는다.
2. 쟁점 후보를 셋 이상 세운다. 쟁점은 서로 다른 답이 나올 수 있고, 답이 갈리는 까닭이 조각 안에 있어야 한다. 갈림의 밑바닥에 놓인 중심 개념도 적는다.
3. 다툼이 가장 깊은 쟁점 하나를 고른다. 중심 개념이 무엇을 담는지, 왜 판단하기 어려운지, 그래서 답이 어떻게 갈리는지까지 이어지는 것을 고른다. 사건이나 판결이 많은 것은 고르는 까닭이 되지 않는다.
4. 그 쟁점에 걸리는 명제만 15~24개 남기고 구실을 붙인다. 구실: 전제, 개념 규정, 개념 구별, 어려움, 답, 답의 까닭, 반박, 귀결, 한계. 중심 개념을 다루는 명제를 되도록 다 남긴다. 버려도 쟁점이 그대로 서는 명제는 중요해 보여도 버린다.
JSON만: {"issues":[{"q":"","concept":"","why":""}],"chosen":0,"keep":[["구실","명제"]],"drop":["버린 소재"]}

'''+'\n\n'.join(f'[{i}] {CH8[i]}' for i in used(K8)),'claude-opus-5-5',lite=True,effort='high',once=True)); json.dump(a,open(fp,'w'),ensure_ascii=False,indent=1)
    a=json.load(open(fp)); I=a['issues'][int(a['chosen'])]
    if not os.path.exists(f):
        src=open('orig52/para70.py').read(); R=src[src.index("R='''")+5:src.index("'''\n",src.index("R='''")+5)]; i=R.index('- 물음:'); j=R.index('쓴다 (공백')
        exp=lambda x:'[원문 조각]\n'+'\n…\n'.join(chunks(paper(SETS[x]))[b] for b in used(x))[:11000]+'\n\n[실제 지문]\n'+Lb.LIB[x]['text']
        q=R[:i]+f'''- 새 지문의 재료는 아래 [남긴 명제]뿐이다. 없는 사실이나 소재를 더하지 않는다. {NM_}
- 지문 전체가 쟁점 하나를 다룬다. 쟁점: {I['q']} 중심 개념: {I['concept']}. 쟁점을 물음으로 내걸지는 않는다.
- 중심 개념이 무엇을 담는지, 왜 판단하기 어려운지, 그래서 판단이 어떻게 갈리는지의 순서로 깊이 들어간다. 뒤 문단은 앞 문단에서 세운 개념을 되받아 쓴다.
- 사실이나 판결을 나란히 늘어놓지 않는다. 판결은 쟁점에 답하는 까닭과 함께만 쓴다.
'''+R[j:]+''.join(f'\n\n<짝 {n_}>\n{exp(x)}\n</짝 {n_}>' for n_,x in enumerate(EX8,1))+'\n\n<남긴 명제>\n'+'\n'.join(f'({r}) {t}' for r,t in a['keep'])+'\n</남긴 명제>'
        p=lab.extract_obj(lab.run_coder(q,'claude-opus-5-5',lite=True,effort='high',once=True))['passage'].strip(); open(f,'w').write(p+'\n')
    p=open(f).read(); x_=re.sub(r'\W','',p); y_=re.sub(r'\W','',Lb.LIB[K8]['text']); L=0
    for s in range(len(x_)):
        while s+L<len(x_) and x_[s:s+L+1] in y_: L+=1
    return f"{nm} 쟁점: {I['q']} | 개념: {I['concept']} | 남긴 명제 {len(a['keep'])} 글자 {z(p)} 기출과 최장 겹침 {L} '성실' {p.count('성실')}번"
def full80(nm):
    r=w80(nm); s=subprocess.run([sys.executable,'diag60.py',nm],cwd='item3',capture_output=True,text=True); return r+'\n'+('\n'.join(l for l in s.stdout.split('\n') if '재료' not in l) or s.stderr[-500:])
if __name__=='__main__':
    with ThreadPoolExecutor(2) as e:
        for o in e.map(full80,('v17a','v17b')): print(o[:1100],flush=True)
