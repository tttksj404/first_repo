"""일별 지문에 다섯 선지를 붙일 준비. 두 모델이 함께 짚은 문장만 고치고(뜻은 그대로), 바탕 논문에서 재료를 뽑아 item155가 읽는 자리에 둔다. python week163.py 2027-01-04 2027-01-05 ..."""
import json, re, sys; DAYS = sys.argv[1:]
from concurrent.futures import ThreadPoolExecutor; from pathlib import Path; import hard152 as H, item153 as I, m94_text as MT
W = H.R/'week163'; W.mkdir(exist_ok=True); V = H.E.parent.parent; OUT = H.R/'item147/week'; OUT.mkdir(exist_ok=True); sq = lambda t: re.sub(r'\s', '', t)
MAT = MT.MAT.replace('[떼어 둔 사례]를 다룬 문장 전부(사실, 인용, 경과). 스무 개까지.', '논문이 다루지만 [지문]에는 나오지 않는 사례나 경우 하나를 골라 그것을 다룬 문장(사실, 인용, 경과). 여섯 개에서 스무 개.').replace('JSON만: {"a"', '- marks: [지문]에서 서로 견줄 수 있는 두 대상(입장, 개념, 단계)을 가리키는 말 둘을 지문에 적힌 글자 그대로 옮긴다. 각각 25자 안쪽이다.\nJSON만: {"marks":["",""],"a"')
FL = '아래는 법학적성시험 언어이해 연습 지문이다. 꼼꼼한 국어 편집자로서 실제로 고쳐야 하는 문장만 골라라. 뜻이 둘로 읽히는 말, 앞뒤가 이어지지 않는 문장, 어색한 말. 단순히 어렵거나 취향인 것은 넣지 않는다. quote에는 문장 전체를 글자 그대로 옮긴다. 없으면 빈 목록. 도구를 쓰지 않는다. JSON만: {"bad":[{"quote":"","why":""}]}\n\n'
FX = '지문의 문장을 고친다. 지적된 흠만 없애고 뜻, 조건, 단정의 세기, 지문의 용어는 그대로 둔다. 길이도 비슷하게 한다. 앞뒤 문장과 이어져야 한다. 도구를 쓰지 않는다. JSON만: {"s":[{"old":"글자 그대로","new":""}]}\n\n'
def note(d): return next(f for f in (V/'일별').glob('읽기*.md') if d in f.name)
def paper(t):
    m = re.search(r'\[\[([^\]|]+\.pdf)', t)
    if not m: # PDF가 없는 글은 모아 둔 글에서 찾는다
        u = re.search(r'horizon\.kias\.re\.kr/(\d+)', t); ti = re.search(r'\*\*바탕 논문\*\*: (.+?) \(', t); D = json.loads((H.R/'daily_src.json').read_text()); h = next((k for k, x in D.items() if ti and ti[1] in str(x)), None)
        g = H.R/f'papers2/hz{u[1]}.md' if u else H.R/f'gn2/src/{h}.md'; return g.read_text() if g.exists() else ''
    import pymupdf; return '\n'.join(p.get_text() for p in pymupdf.open(V.parent.parent/m[1]))
def prep(d):
    f = note(d); t = f.read_text(); k = d.replace('-', ''); P = re.search(r'^## 지문\s*\n+(.*?)\n+## 기록', t, re.S | re.M)[1]; S = [s for p in P.split('\n\n') for s in re.split(r'(?<=[.?!])\s+', p)]
    Z = [H.call(FL+P, m, W/f'{k}_flaw_{m[7:10]}.json', lambda z: isinstance(z['bad'], list), 'medium', 400) for m in (I.O6, I.FA)]; hit = [{i for i, s in enumerate(S) for b in z['bad'] if len(sq(b['quote'])) > 9 and (sq(b['quote'])[:25] in sq(s) or sq(s) in sq(b['quote']))} for z in Z]; B = sorted(hit[0] & hit[1]); n = 0
    if B:
        w = lambda i: ' / '.join(b['why'] for z in Z for b in z['bad'] if sq(b['quote'])[:25] in sq(S[i]) or sq(S[i]) in sq(b['quote'])); X = H.call(FX+P+'\n\n[고칠 문장]\n'+'\n'.join(f'- {S[i]}\n  흠: {w(i)}' for i in B), I.O6, W/f'{k}_fix.json', lambda z: z['s'] and all(P.count(x['old']) == 1 for x in z['s']), 'high', 400)
        for x in X['s'] if X else []: P = P.replace(x['old'], x['new']); n += 1
    pp = paper(t) or P; (W/f'{k}.txt').write_text(P); M = H.call(MAT+'[지문]\n'+P+'\n\n[논문]\n'+pp[:60000], I.O6, OUT/f'{k}_mat.json', lambda y: len(y['a']) >= 8 and len(y['marks']) == 2 and all(P.count(m) >= 1 for m in y['marks']) and y['marks'][0] != y['marks'][1], 'medium', 580)
    if not M: return k, None, d, '재료 못 뽑음'
    for s, m in zip('㉠㉡', M['marks']): P = P.replace(m, s+m, 1)
    assert P.count('㉠') == P.count('㉡') == 1; return k, P, d, f'논문 {len(pp)}자, 재료 {len(M["a"])}/{len(M["b"])}, 표지 {M["marks"]}, 지적 {[len(z["bad"]) for z in Z]}, 고침 {n}'
if __name__ == '__main__':
    with ThreadPoolExecutor(5) as e: R = list(e.map(prep, DAYS))
    F = H.R/'item153/texts.json'; T = json.loads(F.read_text())
    for k, P, d, s in R: print(d, s, flush=True); T.update({k: P} if P else {})
    F.write_text(json.dumps(T, ensure_ascii=False))
