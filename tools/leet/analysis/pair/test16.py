import tempfile,json
from pathlib import Path
import go16 as m
m.H=Path(tempfile.mkdtemp()); [(m.H/x).mkdir() for x in('psg','duel','sel','js')]; T={}
def fake(p,s):
    if '[고칠 곳]' in p: t=p.split('[지문]\n')[-1]; o=t[:t.index('다.')+2]; return json.dumps({'edits':[{'old':o,'new':o+' 덧붙인 풀이 문장이다.'}]},ensure_ascii=False)
    if '"problems"' in p: return '{"problems":[]}'
    if '"weakest"' in p: b=[] if '덧붙인' in p else ['x']; return json.dumps({**{k:b for k in m.X.D},**{k:7 for k in m.X.A}})
    return '{"real":1,"confidence":60,"reasons":[]}'
m.FAKE=fake; m.q.FAKE=fake; m.main()
