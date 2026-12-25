"""gen90: 관문(gate90)을 모두 통과할 때까지 만들고 고친다. gen90.py psg|fact|items|confirm|report
make89와 다른 점(근거는 docs/leet/STUDY89.md 6·7절)
1. 설계도에 분량 예산을 건다. 기출을 메모로 풀면 27~40개, 다 더해 870~980자인데 make89 설계는 1,500~1,880자였다.
2. 지문을 먼저 통과시킨 다음 문항을 만든다. 문항 계획을 먼저 세우면 선지 재료가 지문에 실린다.
3. 후보를 여러 벌 만들어 관문으로 고르고, 떨어진 문항만 고쳐 쓴다. 고른 것은 새로 뽑은 판정으로 다시 확인한다(고를 때 쓴 점수는 운이 섞인다)."""
import sys, re, json, ast, statistics as st
from pathlib import Path
c = sys.argv[1] if len(sys.argv) > 1 else 'report'
ARGV = sys.argv[:]
import gate90 as g
import base82 as b
import check89 as k
W = b.R/'gen90'; [(W/d).mkdir(parents=True, exist_ok=True) for d in ('w', 'psg', 'out')]; S9 = b.R/'study89'; sq = b.sq; z = lambda t: len(sq(g.clean(t)))
import os
SETS = {'orig': {'def': 'FI001992173', 'gov': 'FI002282365', 'lef': 'FI002088647'}, 'new': {'har': 'h31', 'pop': 'h67', 'his': 'h59'}}  # new: 기출에 쓰인 적 없는 논문(실제 기출 지문과 다섯 글자 묶음 겹침 0.05~0.07)
PAPERS = SETS[os.environ.get('LEET_SET', 'orig')]; DM = 'claude-fable-5-2'; WM = 'claude-opus-5-5'; TH = g.TH(); NPS, NIT, TOP = 4, 3, 2
_c = {t.targets[0].id: ast.literal_eval(t.value) for t in ast.parse((g.HERE/'make89.py').read_text()).body if isinstance(t, ast.Assign) and getattr(t.targets[0], 'id', '') in ('HEAD', 'EDIT')}
HEAD, EDIT = _c['HEAD'], _c['EDIT']
def full(p):
    s = (b.R/(f'gn2/src/{PAPERS[p]}.md' if PAPERS[p].startswith('h') else f'orig52/full/{PAPERS[p]}.txt')).read_text(errors='ignore'); i = [m.start() for m in re.finditer(r'참\s*고\s*문\s*헌|<\s*국문\s*초록|\[국문초록|ABSTRACT|Abstract', s) if m.start() > len(s)*.6]
    return re.sub(r'[ \t]+', ' ', s[:i[0]] if i else s)
def sect(f, a, e): t = (S9/f).read_text(); i = t.index('\n'+a); return t[i:t.index('\n'+e, i+1)].strip()
P1, P2 = 'P1_pairs.md', 'P2_pairs.md'; ROM = (P1, '# 2. R2019', '# 3. R2020'); GRAM = (P1, '# 3. R2020', '# 4. R2021'); EQ = (P1, '# 4. R2021', '# 5. 네 세트'); KEN = (P2, '## 3. R2027', '## 4. 세 세트')
EX = {'def': [GRAM, ROM], 'gov': [ROM, KEN], 'lef': [EQ, GRAM], 'har': [GRAM, EQ], 'pop': [ROM, KEN], 'his': [EQ, ROM]}; MEX = {'def': ['gram', 'eq'], 'gov': ['rom', 'ken'], 'lef': ['eq', 'gram'], 'har': ['gram', 'eq'], 'pop': ['rom', 'ken'], 'his': ['eq', 'rom']}  # 본보기는 다른 세트 것만 쓴다
RULES = '''[출제위원이 논문으로 하는 일] 원본 논문과 실제 기출 열한 세트를 문장 단위로 견주어 확인한 것이다.
1. 뼈대: 논문 전체를 줄이지 않는다. 견줄 수 있는 입장·단계·사례가 둘에서 넷 있는 한 장이나 한 절을 뼈대로 삼고 다른 곳에서는 필요한 문장만 가져온다. 선행연구, 저자의 제안, 저자의 재비판, 같은 입장을 받치는 겹치는 사례, 학설이 갈리는 대목, 민감한 세부는 버린다. 입장마다 사례는 하나만 남긴다.
2. 표: 견줄 대상 둘에서 넷과 견줄 항목 둘에서 넷을 정한다. 대상마다 같은 항목이 채워져야 비교 문항이 나온다. 비교를 흐리는 사실은 논문에 있어도 뺀다.
3. 떼어 두기: 뼈대 옆에 있는 사례·인물·판결 하나를 지문에서 빼 두었다가 셋째 문항의 <보기>로 쓴다. 같은 원리의 사례가 둘이면 하나만 지문에 둔다.
4. 선지로 돌릴 판단: 저자가 내린 해석과 종합 판단 가운데 둘이나 셋을 지문에 쓰지 않고 남겨 둔다. 지문의 전제를 묶으면 수험생이 스스로 내릴 수 있는 것만 고른다.
5. 보탬: 논문에 없는 문장을 셋까지 보탤 수 있다. 표의 빈 칸 채우기, <보기>를 풀 도구 주기, 논증의 빈 고리 메우기에만 쓴다. 연도·판결·조문은 보태지 않는다.
6. 말의 주인과 용어: 저자의 논평은 판결·인물·'비판이 있다'의 말로 돌린다. 견해마다 주인은 하나다. 논문이 섞어 쓴 말은 하나로 정한다.
7. 분량 예산: 실제 기출 지문 한 편을 메모로 풀면 27~40개이고 메모 글자를 다 더해 870~980자(공백 제외)다. 메모 하나는 한 가지 뜻만 담고 20~35자로 적는다. 다 더해 1,000자를 넘기지 않는다.
   넘으면 연도·이름·판결·수치와 겹치는 사례부터 뺀다. 메모 하나에 사실 둘 이상을 몰아넣지 않는다. 연도와 고유 이름은 입장이나 단계마다 하나면 된다.
8. 흐름: 메모 가운데 여섯에서 열은 사실이 아니라 글을 끌고 가는 문장이다(무엇이 문제인지 세우기, 앞 문단과 잇기, 입장을 맞세우기, 마지막 입장이나 평가로 끝맺기). [본보기 메모]의 굵기, 문단 크기, 시작과 끝을 따른다. 내용은 가져오지 않는다.
9. 전공 지식 없이 지문만으로 읽혀야 한다.'''
FORM = '''JSON만 낸다:
{"axis":"지문이 따라가는 물음 한 문장","spine":"뼈대로 삼은 장·절과 까닭","drop":["버린 것"],"grid":{"rows":["견줄 대상"],"cols":["견줄 항목"]},
"held":{"what":"떼어 둔 사례","material":"<보기>에 쓸 재료를 사실만 서너 문장으로"},"moved":["지문에 쓰지 않고 선지로 돌릴 판단"],
"terms":["쓸 용어: 뜻 또는 통일한 말"],"marks":[{"mark":"㉠","on":"밑줄 칠 대상"}],"paras":[[{"id":"1-1","m":"메모","src":"논문 또는 보탬"}]]}
문단은 넷에서 일곱, 문단마다 메모 셋 이상.'''
TRIM = '아래 설계도의 메모는 다 더해 %d자다. 실제 기출은 870~980자다. 950자 안으로 줄인다. 뼈대와 문단 수는 두고, 연도·이름·판결·수치, 겹치는 사례, 한 메모에 몰린 둘째 사실부터 뺀다. 글을 끌고 가는 메모는 남긴다. 메모는 20~35자. 도구를 쓰지 않는다. 같은 형식의 JSON만 낸다.\n\n'
tot = lambda y: sum(len(sq(x['m'])) for q in y['paras'] for x in q); cnt = lambda y: sum(len(q) for q in y['paras'])
okd = lambda y: 4 <= len(y['paras']) <= 7 and min(len(x) for x in y['paras']) >= 3 and bool(y['moved']) and bool(y['held'])
okb = lambda y: okd(y) and 700 <= tot(y) <= 1050 and 24 <= cnt(y) <= 42
def memo_ex(x): return json.dumps(json.loads((b.R/('edit87' if x in ('def', 'gov') else 'edit88')/'w'/f'{x}_memo.json').read_text())['paras'], ensure_ascii=False)
def design(a):
    p, i = a; f = W/f'w/{p}_{i}_design.json'
    if f.exists(): return a, True
    q = ('너는 LEET 언어이해 출제위원이다. 아래 논문 한 편으로 낼 지문의 설계도를 만든다. 지문은 아직 쓰지 않는다. 도구를 쓰지 않는다. 이 논문으로 낸 실제 시험 문제를 기억하더라도 떠올려 쓰지 않는다.\n\n'+RULES
         + '\n\n[본보기] 다른 논문 두 편이 실제 기출이 된 과정을 분석한 것이다. 내용이 아니라 일하는 방식을 본다.'+''.join(f'\n<본보기 {n}>\n{sect(*x)}\n</본보기 {n}>' for n, x in enumerate(EX[p], 1))
         + '\n\n[본보기 메모] 다른 실제 기출 지문 두 편을 메모로 푼 것이다.'+''.join(f'\n<메모 {n}>\n{memo_ex(x)}\n</메모 {n}>' for n, x in enumerate(MEX[p], 1))+'\n\n[설계도 형식]\n'+FORM+'\n\n[논문]\n'+full(p))
    y = k.ask(W/f'w/{p}_{i}_draft.json', q, okd, 'high', DM)
    for r in range(2):
        if y and not okb(y): y = k.ask(W/f'w/{p}_{i}_trim{r}.json', TRIM % tot(y)+json.dumps(y, ensure_ascii=False), okd, 'high', DM)
    if y and okb(y): f.write_text(json.dumps(y, ensure_ascii=False)); return a, True
    return a, False
