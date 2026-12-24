"""bank93: 끌어낸 명제 은행을 먼저 만들고 거기서 선지를 뽑는다. bank93.py real|ours
근거: pair92(같은 지문 위 실제 문항과 우리 문항을 맞댐, 심판이 27번 모두 실제를 맞힘)에서 일관되게 나온 차이.
- 실제 선지는 떨어진 대목들을 이어야 나오는 새 명제다. 우리 선지는 지문 문장 하나를 옮기거나 방향만 뒤집은 것이었다.
- 실제 오답은 논지를 오해한 사람이 내릴 결론이다. 대상을 이름 대신 풀어 쓴 말로 가리켜, 지문에서 그 대상을 먼저 찾게 한다.
- 실제 <보기>는 지문에 없는 새 틀(가정이 붙은 가상 상황, 그림)을 주고 선지들이 그 틀 위에서 서로 맞물린다. 우리 <보기>는 지문의 사례를 이름만 바꿔 옮긴 것이었다.
real: 실제 2027 지문 셋 위에서 시험(pair92의 바탕값 27.8과 견준다). ours: gen90에서 고른 우리 지문에 적용."""
import sys, re, json, statistics as st
c = sys.argv[1] if len(sys.argv) > 1 else 'real'
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
D = b.R/'bank93'; D.mkdir(exist_ok=True); RS = {int(S['name'][4:6]): S for S in g.sets_real()}
BANK = '''너는 LEET 언어이해 출제위원이다. 아래 지문으로 문항을 내기 전에 '끌어낸 명제' 열다섯 개를 만든다. 도구를 쓰지 않는다.
- 명제마다 지문의 서로 떨어진 대목 둘 이상을 이어야 나오고, 지문에는 그대로 적혀 있지 않아야 한다. 지문 문장 하나를 다른 말로 옮기거나 뒤집은 것은 명제가 아니다.
- 종류를 섞는다: (가) 두 대목을 이으면 나오는 인과나 조건의 귀결 (나) 지문이 직접 견주지 않은 두 대상에 대해 지문의 사실에서 확정되는 같은 점이나 다른 점 (다) 지문의 한 구분이나 원리를 지문 속 다른 사례에 대면 어떻게 되는가 (라) 지문의 조건 하나가 달라지면 어떻게 되는가
- s: 참인 명제. 구체적인 말로, 공백을 빼고 25~45자. 평하는 말('통한다', '부합한다', '의의가 있다')을 쓰지 않는다.
- from: 기댄 대목들의 첫 10자.
- mis: 그 대목들을 잘못 읽은 사람이 내릴 틀린 결론. 그 자체로는 그럴듯하고, 지문의 한 문장만 봐서는 틀린 줄 모르며, 대목들을 이어야 틀린 줄 안다. 방향만 뒤집거나 '모두', '만' 같은 말을 넣어 만든 것은 안 된다.
- how: 어떤 오독인지 한 줄.
- 명제 가운데 다섯은 대상을 이름으로 부르지 않고 지문 내용으로 풀어 쓴 말로 가리킨다. 읽는 사람이 지문에서 그 대상이 무엇인지 먼저 찾아야 한다.
JSON만: {"bank":[{"s":"","from":["",""],"mis":"","how":""}]}

[지문]
'''
PICK = '''너는 LEET 언어이해 출제위원이다. 아래 지문과 [명제 은행]으로 문항 하나를 짠다. 도구를 쓰지 않는다.
- 선지 다섯은 은행에서 고른다. 참인 선지는 s를, 거짓인 선지는 mis를 쓴다. 문장은 은행의 것을 그대로 쓰되 발문에 맞게 끝만 고칠 수 있다. 새로 짓지 않는다.
- 다섯 선지가 지문의 서로 다른 대목을 다루게 고른다. 길이를 일부러 맞추지 않는다.
- %s
- 답은 하나다. 고른 선지가 지문만으로 참·거짓이 분명히 갈리는지 다시 확인하고, 흐린 것은 다른 명제로 바꾼다.
JSON만: {"items":[{"stem":"발문","view":"","opts":["선지 다섯"],"ans":정답 번호(1~5)}]}

'''
PSLOT = ["발문은 '윗글에서 추론한 내용으로 가장 적절한 것은?'. 참인 선지 하나, 거짓인 선지 넷.", "발문은 '윗글에서 추론한 내용으로 적절하지 않은 것은?'. 참인 선지 넷, 거짓인 선지 하나.", "발문은 '윗글에 대한 이해로 적절하지 않은 것은?'. 참인 선지 넷, 거짓인 선지 하나."]
VIEW = '''너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 <보기> 문항 하나를 쓴다. 도구를 쓰지 않는다.
실제 기출의 <보기>는 지문의 사례를 이름만 바꿔 옮긴 것이 아니다. 지문에 없는 새 틀을 주고, 지문의 구분이나 원리를 그 틀 위에 스스로 옮겨야 풀리게 한다.
- <보기>에 지문에 없는 가상의 경우를 셋에서 다섯 놓는다(A~E, 또는 X국의 정당·기관·사람들). 경우마다 지문의 기준 둘 이상에 걸리는 특징을 한 줄씩 준다. 지문의 원리를 겹쳐 대면 경우들 사이에 서열이나 갈래가 생기도록 가정 하나를 덧붙인다(예: 요인들의 영향 크기는 같다, 다른 조건은 같다).
- <보기>는 사실과 가정만 적는다. 지문의 용어로 판정을 미리 말하지 않는다. <보기>만 읽어서는 어떤 선지도 가릴 수 없어야 한다.
- 선지는 경우와 경우를 견주거나(가장 큰 것, 같은 것, 차이) 한 경우에 지문의 원리 둘을 겹쳐 댄 판단이다. 다섯 선지가 같은 틀을 함께 쓰며 서로 맞물린다. 지문 문장 하나를 사례에 붙인 확인용 선지는 하나까지만.
- 거짓인 선지는 지문의 원리 하나만 대고 다른 하나를 빠뜨린 사람이 내릴 결론으로 만든다.
- 발문은 '윗글을 바탕으로 <보기>의 상황을 추론할 때 적절하지 않은 것은?' 또는 '윗글을 바탕으로 <보기>를 이해할 때 가장 적절한 것은?'. 답은 하나다.
JSON만: {"items":[{"stem":"발문","view":"<보기> 본문","opts":["선지 다섯"],"ans":정답 번호(1~5),"key":"틀에서 경우들이 어떻게 갈리는지 풀이 한두 줄"}]}

[지문]
'''
ok1 = lambda y: len(y['items']) == 1 and len(y['items'][0]['opts']) == 5 and 1 <= int(y['items'][0]['ans']) <= 5
def bank(a): nm, psg, m = a; return a, k.ask(D/f'{nm}_bank{m}.json', BANK+psg, lambda y: len(y['bank']) >= 12, 'high', G9.DM if m == 'd' else G9.WM)
def pick(a):
    nm, psg, m, n, extra = a; B = json.loads((D/f'{nm}_bank{m}.json').read_text())['bank']
    return a, k.ask(D/f'{nm}_q{m}{n}.json', PICK % (PSLOT[n % 3] if not extra else extra)+'[명제 은행]\n'+json.dumps(B, ensure_ascii=False)+'\n\n[지문]\n'+psg, ok1, 'high', G9.DM if m == 'd' else G9.WM)
