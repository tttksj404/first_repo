"""make89: 논문만 보고 설계도(지문+문항)를 먼저 만든 뒤 옮겨 고치기로 지문을 쓰고 문항을 붙인다. make89.py run|report
무엇을 왜 바꾸는지는 docs/leet/STUDY89.md, 기준은 docs/leet/experiments/make89_PREREG.md"""
import sys, os, re, json, statistics as st
from pathlib import Path
c = sys.argv[1] if len(sys.argv) > 1 else 'report'; sys.argv = [sys.argv[0], 'x', '9']; sys.path.insert(0, str(Path(__file__).resolve().parent))
import base82 as b
from base82 import lab
W = b.R/'make89'; [(W/d).mkdir(parents=True, exist_ok=True) for d in ('w', 'psg', 'score', 'solve')]; S9 = b.R/'study89'
PAPERS = {'def': ('FI001992173', 'R2017_33-35'), 'gov': ('FI002282365', 'R2026_28-30'), 'lef': ('FI002088647', 'R2021_13-15')}
OLD = {'def': [25, 33, 61], 'gov': [38, 52, 67], 'lef': [77, 60, 70]}  # compare84 예전 방식, 같은 논문
MEMO = {'def': 78.2, 'gov': 63.9, 'lef': 93.0}  # edit87·88: 기출에서 뽑은 메모 + 옮겨 고치기
DM = 'claude-fable-5-2'; WM = 'claude-opus-5-5'; K = 4; JOBS = [(p, i) for p in PAPERS for i in (1, 2, 3)]; z = lambda t: len(b.sq(t))
P = eval(re.search(r"^P = ('.*')$", (Path(__file__).resolve().parent/'solo83.py').read_text(), re.M)[1])
def full(p):
    s = (b.R/f'orig52/full/{PAPERS[p][0]}.txt').read_text(errors='ignore'); i = [m.start() for m in re.finditer(r'참\s*고\s*문\s*헌|<\s*국문\s*초록|\[국문초록|ABSTRACT|Abstract', s) if m.start() > len(s)*.6]
    return re.sub(r'[ \t]+', ' ', s[:i[0]] if i else s)
