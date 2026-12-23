import sqlite3,json,shutil,re,subprocess,fitz,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; G=H.parent/'gn'; D=Path.home()/'Library/Containers/com.goodnotesapp.x/Data/Library'; V=str(H.parent/'ocr/vocr'); t0=time.time()
c=sqlite3.connect(f"file:{D}/Databases/projection.sqlite?mode=ro",uri=True); R=json.load(open(G/'all.json')); used={x['name'] for x in json.load(open(G/'list.json'))}
P=[r for r in R if not r['pw'] and r['name'] not in used and '평소 읽을' not in r['folder'] and 13<=r['pages']<=80 and ('논문' in r['folder'] or r['name'].startswith('KCI_FI'))]; P.sort(key=lambda r:r['id']); L=[]; J=[]
for n,r in enumerate(P):
    for p, in c.execute('select path from attachments where document_id=?',(r['id'],)).fetchall()[:1]:
        s=D/'Attachments'/p; k=f'h{n:02d}'
        if not s.exists() or s.open('rb').read(5)!=b'%PDF-': print('건너뜀',r['name'][:30]); continue
        f=H/'pdf'/f'{k}.pdf'; f.exists() or shutil.copy2(s,f); t=subprocess.run(['pdftotext',str(f),'-'],capture_output=True,text=True).stdout; ko=len(re.findall('[가-힣]',t)); L.append(dict(k=k,name=r['name'],folder=r['folder'],n=ko,ocr=ko<5000))
        if ko>=5000: (H/'raw'/f'{k}.txt').write_text(t)
        elif not (H/'raw'/f'{k}.txt').exists(): J.append(k)
json.dump(L,open(H/'list.json','w'),ensure_ascii=False,indent=0); print('문서',len(L),'글자 인식 필요',len(J),round(time.time()-t0),'초',flush=True)
def ren(k):
    d=fitz.open(H/'pdf'/f'{k}.pdf'); o=[]
    for i,p in enumerate(d):
        f=H/'png'/f'{k}_{i:02d}.png'; f.exists() or p.get_pixmap(dpi=170).save(f); o.append((k,i,str(f)))
    return o
O={}
def rd(a): k,i,f=a; return a,'\n'.join(x.split('\t')[-1] for x in subprocess.run([V,f,'--single-column'],capture_output=True,text=True).stdout.splitlines())
for k in J:
    with ThreadPoolExecutor(6) as e: z=[t for _,t in e.map(rd,ren(k))]
    (H/'raw'/f'{k}.txt').write_text('\f'.join(z)); print(k,len(re.findall('[가-힣]',''.join(z))),flush=True)
print('DONE',round(time.time()-t0),'초')
