import json,subprocess,fitz,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; (H/'png').mkdir(exist_ok=True); (H/'raw').mkdir(exist_ok=True); V=str(H.parent/'ocr/vocr'); R=json.load(open(H/'list.json'))
def page(a):
    k,i,f=a; r=subprocess.run([V,f,'--single-column'],capture_output=True,text=True); return a,'\n'.join(x.split('\t')[-1] for x in r.stdout.splitlines())
J=[]
for r in R:
    k=r['k']
    if r['n']: (H/'raw'/f'{k}.txt').write_text(subprocess.run(['pdftotext',f'{H}/pdf/{k}.pdf','-'],capture_output=True,text=True).stdout); continue
    d=fitz.open(H/'pdf'/f'{k}.pdf')
    for i,p in enumerate(d):
        f=str(H/'png'/f'{k}_{i:02d}.png'); p.get_pixmap(dpi=200).save(f); J.append((k,i,f))
O={}
with ThreadPoolExecutor(6) as e:
    for (k,i,f),t in e.map(page,J): O.setdefault(k,{})[i]=t
for k,p in O.items(): (H/'raw'/f'{k}.txt').write_text('\f'.join(p[i] for i in sorted(p)))
for k in O: t=(H/'raw'/f'{k}.txt').read_text(); print(k,len(re.sub(r'\s','',t)),len(re.findall('[가-힣]',t)),re.sub(r'\s+',' ',t)[:70])
print('DONE')