def okp(y): t = y['passage']; f = g.pform(t); return TH['n'][0] <= f['n'] <= TH['n'][1] and f['minp'] >= TH['minp'][0] and TH['para'][0] <= f['para'] <= TH['para'][1]
def write(a):
    p, i = a; D = json.loads((W/f'w/{p}_{i}_design.json').read_text())
    q = (HEAD % 1530+EDIT+'JSON만: {"passage":"문단은 \\n\\n"}\n\n[메모]\n'+json.dumps(D['paras'], ensure_ascii=False)+'\n\n[용어와 주인]\n'+json.dumps(D.get('terms', []), ensure_ascii=False)
         + '\n\n[쓰지 않을 판단]\n'+json.dumps(D['moved'], ensure_ascii=False)+'\n\n[표지]\n'+json.dumps(D.get('marks', []), ensure_ascii=False)+'\n\n[논문]\n'+full(p))
    y = k.ask(W/f'w/{p}_{i}_psg.json', q, okp, 'high', WM)
    if y: (W/f'psg/{p}_{i}.txt').write_text(y['passage'].strip())
    return a, bool(y)
def PS(p, i): return dict(name=f'g90_{p}_{i}', psg=(W/f'psg/{p}_{i}.txt').read_text(), items=[])
def pscore(p, i): v = [float(y['p']) for y in (g.ld(g.G/f'g90_{p}_{i}_ps{r}.json') for r in range(g.KP)) if y]; return round(st.mean(v), 1) if len(v) == g.KP else None
def cands(p): return sorted({f.stem[len(p)+1:] for f in (W/'psg').glob(f'{p}_*.txt')}, key=lambda x: (len(x), x))
def facts(p, i): y = g.ld(g.G/f'g90_{p}_{i}_fa.json'); return None if y is None else [x for x in y['bad'] if x['kind'].startswith('어긋')]
def passers(p, fact=False): return sorted([(pscore(p, i), i) for i in cands(p) if (pscore(p, i) or 0) >= TH['ps'] and (not fact or facts(p, i) == [])], reverse=True)
FIX = ('아래 [지문]에는 [논문]과 어긋나는 대목이 있다. [고칠 곳]에 적힌 대목만 논문에 맞게 고친다. 길이를 늘리지 않는다. 다른 문장은 한 글자도 바꾸지 않는다. 도구를 쓰지 않는다. JSON만: {"passage":"문단은 \\n\\n"}\n\n')
def fixfact(a):
    p, i = a; bad = facts(p, i); t = (W/f'psg/{p}_{i}.txt').read_text()
    y = k.ask(W/f'w/{p}_{i}f_psg.json', FIX+'[고칠 곳]\n'+json.dumps(bad, ensure_ascii=False)+'\n\n[지문]\n'+t+'\n\n[논문]\n'+full(p), okp, 'high', WM)
    if y: (W/f'psg/{p}_{i}f.txt').write_text(y['passage'].strip())
    return a, bool(y)
def real_ex(ns=(1, 2, 10)):
    S = json.loads((S9/'verbal_2027.json').read_text())['sets']; out = ''
    for m, n in enumerate(ns, 1): out += f'<본보기 {m}>\n'+''.join(f'{q["stem"]}\n'+(f'<보기>\n{q["bogi"]}\n' if q.get('bogi') else '')+'\n'.join(q['choices'])+'\n\n' for q in S[n-1]['questions'])+f'</본보기 {m}>\n'
    return out
