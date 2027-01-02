"""여러 세트에서 글 없이 새지 않는 문항을 골라 한 세트로 묶는다. python mix165.py 나갈폴더 새세트id 폴더:세트id:번호 ×3"""
import json, sys; import hard152 as H
o, k = sys.argv[1:3]; W = H.R/o; W.mkdir(exist_ok=True); f = W/'cand.json'; C = [c for c in (json.loads(f.read_text()) if f.exists() else []) if c['set'] != k]
for n, x in enumerate(sys.argv[3:], 1):
    d, s, q = x.split(':'); c = next(c for c in json.loads((H.R/d/'cand.json').read_text()) if c['set'] == s and c['no'] == int(q)); C.append(dict(c, set=k, no=n, src=x)); print(x, c['leak'], c['bad'])
f.write_text(json.dumps(C, ensure_ascii=False))
