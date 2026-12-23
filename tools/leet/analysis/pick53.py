"""orig53: 본줄기 규칙으로 고르기. pick52와 같은 채점."""
import sys; A=sys.argv[1:]; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from pick52 import *
P2='''너는 LEET 언어이해 출제위원이다. 아래는 번호를 붙여 나눈 논문이다. 지문을 쓰기 전에 무엇을 어디서 가져올지만 정한다. 글은 쓰지 않는다. 도구를 쓰지 않는다. 기억하는 기출이 있어도 쓰지 말고 논문만 보고 정한다.

출제위원은 논문에서 기발한 각도를 찾지 않는다. 논문이 다루는 소재 자체를 처음 듣는 사람에게 처음부터 끝까지 알려 주는 줄기를 잡고, 그 줄기의 단계마다 한두 문장씩 가져온다.
1. 범위 정하기. 본문이 한 소재를 죽 따라가면 본문 전체를 범위로 잡는다. 본문의 절들이 서로 다른 소재를 다루면 따로 떼어도 글이 되는 한 절을 범위로 잡고 그 절을 끝까지 쓴다.
2. 줄기 적기. 범위 안에서 소재가 나아가는 단계를 논문 순서대로 4~8개 적는다. 단계는 출발 상황, 입장이나 제도나 사건의 차례, 그것이 바뀐 까닭, 남은 문제나 도달점이다. 주체와 행위와 까닭이 있는 단계를 고른다.
3. 조각 고르기. 단계마다 그 단계를 대표하는 조각을 1~3개 고른다. 중간 단계를 건너뛰지 않는다. 출발 상황을 알려 주는 조각과 마지막 단계의 조각을 반드시 넣는다. 모두 10~16개로 한다.
4. 버리기. 연구사, 방법, 논문이 판정을 위해 세운 정의와 분류 틀, 줄기에서 갈라져 나온 세부 사례의 나열, 같은 말을 되풀이한 조각을 버린다.

JSON 하나로만 답한다.
{"scope":"범위와 까닭","stages":[{"what":"단계 한 문장","chunks":[번호]}],"dropped":"버린 것"}

논문:
'''
def go2(k):
    f=f'orig52/pick53_{k}.json'; C,r=gold(k)
    if not os.path.exists(f):
        x=lab.extract_obj(lab.run_coder(P2+'\n'.join(f'[{i}] {c}' for i,c in enumerate(C)),'claude-opus-5-5',lite=True,effort='medium',once=True)); assert len(x['stages'])>=3; json.dump(x,open(f,'w'),ensure_ascii=False,indent=1)
    return k,json.load(open(f)),r,len(C)
if __name__=='__main__':
    with ThreadPoolExecutor(6) as e:
        for k,x,r,N in e.map(go2,A or ['R2026_28-30','R2017_33-35','R2027_7-9','R2021_7-9','R2019_4-6','R2020_1-3']):
            sel=sorted({c for s in x['stages'] for c in s['chunks']}); print('##',k,score(sel,r,N),'고른',sel,'기출',sorted({y[0] for y in r if y[1]>=.22}),'/',N); print('   ',' → '.join(s['what'][:42] for s in x['stages']))
