import sys,json,glob,random,statistics as st
from pathlib import Path
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair17')]
import go17 as g
q=g.q; lop=g.lop
def call(p,shared='',once=False):
    if q.FAKE: return q.FAKE(p,shared)
    return lop.run_coder(p,q.M,lite=True,shared=shared,once=once,effort='medium' if '[번역 작업]' in p or '발췌와 연결' in p else '')
q.call=call; g.call=call; g.H=H
g.TR='''[번역 작업]
위 외국어 논문을 바탕으로, LEET 언어이해 지문을 발췌해 낼 한국어 바탕글을 만든다. 해당 분야를 전공하지 않은 대학생이 이 글만 읽고 논증을 끝까지 따라갈 수 있어야 한다.
먼저 고른다.
- 쟁점 하나와, 그 쟁점을 판단하는 데 꼭 필요한 핵심 개념 두세 개만 고른다. 서로 맞서는 견해나 설명이 있고, 그 차이가 어떤 조건이나 전제에서 생기는지 드러나는 대목이라야 한다.
- 뒤의 추론에 쓰이지 않는 것은 버린다: 개별 수치와 표본의 크기, 일화, 자료의 출처를 밝히는 세부, 곁가지 인명, 형식 증명의 기호. '지금', '최근'처럼 원문을 쓴 때에 묶인 말과 필자의 권유나 전망도 버리거나 때와 무관한 진술로 바꾼다.
그다음 옮긴다.
- 핵심 개념은 처음 나올 때 무엇을 뜻하는지 풀어 정의하고, 추상적이면 원문에 있는 예로 보인다. 원문이 독자가 안다고 여기고 넘어간 전문어도 풀어 주되, 풀 수 없거나 한 번만 쓰이는 전문어는 쓰지 않는다.
- 원문이 건너뛴 추론 단계는 원문에 있는 근거로 채워 적는다. 원문에 없는 주장이나 사례를 보태지 않는다.
- 고른 논증은 줄거리로 줄이지 않고 이유와 조건까지 옮긴다. 한정과 유보, 주장의 주체를 그대로 둔다.
- 한국어로 처음부터 쓰인 학술지 논문의 문체로 쓴다. 원문의 어순과 구문을 따라가지 않고, 이유·조건·양보·대조를 이음씨끝과 관형절로 엮는다. 비유적 관용 표현과 칼럼 말투는 쓰지 않는다.
- 각주, 인용 표시, 절 번호는 뺀다.
공백 제외 5,000~7,000자로 쓴다. 바탕글만 <tr>과 </tr> 사이에 적는다.'''
[(H/x).mkdir(exist_ok=True) for x in('psg','duel','js','sel')]
if __name__=='__main__':
    g.main(); D=[]
    for d in g.D:
        h=lambda p:{Path(f).stem.split('__')[1]:json.load(open(f))['hit'] for f in glob.glob(str(C/p/f'duel/{d}_L__*.json'))}
        a,b=h('pair19'),h('pair17'); k=set(a)&set(b)
        if k: D.append((d,st.mean(a[i] for i in k),st.mean(b[i] for i in k),len(k)))
    r=random.Random(0); z=[a-b for _,a,b,_ in D]; B=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000))
    print('N 대 L(같은 기출)',D); print('N',round(st.mean(x[1] for x in D),3),'L',round(st.mean(x[2] for x in D),3),'N-L',round(st.mean(z),3),(round(B[100],2),round(B[3900],2)))
