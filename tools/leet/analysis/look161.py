"""사용자가 푼 일별 지문(2027-01-01)과 일별 표본을 기출과 섞어 본다. 글의 흠, 진술에 드는 판단, 문단 잇기 답의 믿을 만함. python look161.py flaw|need|link|ox"""
import glob, json, random, re, statistics as st, sys; from concurrent.futures import ThreadPoolExecutor; import hard152 as H, item153 as I
W = H.R/'look161'; W.mkdir(exist_ok=True); D = H.E.parent.parent/'일별'; ME = '2027-01-01'
def note(f):
    t = f.read_text(); P = re.search(r'^## 지문\s*\n+(.*?)\n+## 기록', t, re.S | re.M)
    if not P or '글을 덮고' not in t: return
    q = t[t.index('글을 덮고'):t.index('적은 것과')]; a = t[t.index('적은 것과'):]
    return dict(id='D'+re.search(r'\d{4}-\d\d-\d\d', f.name)[0], psg=P[1].split('\n\n'), ox=re.findall(r'^> \*\*(\d)\.\*\* (.*)$', q, re.M), key=dict(re.findall(r'^> > - \*\*(\d) ([OX])\*\*', q, re.M)), link=re.findall(r'^> - (\d+)문단 (\S+) \((\d+)문단을 받음\)', a, re.M))
A = [x for x in (note(f) for f in sorted(D.glob('읽기*.md'))) if x]; S = [x for x in A if ME in x['id']]+random.Random(161).sample([x for x in A if ME not in x['id']], 11); G = H.recent(12); J = ('opus-5-6', 'fable-5-2')
run = lambda L, f: list(ThreadPoolExecutor(6).map(f, L)); body = lambda x: '\n\n'.join(f'({n}) {p}' for n, p in enumerate(x['psg'], 1)); c = sys.argv[1]; av = lambda L: round(st.mean(L), 2) if L else None
if c == 'flaw':  # 어느 쪽 글인지 알리지 않는다
    Q = '아래는 법학적성시험 언어이해 연습에 쓰는 지문이다. 꼼꼼한 국어 편집자로서 실제로 고쳐야 하는 문장만 골라라. 뜻이 둘로 읽히는 말, 앞뒤가 이어지지 않는 문장, 어색한 말. 단순히 어렵거나 취향인 것은 넣지 않는다. 없으면 빈 목록. 도구를 쓰지 않는다. JSON만: {"bad":[{"p":1,"quote":"","why":""}]}\n\n'
    for m in J:
        Z = dict(zip([x['id'] for x in S+G], run(S+G, lambda x: H.call(Q+body(x), 'claude-'+m, W/f'{x["id"]}_flaw_{m[:3]}.json', lambda z: isinstance(z['bad'], list), 'medium', 400)))); n = lambda L: [len(Z[x['id']]['bad']) for x in L if Z[x['id']]]
        print('글의 흠', m, '푸신 글', n(S[:1]), '우리', av(n(S)), sorted(n(S)), '기출', av(n(G)), sorted(n(G))); [print('   ', b['p'], b['quote'][:70], '|', b['why'][:90]) for b in (Z[S[0]['id']] or {'bad': []})['bad']]
if c == 'need':  # 진술 하나를 가리는 데 드는 일
    Q = '지문과 진술들이다. 진술마다 참거짓을 가리려면 무엇이 드는지 매긴다. kind: 1=지문 한 곳의 말을 바꿔 쓴 것이라 그 문장만 찾으면 됨, 2=지문의 두 곳 이상을 이어야 함, 3=지문에 없는 경우나 가정, 보기에 지문의 원리를 적용하거나 추론해야 함. 진술 순서대로. 도구를 쓰지 않는다. JSON만: {"k":[1,2]}\n\n'
    def one(a):
        x, m = a; T = [s for _, s in x['ox']] if 'ox' in x else [i['stem']+' → '+o for i in x['items'] for o in i['opt']]; z = H.call(Q+body(x)+'\n\n'+'\n'.join(f'{n}. {t}' for n, t in enumerate(T, 1)), 'claude-'+m, W/f'{x["id"]}_need_{m[:3]}.json', lambda z: len(z['k']) == len(T), 'medium', 400); return z and z['k']
    for m in J:
        K = run([(x, m) for x in S+G], one); f = lambda L: [round(sum(k == v for q in L if q for k in q)/sum(len(q) for q in L if q), 2) for v in (1, 2, 3)]; print('판단', m, '[한 곳 확인, 두 곳 잇기, 적용·추론] 푸신 글', K[0], '우리', f(K[:12]), '기출', f(K[12:]))
if c == 'link':
    R = ['풀이·사례', '까닭', '결과·다음', '반박·한계', '나란히', '맺음']; Q = '지문을 읽고, 적힌 문단이 앞 문단을 받아 무슨 일을 하는지 여섯 가운데 하나를 고른다: '+', '.join(R)+'. 도구를 쓰지 않는다. JSON만: {"r":["",""]} (적힌 순서대로)\n\n'
    for m in (*J, 'sonnet-5-6'):
        Z = run(S, lambda x: H.call(Q+body(x)+'\n\n'+'\n'.join(f'{p}문단은 {q}문단에 대해' for p, _, q in x['link']), 'claude-'+m, W/f'{x["id"]}_link_{m[:3]}.json', lambda z: len(z['r']) == len(x['link']), 'medium', 400)); h = [[a == b[1] for a, b in zip(z['r'], x['link'])] for z, x in zip(Z, S) if z]; print('잇기', m, '푸신 글', f'{sum(h[0])}/{len(h[0])}', Z[0]['r'], '모두', av([y for q in h for y in q]))
    print('답', S[0]['link'])
if c == 'ox':
    def one(a):
        x, m, b, r = a; z = H.call(('지문을 보지 않고 상식과 진술의 말투만으로 참거짓을 고른다.' if b else '지문을 읽고 진술의 참거짓을 고른다.\n\n'+body(x))+' 도구를 쓰지 않는다. JSON만: {"a":["O","X"]}\n\n'+'\n'.join(f'{k}. {s}' for k, s in x['ox']), m, W/f'{x["id"]}_ox{b}{r}_{m[7:10]}.json', lambda z: len(z['a']) == len(x['ox'])); return z and [p == x['key'][k] for p, (k, _) in zip(z['a'], x['ox'])]
    for m in (H.WEAK, I.S6):
        for b in (0, 1): Z = run([(x, m, b, r) for x in S for r in (0, 1)], one); print('OX', m, '글 없이' if b else '글 보고', '푸신 글', av([y for q in Z[:2] if q for y in q]), '우리', av([y for q in Z if q for y in q]))
