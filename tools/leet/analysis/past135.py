"""past134를 통과한 기출을 플러그인이 읽는 파일 하나로 묶어 보관함에 넣는다. 기출 글이라 레포에는 넣지 않는다. python past135.py [write]"""
import json, re, sys, pathlib, collections as C, unicodedata as U
O = pathlib.Path.home()/'.cache/leet_work/past133'; V = pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기'
def tidy(P, items):  # 밑줄 친 말만 따로 뽑힌 토막과 겹친 표시를 빼고 문단 번호를 옮긴다
    K, m = [], {}; full = [p for p in P if len(p) >= 40]
    for i, p in enumerate(P, 1):
        frag = (len(p) < 40 and (any(p in q for q in full) or p in K)) or (p in K and len(p) > 12)
        if not frag: K.append(p)
        m[i] = max(1, len(K))
    for x in items: x['p'] = [m.get(v, 0) for v in x['p']]
    return K
R, ODD = {}, []
for n in ('verbal', 'reason'):
    src = {x['id']: x for x in json.loads((O/f'{n}.json').read_text()) if 'bad' not in x}; R[n] = []
    for i, x in src.items():
        f = O/f'out/{i}.json'
        if not f.exists(): continue
        z = json.loads(f.read_text()); its = [{k: v for k, v in e.items()} for e in z['items']]; new = {e['no']: e for e in x['items']}
        for e in its: e.update(stem=new[e['no']]['stem'], opt=new[e['no']]['opt']); assert e['ans'] == new[e['no']]['ans'] and len(e['opt']) == len(e['why']) == len(e['trap']) == 5
        for e in its:  # '않은 것'을 찾는 문항은 답이 틀린 진술이고 나머지가 맞는 진술이다
            neg = bool(re.search(r'(않은|없는|아닌|어긋나는|못한) [^\n?]*\?', e['stem'])); a = e['trap'][e['ans']-1] == '맞음'
            if neg == a: ODD.append((i, e['no'], neg, e['ans'], ''.join(t[0] for t in e['trap']), e['stem'][:40]))
        R[n].append(dict(id=i, psg=tidy(z['psg'], its), items=its))
q = lambda n: sum(len(x['items']) for x in R[n]); print('언어', len(R['verbal']), q('verbal'), '추리', len(R['reason']), dict(C.Counter(x['id'][1:5] for x in R['reason'])))
print('정답 번호', [C.Counter(e['ans'] for x in R[n] for e in x['items']) for n in R], '까닭 없음', sum(w is None for n in R for x in R[n] for e in x['items'] for w in e['why']))
print('갈래 볼 것', len(ODD), ODD[:8])
R['verbal'].sort(key=lambda x: int(x['id'][1:5]) < 2013)  # 2009~2012학년도는 뒤에 둔다. 앞 순서는 그대로
R['reason'].sort(key=lambda x: (x['id'][1:5] == '2009', x['id'][1:5], int(x['id'].split('_')[1])))  # 가장 오래된 해는 시간이 남을 때 푼다
if sys.argv[1:] == ['write']: f = V/'시간 재기/기출.json'; f.write_text(json.dumps(R, ensure_ascii=False)); print(f.stat().st_size)