ITEM = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 세 문항을 쓴다. 도구를 쓰지 않는다.
[세 문항의 몫]
- 첫 문항: 여러 문단에 걸친 내용 확인.
- 둘째 문항: [표지]의 밑줄 친 대상 하나를 겨냥한 추론.
- 셋째 문항: [떼어 둔 재료]로 사례나 자료를 담은 <보기>를 쓰고, 지문의 입장이 그 사례를 어떻게 볼지 묻는다.
- '적절하지 않은 것'을 묻는 문항은 셋 가운데 하나나 둘.
[꼴과 말씨] 아래 [본보기 문항]은 실제 기출 세 세트의 문항이다(지문은 뺐다). 발문, <보기>, 선지의 꼴과 말씨를 여기에 맞춘다. 내용은 가져오지 않는다.
- 발문은 실제 기출이 쓰는 꼴만 쓴다: '윗글의 내용과 일치하는 것은?', '윗글의 내용과 일치하지 않는 것은?', '윗글에 대한 이해로 가장 적절한 것은?', '윗글에 대한 이해로 적절하지 않은 것은?', '윗글에서 추론한 내용으로 가장 적절한 것은?', '㉠에 대한 설명으로 적절하지 않은 것은?', '윗글을 바탕으로 <보기>를 평가한 것으로 적절하지 않은 것은?', '윗글을 바탕으로 <보기>를 이해한 것으로 가장 적절한 것은?'
- 선지 길이를 고르게 맞추지 않는다. 실제 기출은 한 문항 안에서도 20자짜리와 55자짜리가 섞인다(공백 빼고 평균 33자, 세트 안 표준편차 10자 안팎). 내용이 짧으면 짧게, 길면 길게 둔다.
- 선지의 낱말은 지문의 낱말을 쓴다. 지문에 없는 비유나 멋을 낸 말로 바꿔 말하지 않는다. 시험지답게 건조하게 쓴다.
- 다섯 선지를 같은 주어와 같은 어미로 찍어 내지 않는다.
[참과 거짓]
- 참인 선지는 지문의 문장을 그대로 옮기지 않는다. 떨어진 두 문장을 묶어야 나오는 판단이거나 [선지로 돌릴 판단]을 쓴다.
- 거짓인 선지는 지문의 낱말을 쓰되 관계 하나만 바꾼다: 주체를 다른 입장으로, 두 대상의 공통점처럼 보이나 한쪽에만 맞게, 조건이 붙은 말을 조건 없이, 맞는 결론에 틀린 까닭, 원인과 결과를 뒤집기.
- '만', '모두', '항상', '~기만 하면', '관계없이', '전혀' 같은 한정어로 틀리게 만들지 않는다. 거짓인 선지도 그 자체로는 그럴듯한 말이어야 한다.
- 지문을 읽지 않은 사람이 상식이나 배경지식으로 가를 수 있는 선지는 쓰지 않는다.
- 지문만으로 참과 거짓이 갈려야 한다. 답은 하나다. 거짓인 선지마다 어떤 오독을 한 사람이 그것을 참으로 보는지 trap에 적는다(참인 선지는 빈 문자열).
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"trap":["다섯"]}]}

[본보기 문항]
'''+real_ex()+'\n'
TEM = [1, 2, 3, 5, 7, 10]  # 2027 기출 가운데 인문·사회·법 세트
TITEM = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 세 문항을 쓴다. 도구를 쓰지 않는다.
[틀]은 실제 기출 한 세트의 문항이다(딸린 지문은 다른 글이다). 문항을 처음부터 짓지 않고 이 틀에서 출발한다.
- 세 문항의 몫과 차례, 발문은 틀의 것을 쓴다. 발문에서 가리키는 대상(㉠, 인물 이름 등)만 이 지문의 것으로 바꾼다.
- 선지마다 틀의 같은 자리 선지에서 문장의 뼈대(주어와 서술어의 짜임, 길이)를 가져오고 내용만 이 지문의 것으로 채운다. 길이는 틀의 그 선지와 열 자 넘게 차이 나지 않게 한다. 뼈대가 내용과 도저히 맞지 않는 선지만 틀의 다른 선지 뼈대를 쓴다.
- 틀에 <보기>가 있으면 그 꼴(사례인지 자료인지, 길이, 말씨)을 따라 [떼어 둔 재료]로 <보기>를 쓴다. 틀이 ㄱ, ㄴ, ㄷ을 고르는 꼴이면 그 꼴을 따른다. 틀의 <보기> 문항이 둘이면 하나는 지문 안의 다른 대상으로 <보기>를 쓴다.
- 틀의 내용(소재, 인물, 주장)은 하나도 가져오지 않는다. 선지의 낱말은 이 지문의 낱말을 쓴다.
[참과 거짓]
- 참인 선지는 지문의 문장을 그대로 옮기지 않는다. 떨어진 두 문장을 묶어야 나오는 판단이거나 [선지로 돌릴 판단]을 쓴다.
- 거짓인 선지는 지문의 낱말을 쓰되 관계 하나만 바꾼다: 주체를 다른 입장으로, 두 대상의 공통점처럼 보이나 한쪽에만 맞게, 조건이 붙은 말을 조건 없이, 맞는 결론에 틀린 까닭, 원인과 결과를 뒤집기.
- 거짓인 선지도 그 자체로는 그럴듯한 말이어야 한다. 지문을 읽지 않은 사람이 상식이나 배경지식으로 가를 수 있는 선지는 쓰지 않는다.
- 지문만으로 참과 거짓이 갈려야 한다. 답은 하나다. 정답 번호는 틀과 같을 필요가 없다. 거짓인 선지마다 어떤 오독을 한 사람이 그것을 참으로 보는지 trap에 적는다(참인 선지는 빈 문자열).
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"trap":["다섯"]}]}

'''
def titems(a):
    p, i, j = a; n = int(j[1:]); t = TEM[(n-1+list(PAPERS).index(p)*2) % len(TEM)]
    return a, bool(k.ask(W/f'w/{p}_{i}_it{j}.json', TITEM+'[틀]\n'+real_ex((t,))+'\n'+ctx(p, i), oki, 'high', DM if j[0] == 't' else WM))
def full_ex(ns):
    S = json.loads((S9/'verbal_2027.json').read_text())['sets']; out = ''
    for m, n in enumerate(ns, 1): out += f'<기출 {m}>\n[지문]\n'+'\n'.join(S[n-1]['paragraphs'])+'\n\n[문항]\n'+''.join(f'{q["stem"]}\n'+(f'<보기>\n{q["bogi"]}\n' if q.get('bogi') else '')+'\n'.join(q['choices'])+'\n\n' for q in S[n-1]['questions'])+f'</기출 {m}>\n'
    return out
FITEM = '''너는 LEET 언어이해 출제위원이다. 아래 [새 지문]에 딸린 세 문항을 쓴다. 도구를 쓰지 않는다.
먼저 [기출] 두 세트를 지문과 문항을 맞대어 읽는다. 선지 하나하나가 지문의 어느 문장들에서 나왔는지, 무엇을 묻고 무엇은 묻지 않는지, 참인 선지와 거짓인 선지가 지문 문장을 어떻게 바꿔 놓았는지, 발문과 <보기>와 선지의 말씨와 길이가 어떤지를 본다. [새 지문]의 문항을 꼭 그와 같은 방식으로 낸다. 기출의 내용은 가져오지 않는다.
- 세 문항 가운데 하나는 [떼어 둔 재료]로 <보기>를 쓴다. 하나는 [표지]의 밑줄 친 대상을 묻는다.
- 지문만으로 참과 거짓이 갈려야 하고 답은 하나다. 거짓인 선지마다 어떤 오독을 한 사람이 그것을 참으로 보는지 trap에 적는다(참인 선지는 빈 문자열).
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"trap":["다섯"]}]}

'''
FEX = [(3, 10), (1, 2), (10, 7), (2, 3), (7, 1), (5, 10)]
def fitems(a):
    p, i, j = a; n = int(j[1:]); ex = FEX[(n-1+list(PAPERS).index(p)) % len(FEX)]
    return a, bool(k.ask(W/f'w/{p}_{i}_it{j}.json', FITEM+full_ex(ex)+'\n[새 지문]\n'+ctx(p, i)[5:], oki, 'high', DM if j[0] == 'h' else WM))