def sect(f, a, e): t = (S9/f).read_text(); i = t.index('\n'+a); return t[i:t.index('\n'+e, i+1)].strip()
P1, P2 = 'P1_pairs.md', 'P2_pairs.md'; ROM = (P1, '# 2. R2019', '# 3. R2020'); GRAM = (P1, '# 3. R2020', '# 4. R2021'); EQ = (P1, '# 4. R2021', '# 5. 네 세트'); KEN = (P2, '## 3. R2027', '## 4. 세 세트')
EX = {'def': [GRAM, ROM], 'gov': [ROM, KEN], 'lef': [EQ, GRAM]}  # 본보기는 다른 세트의 대조 분석만 쓴다
RULES = '''[출제위원이 논문으로 하는 일] 원본 논문과 실제 기출 일곱 세트를 문장 단위로 견주어 확인한 것이다.
1. 뼈대: 논문 전체를 줄이지 않는다. 견줄 수 있는 입장·단계·사례가 서넛 있는 한 장이나 한 절을 뼈대로 삼고 다른 곳에서는 필요한 문장만 가져온다. 선행연구, 저자의 결론과 제안, 저자의 재비판, 같은 입장을 받치는 겹치는 사례, 학설이 갈리는 대목, 민감한 세부는 버린다. 입장마다 사례는 하나만 남긴다.
2. 표: 견줄 대상 둘에서 넷과 견줄 항목 둘에서 넷을 정한다. 대상마다 같은 항목이 채워져야 비교 문항이 나온다. 비교를 흐리는 사실은 논문에 있어도 뺀다.
3. 떼어 두기: 뼈대 옆에 있는 사례·인물·판결 하나를 지문에서 빼 두었다가 셋째 문항의 <보기>로 쓴다. 같은 원리의 사례가 둘이면 하나만 지문에 둔다. 마땅한 것이 없으면 <보기> 없이 두 대상의 교차 비교나 밑줄 친 대상의 까닭 추론으로 낸다.
4. 선지로 돌릴 판단: 저자가 내린 해석, 종합 판단, 스스로 묻고 답한 대목의 답을 셋에서 다섯 고른다. 이것은 지문에 쓰지 않는다. 지문에는 전제와 사실만 두고 결론은 선지에서 수험생이 내리게 한다.
5. 보탬: 논문에 없는 문장을 넷까지 보탤 수 있다. 까닭은 넷 가운데 하나여야 한다. 표의 빈 칸 채우기, <보기>를 풀 도구 주기, 오답을 확실히 틀리게 할 한 문장, 논증의 빈 고리 메우기. 확실한 사실만 보탠다. 연도·판결·조문이 확실하지 않으면 보태지 않는다.
6. 말의 주인과 용어: 저자의 논평은 판결·인물·'비판이 있다'의 말로 돌린다. 견해마다 주인은 하나다. 논문이 섞어 쓴 말은 하나로 정하고, 이름 없는 단계에는 이름을 지어 주며, 은유는 둘로 가를 수 있는 말로 푼다.
7. 문단 메모: 넷에서 여섯 문단. 문단마다 메모 넷에서 여덟. 메모는 뜻만 짧게 적고 논문 문장을 옮기지 않는다. 끝 문단은 맺음말이 아니라 마지막으로 다룬 입장·비판·사례에서 끝난다. 한 줄짜리 문단을 만들지 않는다.
8. 문항 셋: 첫 문항은 여러 문단에 걸친 확인, 둘째는 밑줄 친 대상·인물·개념 하나를 겨냥, 셋째는 떼어 둔 사례에 적용하거나 두 대상을 교차 비교한다. 뒤 문항은 앞 문항이 쓰지 않은 메모를 쓴다. 참인 선지는 되도록 메모 둘 이상을 묶어야 나오게 한다. 거짓인 선지는 지문의 낱말로 지문에 없는 관계를 만든다(주체 바꾸기, 시기 옮기기, 일부를 전부로, 이유 바꾸기, 공통점을 차이점으로, 조건 둘 가운데 하나만으로 된다고 하기, 가능을 단정으로, 맞는 앞절에 틀린 뒷절). 이론 글은 메모의 아홉 할, 역사 글은 일곱 할이 어느 선지엔가 쓰여야 한다.
9. 전공 지식 없이 지문만으로 풀려야 한다. 지문 없이 상식으로 풀리는 선지는 만들지 않는다.'''
FORM = '''JSON만 낸다:
{"axis":"지문이 따라가는 물음 한 문장(저자의 물음이 아니어도 된다)","spine":"뼈대로 삼은 장·절과 까닭","drop":["버린 것"],
"grid":{"rows":["견줄 대상"],"cols":["견줄 항목"]},
"held":{"what":"떼어 둔 사례 또는 '없음'","material":"<보기>에 쓸 재료를 사실만 서너 문장으로"},
"moved":["지문에 쓰지 않고 선지로 돌릴 판단"],
"add":[{"t":"보탤 내용","why":"까닭"}],
"terms":["쓸 용어: 뜻 또는 통일한 말"],
"marks":[{"mark":"㉠","on":"밑줄 칠 대상"}],
"paras":[[{"id":"1-1","m":"메모","src":"논문 또는 보탬"}]],
"items":[{"type":"문항의 몫","stem":"발문","opts":[{"ok":true,"plan":"선지가 말할 것","basis":["2-1","5-3"],"how":"만드는 법"}]}]}
items는 셋, opts는 다섯씩. '적절하지 않은 것'을 묻는 문항은 거짓인 선지가 하나, '적절한 것'을 묻는 문항은 참인 선지가 하나다.'''
HEAD = '너는 LEET 언어이해 출제위원이다. 아래 메모의 내용으로 지문을 쓴다. [논문]은 메모의 내용이 나온 원문이다. 메모의 내용을 모두 담고 더하지 않는다. 메모의 차례와 문단을 지킨다. 공백 빼고 %d자 안팎. 도구를 쓰지 않는다. 기억하는 글이 있어도 가져오지 않는다.\n'
EDIT = ('- 문장을 새로 짓지 않는다. 메모마다 그 내용이 나온 논문 문장을 찾아 그 문장에서 출발한다.\n- 할 수 있는 일은 넷뿐이다: 필요 없는 말 지우기, 이웃한 문장 합치기, 용어를 하나로 맞추기, 문장 끝과 이음말을 글에 맞게 고치기. 논문의 낱말과 말차례는 되도록 그대로 둔다.\n'
        '- 매끄럽게 다듬거나 문장 길이와 꼴을 고르게 맞추지 않는다. 논문 문장이 투박하면 투박한 대로 둔다.\n- src가 보탬인 메모만 새로 쓴다.\n- 각주 번호와 인용 표시, 뜻을 아는 데 필요 없는 한자·원어 병기, 조항 번호와 액수는 지운다.\n'
        '- 논문 저자의 논평은 [용어와 주인]에 정한 주인의 말로 적는다. [쓰지 않을 판단]은 지문에 적지 않는다.\n- [표지]의 대상이 처음 나오는 자리에 그 기호를 붙인다.\n')
