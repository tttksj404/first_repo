"""python3 audit7.py <폴더> <변형> <원문함수모듈> : 원문 대조 감사 1회씩"""
import sys,json; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=['/Users/tttksj/first_repo/scripts']; import leet_source_audit as L
H=Path(sys.argv[1]); v=sys.argv[2]; sys.path[:0]=[str(H)]; g=__import__(sys.argv[3]); (H/'aud').mkdir(exist_ok=True)
def one(p):
    o=H/'aud'/(p.stem+'.json')
    if not o.exists():
        x=L.extract_obj(L.run_coder(L.AUDIT_PROMPT+'\n[원문]\n'+g.b.source(int(p.stem.split('_')[0]))[:L.MAX_SOURCE_CHARS]+'\n\n[지문]\n'+p.read_text(),'claude-opus-5-5',lite=True))
        if not x or 'counts' not in x: return p.stem,None,None
        o.write_text(json.dumps(x,ensure_ascii=False))
    x=json.load(open(o)); return p.stem,L.evaluate(x),x
with ThreadPoolExecutor(9) as e: R=list(e.map(one,sorted((H/'psg').glob(f'*_{v}.txt'))))
print('감사',len(R),'통과',sum(f==[] or f is False or f is None and x is not None for _,f,x in R),'실패',[(k,f) for k,f,x in R if f],'호출실패',[k for k,f,x in R if x is None])
for k,f,x in R:
    if f:
        for q in x['problems'][:3]: print(' ',k,q.get('type'),str(q.get('sentence'))[:60],'|',str(q.get('why'))[:110])