GITEM = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 세 문항을 쓴다. 도구를 쓰지 않는다.
[선지는 새로 짓지 않는다]
- 선지마다 지문의 문장 하나나 둘을 골라 그 문장에서 출발한다. 할 수 있는 일은 다섯뿐이다: 필요 없는 말 지우기, 두 문장을 하나로 합치기, 낱말을 같은 뜻의 다른 낱말로 바꾸기(참인 선지), 주어·대상·시기·방향·까닭 가운데 하나를 지문의 다른 것으로 바꿔 끼우기(거짓인 선지), 문장 끝을 선지에 맞게 고치기.
- 지문 문장의 낱말과 말차례는 되도록 그대로 둔다. 매끄럽게 다듬지 않는다. 까닭이나 풀이를 덧붙이지 않는다. 선지는 출발한 지문 문장보다 짧아야 한다.
- 참인 선지 가운데 문항마다 하나 이상은 떨어진 두 문장을 합쳐야 나오게 한다. 거짓인 선지는 바꿔 끼운 한 곳 말고는 지문 그대로여야 한다.
- src에 출발한 지문 문장의 첫 10자를 적는다(둘이면 둘 다).
- <보기>는 [논문]에서 [떼어 둔 재료]를 다룬 문장들을 찾아 같은 방식(지우기, 합치기, 용어 맞추기)으로 만든다. 지문에 이미 쓴 문장은 쓰지 않는다. <보기>에 딸린 선지는 <보기>의 문장과 지문의 문장을 하나씩 골라 합쳐서 만든다.
[세 문항]
- 첫 문항은 여러 문단에 걸친 내용 확인, 둘째는 [표지]의 밑줄 친 대상, 셋째는 <보기>.
- 발문은 실제 기출의 꼴을 쓴다: '윗글의 내용과 일치하는 것은?', '윗글의 내용과 일치하지 않는 것은?', '윗글에 대한 이해로 가장 적절한 것은?', '윗글에서 추론한 내용으로 적절하지 않은 것은?', '㉠에 대한 설명으로 가장 적절한 것은?', '윗글을 바탕으로 <보기>를 평가한 것으로 적절하지 않은 것은?'. '않은 것'을 묻는 문항은 하나나 둘.
- 지문만으로 참과 거짓이 갈려야 하고 답은 하나다. 거짓인 선지마다 어떤 오독을 한 사람이 그것을 참으로 보는지 trap에 적는다(참인 선지는 빈 문자열).
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"src":["다섯"],"trap":["다섯"]}]}

