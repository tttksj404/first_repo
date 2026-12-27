"""새 글(remake103, new104)의 소재와 제목을 다시 달고 겹침을 잰다. python gate106.py 새논문폴더 평일재료폴더
topic.json을 다시 쓰고, 기출이나 논문과 길게 겹친 글, 흠이 남은 글을 gate106.json에 적는다."""
import sys, json, re, pathlib, collections as C
A = sys.argv[:]; sys.argv = ['x', 'score_', A[1], A[2]]; import new104 as N4; sys.argv = A; from concurrent.futures import ThreadPoolExecutor
k, b, v, lg = N4.k, N4.b, N4.v, N4.lg; N = pathlib.Path(A[1]); W = b.R/'gate106'; W.mkdir(exist_ok=True); import hashlib
TP = ['철학·윤리', '법·인권', '정치·사회', '경제·제도', '역사', '과학·기술', '의학·생명윤리', '예술·미학', '언어·심리']
Y = [json.loads(g.read_text()) for d in ('remake103', 'new104') for g in sorted((b.R/d/'out').glob('*.json'))]
if __import__('os').environ.get('GRAIN'): Y = [json.loads(g.read_text()) if (g := b.R/f'grain110/out/{y["id"]}.json').exists() else y for y in Y]  # 결을 맞춘 글로 본다
Q = 'LEET 언어이해 연습 지문의 소재를 하나 고르고 짧은 제목을 단다. 소재는 이 가운데 하나: '+', '.join(TP)+'. 과학철학과 과학사, 인공지능 기술은 과학·기술이다. 기록학과 문헌정보는 정치·사회다. 제목은 지문이 견주는 대상이나 물음이 드러나는 한국어 명사구로 열네 자 안팎, 물음표 없이. 도구를 쓰지 않는다. JSON만: {"topic":"소재","title":"제목"}\n\n'
key = lambda t: hashlib.md5(t.encode()).hexdigest()[:8]
c = lambda y: (y['id'], k.ask(W/f'{y["id"]}_{key(y["psg"])}.json', Q+y['psg'], lambda q: q['topic'] in TP and 4 <= len(q['title']) <= 26, 'low', b.SO if hasattr(b, 'SO') else N4.q1.SO))
sq = lambda t: re.sub(r'\s', '', t)
def grams(t, n): t = sq(t); return {t[i:i+n] for i in range(len(t)-n+1)}
def lcs(t, s):  # t와 s가 이어서 겹치는 가장 긴 글자 수
    t, s = sq(t), sq(s); m = i = 0
    while i+m < len(t):
        if t[i:i+m+1] in s: m += 1
        else: i += 1
    return m, next((t[i:i+m] for i in range(len(t)-m+1) if t[i:i+m] in s), '')
if __name__ == '__main__':
    with ThreadPoolExecutor(12) as e: Z = dict(e.map(c, Y))
    T = json.loads((N/'topic.json').read_text()); T.update({i: z for i, z in Z.items() if z}); (N/'topic.json').write_text(json.dumps(T, ensure_ascii=False)); print('소재', len(Z), '실패', [i for i, z in Z.items() if not z], C.Counter(z['topic'] for z in Z.values() if z))
    real = '\n'.join(v.RT.values()); G = {}
    for y in Y: a, qa = lcs(y['psg'], real); p, qp = lcs(y['psg'], lg.src(N4.f.SRC[y['doc']])); G[y['id']] = dict(real=a, rq=qa, paper=p, pq=qp, bad=y['bad'], left=len(y['left']), h=y['h'])
    (W.parent/'gate106.json').write_text(json.dumps(G, ensure_ascii=False)); print('기출', len(v.RT), '편과 15자 이상', [(i, g['real'], g['rq']) for i, g in G.items() if g['real'] >= 15]); P = sorted((g['paper'], i, g['pq']) for i, g in G.items()); print('논문과 겹침 중앙값', P[len(P)//2][0], '40자 이상', sum(x[0] >= 40 for x in P), P[-3:]); print('어긋남 남음', [i for i, g in G.items() if g['bad']], '흠 남음', [i for i, g in G.items() if g['left'] and not g['bad']])