def view(a): nm, psg, m, n = a; return a, k.ask(D/f'{nm}_v{m}{n}.json', VIEW+psg, lambda y: ok1(y) and y['items'][0]['view'], 'high', G9.DM if m == 'd' else G9.WM)
def items(nm, psg):
    I = []
    for f in sorted(D.glob(f'{nm}_[qv]*.json')): x = json.loads(f.read_text())['items'][0]; I.append((f'b93_{f.stem}', psg, x['stem'], x.get('view') or '', [k.strip(o) for o in x['opts']], int(x['ans'])))
    return I
sty = lambda it: (lambda v: st.mean(v) if v else 0)([float(y['p']) for y in (g.ld(g.G/f'{it[0]}_i1_{r}.json') for r in range(2)) if y])
def run(P, NQ=3, NV=2):
    b.run(bank, [(nm, psg, m) for nm, psg in P for m in 'dw']); J = [(nm, psg, m, n, '') for nm, psg in P for m in 'dw' for n in range(NQ) if (D/f'{nm}_bank{m}.json').exists()]
    print('은행에서 뽑기 실패', [a[0] for a, y in b.run(pick, J) if not y], '<보기> 쓰기 실패', [a[0] for a, y in b.run(view, [(nm, psg, m, n) for nm, psg in P for m in 'dw' for n in range(NV)]) if not y])
    I = [it for nm, psg in P for it in items(nm, psg)]; b.run(G9.one, [((it[0], '')+it[2:], r) for it in I for r in range(2)])
    for nm, psg in P: print(nm, '확인·추론', sorted([round(sty(it)) for it in items(nm, psg) if not it[3]], reverse=True), '<보기>', sorted([round(sty(it)) for it in items(nm, psg) if it[3]], reverse=True))
    q = [sty(it) for it in I if not it[3]]; v = [sty(it) for it in I if it[3]]; print('확인·추론', len(q), '평균', round(st.mean(q), 1), '66 이상', sum(x >= 66 for x in q), '| <보기>', len(v), '평균', round(st.mean(v), 1), '66 이상', sum(x >= 66 for x in v))
if c == 'real': run([(f's{n}', RS[n]['psg']) for n in (2, 3, 10)])
if c == 'ours': run([(p, (G9.W/f'psg/{p}_{G9.passers(p, True)[0][1]}.txt').read_text()) for p in G9.PAPERS], NQ=4, NV=3)
