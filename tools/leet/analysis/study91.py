"""study91: 실제 기출 선지와 우리 선지를 지문과 맞대어 잰다(모델 없이 셀 수 있는 것부터). study91.py
묻는 것: 실제 선지는 지문의 낱말을 얼마나 그대로 쓰는가, 지문의 어느 문단에서 나오는가, <보기> 문항의 선지는 <보기>와 지문 가운데 어디에 기대는가."""
import sys, re, json, statistics as st
import gate90 as g
import base82 as b
import check89 as k
import gen90 as G9
sq = b.sq; W = b.R/'gen90'
def toks(t): return [w for w in re.findall(r'[가-힣A-Za-z0-9]{2,}', t)]
def stem2(w): return w[:2]  # 조사와 어미를 떼는 대신 앞 두 글자로 견준다
def lcs(a, s):
    best = 0; a = sq(a); s = sq(s)
    for i in range(len(a)):
        j = best+1
        while i+j <= len(a) and a[i:i+j] in s: best = j; j += 1
    return best
def feats(it):
    psg = it[1]; view = it[3]; P = [p for p in psg.split('\n') if p.strip()]; out = []
    for o in it[4]:
        o = k.strip(o)
        if k.COMBO.match(o) or len(sq(o)) < 8: continue
        T = toks(o); ps = {stem2(w) for w in toks(psg)}; vs = {stem2(w) for w in toks(view)}
        inp = sum(stem2(w) in ps for w in T)/len(T); inv = sum(stem2(w) in vs for w in T)/len(T) if view else None
        hit = [sum(stem2(w) in {stem2(x) for x in toks(p)} for w in T) for p in P]; top = max(range(len(P)), key=lambda n: hit[n])
        out.append(dict(n=len(sq(o)), inp=inp, inv=inv, new=sum(stem2(w) not in ps and stem2(w) not in vs for w in T)/len(T), lcs=lcs(o, psg)/len(sq(o)), top=top/(max(1, len(P)-1)), conc=hit[top]/max(1, sum(hit))))
    return out
def agg(F, f): v = [x[f] for x in F if x[f] is not None]; return round(st.mean(v), 2) if v else None
if __name__ == '__main__':
    R = [(it, feats(it)) for S in g.sets_real() for it in g.tup(S)]
    O = []
    for p in G9.PAPERS:
        i = G9.passers(p, True)[0][1]; psg = (W/f'psg/{p}_{i}.txt').read_text()
        O += [((it[0], psg)+it[2:], feats((it[0], psg)+it[2:])) for it in G9.pool(p, i)]
    sty = lambda nm: (lambda v: st.mean(v) if len(v) == 2 else None)([float(y['p']) for y in (g.ld(g.G/f'{nm}_i1_{r}.json') for r in range(2)) if y])
    for kd in ('확인', '밑줄', '<보기>'):
        for nm, X in (('실제', R), ('우리', O)):
            F = [x for it, fs in X if G9.kind(it) == kd for x in fs]; print(kd, nm, '선지', len(F), {f: agg(F, f) for f in ('n', 'inp', 'inv', 'new', 'lcs', 'conc')})
        hi = [x for it, fs in O if G9.kind(it) == kd and (sty(it[0]) or 0) >= 66 for x in fs]; lo = [x for it, fs in O if G9.kind(it) == kd and sty(it[0]) is not None and sty(it[0]) <= 25 for x in fs]
        print(kd, '우리 가운데 꼴 66 이상', len(hi), {f: agg(hi, f) for f in ('n', 'inp', 'inv', 'new', 'lcs', 'conc')}); print(kd, '우리 가운데 꼴 25 이하', len(lo), {f: agg(lo, f) for f in ('n', 'inp', 'inv', 'new', 'lcs', 'conc')})
    # 문항 안에서 다섯 선지가 기대는 문단이 얼마나 흩어지는가
    for nm, X in (('실제', R), ('우리', O)): print(nm, '문항 안 선지가 기대는 문단 종류 수(평균)', round(st.mean(len({round(x['top'], 2) for x in fs}) for it, fs in X if len(fs) == 5), 2))
