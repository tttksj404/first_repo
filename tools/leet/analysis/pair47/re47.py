"""h24·h43 지문을 다른 쟁점으로 다시 쓴다(pair32 공정의 둘째 바퀴)."""
import sys; ARG=sys.argv[1:]; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path[:0]=[str(H.parent/'pair32'),str(H.parent/'pair31'),str(H.parent/'pair30')]
import json,re,shutil,time
from concurrent.futures import ThreadPoolExecutor
s=(H.parent/'pair32/go32.py').read_text(); assert "for pre in('','b_')" in s
n=dict(__name__='go47',__file__=str(H/'go47.py')); exec(compile(s.replace("for pre in('','b_')","for pre in('b_',)"),'go47','exec'),n)
w=n['w']; w.H=H; n['H']=H; n['z'].H=H
if 'dry' in ARG: print(w.make is n['make'],n['y'].fld('h43')); sys.exit()
t0=time.time(); T=dict(re.findall(r'^(h\d+) .*본보기 (\S+)',(H.parent/'pair32/run.log').read_text(),re.M))
for k in('h24','h43'):
    W=H/'js'/k; W.mkdir(parents=True,exist_ok=True); shutil.copy(H.parent/'pair32/js'/k/'match.json',W/'match.json')
with ThreadPoolExecutor(2) as e:
    for x in e.map(w.safe,['h24','h43']):
        print(x[0],x[1],x[3][-230:],flush=True); T.pop(x[0],None)
        if x[1]==0: (H/'psg'/f'{x[0]}.txt').write_text(w.norm(x[2])); T[x[0]]=re.findall(r'본보기 (\S+)',x[3])[-1]
(H/'tpl.json').write_text(json.dumps(T)); print('DONE',round((time.time()-t0)/60,1),'분')
