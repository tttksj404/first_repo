import subprocess,json,os,sys
from pathlib import Path
os.chdir(Path.home()/'.cache/leet_work/pair13'); sys.path[:0]=['.']; import go13 as g
S=g.src(g.D[2]); env={k:v for k,v in os.environ.items() if k!='CLAUDECODE'}; SP='너는 LEET 언어이해 전문가다. 요청한 형식으로만 답한다.'
def run(n,sysp,q):
    B=[str(Path.home()/'.local/bin/claude'),'-p','--no-session-persistence','--strict-mcp-config','--model','claude-opus-5-5','--output-format','json','--tools','','--setting-sources','','--disable-slash-commands','--system-prompt',sysp]
    d=json.loads(subprocess.run(B,input=q,capture_output=True,text=True,env=env,cwd=Path.home()/'.cache/leet_lite').stdout); u=d['usage']; print(n,'저장',u['cache_creation_input_tokens'],'읽기',u['cache_read_input_tokens'],'비용',round(d['total_cost_usd'],3),flush=True)
print('원문 글자',len(S)); T='\n\n(측정용: OK만 답한다)'
run('본문 맨앞 1',SP,f'[원문]\n{S}\n\n작업 가'+T); run('본문 맨앞 2(뒤만 다름)',SP,f'[원문]\n{S}\n\n작업 나'+T)
Y=SP+'\n\n[원문]\n'+S; run('시스템 자리 1',Y,'작업 가'+T); run('시스템 자리 2(뒤만 다름)',Y,'작업 나'+T)