ITEM = ('너는 LEET 언어이해 출제위원이다. 아래 지문에 딸린 세 문항을 [문항 계획]대로 쓴다. 도구를 쓰지 않는다.\n- 선지는 지문의 문장을 그대로 옮기지 않는다. 참인 선지는 낱말을 바꾸고 관계를 지킨다. 거짓인 선지는 지문의 낱말을 쓰되 관계 하나만 바꾼다.\n'
        '- 선지에 까닭을 달지 않는다. 다섯 선지의 길이를 일부러 고르게 맞추지 않고, 정답이 길이나 말투로 드러나지 않게 한다.\n- 지문만으로 참과 거짓이 갈려야 한다. 답이 둘이 되거나 없으면 안 된다. 계획이 지문과 어긋나면 지문에 맞춰 고친다.\n'
        '- <보기>가 필요한 문항은 [떼어 둔 재료]로 <보기>를 쓴다. 필요 없으면 view를 비운다.\nJSON만: {"items":[{"stem":"발문","view":"<보기> 본문 또는 빈 문자열","opts":["선지 다섯"],"ans":정답 번호(1~5)}]}\n\n')
SOLVE = '다음은 법학적성시험 언어이해 지문과 문항이다. 지문만을 근거로 푼다. 도구를 쓰지 않는다. JSON만: {"a":[답 셋],"doubt":["답이 둘 이상이거나 없어 보이는 문항이 있으면 번호와 까닭, 없으면 빈 배열"]}\n\n'
BLIND = '다음은 법학적성시험 언어이해 문항이다. 지문은 주지 않는다. 문항과 선지만 보고 가장 그럴듯한 답을 고른다. 도구를 쓰지 않는다. JSON만: {"a":[답 셋]}\n\n'
def ask(f, q, ok, m, eff='high'):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        try: y = lab.extract_obj(lab.run_coder(q, m, lite=True, effort=eff, once=True)); assert ok(y); f.write_text(json.dumps(y, ensure_ascii=False)); return y
        except Exception as e: print('다시', f.name, type(e).__name__, flush=True)
def okd(y): return len(y['paras']) >= 4 and min(len(x) for x in y['paras']) >= 2 and len(y['items']) == 3 and all(len(i['opts']) == 5 for i in y['items']) and y['moved']
def design(a):
    p, i = a; ex = ''.join(f'\n<본보기 {n}>\n{sect(*x)}\n</본보기 {n}>' for n, x in enumerate(EX[p], 1))
    q = ('너는 LEET 언어이해 출제위원이다. 아래 논문 한 편으로 지문 하나와 문항 셋을 낼 설계도를 만든다. 지문은 아직 쓰지 않는다. 도구를 쓰지 않는다. 이 논문으로 낸 실제 시험 문제를 기억하더라도 떠올려 쓰지 않는다.\n\n'+RULES
         + '\n\n[본보기] 다른 논문 두 편이 실제 기출이 된 과정을 분석한 것이다. 내용이 아니라 일하는 방식을 본다.'+ex+'\n\n[설계도 형식]\n'+FORM+'\n\n[논문]\n'+full(p))
    return p, i, bool(ask(W/f'w/{p}_{i}_design.json', q, okd, DM))
