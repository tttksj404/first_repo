"""글자 추출 검사에서 떨어진 추리논증 문항을 되살린다. 겹쳐 뽑힌 줄을 정리하고, 답을 모르는 풀이 둘이 공식 정답과 모두 같을 때만 쓴다.
모형 추리인데 변형이 없던 문항도 다시 만든다. python rescue126.py 새논문폴더 평일재료폴더 학년도"""
import sys, json, re, difflib
A = sys.argv[:]; sys.argv = ['x', A[1], A[2], A[3]]; import reas116 as R; sys.argv = A; from concurrent.futures import ThreadPoolExecutor as T
Y, W, k, q1, nz = A[3], R.W, R.k, R.q1, R.nz; J = (q1.O5, q1.SO); OUT = W/f'out/{Y}.json'; O = json.loads(OUT.read_text()); SF = W/f'shown126_{Y}.json'
MF = R.b.R/f'audit124/miss_{Y}.json'; MS = {e['no']: e for e in (json.loads(MF.read_text())['r'] if MF.exists() else [])}
EV = next((f.read_text() for d in R.V.iterdir() if R.n(d.name).startswith(Y+'학년도 추리') for f in d.glob('*.md') if '짝' in R.n(f.name)), '')
def twin(x):  # 짝수형에서 같은 문항을 찾는다. 홀수형에서 선택지가 빠진 때를 메운다
    c = nz(re.sub(r'^\s*\d+\.', '', x)); c = c[60:110]; e = [(m.start(), m.end()) for m in re.finditer(r'(?m)^\s*\d+\. ', EV)]
    for a, (s, _) in enumerate(e):
        t = EV[s:(e[a+1][0] if a+1 < len(e) else len(EV))]
        if len(c) > 30 and c in nz(t): return t[:4000]
    return ''
Q = '''아래는 시험 문항 하나를 파일에서 뽑은 글이다. 상자 속 글이 두세 번 겹쳐 나오고 줄이 끊겨 있다. 글자와 부호는 바꾸지 말고 겹친 것을 한 번만 남겨 정리한다.
- 문제를 풀지 않는다. 빠진 내용을 짐작해 채우지 않는다. 표는 행마다 한 줄로 '이름: 열 이름 값, 열 이름 값' 꼴로 푼다.
- 그림이나 표가 빠져 글만으로 풀 수 없으면 broken을 true로 한다.
- units는 판정할 진술이다. <보기>의 ㄱ, ㄴ, ㄷ이 있으면 그것들(기호는 뺀다)이고 combo에 선택지 ①~⑤의 기호 묶음을 순서대로 쓴다(예: ["ㄱ","ㄷ","ㄱㄴ"...]). <보기>가 없으면 units는 선택지 다섯 개, combo는 빈 목록이다. 선택지가 안 보이면 [다른 판]에서 찾고, 거기에도 없으면 빈 목록으로 둔다.
- body에는 발문, 진술, 선택지를 넣지 않는다.
도구를 쓰지 않는다. JSON만: {"stem":"","body":"문단마다 줄을 바꾼다","units":[""],"combo":[""],"broken":false}

'''
def fix(i):
    x = R.IT.get(i, ''); tw = twin(x)
    def ok(z): c = R.gr(nz(z['stem']+z['body']+''.join(z['units'])), 6); a = R.gr(nz(x+tw), 6); assert z['units'] and len(c-a)/max(1, len(c)) < .25, 'new'; return True
    return k.ask(W/f'w/{Y}_{i}_r126.json', Q+'[문항]\n'+x[:6000]+('\n\n[다른 판. 순서와 번호가 다를 수 있다]\n'+tw if tw else ''), ok, 'medium', q1.O6)
def mut(i, z, tr):
    for r in range(3):
        y = k.ask(W/f'w/{Y}_{i}_m126_{r}.json', R.MQ+('앞서 만든 것은 답이 갈려 버렸다. 다른 조건을 바꾼다.\n\n' if r else '')+f'[발문] {z["stem"]}\n\n[본문]\n{z["body"]}\n\n[진술과 원래 판정]\n'+'\n'.join(f'{j}. {u} → {tr[j]}' for j, u in enumerate(z['units'])), lambda y: len(y['v']) == len(tr) and y['v'] != tr and any(a == c for a, c in zip(y['v'], tr)), 'high', q1.O6)
        if not y: continue
        b = z['body']+'\n\n[조건 바꾸기. 아래 내용이 위 본문의 해당 부분을 대신한다. 나머지는 그대로다]\n'+y['change']
        if all(s and s['v'] == y['v'] and not s['unsure'] for m in J for s in (R.solve(f'{Y}_{i}_m126_{r}a', z['stem'], y['body'], z['units'], m), R.solve(f'{Y}_{i}_m126_{r}b', z['stem'], b, z['units'], m))): return dict(y, tries=r+1)
def one(i):
    if str(i) in O: z, tr = O[str(i)], O[str(i)]['key']; new = None
    else:
        z = fix(i)
        if not z: return i, '정리 실패', None
        if z['broken']: return i, '그림이나 표가 없음', None
        z['combo'] = [re.sub('[^ㄱ-ㅎ]', '', c) for c in z['combo']]; tr = R.truth(i, z)
        if not tr: return i, '정답을 O·X로 못 바꿈', None
        P = [R.solve(f'{Y}_{i}_b126', z['stem'], z['body'], z['units'], m) for m in J]
        if not all(s and s['v'] == tr for s in P): return i, '풀이가 공식 정답과 다름', None
        z = dict(z, junk=[], key=tr, ans=R.KEY[i], why=P[0]['why'], mut=None)
    y = mut(i, z, tr); return i, '합격' if y else '변형 실패', dict(z, mut=y or z.get('mut'), dom=MS.get(i, {}).get('dom'), typ=MS.get(i, {}).get('typ')) if y else None
if __name__ == '__main__':
    N = 41 if Y > '2018' else 36; I = [i for i in range(1, N) if i in R.KEY and (str(i) not in O or not O[str(i)]['mut'])]
    with T(5) as e: Z = list(e.map(one, I))
    print(Y, len(I), [(i, s, MS.get(i, {}).get('typ')) for i, s, _ in Z]); (W/f'r126_{Y}.json').write_text(json.dumps({str(i): z for i, _, z in Z if z}, ensure_ascii=False))
