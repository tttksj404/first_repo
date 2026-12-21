import re,json,os
from pathlib import Path
T=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/02. Resources/LEET/01. 기출 텍스트화'))
B=Path(os.path.expanduser('~/Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet_2027_quality'))
files={2022:T/'2022학년도 언어이해 문제 및 정답'/'2022_LEET_언어이해(홀수형)_배포용.md',2023:T/'2023학년도 언어이해 문제 및 정답'/'언어이해홀수형.md'}
for y in (2024,2025,2026): files[y]=T/f'{y}학년도 언어이해 문제 및 정답'/f'{y}_LEET_언어이해(홀수형).md'
out=[]
for y,f in files.items():
    t=f.read_text()
    parts=re.split(r'\[\s*(\d+)\s*[~∼～]\s*(\d+)\s*\]\s*다음\s*글을\s*읽고[^\n]*\n',t)
    for i in range(1,len(parts),3):
        a,b,body=parts[i],parts[i+1],parts[i+2]
        m=re.search(r'\n\s*'+a+r'\s*\.\s*\S',body)
        psg=(body[:m.start()] if m else body[:4000])
        psg=re.sub(r'(?m)^.*(언어이해|홀수형|^\s*-?\s*\d+\s*-?\s*$|\d+\s*/\s*\d+).*$','',psg).strip()
        out.append({'id':f'R{y}_{a}-{b}','year':y,'src':'real','text':psg})
for s in json.load(open(B/'real/verbal_2027.json'))['sets']:
    out.append({'id':f"R2027_{s['range']}",'year':2027,'src':'real','text':'\n\n'.join(s['paragraphs'])})
import sys; sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_blind_eval import parse_mc_markdown
V=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT'))
for d in range(89,152):
    fs=sorted(V.glob(f'LEET_언어_Day{d}_*.md'))
    if fs: out.append({'id':f'G{d}','year':0,'src':'gen','name':fs[0].name,'text':parse_mc_markdown(fs[0])['passage']})
json.dump(out,open(Path(__file__).parent/'passages.json','w'),ensure_ascii=False,indent=0)
from collections import Counter
print(Counter((o['src'],o['year']) for o in out)); print('short',[(o['id'],len(re.sub(r'\s','',o['text']))) for o in out if len(re.sub(r'\s','',o['text']))<1000])
