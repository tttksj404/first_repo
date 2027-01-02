"""'만든 문항.json'의 문항마다 응시자 예상 정답률 pr을 적는다. 자가 시험 전체 평균을 4~7%p 낮게 읽으므로(2026 55.8/63.1, 2027 62.2/65.9) 5.5를 더한다. python addp165.py"""
import json, human165 as h, hard152 as H, statistics as st
f = H.E.parent/'만든 문항.json'; L = json.loads(f.read_text()); O, _ = h.rate([dict(x, id=x['id']+'_'+x['src'].split(':')[1]) for x in L])
for x in L:
    for i, v in zip(x['items'], O[x['id']+'_'+x['src'].split(':')[1]]): i['pr'] = int(min(95, max(10, round(v+5.5))))
f.write_text(json.dumps(L, ensure_ascii=False)); print([(x['id'], [i['pr'] for i in x['items']]) for x in L], '평균', st.mean(i['pr'] for x in L for i in x['items']))
