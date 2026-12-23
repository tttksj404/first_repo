"""굿노트의 언어이해 교재·분석·기출을 읽기 전용으로 복사하고 글자를 뽑는다."""
import sqlite3,json,shutil,re,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent; D=Path.home()/'Library/Containers/com.goodnotesapp.x/Data/Library'
c=sqlite3.connect(f"file:{D}/Databases/projection.sqlite?mode=ro",uri=True); R=json.load(open(H.parent/'gn/all.json')); L=[]
W=[r for r in R if not r['pw'] and '논문' not in r['folder'] and '추리' not in r['folder']+r['name'] and re.search('언어이해|이재빈|언어 방법론|출제원리|모의고사 정리|리트 분석|Leet bible|LEET 홀수|리트 기출 원본',r['folder']+' '+r['name'],re.I) and not re.search('PRINCIPLE|복습용|답지',r['name']+r['folder'])]
W.sort(key=lambda r:(r['folder'],r['name'],r['id']))
for n,r in enumerate(W):
    A=[p for p, in c.execute('select path from attachments where document_id=?',(r['id'],)).fetchall()]; k=f'j{n:03d}'; o=[]
    for i,p in enumerate(A):
        s=D/'Attachments'/p
        if s.exists() and s.open('rb').read(5)==b'%PDF-': f=H/'pdf'/f'{k}_{i}.pdf'; f.exists() or shutil.copy2(s,f); t=subprocess.run(['pdftotext','-layout',str(f),'-'],capture_output=True,text=True).stdout; o.append(t)
    (H/'raw'/f'{k}.txt').write_text('\n'.join(o)); L.append(dict(k=k,name=r['name'],folder=r['folder'],pages=r['pages'],att=len(A),pdf=len(o),ko=len(re.findall('[가-힣]',''.join(o))),id=r['id']))
json.dump(L,open(H/'list.json','w'),ensure_ascii=False,indent=0); print(len(L))
for x in L: print(x['k'],x['pages'],x['att'],x['pdf'],x['ko'],x['folder'].split('/')[-1][-14:],'|',x['name'][-44:])
