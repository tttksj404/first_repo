"""고칠 때 쓰지 않은 다른 풀이(소네트, 생각 적게)로 요즘 기출, 앞서 만든 것(item147), 이번 것(item153)을 나란히 잰다. python cmp153.py full|memo|blind [item154] [haiku]"""
import sys, json, statistics as st; import hard152 as H
S6 = 'claude-sonnet-5-6'; H.WEAK = S6; H.table.__defaults__ = (S6, 'low')
def item153(d='item153'):
    G = {}; T = {c['h']: c['t'] for c in json.loads((H.R/'item147/cand.json').read_text())}
    if (f := H.R/'item153/texts.json').exists(): T.update(json.loads(f.read_text()))
    for c in json.loads((H.R/d/'cand.json').read_text()):
        if not [b for b in c['bad'] if '번 말' not in b[:5]]: G.setdefault(c['set'], []).append(c)
    return [dict(id=f'n{d[4:] if d != "item153" else ""}{k}', psg=[T[v[0]['h']]], items=v) for k, v in G.items()]
if __name__ == '__main__':
    if len(sys.argv) > 3: H.WEAK = 'claude-haiku-5-5'; H.table.__defaults__ = (H.WEAK, 'low')
    for nm, S in ([(sys.argv[2], item153(sys.argv[2]))] if len(sys.argv) > 2 else (('요즘 기출', H.recent(14)), ('item147', H.ours()), ('item153', item153()))): H.line(f'{nm} {sys.argv[1]}', H.cond([dict(s, id='S'+s['id']) for s in S], sys.argv[1], 3))
