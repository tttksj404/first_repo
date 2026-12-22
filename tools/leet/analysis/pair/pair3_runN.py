import sys,json,re,time,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).parent)); import run as p3; import leet_structure_gate as sg
G={'law':'법·정치','society':'경제·사회','humanities':'철학·윤리','science':'과학','art':'예술·문학'}
pool=[k for k in json.load(open(sg.PROFILE))['skeletons'] if not k['id'].startswith('R2027') and k['ending'] not in sg.EXCLUDE_ENDINGS]
VO={'중립서술':"서술자는 끝까지 어느 편도 들지 않는다. 원문 저자의 주장도 여러 견해 가운데 하나로 보아 그 주장자에게 돌리거나, 개념과 사실의 설명으로 바꾸어 쓴다. '타당하다', '설득력이 없다' 같은 판정을 서술자가 내리지 않는다.",
 '평가개입':'서술자는 대체로 중립을 지키고, 한 곳에서만 평가를 드러낸다.','입장주장':'서술자가 원문의 입장을 받아들여 논증을 이끈다.'}
EN={'평가확정':'마지막 문단은 앞의 논의를 평가해 결론을 확정한다.','함의·적용':'마지막 문단은 앞에서 세운 개념이나 구분을 원문에 나오는 다른 사례·영역에 적용하면서 끝난다. 전체를 평가하거나 정리하지 않는다.',
 '새견해제시':'마지막 문단은 앞의 논의와 다른 견해나 한 걸음 더 나아간 관점을 새로 소개하면서 끝난다. 어느 쪽이 옳은지 판정하지 않는다.',
 '사례·세부로끝':'마지막 문단은 구체적인 사례나 메커니즘의 세부 설명으로 끝난다. 정리하는 문장을 따로 두지 않는다.',
 '한계·남은문제':"마지막 문단은 앞에서 설명한 견해나 방법의 구체적인 한계를 짚으면서 끝난다. '과제로 남는다' 같은 말은 쓰지 않는다."}
def assign(d,f):
    if d%9==(111%9): f='역사'
    g=G.get(f,f); c=[k for k in pool if k['group']==g] or pool; s=random.Random(f'N{d}').choice(c); return s['author_voice'],s['ending'],s['id']
def N(n,d):
    r=p3.R[n]; o=r.H/'psg'/f'{d}_N.txt'
    if not o.exists():
        v,e,_=assign(d,r.SRC[d])
        t=p3.get(r,f'''너는 LEET 언어이해 출제위원이다. 아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[작성 규칙]
{r.RULES}

[이번 지문의 서술 태도와 결말: 위 규칙의 마무리 지시보다 우선한다]
- 서술 태도: {VO[v]}
- 결말: {EN[e]}

[같은 분야 2027 기출 예시: 서술 밀도와 문체만 참고하고 내용·문장은 가져오지 않는다]
{r.exemplar(r.SRC[d])}

[원문]
{r.source(d)}

먼저 '지문 문단 n ← 원문 위치' 대응표를 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다.''')
        if t: o.write_text(t)
    return n,d
if __name__=='__main__':
    from collections import Counter
    A=[assign(d,p3.R[n].SRC[d]) for n in p3.R for d in p3.R[n].SRC]; print(Counter(a[0] for a in A),Counter(a[1] for a in A),flush=True)
    t0=time.time(); J=[]
    with ThreadPoolExecutor(20) as ex, ThreadPoolExecutor(10) as jx:
        for f in as_completed([ex.submit(N,n,d) for n in p3.R for d in p3.R[n].SRC]):
            n,d=f.result(); p=p3.R[n].H/'psg'/f'{d}_N.txt'
            if p.exists(): J+=[jx.submit(p3.R[n].judge,f'{d}_N',p.read_text(),j) for j in range(4)]
        [j.result() for j in J]
    print('DONE',round((time.time()-t0)/60,1),'min')