def write(a):
    p, i = a; D = json.loads((W/f'w/{p}_{i}_design.json').read_text())
    q = (HEAD % z(b.T(PAPERS[p][1]))+EDIT+'JSON만: {"passage":"문단은 \\n\\n"}\n\n[메모]\n'+json.dumps(D['paras'], ensure_ascii=False)+'\n\n[용어와 주인]\n'+json.dumps(D.get('terms', []), ensure_ascii=False)
         + '\n\n[쓰지 않을 판단]\n'+json.dumps(D['moved'], ensure_ascii=False)+'\n\n[표지]\n'+json.dumps(D.get('marks', []), ensure_ascii=False)+'\n\n[논문]\n'+full(p))
    y = ask(W/f'w/{p}_{i}_psg.json', q, lambda y: z(y['passage']) >= 900, WM)
    if y: (W/f'psg/{p}_{i}.txt').write_text(y['passage'].strip())
    return p, i, bool(y)
def oki(y): return len(y['items']) == 3 and all(len(i['opts']) == 5 and 1 <= int(i['ans']) <= 5 for i in y['items'])
def items(a):
    p, i = a; D = json.loads((W/f'w/{p}_{i}_design.json').read_text())
    q = ITEM+'[지문]\n'+(W/f'psg/{p}_{i}.txt').read_text()+'\n\n[문항 계획]\n'+json.dumps(D['items'], ensure_ascii=False)+'\n\n[메모 번호와 내용]\n'+json.dumps(D['paras'], ensure_ascii=False)+'\n\n[떼어 둔 재료]\n'+json.dumps(D.get('held', {}), ensure_ascii=False)
    return p, i, bool(ask(W/f'w/{p}_{i}_items.json', q, oki, DM))
def sheet(p, i, psg=True):
    I = json.loads((W/f'w/{p}_{i}_items.json').read_text())['items']; t = ('[지문]\n'+(W/f'psg/{p}_{i}.txt').read_text()+'\n\n') if psg else ''
    for n, x in enumerate(I, 1): t += f'{n}. {x["stem"]}\n'+(f'<보기>\n{x["view"]}\n' if x.get('view') else '')+'\n'.join(f'{"①②③④⑤"[k]} '+re.sub(r'^[①-⑤]\s*', '', o) for k, o in enumerate(x['opts']))+'\n\n'
    return t, [int(x['ans']) for x in I]
oka = lambda y: len(y['a']) == 3 and all(1 <= int(v) <= 5 for v in y['a'])
def solve(a): p, i, r = a; return a, ask(W/f'solve/{p}_{i}_s{r}.json', SOLVE+sheet(p, i)[0], oka, b.J, 'medium')
def blind(a): p, i, r = a; return a, ask(W/f'solve/{p}_{i}_b{r}.json', BLIND+sheet(p, i, False)[0], oka, b.J, 'medium')
def cover(t, s, n=12):
    t, s = b.sq(t), b.sq(s); hit = [0]*len(t); best = 0; i = 0
    while i < len(t):
        L = 0
        while i+L < len(t) and t[i:i+L+1] in s: L += 1
        best = max(best, L)
        if L >= n: hit[i:i+L] = [1]*L; i += L
        else: i += 1
    return sum(hit)/max(1, len(t)), best
