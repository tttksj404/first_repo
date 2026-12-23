import sqlite3,json,re,shutil,collections
from pathlib import Path
H=Path(__file__).resolve().parent; D=Path.home()/'Library/Containers/com.goodnotesapp.x/Data/Library'
f=sqlite3.connect(f'file:{D}/Databases/fts.sqlite?mode=ro',uri=True); p=sqlite3.connect(f'file:{D}/Databases/projection.sqlite?mode=ro',uri=True); L=json.load(open(H/'list.json')); A=collections.defaultdict(list)
for pg,t,e in f.execute('select page_id,text,engine_type from annotation_text_content'): A[pg].append(t or '')
for x in L:
    if '추리' in x['name']: continue
    P=p.execute('select id from pages where document_id=? and deleted=0 order by position',(x['id'],)).fetchall(); o=[]
    for i,(g,) in enumerate(P):
        t='\n'.join(A.get(g,[])).strip()
        if t: o.append(f'[{i+1}쪽]\n{t}')
    s='\n\n'.join(o); n=len(re.findall('[가-힣]',s)); x['ann']=n
    if n: (H/'ann'/f"{x['k']}.txt").write_text(s)
    if x['k'] in('j008','j009','j010','j081','j082','j084','j085') or x['k']>='j099':
        for i,(a,) in enumerate(p.execute('select path from attachments where document_id=?',(x['id'],)).fetchall()):
            s=D/'Attachments'/a; h=s.open('rb').read(4) if s.exists() else b''; e='jpg' if h[:2]==b'\xff\xd8' else 'png' if h[:2]==b'\x89P' else 'heic' if h[:3]==b'\0\0\0' else ''
            if e: q=H/'img'/f"{x['k']}_{i:02d}.{e}"; q.exists() or shutil.copy2(s,q)
print([(x['k'],x['name'][-22:],x['ann']) for x in L if x.get('ann')])
