import json,glob,re,os,sys,subprocess,collections,statistics as st
from pathlib import Path
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair15')]; import go15 as m; q=m.q
# 1) 비교 횟수: 같은 상대끼리 짝지은 차이의 분산을 원문 간/원문 안으로 나눈다
D=collections.defaultdict(list)
for p,a in((13,'Z'),(14,'T')):
    for f in glob.glob(str(C/f'pair{p}/duel/*_{a}__*.json')):
        f2=f.replace(f'_{a}__','_F__')
        if os.path.exists(f2): D[(p,Path(f).stem[:3])].append(json.load(open(f))['hit']-json.load(open(f2))['hit'])
D={k:v for k,v in D.items() if len(v)>=6}; w=st.mean(st.variance(v) for v in D.values()); mm=st.mean(map(len,D.values()))
b=st.mean(st.variance([st.mean(v) for k,v in D.items() if k[0]==p]) for p in(13,14))-w/mm; b=max(b,0.0)
print('짝차이 분산: 원문 안',round(w,3),'원문 간',round(b,3)); 
for S,M,c in((9,8,None),(9,6,None),(9,4,None),(12,4,None),(16,4,None),(16,8,None)): print(f'원문 {S} 상대 {M}: 차이의 표준오차 {((b+w/M)/S)**.5*100:.1f}%p, 비교 {S*M}회')
# 2) 초고 3편 중 고르기의 값어치: 단독 점수가 들킨 비율을 맞히나
X=[]
for p,vs in((10,'AWVX'),(13,'ZF'),(14,'TF')): pass
s=collections.defaultdict(list)
for p in(13,14):
    for f in glob.glob(str(C/f'pair{p}/sel/*_v?.json')): s[(p,Path(f).stem.split('_v')[0])].append(float(json.load(open(f))['p_real']))
G=collections.defaultdict(list); [G[(k[0],re.sub(r'\d$','',k[1]))].append(st.mean(v)) for k,v in s.items()]
print('초고 3편 중 최고-평균 이득(점)',round(st.mean(max(v)-st.mean(v) for v in G.values()),1))
# 3) 초고 1회의 실제 출력 구성 (한 번만 호출)
d=125; pr=m.k13.prompts(d)['W']+m.EXC; env={k:v for k,v in os.environ.items() if k!='CLAUDECODE'}
B=[str(Path.home()/'.local/bin/claude'),'-p','--no-session-persistence','--strict-mcp-config','--model','claude-opus-5-5','--output-format','json','--tools','','--setting-sources','','--disable-slash-commands','--system-prompt','너는 LEET 언어이해 전문가다. 요청한 형식으로만 답한다.']
x=json.loads(subprocess.run(B,input=pr,capture_output=True,text=True,env=env,cwd=C.parent/'leet_lite').stdout); u=x['usage']; t=x['result']; ps=re.findall(r'<passage>(.*?)</passage>',t,re.S)
print('초고: 입력 저장',u['cache_creation_input_tokens'],'읽기',u['cache_read_input_tokens'],'출력',u['output_tokens'],'$',round(x['total_cost_usd'],3),'| 보이는 답 글자',len(t),'그중 지문',len(ps[-1]) if ps else 0,'| 생각',(u.get('output_tokens_details') or {}))
print('원문 글자',len(q.SRC(d)),'프롬프트',len(pr))
