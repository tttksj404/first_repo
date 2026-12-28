"""글자 인식이 깨진 기출 쪽 그림을 두 모델이 따로 옮겨 적고 견준다. python page121.py 그림폴더 학년도 → ~/.cache/leet_work/page121/학년도.txt"""
import sys, re, json, subprocess, pathlib, difflib
from concurrent.futures import ThreadPoolExecutor as T
PG, Y = pathlib.Path(sys.argv[1]), sys.argv[2]; W = pathlib.Path.home()/'.cache/leet_work/page121'; W.mkdir(parents=True, exist_ok=True)
Q = '''이 그림 파일을 Read로 열어 시험지 한 단의 글을 글자 그대로 옮겨 적는다: {p}
맞춤법이 이상해도 고치지 않고, 빠뜨리거나 보태지 않는다. 문단 안의 줄바꿈은 이어 붙이고 문단마다 줄을 바꾼다. 문항 번호는 줄 맨 앞에 "3. " 꼴로, <보기>·<상황> 같은 이름표와 ㄱ. ㄴ. ㄷ., ①~⑤는 줄을 바꿔 적는다. 쪽 번호와 머리말, 잘린 과목 이름은 뺀다. 밑줄은 적지 않고 ㉠㉡은 적는다. 표는 칸을 | 로 나눠 적고, 글로 옮길 수 없는 그림은 [그림]이라고 적는다. 글이 없으면 [빈 단]이라고만 적는다. 옮긴 글만 답한다.'''
def one(a):
    p, m = a; o = W/f'{p.stem}_{m}.txt'
    if o.exists(): return
    for _ in range(3):
        try: r = subprocess.run(['claude', '-p', Q.format(p=p), '--model', m, '--allowedTools', 'Read', '--add-dir', str(PG)], capture_output=True, text=True, timeout=400, cwd=PG, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired: continue
        if r.returncode == 0 and r.stdout.strip() and 'limit' not in r.stdout[:80]: o.write_text(r.stdout.strip()); return
    print('실패', p.stem, m, r.stdout[:120], flush=True)
M = ('claude-opus-5-6', 'claude-fable-5-2'); P = sorted(PG.glob(Y+'_*.png'))
with T(10) as e: list(e.map(one, [(p, m) for p in P for m in M]))
nz = lambda t: re.sub(r'[\s|]', '', t); D = []; X = []
for p in P:
    a, b = ((W/f'{p.stem}_{m}.txt').read_text() for m in M); X.append('' if '[빈 단]' in a else a); s = difflib.SequenceMatcher(None, nz(a), nz(b), autojunk=False)
    D += [(p.stem, nz(a)[max(0, i-8):i]+'【'+nz(a)[i:j]+'】'+nz(a)[j:j+5], nz(b)[k:l]) for o, i, j, k, l in s.get_opcodes() if o != 'equal']
(W/f'{Y}.txt').write_text('\n'.join(X)); (W/f'{Y}_diff.json').write_text(json.dumps(D, ensure_ascii=False)); print(Y, '글자', sum(len(nz(x)) for x in X), '다른 곳', len(D)); [print(*d) for d in D[:40]]
