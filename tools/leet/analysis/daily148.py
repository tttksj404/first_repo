"""날마다 푸는 추리 노트를 폰 화면에 보이는 글만으로 풀 수 있는지 읽힌다. python daily148.py. 결과는 past133/daily148"""
import json, re, subprocess, unicodedata as U
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
W = Path.home()/'.cache/leet_work/past133/daily148'; W.mkdir(exist_ok=True)
D = Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기/추리논증'
def ask(f, m):
    n = U.normalize('NFC', f.stem); o = W/f'{n}_{m}.json'
    if o.exists(): return json.loads(o.read_text())
    t = '\n'.join(l for l in f.read_text().split('---', 2)[2].split('\n') if not l.startswith('>'))
    q = ('시험 문항 몇 개가 휴대폰 화면에 이렇게 보인다. 수험생이 이 화면만 보고 ㄱ, ㄴ, ㄷ 같은 진술을 판정할 수 있는지 문항마다 본다. 답을 맞힐 필요는 없고 기억에 기대지 않는다. 정답 칸은 일부러 뺐다.\n판정에 필요한 그림, 그래프, 표의 칸, 기호나 수식이 빠졌거나 글이 끊기거나 뒤섞여 판정할 수 없으면 "안 됨", 그림이 없어도 글로 다 설명되면 "됨"이다. why는 "안 됨"일 때만 한 줄 적는다.\n도구를 쓰지 않는다. JSON만: {"r":[{"no":1,"read":"됨","why":""}]}\n\n'+t)
    for _ in range(2):
        try:
            r = subprocess.run(['claude', '-p', '--model', m, '--output-format', 'text'], input=q, capture_output=True, text=True, timeout=200, cwd=W).stdout; z = json.loads(re.search(r'\{.*\}', r, re.S)[0]); assert z['r']; o.write_text(json.dumps(z, ensure_ascii=False)); return z
        except Exception as e: err = e
    print('못 물음', n, type(err).__name__); return dict(r=[dict(no=0, read='안 됨', why='못 물음')])
F = sorted(D.glob('*.md'))
with ThreadPoolExecutor(6) as e: Z = list(e.map(lambda f: ask(f, 'claude-sonnet-5-6'), F))
B = [f for f, z in zip(F, Z) if any(e['read'] == '안 됨' for e in z['r'])]
with ThreadPoolExecutor(6) as e: Y = list(e.map(lambda f: ask(f, 'claude-opus-5-6'), B))
print('노트', len(F), '문항', sum(len(z['r']) for z in Z), '한 모델이 안 됨', len(B))
for f, y in zip(B, Y):
    z = ask(f, 'claude-sonnet-5-6')
    for n, r in (('sonnet', z), ('opus', y)):
        for e in r['r']:
            if e['read'] == '안 됨': print(' ', U.normalize('NFC', f.stem), n, e['no'], e['why'][:110])
