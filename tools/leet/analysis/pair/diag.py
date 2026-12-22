"""같은 외국어 경로를 거친 글인데 외국어 논문(들킴)과 한국어 논문(덜 들킴)은 무엇이 다른가. 묶음의 정체는 알리지 않는다."""
import sys,json,random; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair14')]; import go14 as q
from leet_option_profile import run_coder
F=[113,126,144,145,159,205]; K=[108,125,143,203,211,217]; H=C/'diag'
P='''위에 두 묶음의 글이 있다. 두 묶음 사이에 되풀이해서 나타나는 차이를 찾는다. 주제나 분야의 차이, 개별 글에만 있는 특징은 넣지 않는다. 한 묶음의 여섯 편 가운데 다섯 편 이상에 있고 다른 묶음에는 두 편 이하인 차이만 넣는다. 다음을 특히 살핀다: 필자가 직접 논증하는지 아니면 다른 이들의 견해를 소개하고 검토하는지, 견해와 주체가 배치되는 방식, 개념을 도입하고 정의하는 방식, 문단의 역할과 이어지는 순서, 결론을 맺는 방식, 정보의 밀도와 추상 수준.
차이마다 어느 묶음의 어느 글에 있는지 번호로 밝힌다. 뚜렷한 차이가 없으면 빈 배열을 낸다.
JSON만 낸다: {"diff":[{"what":"한 문장","가":[번호],"나":[번호],"예_가":"30자 이내 인용","예_나":"30자 이내 인용"}]}'''
def run(n,A,B,sw):
    f=H/f'{n}.json'
    if not f.exists():
        a,b=(B,A) if sw else (A,B); t='\n\n'.join(f'[묶음 가 - {i+1}]\n{x}' for i,x in enumerate(a))+'\n\n'+'\n\n'.join(f'[묶음 나 - {i+1}]\n{x}' for i,x in enumerate(b))
        x=q.pm.extract_obj(run_coder(P,q.M,lite=True,shared=t,once=True,effort='medium')); f.write_text(json.dumps(x,ensure_ascii=False))
    x=json.loads(f.read_text()); print('==',n,'외국어 논문 =','나' if sw else '가')
    for d in x['diff']: print('-',d['what'][:170],'| 가',d.get('가'),'나',d.get('나'))
R=lambda p:Path(p).read_text()
T=[('바탕글1',[R(C/f'pair17/js/{d}_tr.txt') for d in F],[R(C/f'pair20/js/{d}_tr.txt') for d in K],0),('바탕글2',[R(C/f'pair17/js/{d}_tr.txt') for d in F],[R(C/f'pair20/js/{d}_tr.txt') for d in K],1),('지문1',[R(C/f'pair17/psg/{d}_L.txt') for d in F],[R(C/f'pair20/psg/{d}_E.txt') for d in K],0),('지문2',[R(C/f'pair17/psg/{d}_L.txt') for d in F],[R(C/f'pair20/psg/{d}_E.txt') for d in K],1)]
if __name__=='__main__':
    def go(t):
        import io,contextlib; return run(*t)
    with ThreadPoolExecutor(4) as e: list(e.map(go,T))
