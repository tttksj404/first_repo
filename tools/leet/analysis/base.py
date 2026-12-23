import sys,json,re,random
from pathlib import Path
H=Path(__file__).resolve().parent; C=H.parent; _v=sys.argv; sys.argv=['x']; sys.path[:0]=[str(C/'item2')]
import go as g; sys.argv=_v
I=g.I; N=g.I; import importlib
sys.path[:0]=[str(C/'pair11')]
raw=json.load(open(C/'ocr/real_ocr.json')); RI=json.load(open(H/'real_items.json')); MK='[㉠-㉭ⓐ-ⓩ]'
SETS={}
for k,v in RI.items():
    t=raw[k]['text'] if k in raw else ''; q=[dict(z) for z in v['q']]; need=set(re.findall(MK,' '.join(z['stem']+z['bogi']+''.join(z['choices']) for z in q)))-set(re.findall(MK,' '.join(z['bogi'] for z in q)))
    SETS[k]=dict(paragraphs=t.split('\n\n'),questions=[dict(num=i+1,stem=z['stem'],bogi=z['bogi'],choices=z['choices'],type='') for i,z in enumerate(q)],figure=v['figure'],need=need,ok=bool(t) and need<=set(re.findall(MK,t)))
if __name__=='__main__':
    print(len(SETS),'지문 있음',sum(bool(s['paragraphs'][0]) for s in SETS.values()),'표지 온전',sum(s['ok'] for s in SETS.values()),'그림 없음까지',sum(s['ok'] and not s['figure'] for s in SETS.values()))
    print('표지 빠짐',{k:''.join(sorted(s['need'])) for k,s in SETS.items() if not s['ok']})
    k=next(k for k,s in SETS.items() if s['ok'] and not s['figure']); print(I.real(SETS[k])[:300]); print(I.real(SETS[k])[-1100:])
    for k,s in list(SETS.items()):
        t='\n'.join(s['paragraphs']); x=re.findall(r'.{0,8}[⑦@⑥ⓛ㉡㉠⑨].{0,8}',t)
        if not s['ok']: print(k,x[:5])
