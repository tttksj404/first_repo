"""고른 세트를 플러그인이 읽는 '만든 문항.json'으로 묶는다. 세 문항이 모두 옳음 검사를 통과하고 글 없이 답이 새지 않은 세트만 넣는다.
python made156.py [write] 폴더:세트id=이름 ..."""
import json, re, sys; import item153 as I, hard152 as H
OUT = H.E.parent/'만든 문항.json'; T = {c['h']: c['t'] for c in json.loads((H.R/'item147/cand.json').read_text())}; T.update(json.loads((H.R/'item153/texts.json').read_text()))
def pack(n, spec):
    d, r = spec.split(':'); k, nm = r.split('='); L = sorted((c for c in json.loads((H.R/d/'cand.json').read_text()) if c['set'] == k), key=lambda c: c['no'])
    assert len(L) == 3, (k, len(L)); assert not any(I.cut(c['bad']) for c in L), k; print(k, '샘', [c.get('leak') for c in L])
    assert all(len(c['opt']) == 5 and 1 <= c['ans'] <= 5 and len(c['why']) == 5 for c in L) and all(m in T[k[:8]] for m in '㉠㉡')
    used = set()
    for c in L:  # 한 세트의 정답 자리가 겹치면 옮긴다
        a = c['ans']-1; b = a if a not in used else next(x for x in ((a+q) % 5 for q in (2, 4, 1, 3)) if x not in used); used.add(b)
        for f in ('opt', 'why'): c[f][a], c[f][b] = c[f][b], c[f][a]
        c['ans'] = b+1; assert not re.search(r'[①-⑤]|\d번', ''.join(c['why']))
    return dict(id=f'N{n:03d}', src=f'{d}:{k}', name=nm, psg=[p for p in T[k[:8]].split('\n\n') if p.strip()], items=[dict(no=c['no'], stem=c['stem'], opt=c['opt'], ans=c['ans'], why=c['why']) for c in L])
if __name__ == '__main__':
    a = sys.argv[1:]; w = a[:1] == ['write']; old = json.loads(OUT.read_text()) if OUT.exists() else []; new = [s for s in a[w:] if s.split('=')[0] not in {x['src'] for x in old}]
    L = old+[pack(len(old)+n, s) for n, s in enumerate(new, 1)]; print([(x['id'], x['name'], [i['ans'] for i in x['items']]) for x in L])
    if w: OUT.write_text(json.dumps(L, ensure_ascii=False)); print('씀', len(L))
