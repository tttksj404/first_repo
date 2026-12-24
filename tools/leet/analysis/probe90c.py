"""probe90c: 문항 꼴 잣대가 2027 밖의 실제 기출에서도 높게 나오는지 본다. 낮게 나오면 이 잣대는 2027 자료의 겉(옮겨 적은 꼴)에 맞춰진 것이라 관문으로 쓸 수 없다."""
import sys, re, json, ast, statistics as st
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
I = []
for n, v in sorted(b.L.items()):
    if len(v['items']) != 3 or not (2022 <= v['year'] <= 2026 or n in ('R2017_33-35', 'R2026_28-30')): continue
    for m, i in enumerate(v['items'], 1):
        ch = ast.literal_eval(i['ch']) if isinstance(i['ch'], str) else i['ch']; stem = re.sub(r'\s+([?.,])', r'\1', i['stem']).strip()
        if len(ch) == 5 and not re.search(r'[<>‘’]\s*$|< >|보기 ', stem) and all(len(c) > 8 for c in ch): I.append((f'{n}_{m}', '', stem, i.get('box') or '', ch, 1))
I = [it for it in I if not it[3]][:60]; Z = b.run(G9.one, [(it, r) for it in I for r in range(2)]); D = {}
for (it, r), y in Z:
    if y: D.setdefault(it[0], []).append(float(y['p']))
by = {}
for it in I: by.setdefault(it[0][1:5], []).append(st.mean(D[it[0]]))
print('다른 해 실제 문항(<보기> 없는 것)', len(I), '평균', round(st.mean(st.mean(v) for v in D.values()), 1), '| 해마다', {y: (len(v), round(st.mean(v))) for y, v in sorted(by.items())})
print('우리 논문의 실제 기출 문항', {n: [round(st.mean(D[it[0]])) for it in I if it[0].startswith(n)] for n in ('R2017_33-35', 'R2026_28-30')})
print('40 미만인 실제 문항 수', sum(st.mean(v) < 40 for v in D.values()), '/ 66 이상', sum(st.mean(v) >= 66 for v in D.values()))
