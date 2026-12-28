"""gate106에서 걸린 글(남은 흠, 논문 어긋남, 논문과 30자 이상 겹침)만 이어서 고친다. python fix107.py 새논문폴더 평일재료폴더 [회차 이름]
앞 검수는 괄호 안을 지우고 읽어 식이 빠진 것으로 보았으므로 여기서는 글을 그대로 보인다."""
import sys, json
A = sys.argv[:]; sys.argv = ['x', A[1], A[2]]; import gate106 as G6; sys.argv = A; from concurrent.futures import ThreadPoolExecutor
N4, k, lg = G6.N4, G6.k, G6.lg; R3, f, q1, b = N4.R3, N4.f, N4.q1, N4.b; TAG = A[3] if len(A) > 3 else 'a'; W = b.R/'fix107'; W.mkdir(exist_ok=True); ln = R3.ln; G = json.loads((b.R/'gate106.json').read_text())
SUB = __import__('os').environ.get('SUB')  # SUB=1이면 fable 대신 sonnet이 논리를, opus-5-5가 논문 대조를 본다
def look(n, x, t, tag):
    L = [k.ask(W/f'{n}_l{tag}{G6.key(t)}{m[7:]}.json', q1.LQ+t, lambda z: isinstance(z['flaws'], list), 'medium', m) for m in (q1.SO if SUB else q1.FA, q1.O6)]; B = k.ask(W/f'{n}_f{tag}{G6.key(t)}.json', f.FCT+f.exc(x, t)+'\n\n[지문]\n'+t, lambda z: isinstance(z['bad'], list), 'medium', q1.O5 if SUB else q1.FA)
    return None if B is None or None in L else ([(a['quote'], a['why']) for g in L for a in g['flaws']]+[(a['t'], '논문과 어긋남: '+a['why']) for a in B['bad']], len(B['bad']))
def judged(n, t):  # 채점 심판이 이 글에서 짚은 흠
    import hashlib; h = hashlib.md5(t.encode()).hexdigest()[:6]; return [(e['quote'], e['why']) for z in ('_r3', '_n4', '_g1') for m in (q1.O5, q1.SO) if (g := q1.W/f'logic/{n}{z}{h}_{m[7:]}.json').exists() for e in json.loads(g.read_text())['flaws']]
DIRS = ('grain110',) if __import__('os').environ.get('GRAIN') else ('remake103', 'new104')  # GRAIN=1이면 결을 맞춘 글을 고친다
def one(n):
    o = next(p for d in DIRS if (p := b.R/d/'out'/f'{n}.json').exists()); y = json.loads(o.read_text()); x = f.SRC[y['doc']]; t = y['psg']; src = lg.src(x); extra = (y['left'] if y['bad'] else [])+judged(n, t); best = None; hist = []
    for r in range(6):
        a = look(n, x, t, TAG)
        if not a: return n, '호출 실패'
        c, bad = a; c = c+[tuple(e) for e in extra if e[0] in t and e[0] not in [q for q, _ in c]]; m, q = G6.lcs(t, src)
        if m >= 30: c.append((q, f'논문 문장을 띄어쓰기 빼고 {m}자나 그대로 옮겼다. 뜻은 지키고 문장을 새로 짠다.'))
        hist.append(len(c)); key = (bad, len(c))
        if best is None or key < best[0]: best = (key, t, c)
        if not c or r == 5: break
        def ok(z, t=t):
            u = t
            for e in z['edits']: assert u.count(e['old']) == 1, 'old'; u = u.replace(e['old'], e['new'])
            assert z['edits'] and 1600 <= ln(u) <= 2300 and u.count('\n\n') == t.count('\n\n'); z['psg'] = u; return True
        z = k.ask(W/f'{n}_x{TAG}{G6.key(t)}.json', f.FX+'\n[지적]\n'+'\n'.join(f'- "{a}" / {w}' for a, w in c)+'\n\n[논문 발췌]\n'+f.exc(x, t, '\n'.join(a+' '+w for a, w in c))+'\n\n[지문]\n'+t, ok, 'medium', q1.O6)
        if not z: break
        t = z['psg']
    (bad, nc), t, c = best; y.update(left=c, bad=bad)
    if t != y['psg']:
        h, cl = lg.dif(n+'_r7'+G6.key(t), t); m = k.ask(W/f'{n}_m{G6.key(t)}.json', R3.m1.MT+'[물음] '+y['axis']+'\n\n[지문]\n'+t, lambda z: 2 <= len(z['hard']) <= 4 and 2 <= len(z['moved']) <= 4, 'medium', q1.O6); g = R3.fm(f'{n}_f107_{G6.key(t)}', t)
        if not m or not g or h is None: return n, '호출 실패'
        y.update(psg=t, hard=m['hard'], moved=m['moved'], h=h, cl=cl, n=ln(t), form=g)
    o.write_text(json.dumps(y, ensure_ascii=False)); return n, hist, c
if __name__ == '__main__':
    I = [i for i, g in G.items() if g['left'] or g['bad'] or g['paper'] >= 30]
    if TAG != 'a': I = [p.stem for d in DIRS for p in sorted((b.R/d/'out').glob('*.json')) if (y := json.loads(p.read_text())) and (y['left'] or y['bad'] or judged(p.stem, y['psg']))]
    print(len(I))
    with ThreadPoolExecutor(18) as e:
        for r in e.map(one, I): print(*r, flush=True)
