import sqlite3,json,shutil,re,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent; D=Path.home()/'Library/Containers/com.goodnotesapp.x/Data/Library'
c=sqlite3.connect(f"file:{D}/Databases/projection.sqlite?mode=ro",uri=True); O=json.load(open('/private/tmp/claude-501/s/228095317501/scratchpad/gn.json')); R=[]
for n,x in enumerate(O):
    for j,(p,) in enumerate(c.execute('select path from attachments where document_id=?',(x['id'],)).fetchall()):
        s=D/'Attachments'/p
        if not s.exists() or s.open('rb').read(5)!=b'%PDF-': print('건너뜀',x['name'][:30],s.exists()); continue
        k=f'g{n:02d}_{j}'; shutil.copy2(s,H/'pdf'/f'{k}.pdf')
        subprocess.run(['pdftotext','-layout',H/'pdf'/f'{k}.pdf',H/'txt'/f'{k}.txt'],stderr=subprocess.DEVNULL)
        t=(H/'txt'/f'{k}.txt').read_text(errors='ignore'); pg=t.count('\f'); R.append(dict(k=k,name=x['name'],folder=x['folder'],pages=pg,ko=len(re.findall('[가-힣]',t)),n=len(re.sub(r'\s','',t))))
json.dump(R,open(H/'list.json','w'),ensure_ascii=False,indent=0)
for r in R: print(r['k'],r['pages'],r['n'],r['ko'],r['folder'][:6],r['name'][:44])
