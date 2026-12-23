import re,json,statistics as S
from pathlib import Path
H=Path(__file__).resolve().parent; C='①②③④⑤'; out=[]
def join(L):
    s=''
    for l in L:
        l=l.strip()
        if not l: continue
        # 줄 끝에서 잘린 낱말: 조판 줄바꿈이 어절 가운데 오면 붙이고, 아니면 띄운다(원문 PDF의 줄 끝 공백이 사라져 정확히 알 수 없어 통계에는 공백을 빼고 센다)
        s+=(' ' if s else '')+l
    return re.sub(r'\s+',' ',s)
def mark(t):
    r=[]
    for c in t.split('\f@@'):
        L=c.replace('\f','\n').split('\n'); I=[len(l)-len(l.lstrip()) for l in L if len(re.findall('[가-힣]',l))>=22]; b=S.mode(I) if I else 0
        for i,l in enumerate(L):
            k=len(re.findall('[가-힣]',l)); d=len(l)-len(l.lstrip())
            if re.match(r'\s*\d{1,2}(\s+\d{1,2})?\s*$',l) or re.search('언\s*어\s*이\s*해?\s*$|홀수형\s*$|짝수형\s*$',l): continue
            r.append(('¶' if k>=12 and b+1<=d<=b+4 and not re.match(r'\s*[①-⑤]',l) else '')+l)
    return '\n'.join(r)
for f in sorted((H/'col').glob('*.txt')):
    y=f.stem; t=mark(f.read_text()); t=re.sub(r'(?m)^\s*\[\s*$','',t); L=t.split('\n')
    heads=[(i,m) for i,l in enumerate(L) if (m:=re.search(r'\[?\s*(\d+)\s*[～~∼\-–]\s*(\d+)\s*\]\s*다음',l))]
    for n,(i,m) in enumerate(heads):
        a,b=int(m[1]),int(m[2]); B=L[i+1:heads[n+1][0] if n+1<len(heads) else None]; q=[]
        for j,l in enumerate(B):
            k=re.match(r'\s{0,12}(\d{1,2})\s*\.\s*[^\d\s]',l)
            if k and int(k[1])==a+len(q) and int(k[1])<=b: q.append(j)
        if not q: print(y,a,b,'문항 없음'); continue
        P=B[:q[0]]; para=[]
        for l in P:
            if not l.strip('¶ ') or re.match(r'\s*[\[(]?[가-힣]?\s*$',l): continue
            if l[0]=='¶' or not para: para.append([l.strip('¶')])
            else: para[-1].append(l)
        Q=[]
        for z,j in enumerate(q):
            E=B[j:q[z+1] if z+1<len(q) else None]; tx='\n'.join(E).replace('¶',''); pos=[tx.find(c) for c in C]
            if min(pos)<0 or pos!=sorted(pos): Q.append(dict(no=a+z,bad=1)); continue
            head=tx[:pos[0]]; ch=[join(tx[pos[k]+1:(pos[k+1] if k<4 else None)].split('\n')) for k in range(5)]; h=join(head.split('\n')); st=re.match(r'\d+\s*\.\s*(.*?[?])(.*)',h); Q.append(dict(no=a+z,stem=st[1] if st else h,box=st[2].strip() if st else '',ch=ch))
        out.append(dict(id=f'{y}_{a}-{b}',year=y,para=[join(p) for p in para],items=Q))
json.dump(out,open(H/'sets.json','w'),ensure_ascii=False,indent=0)
import collections
print(len(out),'세트',sum(len(s['items']) for s in out),'문항',sum(1 for s in out for q in s['items'] if q.get('bad')),'문항 실패'); c=collections.defaultdict(list)
for s in out: c[s['year']].append((len(s['para']),len(re.sub(r'\s','',''.join(s['para'])))))
for y in c: print(y,c[y])
