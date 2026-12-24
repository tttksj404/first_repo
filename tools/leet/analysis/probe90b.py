"""probe90b: 문항 꼴 판정을 문항 하나씩 따로 돌려, 세 문항 가운데 어느 몫(확인·밑줄·<보기>)에서 실제와 벌어지는지 본다."""
import sys, json, re, statistics as st
import gate90 as g
import base82 as b
import check89 as k
W = b.R/'gen90'
Q = ('다음은 법학적성시험 언어이해의 한 지문에 딸린 문항 하나다. 지문은 주지 않는다. 실제 기출 문항이거나 AI가 기출을 흉내 내어 만든 문항이다. 둘의 비율은 반반이다. '
     '소재가 아니라 발문, <보기>, 선지의 꼴과 말씨를 보고 실제 기출일 확률을 적는다. 도구를 쓰지 않는다. JSON만: {"p":0~100,"why":"한 문장"}\n\n')
def one(a): it, r = a; return a, k.ask(g.G/f'{it[0]}_i1_{r}.json', Q+k.sheet3([it])[3:], lambda y: 0 <= float(y['p']) <= 100)
I = [it for S in g.sets_real() for it in g.tup(S)]
for f in sorted((W/'w').glob('*_it[eufh][12].json')):
    m = re.match(r'(\w+?)_(\w+?)_it(\w+)', f.stem); y = json.loads(f.read_text())['items']
    I += [(f'g90_{m[1]}_{m[2]}_c{m[3]}_{n}', '', x['stem'], x.get('view') or '', [k.strip(o) for o in x['opts']], int(x['ans'])) for n, x in enumerate(y, 1)]
Z = b.run(one, [(it, r) for it in I for r in range(2)]); D = {}
for (it, r), y in Z:
    if y: D.setdefault(it[0], []).append(float(y['p']))
kind = lambda it: '<보기>' if it[3] else '밑줄' if re.search('[㉠-㉭]', it[2]) else '확인'
for src in ('R27', 'g90'):
    for kd in ('확인', '밑줄', '<보기>'):
        v = [st.mean(D[it[0]]) for it in I if it[0].startswith(src) and kind(it) == kd and it[0] in D]; print(src, kd, len(v), '평균', round(st.mean(v), 1) if v else None, '최저', min(v) if v else None, '최고', max(v) if v else None)
top = sorted([(st.mean(D[it[0]]), it[0]) for it in I if it[0].startswith('g90') and it[0] in D], reverse=True); print('우리 가운데 높은 것', top[:5]); print('낮은 것', top[-3:])
