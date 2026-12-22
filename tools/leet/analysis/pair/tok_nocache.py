import json,os,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
W=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(W/'pair10'),str(Path.home()/'first_repo/scripts')]; import go10 as g, leet_passage_make as pm
t=(W/'pair13/psg/209_Z.txt').read_text(); k=sorted(g.N)
def run(a):
    n,q,x=a; env={k:v for k,v in os.environ.items() if k!='CLAUDECODE'}; env.update(x); B=[str(Path.home()/'.local/bin/claude'),'-p','--no-session-persistence','--strict-mcp-config','--model','claude-opus-5-5','--output-format','json','--tools','','--setting-sources','','--disable-slash-commands','--system-prompt','너는 LEET 언어이해 전문가다. 요청한 형식으로만 답한다.']
    d=json.loads(subprocess.run(B,input=q,capture_output=True,text=True,env=env,cwd=Path.home()/'.cache/leet_lite').stdout); u=d['usage']; return n,'캐시저장',u['cache_creation_input_tokens'],'일반',u['input_tokens'],'읽기',u['cache_read_input_tokens'],'출력',u['output_tokens'],'$',round(d['total_cost_usd'],4)
N={'DISABLE_PROMPT_CACHING':'1'}
with ThreadPoolExecutor(4) as e: [print(*x) for x in e.map(run,[('비교 지금',g.DP%(g.N[k[1]],t),{}),('비교 캐시끔',g.DP%(g.N[k[2]],t),N),('단독 지금',pm.JUDGE+t+'\n',{}),('단독 캐시끔',pm.JUDGE+t+' ',N)])]
