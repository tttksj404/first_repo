"""글의 틀과 독해에서 요구하는 관계를 실제 기출과 견준다. python form102.py 새논문폴더 평일재료폴더"""
import sys, json, collections as C, random
A = sys.argv[:]; sys.argv = ['x', 'none', A[1], A[2]]; import qual100 as q; sys.argv = A
from concurrent.futures import ThreadPoolExecutor
W = q.b.R/'form102'; W.mkdir(exist_ok=True); k, v = q.k, q.v
OP = ['통념이나 상황에서 물음을 세움', '개념 정의나 구분으로 시작', '사건·역사·제도의 서술로 시작', '학자나 이론 소개로 시작']; DV = ['물음 하나에 입장들이 맞서고 반박·재반박', '한 이론이나 개념을 차례로 풀어 설명', '원리나 과정, 메커니즘을 단계로 설명', '시간이나 사건의 흐름을 따라감', '여러 요인·유형·사례를 나란히 견줌', '한 주장을 근거를 쌓아 논증']; ED = ['첫 물음으로 돌아와 답을 정리', '함의나 의의를 덧붙임', '한계나 남은 문제를 남김', '정리 없이 마지막 내용으로 끝남']
RE = ['입장 비교', '조건·예외', '인과', '개념의 이차 구분', '원리를 사례에 적용', '반박의 겨냥점', '수량·비례 관계', '시간에 따른 변화']
Q = '아래 글의 틀을 가른다. 도구를 쓰지 않는다. open, dev, end는 가장 가까운 것 하나의 번호, rel은 이 글을 이해하는 데 꼭 필요한 관계를 중요한 차례로 3개 고른 번호다. voice는 필자가 자기 주장을 내세우면 "주장", 남의 논의나 사실을 전달하면 "전달".\n'+'\n'.join(n+': '+' / '.join(f'{i} {x}' for i, x in enumerate(L)) for n, L in (('open', OP), ('dev', DV), ('end', ED), ('rel', RE)))+'\nJSON만: {"open":0,"dev":0,"end":0,"rel":[0,1,2],"voice":""}\n\n[글]\n'
def one(a): return a[0], k.ask(W/f'{a[1]}.json', Q+v.cl(a[2]), lambda z: len(z['rel']) == 3 and z['open'] in range(4) and z['dev'] in range(6) and z['end'] in range(4), 'medium', q.O5)
D = [json.loads(f.read_text()) for f in sorted((q.b.R/'remake101/out').glob('*.json'))]; N = random.Random(1).sample(D, min(60, len(D)))
with ThreadPoolExecutor(8) as e: Z = [z for z in e.map(one, [('기출', r, v.RT[r]) for r in q.REAL]+[('고치기만', x['id']+'_o', x['old']) for x in N]+[('새 글', x['id']+'_n', x['psg']) for x in N]) if z[1]]
for key, L in (('open', OP), ('dev', DV), ('end', ED), ('rel', RE), ('voice', ['주장', '전달'])):
    print('##', key)
    P = {w: C.Counter(L.index(i) if isinstance(i, str) else i for g, z in Z if g == w for i in (z[key] if key == 'rel' else [z[key]]) if not isinstance(i, str) or i in L) for w in ('기출', '고치기만', '새 글')}
    for i, x in enumerate(L): print(f'{x:<26}', *(f'{w} {100*P[w][i]/max(1, sum(g == w for g, _ in Z)):.0f}%' for w in P))
print(C.Counter(g for g, _ in Z))
