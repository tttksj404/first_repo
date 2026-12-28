"""item139의 문항에서 지문 없이 풀리는 까닭을 찾아 고친다. 찾는 모델(sonnet-5-6)과 재는 모델(opus-5-5, fable)을 가른다. python item140.py 새논문폴더 평일재료폴더"""
import sys, json, random, statistics as st
A = sys.argv[:]; sys.argv = A[:3]+['10']; import item139 as I; from item139 import *
def guess(h, items, m, tag):
    q = '지문을 잃어버린 시험 문항이다. 상식, 말투, 선지끼리의 관계만으로 답을 고르고, 무엇 때문에 그 답이 티가 났는지 적는다. 도구를 쓰지 않는다. JSON만: {"r":[{"ans":1,"why":""}]} (문항 셋)\n\n'+'\n\n'.join(show(i, False) for i in items)
    return k.ask(W/f'{h}_g{tag}_{m}.json', q, lambda v: len(v['r']) == len(items) or 1/0, 'medium', m)
def run(z):
    h = z['id']; it = z['items']; hist = [it]
    for r in range(3):
        g = guess(h, it, q1.SO, r)
        if not g: break
        hit = [e['ans'] == i['ans'] for e, i in zip(g['r'], it)]
        if not any(hit): break
        n = k.ask(W/f'{h}_fx{r}.json', f'''지문 없이도 풀리는 문항을 고친다. 지문을 읽은 사람에게는 답이 하나로 정해지고, 지문을 못 본 사람에게는 다섯 선지가 비슷하게 그럴듯해야 한다.
- 오답도 이 분야에서 흔히 참일 법한 말로 쓴다. 지문이 상식과 다르게 말한 대목을 정답의 근거로 삼는다.
- 정답만 조심스럽거나 자세하거나 길면 안 된다. 오답끼리 한 방향으로 몰리면 안 된다.
- 〈보기〉가 답을 스스로 알려 주면 〈보기〉를 고친다. 걸리지 않은 문항은 그대로 둔다.
갈래: {TR}. 도구를 쓰지 않는다. JSON만: {{"items":[{{"no":1,"stem":"","opt":["","","","",""],"ans":1,"trap":["","","","",""],"p":[0,0,0,0,0],"why":["","","","",""]}}]}} (셋 모두)\n\n{Q.num(z["t"])}\n\n'''+'\n\n'.join(show(i) for i in it)+'\n\n[지문 없이 맞힌 문항과 까닭]\n'+'\n'.join(f'문항 {j+1}: {e["why"]}' for j, (e, y) in enumerate(zip(g['r'], hit)) if y), lambda v: ok(v) or 1/0, 'high', q1.O6)
        if not n: break
        it = n['items']; hist.append(it)
    return dict(z, id=h+'f', items=it, n=len(hist)-1)
if __name__ == '__main__':
    M = json.loads((P/'made.json').read_text()); O2 = {z['id']: z for z in O}; D = I.R; D.sample([y for y in Q.N.notes() if y['id'].startswith('일별')], 10); C = [dict(id='real'+z['id'], t='\n\n'.join(z['psg']), items=z['items'], src='기출') for z in D.sample(O, 20)[10:]]
    with T(20) as e:
        F = list(e.map(run, M)); S3 = [('처음', M), ('고친 뒤', F), ('기출', C)]
        for nm, G in S3:
            g = [x for m in (q1.O5, q1.FA) for x in e.map(lambda z: (lambda r: [a['ans'] == i['ans'] for a, i in zip(r['r'], z['items'])] if r else [])(guess(z['id'], z['items'], m, 'end')), G)]; c = [x for x in e.map(lambda z: check(z['id'], z['t'], z['items'], q1.O5), G) if x]; rl = [p for x in e.map(lambda z: real(z, q1.FA), G) for p in x]
            f = lambda L: round(sum(L)/max(1, len(L)), 2); print(nm, '글 없이 맞힘', f([y for x in g for y in x]), '| 글 보고 맞힘', f([y for x in c for y in x['right']]), '| 흠 있는 문항', f([bool(y) for x in c for y in x['kinds']]), '| 실제일 확률', round(st.mean(rl)), flush=True)
    (P/'fixed.json').write_text(json.dumps(F, ensure_ascii=False))
