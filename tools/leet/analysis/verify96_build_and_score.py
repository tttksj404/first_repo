"""verify94: build | score"""
import sys,json,os,re,random,glob,statistics as st
from pathlib import Path
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_blind_eval import parse_mc_markdown, render_verbal_set
H=Path(__file__).parent; B=H.parent; J=B/'judge'/'verify96_psg'
V=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT'))
def paras_of(text): return [p for p in re.split(r'\n\s*\n',text) if p.strip()]
def collect():
    items=[]
    for s in json.load(open(B/'real/verbal_2027_clean.json'))['sets']:
        if s['range'] in ['1-3','4-6','7-9','13-15','22-24','28-30']: items.append(('real27',f"2027 {s['range']}",s['paragraphs']))
    for k,v in json.load(open(H/'real2027_rest_clean.json')).items(): items.append(('real27',f"2027 {k}",v['paragraphs']))
    for lo,hi,b in ((107,116,'gen96'),(98,107,'gen95'),(89,98,'gen94')):
        for d in range(lo,hi):
            fs=sorted(V.glob(f'LEET_언어_Day{d}_*.md'))
            if fs: items.append((b,fs[0].name,paras_of(parse_mc_markdown(fs[0])['passage'])))
    return items
def auc_ci(R,G):
    from sklearn.metrics import roc_auc_score
    import numpy as np
    a=roc_auc_score([1]*len(R)+[0]*len(G),R+G); rng=np.random.default_rng(0); bs=[]
    for _ in range(2000):
        r=list(rng.choice(R,len(R))); g=list(rng.choice(G,len(G)))
        if len(set(r+g))>1: bs.append(roc_auc_score([1]*len(r)+[0]*len(g),r+g))
    return round(a,3),[round(float(x),3) for x in np.percentile(bs,[2.5,97.5])]
if sys.argv[1]=='build':
    items=collect(); random.seed(96); random.shuffle(items)
    (J/'items').mkdir(parents=True,exist_ok=True); key={}
    for i,(b,o,p) in enumerate(items,1):
        iid=f'Q{i:02d}'; key[iid]={'batch':b,'origin':o}; (J/'items'/f'{iid}.txt').write_text(render_verbal_set(p,[]))
    json.dump(key,open(J/'key.json','w'),ensure_ascii=False,indent=1)
    from collections import Counter; print(Counter(b for b,_,_ in items))
else:
    key=json.load(open(J/'key.json')); per={}
    for f in glob.glob(str(B/'diag'/'passage_only_verify96'/'*.json')):
        iid=os.path.basename(f).split('_')[0]; per.setdefault(iid,[]).append(json.load(open(f))['p_real'])
    m={i:st.mean(v) for i,v in per.items()}
    grp=lambda b:[m[i] for i in m if key[i]['batch']==b]
    R,G,G5,G4=grp('real27'),grp('gen96'),grp('gen95'),grp('gen94')
    ge=lambda L: round(sum(x>=50 for x in L)/len(L),2)
    auc,ci=auc_ci(R,G); pa,pci=auc_ci(R,G+G5+G4)
    res={'n':{'real27':len(R),'gen96':len(G),'gen95':len(G5),'gen94':len(G4)},'n_judgments':{b:sum(len(per[i]) for i in per if key[i]['batch']==b) for b in ('real27','gen96','gen95','gen94')},
         'mean':{'real27':round(st.mean(R),1),'gen96':round(st.mean(G),1),'gen95':round(st.mean(G5),1),'gen94':round(st.mean(G4),1)},
         'P1':st.mean(G)>=st.mean(R)-5,'auc_vs_2027':auc,'auc95':ci,'P2':auc<=0.65,
         'ge50':{'real27':ge(R),'gen96':ge(G)},'P3':ge(G)>=ge(R)-0.15,
         'pooled27_auc':pa,'pooled27_auc95':pci,'pooled27_mean':round(st.mean(G+G5+G4),1),
         'per_gen96':{key[i]['origin']:[round(m[i],1),sorted(per[i])] for i in m if key[i]['batch']=='gen96'},
         'per_real27':{key[i]['origin']:round(m[i],1) for i in m if key[i]['batch']=='real27'}}
    json.dump(res,open(H/'result_primary.json','w'),ensure_ascii=False,indent=1)
    print({k:res[k] for k in ['n','n_judgments','mean','P1','auc_vs_2027','auc95','P2','ge50','P3','pooled27_auc','pooled27_auc95']})
