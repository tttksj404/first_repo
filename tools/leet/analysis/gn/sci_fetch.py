"""CC 라이선스 한국어 과학 논문을 OpenAlex에서 무작위로 뽑는다. robots.txt가 막는 곳은 건너뛴다."""
import json,random,re,subprocess,time,urllib.parse,urllib.request,urllib.robotparser,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; UA='Mozilla/5.0 (compatible; paper-reader)'
def get(u,n=60): return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=n).read()
FD='11|13|16|19|23|24|26|27|28|31|17|22|21'   # 생명·생화학·화학·지구·환경·면역·수학·의학·신경·물리·전산·공학·에너지
W={}
def q(a):
    ty,sd=a; u='https://api.openalex.org/works?'+urllib.parse.urlencode(dict(filter=f'language:ko,type:{ty},open_access.is_oa:true,best_oa_location.license:cc-by|cc-by-nc|cc-by-nc-nd|cc-by-sa|cc-by-nc-sa,primary_topic.field.id:{FD}',sample=200,seed=sd,per_page=200))
    try: return json.loads(get(u))['results']
    except Exception as e: print(ty,sd,e); return []
with ThreadPoolExecutor(3) as e:
    for r in e.map(q,[('review',1),('review',2),('article',1),('article',2),('article',3)]): W.update({w['id'].split('/')[-1]:w for w in r})
P=[(k,w,l['pdf_url']) for k,w in W.items() for l in w['locations'][:4] if l.get('pdf_url')]; seen=set(); P=[p for p in P if not(p[0] in seen or seen.add(p[0]))]; random.Random(5).shuffle(P)
RB={}
def allow(u):
    h=urllib.parse.urlparse(u); b=f'{h.scheme}://{h.netloc}'
    if b not in RB:
        r=urllib.robotparser.RobotFileParser()
        try: t=get(b+'/robots.txt',10).decode('utf-8','ignore'); r.parse(t.splitlines()); RB[b]=None if re.search(r'Disallow:\s*/\S*\.pdf',t,re.I) else r
        except urllib.error.HTTPError as e: r.parse([]); RB[b]=r if e.code==404 else None
        except Exception: RB[b]=None
    return RB[b] is not None and RB[b].can_fetch(UA,u)
import collections; print('후보',len(W),'PDF 주소',len(P),collections.Counter(urllib.parse.urlparse(u).netloc for _,_,u in P).most_common(8))
json.dump([(k,w['title'],(w['primary_topic'] or {}).get('field',{}).get('display_name'),u) for k,w,u in P],open(H/'cand.json','w'),ensure_ascii=False)
ok=[]; per=collections.Counter()
def one(p):
    k,w,u=p; f=H/'pdf'/f'{k}.pdf'
    try:
        if not f.exists():
            b=get(u,25)
            if b[:5]!=b'%PDF-' or len(b)>2e7: return None
            f.write_bytes(b)
        t=subprocess.run(['pdftotext',str(f),'-'],capture_output=True,text=True).stdout; ko=len(re.findall('[가-힣]',t)); return k,w['title'],(w['primary_topic'] or {}).get('subfield',{}).get('display_name'),urllib.parse.urlparse(u).netloc,ko
    except Exception: return None
Q=[]
for p in P:
    h=urllib.parse.urlparse(p[2]).netloc
    if per[h]<6 and allow(p[2]): per[h]+=1; Q.append(p)
    if len(Q)>=45: break
with ThreadPoolExecutor(6) as e: R=[r for r in e.map(one,Q) if r]
json.dump(R,open(H/'got.json','w'),ensure_ascii=False); print('받음',len(R),'한글 1만 3천 자 이상',sum(r[4]>=13000 for r in R))
for r in sorted(R,key=lambda r:-r[4]): print(r[4],r[2][:26],r[3][:26],(r[1] or '')[:60])