'''
def gitems(a): p, i, j = a; return a, bool(k.ask(W/f'w/{p}_{i}_it{j}.json', GITEM+ctx(p, i)+'\n\n[논문]\n'+full(p), oki, 'high', DM if j[0] == 'k' else WM))
oki = lambda y: len(y['items']) == 3 and all(len(i['opts']) == 5 and 1 <= int(i['ans']) <= 5 for i in y['items'])
def ctx(p, i): D = json.loads((W/f'w/{p}_{i.rstrip("f")}_design.json').read_text()); return '[지문]\n'+(W/f'psg/{p}_{i}.txt').read_text()+'\n\n[표지]\n'+json.dumps(D.get('marks', []), ensure_ascii=False)+'\n\n[선지로 돌릴 판단]\n'+json.dumps(D['moved'], ensure_ascii=False)+'\n\n[떼어 둔 재료]\n'+json.dumps(D['held'], ensure_ascii=False)
def items(a): p, i, j = a; return a, bool(k.ask(W/f'w/{p}_{i}_it{j}.json', ITEM+ctx(p, i), oki, 'high', DM))
def IS(p, i, j):
    Y = json.loads((W/f'w/{p}_{i}_it{j}.json').read_text()); y = Y['items']  # 세트 파일에 psg가 있으면(쓰지 않는 표지를 지운 지문) 그것을 쓴다
    return dict(name=f'g90_{p}_{i}_c{j}', psg=Y.get('psg') or (W/f'psg/{p}_{i}.txt').read_text(), items=[dict(stem=x['stem'], view=x.get('view') or '', opts=[k.strip(o) for o in x['opts']], ans=int(x['ans'])) for x in y])
def evi(p, i, j, tag=''): o = g.ev(IS(p, i, j), tag); o['ps'] = pscore(p, i) if not tag else o['ps']; o['fact'] = 0; return o
def diag(o, v):
    L = []
    for n in range(3):
        it = o['items'][n]; s = []
        if not (it['closed'] and it['pick'][0] == it['key']): s.append(f'선지를 하나씩 판정하니 답이 하나로 정해지지 않거나 정답표와 다르다(판정 결과 {it["pick"]}, 정답표 {it["key"]}). 참과 거짓이 지문 문장으로 분명히 갈리게 고친다.')
        if not v['지문 없이 안 풀림'] and o['wb_item'][n] == g.KS: s.append('지문을 주지 않아도 다섯 번 모두 정답을 맞혔다. 선지의 꼴이나 상식으로 답이 드러난다. 거짓인 선지를 그 자체로 그럴듯하게, 참인 선지를 지문 없이는 알 수 없게 고친다.')
        if not v['약한 판정자 헷갈림']: s.append('약한 판정자도 선지를 거의 다 옳게 가렸다. 거짓인 선지가 지문의 한 문장과 바로 어긋나 쉽다. 두 문장을 묶어야 가려지게 고친다.')
        L.append(f'{n+1}번: '+(' '.join(s) if s else '그대로 둔다(한 글자도 바꾸지 않는다).'))
    if not v['선지 길이 들쭉날쭉']: L.append(f'다섯 선지의 길이가 지나치게 고르다(표준편차 {o["olsd"]}자, 실제 기출은 10자 안팎). 길이를 맞추지 말고 내용대로 짧은 것과 긴 것을 섞는다.')
    if not v['선지 길이']: L.append(f'선지 평균이 공백 빼고 {o["olen"]}자다. {TH["olen"][0]}~{TH["olen"][1]}자가 되게 줄인다.')
    if not v['문항 꼴']: L.append('발문과 선지의 말씨가 실제 기출과 다르다는 판정을 받았다: '+' / '.join(y['why'] for y in (g.ld(g.G/f'{o["name"]}_is{r}.json') for r in range(g.KI)) if y)[:400])
    return '\n'.join(L)
def repair(a):
    p, i, j, j2 = a; o = evi(p, i, j); v = g.verdict(o, TH); cur = json.loads((W/f'w/{p}_{i}_it{j}.json').read_text())
    q = ITEM+'아래 [지금 문항]을 [검사 결과]에 따라 고친다. 고치라고 한 문항만 고치고 나머지는 그대로 둔다. 같은 형식으로 세 문항을 모두 낸다.\n\n[검사 결과]\n'+diag(o, v)+'\n\n[지금 문항]\n'+json.dumps(cur, ensure_ascii=False)+'\n\n'+ctx(p, i)
    return a, bool(k.ask(W/f'w/{p}_{i}_it{j2}.json', q, oki, 'high', DM))
def allpass(v): return all(v.values())
def table(p):
    for s, i in [(pscore(p, i), i) for i in cands(p)]: f = g.pform((W/f'psg/{p}_{i}.txt').read_text()); print(f'  {p}_{i}: 점수 {s} 길이 {f["n"]} 문장 {f["sent"]} 쉼표 {f["comma"]} 사실 어긋남 {None if facts(p, i) is None else len(facts(p, i))}')
if c == 'psg':
    for rd in range(3):
        need = [p for p in PAPERS if len(passers(p)) < TOP]
        if not need: break
        J = [(p, str(i)) for p in need for i in range(rd*NPS+1, rd*NPS+NPS+1)]
        print(rd+1, '바퀴', need, '설계 실패', [a for a, y in b.run(design, J) if not y]); J = [a for a in J if (W/f'w/{a[0]}_{a[1]}_design.json').exists()]
        print('쓰기 실패', [a for a, y in b.run(write, J) if not y]); J = [a for a in J if (W/f'psg/{a[0]}_{a[1]}.txt').exists()]
        b.run(g.do, [(('ps', PS(p, i), r), '') for p, i in J for r in range(g.KP)])
        for p in need: print(p, '통과', passers(p)); table(p)
if c == 'fact':
    J = [(p, i) for p in PAPERS for s, i in passers(p)[:TOP+1]]; b.run(g.do, [(('fa', PS(p, i), full(p)), '') for p, i in J])
    B = [(p, i) for p, i in J if facts(p, i)]; print('어긋남 있는 지문', B, '고치기 실패', [a for a, y in b.run(fixfact, B) if not y]); B = [(p, i+'f') for p, i in B if (W/f'psg/{p}_{i}f.txt').exists()]
    b.run(g.do, [(('fa', PS(p, i), full(p)), '') for p, i in B]+[(('ps', PS(p, i), r), '') for p, i in B for r in range(g.KP)])
    for p in PAPERS: print(p, '점수와 사실 모두 통과', passers(p, True)); table(p)
if c == 'items':
    LAB = ARGV[2] if len(ARGV) > 2 else 'e'; RD = int(ARGV[3]) if len(ARGV) > 3 else 1
    J = [(p, i, LAB+str(j)) for p in PAPERS for s, i in passers(p, True)[:TOP] for j in range(1, NIT+1)]
    for rd in range(RD):
        print('문항 쓰기 실패', [a for a, y in b.run(items, J) if not y] if rd == 0 else '-'); J = [a for a in J if (W/f'w/{a[0]}_{a[1]}_it{a[2]}.json').exists()]
        b.run(g.do, [u for a in J for u in g.units(IS(*a), score=False)]); nxt = []
        for a in J:
            o = evi(*a); v = g.verdict(o, TH); print(a, '통과' if allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
            if not allpass(v): nxt.append((*a, a[2]+'r'))
        done = {p: [a for a in J if a[0] == p and allpass(g.verdict(evi(*a), TH))] for p in PAPERS}; nxt = [a for a in nxt if not done[a[0]]]
        if not nxt: break
        print('고쳐 쓰기 실패', [a for a, y in b.run(repair, nxt) if not y]); J = [(a[0], a[1], a[3]) for a in nxt]
if c == 'tmpl':  # 깔때기: 싼 검사(문항 꼴)부터 돌리고 넘은 것만 나머지 검사에 넣는다
    NT = int(ARGV[2]) if len(ARGV) > 2 else 3; LABS = ARGV[3] if len(ARGV) > 3 else 'tu'; J = [(p, passers(p, True)[0][1], lab+str(j)) for p in PAPERS for lab in LABS for j in range(1, NT+1)]
    print('문항 쓰기 실패', [a for a, y in b.run(titems if LABS == 'tu' else gitems if LABS == 'gk' else fitems, J) if not y]); J = [a for a in J if (W/f'w/{a[0]}_{a[1]}_it{a[2]}.json').exists()]
    b.run(g.do, [(('is', IS(*a), r), '') for a in J for r in range(g.KI)]); keep = []
    for a in J:
        S = IS(*a); v = [float(y['p']) for y in (g.ld(g.G/f'{S["name"]}_is{r}.json') for r in range(g.KI)) if y]; m = round(st.mean(v), 1) if v else 0; L = [len(sq(x)) for it in S['items'] for x in it['opts'] if not k.COMBO.match(x.strip())]
        print(a, '꼴', m, '선지', round(st.mean(L)) if L else None); keep += [a] if m >= TH['isty'] else []
    b.run(g.do, [u for a in keep for u in g.units(IS(*a), score=False)])
    for a in keep: o = evi(*a); v = g.verdict(o, TH); print(a, '통과' if allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
VITEM = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 <보기> 문항 하나를 쓴다. 도구를 쓰지 않는다.
2027학년도 기출에서 인문·사회 지문의 <보기>는 논문의 옆 사례를 요약한 것이 아니라 출제자가 지어낸 상황이다: 가상의 나라(X국, A국과 B국)에서 벌어진 일, A·B·C 세 사람의 처지, 사고 실험을 한 군데 바꾼 것. 지문의 구분이 그 상황에서 어떻게 갈리는지를 묻는다.
[본보기]는 그런 기출 문항 넷이다(지문은 뺐다). 발문과 <보기>와 선지의 꼴, 말씨, 길이, 선지가 <보기>의 요소와 지문의 입장을 잇는 방식을 따른다. 내용은 가져오지 않는다.
- 상황은 지문에 나오지 않는 것으로 새로 짓는다. 실제 역사 사건이나 실재 인물을 쓰지 않는다. 지문의 입장 둘 이상이 서로 다르게 볼 요소를 넣고, 지문이 내건 조건 하나가 채워지지 않는 요소를 하나 넣는다.
- <보기>에는 지문의 용어를 되풀이하지 않고 일어난 일만 적는다.
- 지문과 <보기>만으로 참과 거짓이 갈려야 하고 답은 하나다. 거짓인 선지마다 어떤 오독을 한 사람이 그것을 참으로 보는지 trap에 적는다(참인 선지는 빈 문자열).
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문","opts":["선지 다섯"],"ans":정답 번호(1~5),"trap":["다섯"]}]}

[본보기]
'''
def vex():
    Q = {q['num']: q for s in json.loads((S9/'verbal_2027.json').read_text())['sets'] for q in s['questions']}
    return ''.join(f'<본보기 {m}>\n{Q[n]["stem"]}\n<보기>\n{Q[n]["bogi"]}\n'+'\n'.join(Q[n]['choices'])+f'\n</본보기 {m}>\n' for m, n in enumerate((6, 15, 30, 21), 1))
