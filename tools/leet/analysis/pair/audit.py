"""audit.py pair1 C E : 지문별 원문 대조(감사 2회) 병렬 실행"""
import sys,json,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path(__file__).parent; H=C/sys.argv[1]; A=H/'aud'; A.mkdir(exist_ok=True)
def one(p):
    d,v=p.stem.split('_'); f=A/f'LEET_언어_Day{d}_{v}.md'
    if not Path(str(f)+'.sourceaudit.json').exists():
        f.write_text(f'# 본문: x\n{p.read_text()}\n\n---\n'); s=next((C/'sources').glob(f'Day{d}_*'))
        subprocess.run([sys.executable,'/Users/tttksj/first_repo/scripts/leet_source_audit.py',str(f),'--source',str(s)],capture_output=True)
    q=Path(str(f)+'.sourceaudit.json'); return d,v,(json.load(open(q))['counts'] if q.exists() else None)
P=[p for p in sorted((H/'psg').glob('*.txt')) if p.stem.split('_')[1] in sys.argv[2:]]; t=time.time()
with ThreadPoolExecutor(8) as ex: R=list(ex.map(one,P))
for v in sys.argv[2:]:
    x=[(d,c) for d,q,c in R if q==v]; print(v,len(x),'통과',sum(bool(c) and c['unsupported']==0 and c['distorted']==0 for _,c in x),{d:(c['unsupported'],c['distorted']) if c else None for d,c in x})
print(round((time.time()-t)/60,1),'min')
