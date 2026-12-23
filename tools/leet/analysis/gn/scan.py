import sqlite3,json,re,collections
from pathlib import Path
D=Path.home()/'Library/Containers/com.goodnotesapp.x/Data/Library'; c=sqlite3.connect(f"file:{D}/Databases/projection.sqlite?mode=ro",uri=True)
F=dict(c.execute('select id,name from folders where deleted=0')); up={}; docs=[]
for i,p,n,pw in c.execute('select item_id,parent_folder_id,item_name,item_passwordProtected from folder_to_folder_items where deleted=0'):
    if i in F: up[i]=p
    else: docs.append((i,p,n,pw))
def path(f):
    o=[]
    while f in F and len(o)<9: o.append(F[f]); f=up.get(f)
    return '/'.join(reversed(o))
live={x for x,in c.execute('select id from documents where deleted=0')}
R=[dict(id=i,name=n,folder=path(p),pw=pw) for i,p,n,pw in docs if i in live]
for r in R: r['pages']=sum(x or 0 for x, in c.execute('select page_range_count from attachments where document_id=?',(r['id'],)))
json.dump(R,open(Path(__file__).parent/'all.json','w'),ensure_ascii=False)
print('문서',len(R),'폴더',len(F)); 
for f,n in collections.Counter(r['folder'] for r in R).most_common(70): print(n,f[-70:])