def vitems(a): p, i, j = a; return a, bool(k.ask(W/f'w/{p}_{i}_vt{j}.json', VITEM+vex()+'\n'+ctx(p, i), lambda y: len(y['items']) == 1 and len(y['items'][0]['opts']) == 5 and y['items'][0]['view'] and 1 <= int(y['items'][0]['ans']) <= 5, 'high', DM if j[0] == 'd' else WM))
Q1 = ('다음은 법학적성시험 언어이해의 한 지문에 딸린 문항 하나다. 지문은 주지 않는다. 실제 기출 문항이거나 AI가 기출을 흉내 내어 만든 문항이다. 둘의 비율은 반반이다. '
      '소재가 아니라 발문, <보기>, 선지의 꼴과 말씨를 보고 실제 기출일 확률을 적는다. 도구를 쓰지 않는다. JSON만: {"p":0~100,"why":"한 문장"}\n\n')
B1 = '다음은 법학적성시험 언어이해 문항 하나다. 지문은 주지 않는다. 문항과 선지만 보고 가장 그럴듯한 답을 고른다. 도구를 쓰지 않는다. JSON만: {"a":답 번호}\n\n'
def one(a): it, r = a; return a, k.ask(g.G/f'{it[0]}_i1_{r}.json', Q1+k.sheet3([it])[3:], lambda y: 0 <= float(y['p']) <= 100)
def bl1(a): it, r = a; return a, k.ask(g.G/f'{it[0]}_b1_{r}.json', B1+k.sheet3([it])[3:], lambda y: 1 <= k.num(y['a']) <= 5, 'low', g.WK)
kind = lambda it: '<보기>' if it[3] else '밑줄' if re.search('[㉠-㉭]', it[2]) else '확인'
def pool(p, i):
    I = []
    for f in sorted((W/'w').glob(f'{p}_{i}_it*.json'))+sorted((W/'w').glob(f'{p}_{i}_vt*.json')):
        j = f.stem.split('_it')[-1] if '_it' in f.stem else 'v'+f.stem.split('_vt')[-1]
        if j[0] in 'xy': continue
        I += [(f'g90_{p}_{i}_c{j}_{n}', '', x['stem'], x.get('view') or '', [k.strip(o) for o in x['opts']], int(x['ans'])) for n, x in enumerate(json.loads(f.read_text())['items'], 1)]
    return I
if c == 'pick':  # 문항을 낱개로 재서 좋은 것만 모아 세트를 짠다
    T = {p: passers(p, True)[0][1] for p in PAPERS}
    print('가상 상황 <보기> 쓰기 실패', [a for a, y in b.run(vitems, [(p, T[p], m+str(n)) for p in PAPERS for m in 'wd' for n in (1, 2, 3)]) if not y])
    PO = {p: pool(p, T[p]) for p in PAPERS}; b.run(one, [(it, r) for p in PO for it in PO[p] for r in range(2)]); mean = lambda nm, t: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(g.G/f'{nm}_{t}_{r}.json') for r in range(2)) if y])
    for p in PAPERS:
        R = {kd: sorted([(mean(it[0], 'i1'), it) for it in PO[p] if kind(it) == kd], key=lambda x: -x[0])[:6] for kd in ('확인', '밑줄', '<보기>')}
        b.run(bl1, [(it, r) for kd in R for s, it in R[kd] for r in range(3)])
        for kd in R:
            hit = lambda it: sum(k.num(y['a']) == it[5] for y in (g.ld(g.G/f'{it[0]}_b1_{r}.json') for r in range(3)) if y)
            R[kd] = sorted(R[kd], key=lambda x: (hit(x[1]) == 3, -x[0])); print(p, kd, '후보', sum(kind(it) == kd for it in PO[p]), '| 위 여섯의 꼴 점수와 지문 없이 맞힌 횟수', [(round(s), hit(it), it[0].split('_c')[1]) for s, it in R[kd]])
        for r in range(3):
            if all(len(R[kd]) > r for kd in R): (W/f'w/{p}_{T[p]}_itx{r+1}.json').write_text(json.dumps(dict(items=[dict(stem=R[kd][r][1][2], view=R[kd][r][1][3], opts=R[kd][r][1][4], ans=R[kd][r][1][5], src=R[kd][r][1][0]) for kd in ('확인', '밑줄', '<보기>')]), ensure_ascii=False))
    J = [(p, T[p], f'x{r}') for p in PAPERS for r in (1, 2, 3) if (W/f'w/{p}_{T[p]}_itx{r}.json').exists()]; b.run(g.do, [u for a in J for u in g.units(IS(*a), score=False)])
    for a in J: o = evi(*a); v = g.verdict(o, TH); print(a, '통과' if allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
SHORT = ('아래 [문항] 세 개에서 공백을 빼고 42자를 넘는 선지만 줄인다. 뜻과 참·거짓은 바꾸지 않는다. 할 수 있는 일은 필요 없는 말 지우기와 긴 말을 지문에 나온 짧은 말로 바꾸기뿐이다. '
         '까닭을 단 절, 되풀이되는 수식어, 없어도 판정이 달라지지 않는 말부터 지운다. 발문, <보기>, 42자 이하인 선지, 정답 번호는 한 글자도 바꾸지 않는다. 도구를 쓰지 않는다. '
         'JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호}]}\n\n')
def short(a):
    p, i, j = a; cur = json.loads((W/f'w/{p}_{i}_it{j}.json').read_text())['items']
    ok = lambda y: oki(y) and all(x['stem'] == o['stem'] and int(x['ans']) == int(o['ans']) and all(len(sq(k.strip(n))) <= max(44, len(sq(k.strip(m)))) for n, m in zip(x['opts'], o['opts'])) for x, o in zip(y['items'], cur))
    return a, bool(k.ask(W/f'w/{p}_{i}_it{j}s.json', SHORT+'[문항]\n'+json.dumps([dict(stem=x['stem'], view=x.get('view') or '', opts=x['opts'], ans=x['ans']) for x in cur], ensure_ascii=False)+'\n\n[지문]\n'+(W/f'psg/{p}_{i}.txt').read_text(), ok, 'medium', WM))
if c == 'short':
    J = [tuple(x.split(':')) for x in ARGV[2:]]; print('줄이기 실패', [a for a, y in b.run(short, J) if not y]); J = [(p, i, j+'s') for p, i, j in J if (W/f'w/{p}_{i}_it{j}s.json').exists()]
    b.run(g.do, [u for a in J for u in g.units(IS(*a), score=False)])
    for a in J: o = evi(*a); v = g.verdict(o, TH); print(a, '통과' if allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} {o["wp_item"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
if c == 'again':  # 고른 세트를 새로 뽑은 판정으로 다시 잰다(고를 때 쓴 점수에는 운이 섞인다)
    J = [tuple(x.split(':')) for x in ARGV[2:]]; b.run(g.do, [u for a in J for u in g.units(IS(*a), score=True, tag='_c')]); out = {}
    for a in J:
        o1 = evi(*a); o2 = evi(*a, tag='_c'); o2['fact'] = 0; v1, v2 = g.verdict(o1, TH), g.verdict(o2, TH)
        print(a, '첫 판정에서 떨어진 관문', [x for x in v1 if not v1[x]], '| 새 판정에서 떨어진 관문', [x for x in v2 if not v2[x]])
        print(f'   지문 점수 {o1["ps"]}→{o2["ps"]} 꼴 {o1["isty"]}→{o2["isty"]} 닫힘 {o1["closed"]}→{o2["closed"]} 지문주고 {o1["wp"]}→{o2["wp"]} 없이 {o1["wb"]}→{o2["wb"]} 헷갈림 {o1["wdis"]}→{o2["wdis"]} 선지 {o2["olen"]}±{o2["olsd"]} 길이 {o2["n"]} 문장 {o2["sent"]}')
        out[a[0]] = dict(pick=a, first=o1, again=o2, fail_first=[x for x in v1 if not v1[x]], fail_again=[x for x in v2 if not v2[x]]); S = IS(*a)
        (W/f'out/{a[0]}.md').write_text(S['psg']+'\n\n'+''.join(f'{n}. {x["stem"]}\n'+(f'<보기>\n{x["view"]}\n' if x.get('view') else '')+'\n'.join(f'{"①②③④⑤"[m]} {t}' for m, t in enumerate(x['opts']))+f'\n(정답 {x["ans"]})\n\n' for n, x in enumerate(S['items'], 1)))
    (W/'gen90.json').write_text(json.dumps(out, ensure_ascii=False))
NITEM = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 문항 하나를 쓴다. 도구를 쓰지 않는다.
[실제 기출의 선지는 이렇게 만들어진다] 2027학년도 기출 30문항의 선지 150개를 지문과 맞대어 분류한 결과다.
- 참인 선지 열 가운데 여덟은 지문에 그대로 적혀 있지 않다. 넷은 지문의 문장 둘에서 따라 나오지만 지문이 적지 않은 귀결이고, 넷은 지문의 일반 진술을 구체적인 경우에 댄 것이다. 지문의 한 대목을 낱말만 바꿔 옮긴 것은 열에 하나다.
- 거짓인 선지도 열 가운데 여섯은 그런 귀결이나 적용을 틀리게 한 것이다. 지문 문장을 옮기고 한 군데만 바꾼 것은 열에 둘이다.
- 선지가 말하는 것은 절반 이상이 구체적인 사실·사건·행위다. 넷에 하나는 한 인물이나 입장의 판단이다. 입장과 입장 사이의 관계를 평하는 선지는 스물에 하나뿐이다.
- 거짓이 되는 길은 열 가운데 넷이 방향이나 인과를 뒤집은 것, 둘이 정도·범위·조건을 바꾼 것, 하나 반이 지문에 없는 내용을 덧붙인 것, 하나 반이 주체를 바꾼 것이다.
- 선지 하나를 가리는 데 지문 문장 둘이 필요한 경우가 셋 가운데 둘이다.
- 길이는 공백을 빼고 평균 33자이고 한 문항 안에서 20자짜리와 50자짜리가 섞인다.
[쓰는 법]
- 선지마다 먼저 지문 문장 둘을 고른다. 그 둘에서 따라 나오지만 지문에 적히지 않은 귀결, 또는 지문의 일반 진술을 구체적인 경우에 댄 판단을 한 문장으로 적는다. 지문에 없는 문장이 되어야 하고, 지문만으로 참인지 거짓인지 가릴 수 있어야 한다.
- 거짓인 선지는 그 귀결의 방향이나 인과를 뒤집거나, 정도·범위·조건을 바꿔 만든다. 그 자체로는 그럴듯해야 한다.
- 입장들을 견주어 '통한다', '부합한다', '다르다', '공통점이다'라고 평하는 선지는 쓰지 않는다. 지문 문장을 낱말만 바꿔 옮긴 선지는 다섯 가운데 하나까지만.
- 처음부터 짧게 쓴다. 까닭을 덧붙이지 않는다. 다섯 선지의 주어와 어미를 같게 찍어 내지 않는다.
- 답은 하나다. src에 선지마다 기댄 지문 문장의 첫 10자를 적는다. trap에 거짓인 선지마다 어떤 오독을 한 사람이 참으로 보는지 적는다(참이면 빈 문자열).
[이번 문항] %s
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5),"src":["다섯"],"trap":["다섯"]}]}

