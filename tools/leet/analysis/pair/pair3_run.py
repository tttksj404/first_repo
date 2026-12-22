import sys,json,re,time,importlib.util
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
C=Path(__file__).parent.parent
def load(n):
    s=importlib.util.spec_from_file_location(n,C/n/'run.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
R={'pair1':load('pair1'),'pair2':load('pair2')}; EP=re.search(r"P='''(.*?)'''",(C/'edit.py').read_text(),re.S).group(1)
def get(r,prompt):
    for _ in range(2):
        m=re.findall(r'<passage>(.*?)</passage>',r.run_coder(prompt,r.M),re.S)
        if m and len(re.sub(r'\s','',m[-1]))>900: return m[-1].strip()
def F(n,d):
    r=R[n]; o=r.H/'psg'/f'{d}_F.txt'
    if not o.exists():
        t=get(r,EP%((r.H/'psg'/f'{d}_A.txt').read_text(),r.source(d)))
        if t: o.write_text(t)
    return n,d,'F'
def L(n,d):
    r=R[n]; o=r.H/'psg'/f'{d}_L.txt'
    if not o.exists():
        s=json.load(open(r.H/'sel'/f'{d}.json'))
        t=get(r,f'''너는 LEET 언어이해 출제위원이다. 아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[작성 규칙]
{r.RULES}

[같은 분야 2027 기출 예시: 서술 밀도와 문체만 참고하고 내용·문장은 가져오지 않는다]
{r.exemplar(r.SRC[d])}

[원문에서 고른 쟁점과 논리]
- 쟁점: {s['issue']}
- 논리: {s['logic']}
지문은 이 쟁점 하나를 붙들고 이 논리를 따라 나아간다. 쟁점과 상관없는 원문 내용은 쓰지 않는다.

[원문]
{r.source(d)}

먼저 '지문 문단 n ← 원문 위치' 대응표를 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다.''')
        if t: o.write_text(t)
    return n,d,'L'
if __name__=='__main__':
    t0=time.time(); J=[]
    with ThreadPoolExecutor(14) as ex, ThreadPoolExecutor(8) as jx:
        fs=[ex.submit(f,n,d) for n in R for d in R[n].SRC for f in (F,L)]
        for f in as_completed(fs):
            n,d,v=f.result(); p=R[n].H/'psg'/f'{d}_{v}.txt'
            if p.exists(): J+=[jx.submit(R[n].judge,f'{d}_{v}',p.read_text(),j) for j in range(4)]
        [j.result() for j in J]
    print('DONE',round((time.time()-t0)/60,1),'min')
