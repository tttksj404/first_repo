import subprocess,re,json,difflib,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
B=Path.home()/'Library/Mobile Documents/com~apple~CloudDocs/leet_기출'
Y={'2022':'hfdw20210725174746','2023':'dkst20220724200157','2025':'fqzb20250612113954','2026':'kmyc20250819180603'}
def page(a):
    g,o=a
    if not o.exists(): o.write_text(subprocess.run(['./vocr',str(g)],capture_output=True,text=True).stdout)
    return o.read_text()
def lines(y):
    if not list(Path('png').glob(f'{y}-*.png')): subprocess.run(['pdftoppm','-r','200','-png',str(B/(Y[y]+'.pdf')),f'png/{y}'],check=True)
    g=sorted(Path('png').glob(f'{y}-*.png'))
    with ThreadPoolExecutor(8) as e: T=list(e.map(page,[(x,Path('txt')/(x.stem+'.txt')) for x in g]))
    return [l for t in T for l in t.splitlines()]
S=lambda t:re.sub(r'\s','',t)
def main():
    old={p['id']:p['text'].split('\n문항 1.')[0] for p in json.load(open('../passages.json')) if p['src']=='real'}; out={}
    for y in Y:
        L=lines(y); cur=None; P={}
        for l in L:
            x,_,t=l.partition('\t'); t=t.strip() if _ else l.strip()
            m=re.search(r'\[\s*(\d+)\s*[~～∼\-–]\s*(\d+)\s*\]',t)
            if m and int(m[2])-int(m[1])==2: cur=f'R{y}_{m[1]}-{m[2]}'; P[cur]=[]; continue
            if cur and re.match(rf"{cur.split('_')[1].split('-')[0]}\s*[.,]\s*\S",t): cur=None
            if cur and _ and t and not re.search(r'홀수형|짝수형|제 ?1 ?교시|이 문제지|언어 ?이해|^\d{1,2}$|문항 수를',t): P[cur].append((float(x),t))
        for k,v in P.items():
            if not v: continue
            base=sorted(x for x,_ in v)[len(v)//3]; s=''
            for x,t in v: s+=('\n\n' if x-base>0.018 and s and re.search(r'[.?!)」』"”’]$',s) else ' ' if s else '')+t
            o=old.get(k,''); r=difflib.SequenceMatcher(None,S(s),S(o),autojunk=False).ratio() if o else 0
            out[k]={'text':s,'sim':round(r,3)}; w=s.split(); print(k,len(S(s)),len(S(o)),'문단',s.count('\n\n')+1,'일치',round(r,3),'어절',round(sum(map(len,w))/len(w),1),flush=True)
    json.dump(out,open('real_ocr.json','w'),ensure_ascii=False)
main()
