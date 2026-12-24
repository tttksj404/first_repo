"""orig55: 원문 조각→기출 지문→문항의 실제 짝 두 개를 보이고 쓴다. 꼴은 기출 분포로 검사하고 벗어나면 한 번 고친다. 2027년은 본보기로 쓰지 않는다."""
import sys; A=sys.argv[1:]; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from pick52 import *; import lib as Lb, statistics as st
O='pair47/hand/'
# 유형: 사건(본줄기 고르기), 이론(한 절 고르기)
T={'R2027_7-9':('n27','사건'),'R2026_28-30':('n26','사건'),'R2017_33-35':('n17','이론'),'R2021_13-15':('n21','이론')}
EXS={'R2027_7-9':['R2026_28-30','R2019_4-6'],'R2026_28-30':['R2019_4-6','R2017_33-35'],'R2017_33-35':['R2020_1-3','R2021_7-9'],'R2021_13-15':['R2021_7-9','R2020_1-3']}
P='''너는 LEET 언어이해 출제위원이다. 아래에는 실제 시험이 논문을 지문과 문항으로 바꾼 짝이 둘 있다. 원문 조각에서 무엇을 버리고 무엇을 뭉뚱그리고 무엇을 덧붙였는지, 선지가 지문의 사실을 어떤 말로 바꿔 뜻을 묻는지 짝마다 확인한 뒤, 같은 솜씨로 새 원문 조각에서 지문 하나와 문항 셋을 낸다. 본보기의 내용이나 기억하는 다른 기출은 가져오지 않는다. 도구를 쓰지 않는다.

지문에서 지킬 것 (공백 빼고 1,450~1,700자, 4~6문단)
- 원문의 세부를 옮겨 나열하지 않는다. 여러 세부를 한 문장으로 뭉뚱그려 흐름을 말하고("생활 수준은 줄곧 하락했다"처럼), 이름과 연도와 숫자는 줄기를 붙잡는 데 꼭 필요한 몇 개만 남긴다. 숫자가 든 표현은 전체에서 열 개를 넘지 않는다.
- 문장 길이를 내용에 맡긴다. 까닭과 조건과 대비가 얽힌 대목은 한 문장으로 길게 잇는다.
- 사실 사이의 관계(까닭, 양보, 조건, 대비)를 문장 안에서 이어 준다. 앞에서 말한 것을 다시 정리하거나 평하는 문장("~한 판단이다, ~한 셈이다, 문턱은 높게 두었다")은 쓰지 않는다.
- 물음을 대놓고 내걸지 않는다("남는 물음은 ~인가이다" 금지). 다툼이 있다는 사실이나 견해의 차이로 드러낸다.
- 필자의 주장이 바로 보이지 않게 한다. "~해야 한다"로 맺지 않고, 견해의 귀결이나 남은 한계를 서술해 뜻이 드러나게 한다.
- 한 문장짜리 문단을 두지 않는다.
- 결정적인 까닭이나 귀결 하나는 직접 말하지 않는다. 떨어진 두세 문장을 합치면 알 수 있게만 두고, 그 결과가 되는 대목에 ㉠을 단다. 필요하면 ㉡도 단다.
- 논문을 쓴 사람의 이름, 연구사, 글의 계획, 앞 내용의 정리, 교훈을 쓰지 않는다. 논문이 나온 때의 시점으로 '예정이다' 하지 않는다.

문항에서 지킬 것
- 선지는 사실이 맞는지 대조하는 말이 아니라 사실의 뜻을 푸는 말이다. 지문의 사실을 지문에 없는 보통 말로 바꾸어 성격, 까닭, 구실, 귀결, 태도를 말한다. 이름과 연도와 숫자의 앞뒤를 바꿔 맞히게 하지 않는다. 선지에 숫자를 쓰지 않는다.
- 오답은 그 사실의 뜻을 잘못 푼 것이다. 지문의 한 문장을 뒤집은 것이 아니라, 그 대목을 급히 읽은 사람이 품을 만한 오해이다. 다섯 선지가 서로 다른 대목을 건드린다.
- 선지는 공백을 빼고 대체로 25~45자이고 문장 틀이 서로 다르다. 'ㄱ은 이렇고 ㄴ은 저렇다' 틀은 한 문항에 하나까지만 쓴다.
- 1번은 일치나 불일치, 2번과 3번은 재료가 정한다. ㉠의 까닭이나 구실을 묻는 문항, 추론, 한 인물이나 이론의 관점 묻기, <보기> 적용 가운데 고른다. <보기>를 쓰면 구체적인 상황이나 실제 자료여야 하고 추상 요건을 늘어놓지 않는다. 적절하지 않은 것을 묻는 문항을 하나 이상 둔다.
- 정답은 하나이며 지문으로 확정된다. 세 정답 번호는 서로 다르다. 정답만 길거나 조심스럽지 않다.

JSON 하나로만 답한다. 줄바꿈은 \\n으로 쓴다.
{"gap":"직접 말하지 않고 남겨 둔 까닭과 그것을 알려 주는 문장들","passage":"문단을 \\n\\n으로 나눈 지문","questions":[{"stem":"","bogi":"","choices":["","","","",""],"answer":1,"why":"정답과 오답의 근거"}]}
'''
z=lambda t:len(re.sub(r'\s','',t))
def items(k): return '\n\n'.join(f"{i}. {q['stem']}\n{q['box'] or ''}\n"+'\n'.join(f'{j}) {c}' for j,c in enumerate(q['ch'],1)) for i,q in enumerate(Lb.LIB[k]['items'],1))
def ex(k):
    C,r=gold(k); u=sorted({x[0] for x in r if x[1]>=.22}); return '[원문 조각]\n'+'\n…\n'.join(C[i] for i in u)[:9000]+'\n\n[실제 지문]\n'+Lb.LIB[k]['text']+'\n\n[실제 문항]\n'+items(k)
