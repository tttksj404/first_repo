"""넣기 전 마지막 검사: 이의 제기 기간의 수험생과 변호사 처지에서 정답을 무너뜨려 본다. python object158.py 폴더 세트id,세트id"""
import json, sys; from concurrent.futures import ThreadPoolExecutor; import item153 as I, hard152 as H, gate156 as G
Q = 'LEET 언어이해의 이의 제기를 심사한다. 먼저 수험생 쪽에서 정답이 틀렸거나 다른 선지도 답이 된다는 가장 센 주장을 문항마다 세우고, 다음에 지문의 문장으로 그 주장이 받아들여질 만한지 판정한다. accept: 받아들여 정답을 고쳐야 하면 true. 말이 조금 모호해도 답이 하나로 정해지면 false. leak: 한 문항의 물음이나 선지가 다른 문항의 정답을 그대로 알려 주면 어디인지, 없으면 빈 글. 도구를 쓰지 않는다. JSON만: {"r":[{"claim":"","accept":false,"why":""}],"leak":""} (세 문항)\n\n[지문]\n'
S = [s for s in G.sets(sys.argv[1]) if any(k in s['id'] for k in sys.argv[2].split(','))]; J = [(s, m) for s in S for m in (I.O6, I.FA, I.S6)]
with ThreadPoolExecutor(6) as e:
    for (s, m), z in zip(J, e.map(lambda j: H.call(Q+j[0]['psg'][0]+'\n\n'+'\n\n'.join(f'[{i["no"]}] '+I.text(i) for i in j[0]['items']), j[1], G.W/f'{j[0]["id"]}_obj_{j[1][7:9]}.json', lambda z: len(z['r']) == 3, 'high', 580), J)): print('\n', s['id'], m[7:], '새는 곳:', z['leak'], *[f'\n  {n} {r["accept"]} | {r["claim"][:150]} | {r["why"][:150]}' for n, r in enumerate(z['r'], 1)])
