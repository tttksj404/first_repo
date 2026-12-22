import sys,json,re,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=['/Users/tttksj/first_repo/scripts',str(C/'pair6')]
from leet_option_profile import run_coder,extract_obj
import duel
R={p['id']:duel.norm(p['text']) for p in json.load(open(C/'passages.json')) if p['src']=='real' and p['id'][1:5] in('2022','2023','2027')}
G={p.stem:duel.norm(p.read_text()) for p in sorted((C/'pair8/psg').glob('*_F.txt'))[:12]}
Q='''아래 글이 어디에 실린 글인지 기억나는지 묻는다. 내용으로 추측하지 말고, 이 글 자체를 본 기억이 있을 때만 답한다. 도구를 쓰지 않는다.
%s

JSON 하나로만 답한다: {"seen": true 또는 false, "where": "시험 이름과 학년도, 문항 번호. 모르면 빈 문자열", "confidence": 0~100}'''
def f(a):
    k,t=a; o=Path('known')/f'{k}.json'
    if not o.exists():
        x=extract_obj(run_coder(Q%t,'claude-opus-5-5',lite=True))
        if x: o.write_text(json.dumps(x,ensure_ascii=False))
    return k,json.load(open(o)) if o.exists() else None
if __name__=='__main__':
    for k,t in R.items():
        if k[1:5]!='2027': print(k,len(re.sub(r'\s','',t)),t.count('\n\n')+1,'|',t[:28].replace('\n','/'),'...',t[-60:].replace('\n','/'))
    with ThreadPoolExecutor(16) as e:
        for k,x in e.map(f,{**R,**G}.items()): print(k,x and (x['seen'],x['confidence'],x['where'][:45]))