def sel(k):
    if T[k][1]=='이론' and os.path.exists(f'orig52/pick_{k}.json') and k=='R2021_13-15': x=json.load(open(f'orig52/pick_{k}.json')); c=x['candidates'][x['rank'][0]-1]; return c['gist'],sorted(c['chunks'])
    x=json.load(open(f'orig52/pick53_{k}.json')); return ' → '.join(s['what'] for s in x['stages']),sorted({c for s in x['stages'] for c in s['chunks']})
def bad(y):
    P_=y['passage']; s=[z(x) for x in re.split(r'(?<=[다까]\.)\s*',P_) if z(x)>5]; C=[c for q in y['questions'] for c in q['choices']]; o=[]
    if not 1400<=z(P_)<=1800: o.append(f'지문이 {z(P_)}자이다. 1,450~1,700자로 맞춘다.')
    if st.pstdev(s)<17: o.append(f'문장 길이가 너무 고르다(표준편차 {st.pstdev(s):.0f}, 기출은 17~35). 얽힌 내용은 한 문장으로 잇되 평하는 짧은 문장을 더하지 않는다.')
    d=len(re.findall(r'\d+',P_))/z(P_)*1000
    if d>13: o.append(f'숫자가 천 자에 {d:.0f}개이다. 13개 아래로 줄인다.')
    if sum(bool(re.search(r'\d',c)) for c in C)>2: o.append('선지에 숫자가 많다. 없앤다.')
    m=st.mean(z(c) for c in C)
    if not 28<=m<=46: o.append(f'선지 평균이 {m:.0f}자이다. 30~45자로 맞춘다.')
    for i,q in enumerate(y['questions'],1):
        l=[z(c) for c in q['choices']]; a=q['answer']-1
        if l[a]==max(l) and l[a]>1.15*sorted(l)[-2]: o.append(f'{i}번은 정답이 혼자 길다.')
    return o,(round(st.mean(s)),round(st.pstdev(s)),round(d),round(m))
def call(p):
    y=lab.extract_obj(lab.run_coder(p,'claude-opus-5-5',lite=True,effort='high',once=True)); assert len(y['questions'])==3 and all(len(q['choices'])==5 for q in y['questions']); return y
def go(k):
    n=T[k][0]; f=O+n+'.raw.json'
    if not os.path.exists(f):
        C=chunks(paper(SETS[k])); g,c=sel(k); p=P+''.join(f'\n\n<짝 {i}>\n{ex(e)}\n</짝 {i}>' for i,e in enumerate(EXS[k],1))+f'\n\n<새 원문 조각>\n줄기: {g}\n\n'+'\n…\n'.join(C[i] for i in c)+'\n</새 원문 조각>'
        y=call(p); o,_=bad(y)
        if o: print(n,'고침',o,flush=True); y2=call(p+'\n\n먼저 쓴 것:\n'+json.dumps(y,ensure_ascii=False)+'\n\n고칠 점만 고쳐 전체를 다시 낸다. 뜻이 어색해지지 않게 문장을 다시 짠다.\n- '+'\n- '.join(o)); y=min((y,y2),key=lambda v:len(bad(v)[0]))
        json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
    y=json.load(open(f)); open(O+n+'.txt','w').write(y['passage'].strip()+'\n'); json.dump({'marks':[],'questions':[{a:q.get(a,'') for a in('stem','bogi','choices','answer')} for q in y['questions']]},open(O+n+'.json','w'),ensure_ascii=False)
    return n,z(y['passage']),bad(y),[q['answer'] for q in y['questions']],[q['stem'][:34] for q in y['questions']]
if __name__=='__main__':
    with ThreadPoolExecutor(4) as e:
        for o in e.map(go,A or T): print(*o)
