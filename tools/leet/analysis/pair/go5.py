"""pair5: python3 go5.py explore|confirm  (VARS=TP). 이미 있는 결과는 다시 만들지 않는다."""
import sys,json,re,time,os,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
H=Path(__file__).parent; C=H.parent; sys.path[:0]=[str(C/'pair3')]
import run as p3
MODE=sys.argv[1] if len(sys.argv)>1 else 'explore'; VARS=os.environ.get('VARS','TPM')
FIELD=['정치','경제','사회','역사','철학','생명','공학','예술','법']   # Day % 9
F4=['법','정치','경제','사회','역사','철학','생명','공학','예술']      # pair4: (Day-201)//2
CASE={'법':['R2024_1-3','R2025_19-21'],'정치':['R2023_1-3','R2022_19-21'],'경제':['R2023_19-21','R2024_13-15'],'사회':['R2024_13-15','R2023_19-21'],
      '역사':['R2022_19-21','R2025_19-21'],'철학':['R2026_13-15','R2023_1-3'],'생명':['R2026_25-27','R2024_4-6'],'공학':['R2024_4-6','R2026_25-27'],'예술':['R2022_7-9','R2026_13-15']}
base=p3.R['pair2']
if MODE=='explore': SRC={d:(FIELD[d%9],p3.R[n]) for n in p3.R for d in p3.R[n].SRC}; source=lambda d: SRC[d][1].source(d)
else: SRC={d:(F4[(d-201)//2],base) for d in range(201,219)}; source=lambda d:(C/'new/src'/f'{d}.md').read_text()[:90000]
def sect(i):
    t=(C/'case'/f'{i}.md').read_text(); return dict(re.findall(r'^## (지문|원문|출제자의 결정|문장별 변환)\s*\n(.*?)(?=^## (?:지문|원문|출제자의 결정|문장별 변환)\s*$|\Z)',t,re.S|re.M))
RAW={p['id']:p['text'] for p in json.load(open(C/'passages.json')) if p['src']=='real'}
def exam(i):   # 해부 파일에 띄어쓰기를 복원한 전문이 있으면 그것을, 없으면 추출본에서 줄바꿈만 정리해 쓴다
    s=sect(i).get('지문','').strip()
    if len(re.sub(r'\s','',s))>=0.9*len(re.sub(r'\s','',RAW[i])): return s
    return '(추출 과정에서 띄어쓰기가 깨져 있다. 띄어쓰기는 본받지 않는다.)\n'+re.sub(r'(?<![.?!다])\n+',' ',RAW[i])
def case(i,n):
    s=sect(i); return f'''<실제 출제 사례 {n}>
[출제자가 본 원문]
{(C/'trace'/f'{i}_source.md').read_text()[:15000].strip()}

[출제자의 결정]
{s['출제자의 결정'].strip()}

[완성된 기출 지문]
{exam(i)}

[문장별 변환]
{s['문장별 변환'].strip()}
</실제 출제 사례 {n}>'''
HEAD='너는 LEET 언어이해 출제위원이다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.\n'
def T(d):
    g,r=SRC[d]; o=H/'psg'/f'{d}_T.txt'
    if o.exists(): return
    t=p3.get(r,HEAD+f'''아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다.

[작성 규칙]
{base.RULES}

[실제 기출이 원문에서 만들어진 과정. 이 출제자가 원문을 다루는 솜씨를 이번 원문에 그대로 적용한다. 사례의 내용·문장은 가져오지 않는다]
{case(CASE[g][0],1)}

[이번 원문]
{source(d)}

먼저 이번 원문에 대한 출제자의 결정을 사례와 같은 방식으로 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다.''')
    if t: o.write_text(t)
def P(d):
    g,r=SRC[d]; o=H/'psg'/f'{d}_P.txt'; q=H/'plan'/f'{d}_P.md'
    if o.exists(): return
    cs='\n\n'.join(case(i,n+1) for n,i in enumerate(CASE[g]))
    if not q.exists():
        x=r.run_coder(HEAD+f'''실제 기출 두 편이 원문에서 만들어진 과정을 보고, 이번 원문으로 같은 일을 하기 위한 설계를 한다. 아직 지문은 쓰지 않는다.

{cs}

[이번 원문]
{source(d)}

두 사례의 출제자가 했을 순서대로 이번 원문을 다룬다. 출력은 다음 두 부분이다.
## 출제자의 결정
사례와 같은 항목 7개. 축이 되는 물음은 원문의 차례를 따라가며 요약해서는 나오지 않는 것, 읽는 사람이 끝까지 따라가야 풀리는 것이어야 한다. 버릴 것을 구체적으로 적는다.
## 문장별 설계
지문 문장마다 한 줄: 무엇을 말하나 ← 원문 어느 대목을 어떻게 바꿔서 | 앞 문장과의 논리 관계''',r.M)
        if len(x)<800: return
        q.write_text(x)
    t=p3.get(r,HEAD+f'''실제 기출 두 편이 원문에서 만들어진 과정과 이번 원문의 설계를 보고 지문을 쓴다. 사례의 내용·문장은 가져오지 않는다.

{cs}

[이번 원문]
{source(d)}

[이번 지문의 설계]
{q.read_text()}

지킬 것: 공백 제외 1,400~1,600자. 원문에 없는 사실·사례·수치를 지어내지 않는다(개념을 풀어 주는 말과 논리를 잇는 말은 새로 써도 된다). ㉠, ㉡ 표지는 필요할 때만 나오는 순서대로 한 번씩 붙인다. 설계가 글의 흐름을 해치는 곳은 흐름을 따른다.
완성된 지문만 <passage>와 </passage> 사이에 적는다.''')
    if t: o.write_text(t)
METHOD=open('/Users/tttksj/first_repo/docs/leet/TRANSFORM_METHOD.md').read()
def M(d):
    g,r=SRC[d]; o=H/'psg'/f'{d}_M.txt'
    if o.exists(): return
    t=p3.get(r,HEAD+f'''아래 실제 원문으로 기출과 같은 지문 한 편을 쓴다.

[출제자가 논문을 지문으로 만드는 과정]
{METHOD}

[같은 분야 2027 기출 예시: 문체와 서술 밀도만 참고하고 내용·문장은 가져오지 않는다]
{base.exemplar({'법':'law','정치':'law','경제':'society','사회':'society','역사':'humanities','철학':'humanities','생명':'science','공학':'science','예술':'art'}[g])}

[원문]
{source(d)}

지킬 것: 공백 제외 1,400~1,600자. 원문에 없는 사실·사례·수치를 지어내지 않는다(개념을 풀어 주는 말과 논리를 잇는 말은 새로 써도 된다). ㉠, ㉡ 표지는 필요할 때만 나오는 순서대로 한 번씩 붙인다.
먼저 축이 되는 물음, 버릴 것, 첫 문단에 심을 것과 그것이 쓰일 자리, 문단마다의 고리, 비워 둘 자리, 끝낼 자리를 짧게 정하고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다.''')
    if t: o.write_text(t)
def W(d,v): {'T':T,'P':P,'M':M}[v](d); return d,v
def J(k,t,j):
    base.H=H; base.judge(k,t,j)
if __name__=='__main__':
    t0=time.time(); NJ=4 if MODE=='explore' else 5; js=[]
    if 'OK' not in base.run_coder('OK 두 글자만 답하라',base.M): sys.exit('모델 호출 불가(로그인 또는 한도)')
    with ThreadPoolExecutor(20) as ex, ThreadPoolExecutor(12) as jx:
        for f in as_completed([ex.submit(W,d,v) for d in SRC for v in VARS]):
            d,v=f.result(); p=H/'psg'/f'{d}_{v}.txt'
            if p.exists(): js+=[jx.submit(J,f'{d}_{v}',p.read_text(),j) for j in range(NJ)]
        [j.result() for j in js]
    miss=[f'{d}_{v}' for d in SRC for v in VARS if not (H/'psg'/f'{d}_{v}.txt').exists()]
    mj=[f'{d}_{v}_{j}' for d in SRC for v in VARS for j in range(NJ) if not (H/'jdg'/f'{d}_{v}_{j}.json').exists()]
    print('미완성' if miss or mj else 'DONE','지문 누락',len(miss),'판정 누락',len(mj),round((time.time()-t0)/60,1),'min')
