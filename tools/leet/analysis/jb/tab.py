import fitz,json,re
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
H=Path(__file__).resolve().parent; F=sorted((H/'pdf').glob('j001_*.pdf'))
def pg(a):
    f,i=a; d=fitz.open(f); r=[]
    for t in d[i].find_tables().tables: r+=[[(c or '').strip() for c in x] for x in t.extract()]
    return r,d[i].get_text()[:0]
if __name__=='__main__':
    J=[(str(f),i) for f in F for i in range(len(fitz.open(f)))]
    with ProcessPoolExecutor(6) as e: R=list(e.map(pg,J))
    json.dump([x for x,_ in R],open(H/'tab.json','w'),ensure_ascii=False)
    print(len(J),[len(x) for x,_ in R][:40]); print([len(c) for c in R[5][0][:6]]); 
    for r in R[3][0][:3]: print([re.sub(r'\s+',' ',c)[:300] for c in r])