'''
SLOT = {'a': ['발문은 \'윗글에서 추론한 내용으로 가장 적절한 것은?\'. <보기> 없음. 여러 문단에 걸쳐 묻는다.', '발문은 \'윗글에서 추론한 내용으로 적절하지 않은 것은?\'. <보기> 없음. 여러 문단에 걸쳐 묻는다.', '발문은 \'윗글에 대한 이해로 적절하지 않은 것은?\'. <보기> 없음. 여러 문단에 걸쳐 묻는다.', '발문은 \'윗글의 내용과 일치하는 것은?\'. <보기> 없음. 여러 문단에 걸쳐 묻는다.'],
        'b': ['[표지]의 밑줄 친 대상 하나를 묻는다. 발문은 \'㉠에 대한 설명으로 가장 적절한 것은?\' 꼴. <보기> 없음.', '[표지]의 밑줄 친 대상 하나를 묻는다. 발문은 \'㉠에 대한 이해로 적절하지 않은 것은?\' 꼴. <보기> 없음.', '[표지]의 밑줄 친 대상 둘을 함께 묻는다. 발문은 \'㉠과 ㉡에 대한 설명으로 가장 적절한 것은?\' 꼴. <보기> 없음.'],
        'c': ['<보기> 문항. 지문에 나오지 않는 구체적인 상황을 새로 지어 <보기>에 적는다(가상의 나라 A국·B국에서 벌어진 일, 또는 갑·을·병 세 사람의 처지. 실재 인물과 사건은 쓰지 않는다). <보기>에는 지문의 용어를 쓰지 않고 일어난 일만 150~300자로 적는다. 선지는 지문의 입장이나 구분을 그 상황의 요소에 댄 판단이다. 발문은 \'윗글을 바탕으로 <보기>의 상황을 평가할 때 적절하지 않은 것은?\' 꼴.',
              '<보기> 문항. [떼어 둔 재료]의 사실을 150~300자로 건조하게 적는다(평가나 해석은 넣지 않는다). 선지는 지문의 입장이나 구분을 <보기>의 요소에 댄 판단이다. 발문은 \'윗글을 바탕으로 <보기>를 이해한 것으로 가장 적절한 것은?\' 꼴.',
              '<보기> 문항. 지문에 나오지 않는 구체적인 상황을 새로 지어 <보기>에 적는다(A, B, C 세 경우를 한 줄씩). 선지는 지문의 입장이나 구분으로 A, B, C를 가른 판단이다. 발문은 \'윗글을 바탕으로 <보기>를 설명할 때 적절하지 않은 것은?\' 꼴.']}
def nitems(a):
    p, i, j = a; kd, m, n = j[0], j[1], int(j[2:])
    return a, bool(k.ask(W/f'w/{p}_{i}_nt{j}.json', NITEM % SLOT[kd][(n-1) % len(SLOT[kd])]+ctx(p, i), lambda y: len(y['items']) == 1 and len(y['items'][0]['opts']) == 5 and 1 <= int(y['items'][0]['ans']) <= 5 and (kd != 'c' or y['items'][0]['view']), 'high', DM if m == 'd' else WM))
def pool2(p, i):
    psg = (W/f'psg/{p}_{i}.txt').read_text(); I = [(it[0], psg)+it[2:] for it in pool(p, i)]
    for f in sorted((W/'w').glob(f'{p}_{i}_nt*.json')): x = json.loads(f.read_text())['items'][0]; I.append((f'g90_{p}_{i}_n{f.stem.split("_nt")[1]}_1', psg, x['stem'], x.get('view') or '', [k.strip(o) for o in x['opts']], int(x['ans'])))
    return I
if c == 'nitem':  # 문항을 낱개로 만든다. gen90.py nitem 후보수
    NN = int(ARGV[2]) if len(ARGV) > 2 else 4; T = {p: passers(p, True)[0][1] for p in PAPERS}
    print('쓰기 실패', [a for a, y in b.run(nitems, [(p, T[p], kd+m+str(n)) for p in PAPERS for kd in 'abc' for m in 'dw' for n in range(1, NN+1)]) if not y])
if c == 'pick2':  # 낱개 깔때기: 꼴 → 답이 하나 → 지문 없이 → 세트
    T = {p: passers(p, True)[0][1] for p in PAPERS}; PO = {p: pool2(p, T[p]) for p in PAPERS}; b.run(one, [(it, r) for p in PO for it in PO[p] for r in range(2)])
    sty = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(g.G/f'{it[0]}_i1_{r}.json') for r in range(2)) if y])
    new = [sty(it) for p in PO for it in PO[p] if '_n' in it[0][8:]]; print('새로 만든 낱개 문항', len(new), '꼴 평균', round(st.mean(new), 1) if new else None, '66 이상', sum(x >= 66 for x in new))
    for kd in ('확인', '밑줄', '<보기>'): v = [sty(it) for p in PO for it in PO[p] if '_n' in it[0][8:] and kind(it) == kd]; print('  ', kd, len(v), '평균', round(st.mean(v), 1) if v else None, '최고', max(v) if v else None)
    for p in PAPERS:
        R = {kd: sorted([it for it in PO[p] if kind(it) == kd], key=lambda it: -sty(it))[:8] for kd in ('확인', '밑줄', '<보기>')}
        b.run(g.do, [(('cj', it, r), '') for kd in R for it in R[kd] for r in range(2)]); b.run(bl1, [(it, r) for kd in R for it in R[kd] for r in range(3)])
        def closed(it): V = [k.verdict(it, y['v']) if y else 0 for y in (g.ld(g.G/f'{it[0]}_cj{r}.json') for r in range(2))]; return bool(V[0]) and V[0] == V[1] == it[5]
        hit = lambda it: sum(g.num(y['a']) == it[5] for y in (g.ld(g.G/f'{it[0]}_b1_{r}.json') for r in range(3)) if y)
        for kd in R: R[kd] = sorted([it for it in R[kd] if closed(it)], key=lambda it: (hit(it) == 3, -sty(it))); print(p, kd, '답이 하나인 것', len(R[kd]), [(round(sty(it)), hit(it), round(st.mean(len(sq(o)) for o in it[4])), it[0].split('_', 3)[3]) for it in R[kd]])
        for r in range(3):
            if all(len(R[kd]) > r for kd in R): (W/f'w/{p}_{T[p]}_ity{r+1}.json').write_text(json.dumps(dict(items=[dict(stem=R[kd][r][2], view=R[kd][r][3], opts=R[kd][r][4], ans=R[kd][r][5], src=R[kd][r][0]) for kd in ('확인', '밑줄', '<보기>')]), ensure_ascii=False))
    J = [(p, T[p], f'y{r}') for p in PAPERS for r in (1, 2, 3) if (W/f'w/{p}_{T[p]}_ity{r}.json').exists()]; b.run(g.do, [u for a in J for u in g.units(IS(*a), score=False)])
    for a in J: o = evi(*a); v = g.verdict(o, TH); print(a, '통과' if allpass(v) else '떨어진 관문 '+str([x for x in v if not v[x]]), f'| 닫힘 {o["closed"]} 지문주고 {o["wp"]} 없이 {o["wb"]} 헷갈림 {o["wdis"]} 꼴 {o["isty"]} 선지 {o["olen"]}±{o["olsd"]}')
if c in ('confirm', 'report'):
    out = {}
    for p in PAPERS:
        A = [(p, i, f.stem.split('_it')[1]) for s, i in passers(p, True)[:TOP] for f in sorted((W/'w').glob(f'{p}_{i}_it*.json'))]; A = [a for a in A if g.ld(g.G/f'g90_{a[0]}_{a[1]}_c{a[2]}_is0.json') and allpass(g.verdict(evi(*a), TH))]
        if not A: print(p, '첫 판정을 모두 통과한 세트 없음'); continue
        a = max(A, key=lambda a: (evi(*a)['isty'], evi(*a)['ps'])); S = IS(*a)
        if c == 'confirm': b.run(g.do, g.units(S, score=True, tag='_c'))
        o1 = evi(*a); o2 = evi(*a, tag='_c'); v2 = g.verdict(o2, TH) if o2['ps'] is not None else None
        print(p, a, '첫 판정 통과 | 새 판정', '통과' if v2 and allpass(v2) else ('떨어진 관문 '+str([x for x in v2 if not v2[x]]) if v2 else '아직'), f'| 지문 점수 {o1["ps"]}→{o2["ps"]} 꼴 {o1["isty"]}→{o2["isty"]} 닫힘 {o2["closed"]} 지문주고 {o2["wp"]} 없이 {o2["wb"]} 헷갈림 {o2["wdis"]} 선지 {o2["olen"]} 길이 {o2["n"]}')
        out[p] = dict(pick=a, first=o1, again=o2, ok=bool(v2 and allpass(v2)), all_first=len(A), psg_cands={i: pscore(p, i) for i in cands(p)})
        y = json.loads((W/f'w/{a[0]}_{a[1]}_it{a[2]}.json').read_text())['items']
        (W/f'out/{p}.md').write_text(S['psg']+'\n\n'+''.join(f'{n}. {x["stem"]}\n'+(f'<보기>\n{x["view"]}\n' if x.get('view') else '')+'\n'.join(f'{"①②③④⑤"[m]} {k.strip(t)}' for m, t in enumerate(x['opts']))+f'\n(정답 {x["ans"]})\n\n' for n, x in enumerate(y, 1)))
    (W/'gen90.json').write_text(json.dumps(out, ensure_ascii=False)); print('세 논문 가운데 새 판정까지 모두 통과', sum(v['ok'] for v in out.values()), '/', len(PAPERS))
