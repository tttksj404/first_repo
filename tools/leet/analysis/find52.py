"""find52: 기출 지문 핵심어 → KCI 검색 → 초록과 지문의 겹침으로 원본 후보를 고른다. LLM을 쓰지 않는다. 인자: 기출 id들 또는 all"""
import sys,re,os,json,math,html,time,collections,itertools,threading,urllib.parse,urllib.request,hashlib
from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
W=Path(__file__).resolve().parent; C=W/'c'; C.mkdir(exist_ok=True); sys.path[:0]=[str(W.parent/'jb'),str(W.parent)]; os.chdir(W.parent)
import lib as Lb; from align51 import Z,G
TX={k:v['text'] for k,v in Lb.LIB.items()}; TX['R2023_1-3']=open('item3/R2023_1-3.txt').read()
SEM=threading.Semaphore(5)
def get(url,data=None):
    f=C/(hashlib.md5((url+str(data)).encode()).hexdigest()+'.txt')
    if f.exists(): return f.read_text()
    for t in range(2):
        try:
            with SEM:
                r=urllib.request.Request(url,data=urllib.parse.urlencode(data).encode() if data else None,headers={'User-Agent':'Mozilla/5.0'}); s=urllib.request.urlopen(r,timeout=75).read().decode('utf-8','ignore'); time.sleep(.25)
            f.write_text(s); return s
        except Exception: time.sleep(3)
    return ''
J=sorted('에서는 에서의 으로서의 으로써 으로서 으로의 에게는 에서도 이라는 이라고 이라면 까지의 에서 에게 으로 부터 까지 이나 이란 이라 처럼 보다 마다 조차 라는 라고 로서 로써 와의 과의 하는 하여 하고 하지 하게 하기 한다 했다 되는 되어 된다 되고 들은 들이 들을 들의 들에 적인 적으로 은 는 이 가 을 를 의 에 와 과 도 로 만 들 한 된 인 할 적'.split(),key=lambda x:-len(x))
def stem(w):
    for _ in range(2):
        for j in J:
            if w.endswith(j) and len(w)-len(j)>=2: w=w[:-len(j)]; break
        else: break
    return w
ST={k:collections.Counter(stem(w) for w in re.findall(r'[가-힣]{2,}',t)) for k,t in TX.items()}
DF=collections.Counter(w for c in ST.values() for w in c)
def terms(k,n=9):
    c=ST[k]; sc={w:(1+math.log(v))*math.log(len(TX)/DF[w])*(1.0 if len(w)<=6 else .8) for w,v in c.items() if (v>=2 or len(c)<150)}
    return sorted(sc,key=lambda w:-sc[w])[:n]
U1='https://www.kci.go.kr/kciportal/po/search/poArtiSearList.kci'; U2='https://www.kci.go.kr/kciportal/ci/sereArticleSearch/ciSereArtiView.kci?sereArticleSearchBean.artiId='
def search(q):
    s=get(U1,{'poSearchBean.conditionList':'KEYALL','poSearchBean.keywordList':q,'poSearchBean.docsCount':20}); o={}
    for m in re.finditer(r"fnArtiDetail\('(ART\d+)'\)[^>]*class=\"subject\">(.*?)</a>",s,re.S): o[m[1]]=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',m[2]))).strip()
    return o
def detail(a):
    s=get(U2+a); y=re.search(r'citation_(?:publication_)?date"\s+content="(\d{4})',s) or re.search(r'(19|20)\d\d(?=[,.\s]*(?:vol|Vol|,))',s)
    ab=' '.join(html.unescape(m) for m in re.findall(r'(?:citation_abstract|og:description|name="description")"?\s+content="([^"]*)"',s)); b=re.search(r'(?:초록|Abstract)(.{200,6000}?)(?:키워드|참고문헌|인용현황)',re.sub(r'\s+',' ',html.unescape(re.sub(r'<script.*?</script>|<[^>]+>',' ',s,flags=re.S))),re.S)
    kw=' '.join(re.findall(r'citation_keywords?"\s+content="([^"]*)"',s)); return (int(y[0][-4:]) if y else 0, ab+' '+(b[1] if b else '')+' '+kw, bool(re.search(r"fncDown\('|원문 ?보기|KCI 원문",s)))
B4=collections.Counter(g for t in TX.values() for g in G(Z(t),3))
def score(k,txt):
    q=G(Z(TX[k]),3); a=G(Z(txt),3); w=lambda g:math.log(len(TX)/B4[g]) if B4[g] else 0
    if not a: return 0
    h=sum(w(g) for g in q&a); wa=lambda g:math.log(len(TX)/max(1,B4[g])); return h/math.sqrt(sum(map(wa,a))+60)
def run(k):
    f=W/f'{k}.json'
    if f.exists(): return k,json.loads(f.read_text())
    T=terms(k); Q=[' '.join(p) for p in itertools.combinations(T[:4],2)]+[f'{T[0]} {x}' for x in T[4:7]]+T[:2]
    H=collections.Counter(); N={}
    for q in Q:
        r=search(q)
        for i,(a,t) in enumerate(r.items()): H[a]+=1/(1+.1*i)/math.sqrt(len(r)); N[a]=t
    pre=sorted(N,key=lambda a:-(H[a]*2+score(k,N[a])))[:14]; ey=int(k[1:5]); o=[]
    for a in pre:
        y,ab,dl=detail(a); 
        if y and y>=ey: continue
        o.append((round(score(k,N[a]+' '+ab),2),a,y,N[a],len(ab)))
    o.sort(reverse=True); f.write_text(json.dumps({'terms':T,'n':len(N),'top':o[:8]},ensure_ascii=False)); return k,json.loads(f.read_text())
if __name__=='__main__':
    K=sorted(TX,key=lambda k:-int(k[1:5])) if sys.argv[1]=='all' else sys.argv[1:]
    with ThreadPoolExecutor(6) as e:
        for k,r in e.map(run,K): print(k,r['terms'][:6],r['n'],'|',[(x[0],x[2],x[3][:44]) for x in r['top'][:3]],flush=True)
