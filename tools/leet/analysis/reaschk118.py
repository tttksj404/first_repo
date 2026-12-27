"""노트에 나오는 그대로(원래 본문 + 바꾼 조건 설명)만 보고도 변형의 답이 같은지 본다. python reaschk118.py 새논문폴더 평일재료폴더"""
import sys, json
A = sys.argv[:]; sys.argv = ['x', A[1], A[2], '2024']; import reas116 as R; from concurrent.futures import ThreadPoolExecutor as T
C = R.W/'shown.json'; ok = json.loads(C.read_text()) if C.exists() else {}; J = [(p.stem, i, x) for p in sorted((R.W/'out').glob('*.json')) for i, x in json.loads(p.read_text()).items() if x['mut']]
def one(a):
    y, i, x = a; b = x['body']+'\n\n[조건 바꾸기. 아래 내용이 위 본문의 해당 부분을 대신한다. 나머지는 그대로다]\n'+x['mut']['change']; Z = [R.solve(f'{y}_{i}_sh{R.D.ky(b)}', x['stem'], b, x['units'], m) for m in (R.q1.O5, R.q1.FA)]; return f'{y}_{i}_{R.D.ky(x["mut"]["change"])}', all(z and z['v'] == x['mut']['v'] and not z['unsure'] for z in Z)
with T(12) as e: ok = dict(e.map(one, J))
C.write_text(json.dumps(ok)); print('설명만 보고도 답이 같음', sum(ok.values()), '/', len(ok))
