"""map137의 논증 지도를 플러그인이 읽는 파일 하나로 묶는다. python map138.py [write]"""
import json, sys, pathlib, re
R = pathlib.Path.home()/'.cache/leet_work'; B = pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note/03. Knowledge/LEET 200일 읽기'
keep = {f.name.split('_t_')[0] for f in (R/'map137/w').glob('R*_t_*.json')}; ar = {i for i in keep if all(json.loads(f.read_text())['type'] == '논증' for f in (R/'map137/w').glob(f'{i}_t_*.json'))}
note = set(); s = ''
for l in (B/'04. 추리논증 유형별.md').read_text().split('\n'):
    if l.startswith('## '): s = l
    elif s.startswith(('## 논증 분석', '## 논쟁·반론', '## 평가·문제')): note |= {f'{d}#{n}' for d, n in re.findall(r'추리 (\d{4}-\d\d-\d\d)#(\d+)번째', l)}
M = {}
for f in (R/'map137/out').glob('*.json'):
    z = json.loads(f.read_text())
    if z['id'] in ar or z['id'] in note: M[z['id']] = dict(c=[dict(s=x['s'], up=x['up'], rel=x['rel'], ok=x['ok']) for x in z['c']], hid=z['hid'])
print('기출', len(ar), '노트', len(note), '지도 있음: 기출', sum(i[0] == 'R' for i in M), '노트', sum(i[0] != 'R' for i in M), '없는 노트', sorted(note-set(M)))
if sys.argv[1:] == ['write']: (B/'시간 재기/논증지도.json').write_text(json.dumps(M, ensure_ascii=False))
