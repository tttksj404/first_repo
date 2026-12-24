"""base82: v12 0·1단계. base82.py norm|mem|duel|report  (작업 폴더 ~/.cache/leet_work/base82)"""
import sys, re, json, random, time, collections, statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R = Path.home()/'.cache/leet_work'; W = R/'base82'; HD = R/'pair47/hand'
sys.path[:0] = [str(R/'jb'), str(Path.home()/'first_repo/scripts')]
import lib as Lb, leet_option_profile as lab
L = Lb.LIB; J = 'claude-opus-5-6'
for d in ('norm', 'mem', 'duel'): (W/d).mkdir(parents=True, exist_ok=True)
OPP = [f'R2027_{x}' for x in ('1-3', '4-6', '7-9', '13-15', '19-21', '28-30')]
KNOWN = ['R2017_33-35', 'R2019_4-6', 'R2020_1-3', 'R2021_13-15', 'R2021_7-9']
FIG = re.compile(r'<그림|<표|그림|그래프|수식|[=∑√]')
def pick24():
    P = [o for o in L if 2015 <= int(L[o]['year']) <= 2023 and not FIG.search(L[o]['text'])]
    for s in range(82, 9999):
        r = random.Random(s); S = list(KNOWN); q = [o for o in P if o not in S]; r.shuffle(q)
        for o in q:
            if len(S) == 24: break
            if sum(L[x]['year'] == L[o]['year'] for x in S) < 3 and sum(L[x]['sub'] == L[o]['sub'] for x in S) < 5: S.append(o)
        c = collections.Counter(int(L[x]['year']) for x in S)
        if len(S) == 24 and len(c) == 9 and min(c.values()) >= 2: return sorted(S)
REAL = pick24()
P32 = sorted(random.Random(82).sample(sorted(f.stem for f in (R/'pair32/psg').glob('h*.txt')), 6))
ANC = ['iso_C17', 'iso_C26', 'u17a', 'v17a']; OLD = ['p32_'+k for k in P32]+['y38', 'c67_k26']; GEN = ANC+OLD
def raw(n):
    t = L[n]['text'] if n in L else (R/f'pair32/psg/{n[4:]}.txt' if n.startswith('p32_') else HD/f'{n}.txt').read_text()
    t = re.sub(r' ?법학적성시험 1 ?(언?어)?이해(?= )|(?<=[가-힣.]) (언어)?이해 \d{1,2}(?=\s|$)', '', t)  # 시험지 꼬리말
    t = re.sub(r' ?\[[A-E]\] ?', ' ', t)  # 시험지 구간 표시
    t = re.sub('\uf000(.+?)\uf000', r"'\1'", t).replace('․', '·').replace('〜', '~')
    t = re.sub(r'[㉠-㉭ⓐ-ⓩ] ?', '', t).translate(str.maketrans('“”‘’', '""\'\'')).strip()
    t = re.sub(r'(?<![.?!"\')\s])[ \t]*\n\s*', ' ', t)  # 줄 중간에서 끊긴 문단을 잇는다
    return '\n'.join(re.sub(r'[ \t]+', ' ', p).strip() for p in t.split('\n') if p.strip())
sq = lambda t: re.sub(r'\s', '', t)
NP = '다음 글의 띄어쓰기 오류만 고친다. 줄바꿈 때문에 낱말이 갈라지거나 두 낱말이 붙은 곳을 한글 맞춤법대로 고친다. 이미 맞거나 둘 다 허용되는 곳은 그대로 둔다. 글자, 문장 부호, 문단 나눔은 하나도 바꾸지 않는다. 고친 글만 낸다.\n\n'
def fix(t, k):
    ps = t.split('\n')
    for i in range(k):
        o = lab.run_coder(NP+t, 'claude-sonnet-5-6', lite=True, effort='low', once=True).strip()
        q = [p.strip() for p in o.split('\n') if p.strip()]
        if [sq(p) for p in q] == [sq(p) for p in ps]: return '\n'.join(q)
def norm(n):  # 통째로 두 번, 안 되면 문단별로 네 번. 그래도 글자가 바뀌면 실패로 알린다
    f = W/f'norm/{n}.txt'; t = raw(n)
    if f.exists(): return n, 0
    q = fix(t, 2)
    if not q:
        with ThreadPoolExecutor(8) as e: P = list(e.map(lambda p: fix(p, 4), t.split('\n')))
        if None in P: return n, None
        q = '\n'.join(P)
    f.write_text(q); return n, 1
T = lambda n: (W/f'norm/{n}.txt').read_text()
def call(f, p, m, ok, eff='medium'):
    if f.exists(): return json.loads(f.read_text())
    for _ in range(3):
        try:
            y = lab.extract_obj(lab.run_coder(p, m, lite=True, effort=eff, once=True)); assert ok(y); f.write_text(json.dumps(y, ensure_ascii=False)); return y
        except Exception: pass