N = lambda p, i: f'm89_{p}_{i}'
def report():
    S = {}; rows = []; tot = [0, 0, 0, 0]
    for p, i in JOBS:
        v = [float(json.loads(f.read_text())['p']) for f in (W/f'score/{N(p, i)}_{k}.json' for k in range(K)) if f.exists()]
        if v: S[(p, i)] = st.mean(v)
    for p in PAPERS:
        g = [S[(p, i)] for i in (1, 2, 3) if (p, i) in S]; pt = full(p); rt = b.T(PAPERS[p][1]); print(f'## {p}: 새 방식 {[round(x) for x in g]} 평균 {st.mean(g):.1f} | 예전 방식 {OLD[p]} {st.mean(OLD[p]):.1f} | 기출 메모+옮겨 {MEMO[p]}'); rows.append((p, st.mean(g), st.mean(OLD[p])))
        for i in (1, 2, 3):
            f = W/f'psg/{p}_{i}.txt'
            if not f.exists() or not (W/f'w/{p}_{i}_items.json').exists(): continue
            t = f.read_text(); key = sheet(p, i)[1]; A = [json.loads(g.read_text())['a'] for g in sorted((W/'solve').glob(f'{p}_{i}_s*.json'))]; B = [json.loads(g.read_text())['a'] for g in sorted((W/'solve').glob(f'{p}_{i}_b*.json'))]
            full3 = sum(all(int(a[n]) == key[n] for a in A) for n in range(3)); bl = sum(int(a[n]) == key[n] for a in B for n in range(3)); tot[0] += full3; tot[1] += 3; tot[2] += bl; tot[3] += 3*len(B)
            D = json.loads((W/f'w/{p}_{i}_design.json').read_text()); ids = {m['id'] for x in D['paras'] for m in x}; usedm = {u for it in D['items'] for o in it['opts'] for u in o.get('basis', [])}
            print(f'  {i}: 점수 {S.get((p, i), float("nan")):.0f} | {z(t)}자 | 논문과 겹침 {100*cover(t, pt)[0]:.0f}% | 실제 기출과 겹침 {100*cover(t, rt)[0]:.0f}% 최장 {cover(t, rt)[1]}자 | 정답 {key} 풀이 {A} 셋 다 맞힌 문항 {full3}/3 | 지문 없이 {bl}/{3*len(B)} | 선지에 쓰인 메모 {len(ids & usedm)}/{len(ids)} | 떼어 둠: {str(D["held"].get("what"))[:40]}')
    M = st.mean(S.values()); up = sum(a > o for _, a, o in rows)
    print(f'전체 평균 {M:.1f} (예전 방식 53.6, 합격선 69, 2027 실제 83.2) | 69 이상 {sum(x >= 69 for x in S.values())}/{len(S)}편 | 예전 방식보다 높은 논문 {up}/3')
    print(f'문항: 풀이자 셋이 모두 정답과 같은 문항 {tot[0]}/{tot[1]} | 지문 없이 맞힌 비율 {tot[2]}/{tot[3]}')
    print('판정:', '된다' if M >= 69 and up == 3 else '나아졌다' if M >= 63.6 and up >= 2 else '안 됐다'); json.dump({N(*k): v for k, v in S.items()}, open(W/'make89.json', 'w'), ensure_ascii=False)
if c == 'run':
    print('설계 실패', [a[:2] for a in b.run(design, JOBS) if not a[2]]); J2 = [j for j in JOBS if (W/f'w/{j[0]}_{j[1]}_design.json').exists()]
    print('쓰기 실패', [a[:2] for a in b.run(write, J2) if not a[2]]); J3 = [j for j in J2 if (W/f'psg/{j[0]}_{j[1]}.txt').exists()]
    print('문항 실패', [a[:2] for a in b.run(items, J3) if not a[2]]); dd = {N(p, i): W/f'psg/{p}_{i}.txt' for p, i in J3}; o = b.raw
    b.raw = lambda n: o(n) if n not in dd else '\n'.join(' '.join(x.split()) for x in re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', dd[n].read_text()).translate(str.maketrans('“”‘’', '""\'\'')).split('\n') if x.strip())
    print('손질 실패', [n for n, i in b.run(b.norm, list(dd)) if i is None]); S = [n for n in dd if (b.W/f'norm/{n}.txt').exists()]
    Z = b.run(lambda a: (a, b.call(W/f'score/{a[0]}_{a[1]}.json', P+b.T(a[0]), b.J, lambda y: 0 <= float(y['p']) <= 100)), [(n, k) for n in S for k in range(K)]); print('채점 빠짐', [a for a, y in Z if not y])
    J4 = [j for j in J3 if (W/f'w/{j[0]}_{j[1]}_items.json').exists()]; print('풀이 빠짐', [a for a, y in b.run(solve, [(p, i, r) for p, i in J4 for r in range(3)])+b.run(blind, [(p, i, r) for p, i in J4 for r in range(3)]) if not y])
report()
