import sys,json,re
from pathlib import Path
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'gn')]
from clean import clean,z
gram=lambda t,n=12:{t[i:i+n] for i in range(0,len(t)-n,3)}; full=lambda t,n=12:{t[i:i+n] for i in range(len(t)-n)}
L=json.load(open(H/'list.json')); T={r['k']:clean((H/'raw'/f"{r['k']}.txt").read_text()) for r in L if (H/'raw'/f"{r['k']}.txt").exists()}; [ (H/'src'/f'{k}.md').write_text(t) for k,t in T.items()]
O={p.stem:full(z(p.read_text(errors='ignore'))) for d in('sources','new/src','gn/src') for p in (C/d).glob('*.md')}
P=json.load(open(C/'ocr/real_ocr.json')); N={k:full(z(v['text'])) for k,v in P.items()}
keep={}; F={}
for r in L:
    k=r['k']
    if k not in T: print(k,'아직',r['name'][:30]); continue
    g=gram(z(T[k])); m=lambda S:max(((len(g&v)/max(1,len(g)),n) for n,v in S.items()),default=(0,'')); a,b=m(O),m(F); d=max(((len(g&v),n) for n,v in N.items()),default=(0,'')); ko=len(z(T[k]))
    why='사용함:'+a[1][:14] if a[0]>.3 else '중복:'+b[1] if b[0]>.3 else '짧음' if ko<9000 else ''
    if d[0]>5: why=why or f'기출 원전 의심:{d[1]}({d[0]})'
    F[k]=full(z(T[k]))
    if not why: keep[k]=r['name']
    print(k,ko,why or '-',re.sub(r'\s+',' ',(r['name'] if not r['name'].startswith('KCI') else T[k][:90]))[:58])
json.dump(keep,open(H/'keep.json','w'),ensure_ascii=False,indent=0); print('쓸 수 있음',len(keep),'/',len(L))
