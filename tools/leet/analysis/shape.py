"""기출 493문항과 우리 문항의 선지 모양 비교(모델 호출 없음)."""
import json,re,statistics as S,random,collections,sys
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedGroupKFold,cross_val_predict
from sklearn.metrics import roc_auc_score
_a=sys.argv; sys.argv=['x']; import lab; sys.argv=_a
n=lambda s:len(re.sub(r'\s','',s)); JO=re.compile(r'(으로써|로써|으로서|로서|에게서|에서의|에서는|에서|에게|으로|이라는|라는|이다|하는|하여|했다|한다|하고|된다|되어|되는|이며|이나|까지|부터|보다|처럼|만을|과의|와의|들은|들이|들을|들의|들|은|는|이|가|을|를|의|에|로|과|와|도|만|며|고)$')
def stem(w): w=re.sub(r'[^가-힣A-Za-z0-9]','',w); return JO.sub('',w) if len(w)>2 else w
def F(q,P):
    c=q['ch']; L=[n(x) for x in c]; pw=re.sub(r'\s','',P); W=[[stem(w) for w in x.split()] for x in c]; W=[[w for w in x if len(w)>=2] or ['-'] for x in W]
    nw=[S.mean(w[:3] not in pw and w[:2]+'' not in pw for w in x) for x in W]; nw2=[S.mean(w not in pw for w in x) for x in W]
    PS=[re.sub(r'\s','',s) for s in re.split(r'(?<=다\.)\s',P)]; bi=lambda s:{s[i:i+2] for i in range(len(s)-1)}; PB=[bi(s) for s in PS]
    best=[]
    for x in c:
        b=bi(re.sub(r'\s','',x)); best.append(max(len(b&p)/max(1,len(b)) for p in PB) if b else 0)
    a=' '.join(c); sets=[set(x) for x in W]
    return dict(길이=S.mean(L),편차=S.pstdev(L)/S.mean(L),새말=S.mean(nw),새꼴=S.mean(nw2),한문장겹침=S.mean(best),공통어=S.mean(len(x&y)/len(x|y) for i,x in enumerate(sets) for y in sets[:i]),끝같음=5-len({x.rstrip('. ')[-3:] for x in c}),쉼표=S.mean(x.count(',') for x in c),달리=S.mean(bool(re.search('달리|반면|보다|비해',x)) for x in c),모두=S.mean(bool(re.search('모두|항상|반드시|모든|만이|유일|오직|언제나',x)) for x in c),하면서=S.mean(bool(re.search('하면서도|지만|으나|면서도|더라도',x)) for x in c),때문=S.mean(bool(re.search('때문|므로|기에 |따라서|아서|어서|여서',x)) for x in c),수있=S.mean('수 있' in x or '수 없' in x for x in c),아니라=S.mean('아니라' in x or '아닌' in x for x in c),본다=S.mean(bool(re.search('(본다|보았다|여긴다|여겼다|파악|간주|평가|이해|주장|비판)',x)) for x in c),따옴=S.mean(len(re.findall("[‘“'\"]",x)) for x in c))
def kind(q): return 'ㄱㄴㄷ' if max(map(n,q['ch']))<12 else '보기' if q.get('box') else '표지' if re.search('[㉠-㉦ⓐ-ⓔ]|\\[A',q['stem']) else '일반'
R=[]
for s in json.load(open('../jb/sets.json')):
    P=' '.join(s['para'])
    for q in s['items']:
        if q.get('bad') or not all(q['ch']) or max(map(n,q['ch']))>160 or kind(q)=='ㄱㄴㄷ': continue
        R.append((s['year'],s['id'],kind(q),F(q,P)))
def ours(v):
    o=[]
    for f in sorted(Path('q').glob(f'*2027*_{v}.json')):
        k=f.stem.rsplit('_',1)[0]
        for a in json.load(open(f))['questions']:
            q=dict(stem=a['stem'],box=a.get('bogi') or '',ch=a['choices'])
            if len(q['ch'])==5 and kind(q)!='ㄱㄴㄷ': o.append((v,k,kind(q),F(q,lab.REALT[k].split('\n1.')[0] if 0 else ' '.join(lab.ALL[k]['paragraphs']))))
    return o
def real27():
    o=[]
    for k in lab.ALL:
        if '2027' in k:
            for a in lab.ALL[k]['questions']:
                q=dict(stem=a['stem'],box=a.get('bogi') or '',ch=a['choices'])
                if len(q['ch'])==5 and kind(q)!='ㄱㄴㄷ': o.append(('R27',k,kind(q),F(q,' '.join(lab.ALL[k]['paragraphs']))))
    return o
if __name__=='__main__':
    G={'09-18':[r for r in R if r[0][:4]<'2019'],'19-26':[r for r in R if r[0][:4]>='2019'],'2027':real27(),**{v:ours(v+'1') for v in('I','E','W','V','N','PZ')}}
    G={k:v for k,v in G.items() if v}; print('문항 수',{k:len(v) for k,v in G.items()})
    for x in G['09-18'][0][3]: print(x.ljust(7),*[f"{k}:{S.mean(r[3][x] for r in v):.2f}" for k,v in G.items()])
    B=G['19-26']+G['2027']
    for v in ('I','E','W','V','N','PZ'):
        if v not in G: continue
        X=np.array([list(r[3].values()) for r in B+G[v]]); y=np.array([0]*len(B)+[1]*len(G[v])); g=[r[1] for r in B+G[v]]
        p=cross_val_predict(make_pipeline(StandardScaler(),LogisticRegression(C=.3,class_weight='balanced',max_iter=500)),X,y,groups=g,cv=StratifiedGroupKFold(5,shuffle=True,random_state=1),method='predict_proba')[:,1]; print(v,'가려내기 AUC',round(roc_auc_score(y,p),3))
