"""verify93: build blind passage batch, then score against PREREG criteria.
usage: build_and_score.py build | score"""
import sys,json,os,re,random,glob,statistics as st
from pathlib import Path
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_blind_eval import parse_mc_markdown, render_verbal_set
H=Path(__file__).parent; B=H.parent; J=B/'judge'/'verify93_psg'
V=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT'))
def paras_of(text): return [p for p in re.split(r'\n\s*\n',text) if p.strip()]
def collect():
    items=[]
    for s in json.load(open(B/'real/verbal_2027_clean.json'))['sets']:
        if s['range'] in ['1-3','4-6','7-9','13-15','22-24','28-30']:
            items.append(('real',f"2027 {s['range']}",s['paragraphs']))
    for f in sorted((H/'real_clean').glob('*.json')):
        r=json.load(open(f))
        if r['ratio']>=0.99 and len(r['paragraphs'])<=9: items.append(('real',f"{r['year']} {r['range']}",r['paragraphs']))
    for d in range(80,89):
        fs=sorted(V.glob(f'LEET_언어_Day{d}_*.md'))
        if fs: items.append(('gen',fs[0].name,paras_of(parse_mc_markdown(fs[0])['passage'])))
    return items
if sys.argv[1]=='build':
    items=collect(); random.seed(93); random.shuffle(items)
    (J/'items').mkdir(parents=True,exist_ok=True); key={}
    for i,(b,o,p) in enumerate(items,1):
        iid=f'P{i:02d}'; key[iid]={'batch':b,'origin':o}
        (J/'items'/f'{iid}.txt').write_text(render_verbal_set(p,[]))
    json.dump(key,open(J/'key.json','w'),ensure_ascii=False,indent=1)
    print('items',len(items),'real',sum(b=='real' for b,_,_ in items),'gen',sum(b=='gen' for b,_,_ in items))
else:
    from sklearn.metrics import roc_auc_score
    import numpy as np
    key=json.load(open(J/'key.json')); per={}
    for f in glob.glob(str(B/'diag'/'passage_only_verify93'/'*.json')):
        iid=os.path.basename(f).split('_')[0]; per.setdefault(iid,[]).append(json.load(open(f))['p_real'])
    m={i:st.mean(v) for i,v in per.items()}
    R=[m[i] for i in m if key[i]['batch']=='real']; G=[m[i] for i in m if key[i]['batch']=='gen']
    auc=roc_auc_score([1]*len(R)+[0]*len(G),R+G)
    rng=np.random.default_rng(0); boots=[]
    for _ in range(2000):
        r=rng.choice(R,len(R)); g=rng.choice(G,len(G))
        if len(set(r))+len(set(g))>2: boots.append(roc_auc_score([1]*len(r)+[0]*len(g),list(r)+list(g)))
    lo,hi=np.percentile(boots,[2.5,97.5])
    p50r=sum(x>=50 for x in R)/len(R); p50g=sum(x>=50 for x in G)/len(G)
    res={'n_real':len(R),'n_gen':len(G),'mean_real':round(st.mean(R),1),'mean_gen':round(st.mean(G),1),
         'P1':st.mean(G)>=st.mean(R)-5,'auc':round(auc,3),'auc95':[round(lo,3),round(hi,3)],'P2':auc<=0.65,
         'ge50_real':round(p50r,2),'ge50_gen':round(p50g,2),'P3':p50g>=p50r-0.15,
         'per_gen':{key[i]['origin']:[round(m[i],1),sorted(per[i])] for i in m if key[i]['batch']=='gen'},
         'per_real':{key[i]['origin']:round(m[i],1) for i in m if key[i]['batch']=='real'}}
    json.dump(res,open(H/'result_primary.json','w'),ensure_ascii=False,indent=1)
    print({k:res[k] for k in ['n_real','n_gen','mean_real','mean_gen','P1','auc','auc95','P2','ge50_real','ge50_gen','P3']})