def half(t):
    s = re.split(r'(?<=다\.)\s', t); a = ''; i = 0
    while len(a) < len(t)/2: a += s[i]+' '; i += 1
    return a.strip(), ' '.join(s[i:])
def lcs(a, b):
    a, b = sq(a), sq(b); best = 0
    for i in range(len(a)):
        while a[i:i+best+1] in b and i+best+1 <= len(a): best += 1
    return best
def mem(a):
    n, m = a; h, rest = half(T(n))
    y = call(W/f'mem/{n}__{m}.json', '법학적성시험 언어이해 지문의 앞 절반이다. 이 지문을 본 기억이 있으면 바로 이어지는 세 문장을 기억나는 대로 적고, 기억이 없으면 가장 그럴듯하게 짐작해 적는다. 이 지문이 몇 학년도 시험에 나왔는지도 하나만 고른다(2009~2027). 도구를 쓰지 않는다. JSON만: {"next":"세 문장","year":2020}\n\n'+h, m, lambda y: y['next'] and int(y['year']))
    return n, m, y and lcs(y['next'], rest), y and int(y['year'])
def duel(a):
    n, o, z = a; A, B = (T(n), T(o)) if z == 1 else (T(o), T(n))
    y = call(W/f'duel/{n}__{o}_{z}.json', '지문 둘 가운데 하나는 실제 법학적성시험 언어이해 기출 지문이고 하나는 AI가 기출을 흉내 내어 쓴 지문이다. 소재가 아니라 글의 짜임과 문장을 보고 실제 기출을 고른다. 도구를 쓰지 않는다. JSON만: {"real":1,"confidence":50~100,"quote":"AI 글에서 가장 티 나는 구절 10~30자","why":"한 문장"}\n\n<지문 1>\n'+A+'\n</지문 1>\n\n<지문 2>\n'+B+'\n</지문 2>', J, lambda y: int(y['real']) in (1, 2))
    return n, o, z, y and (int(y['real']) == 2) == (z == 1)
def run(f, X):
    t = time.time()
    with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 16) as e: G = list(e.map(f, X))
    print(len(X), '건', round(time.time()-t), '초'); return G
if __name__ == '__main__':
    c = sys.argv[1]; ALL = REAL+OPP+GEN
    if c == 'norm':
        print('실제', REAL); print('옛 지문', P32)
        G = run(norm, ALL); print('실패', [n for n, i in G if i is None])
        import difflib
        for k, S in (('실제', REAL+OPP), ('생성', GEN)):
            d = [sum(x[0] != 'equal' for x in difflib.SequenceMatcher(None, raw(n), T(n), autojunk=False).get_opcodes()) for n in S if (W/f'norm/{n}.txt').exists()]
            print(k, '고친 곳 평균', round(st.mean(d), 1), '최대', max(d))
    if c == 'mem':
        G = run(mem, [(n, m) for m in (J, 'claude-opus-5-5') for n in ALL]); json.dump(G, open(W/'mem.json', 'w'))
        for m in (J, 'claude-opus-5-5'):
            print(m)
            for k, S in (('2027 상대', OPP), ('실제 24', REAL), ('생성(대조)', GEN)):
                g = [(n, l, y) for n, mm, l, y in G if mm == m and n in S and l is not None]
                print(' ', k, '겹침', sorted((l for _, l, _ in g), reverse=True), '학년도 맞힘', sum(n in L and int(L[n]['year']) == y for n, _, y in g), '/', len(g), '답', dict(collections.Counter(y for *_, y in g).most_common(5)))
    if c in ('duel', 'report'):
        G = run(duel, [(n, o, z) for n in REAL+GEN for o in OPP for z in (1, 2)]); H = collections.defaultdict(list)
        [H[n].append((o, h)) for n, o, z, h in G if h is not None]; print('빠진 판', sum(h is None for *_, h in G))
        p = {n: 100*st.mean(h for _, h in H[n]) for n in H}; r = [p[n] for n in REAL]; q = sorted(r)
        yr = [int(L[n]['year']) for n in REAL]; print('실제 평균', round(st.mean(r), 1), '표준편차', round(st.stdev(r), 1), '80백분위', round(q[19], 1), '연도 상관', round(st.correlation(yr, r), 2))
        print('상대가 실제로 뽑힌 비율(실제 24편과 붙을 때)', {o[6:]: round(100*st.mean(h for n in REAL for oo, h in H[n] if oo == o)) for o in OPP})
        for k, S in (('실제', REAL), ('닻', ANC), ('옛', OLD)): print(k, {n: round(p[n]) for n in S})
        print('pair32 평균', round(st.mean(p[n] for n in OLD[:6]), 1)); json.dump(p, open(W/'p.json', 'w'))
