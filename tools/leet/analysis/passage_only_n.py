import sys,json,os,re,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
B=Path(os.path.expanduser('~/Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet_2027_quality'))
SRC=B/'judge'/os.environ.get('SRC','opus_v81_verbal'); OUT=B/'diag'/os.environ.get('POUT','passage_only'); OUT.mkdir(exist_ok=True)
P='''아래 글은 LEET 언어이해 지문이다(문항은 뺐다). 실제 LEET 기출 지문일 수도 있고 AI가 만든 연습 지문일 수도 있다. 섞여 있다.
지문만 보고 판단해서 JSON 하나만 출력하라:
{"p_real": 0~100 정수, "cues": [{"quote": "판단에 가장 결정적이었던 지문 속 구절(20자 이내 그대로 인용)", "why": "그 구절이 왜 실제/생성 쪽 근거인지 한 줄"} 3개], "summary": "한 줄"}

'''
k=json.load(open(SRC/'key.json'))
jobs=[]
for iid,m in k.items():
    t=(SRC/'items'/f'{iid}.txt').read_text()
    passage=t.split('\n문항 1.')[0]
    for j in range(int(os.environ.get('NJ','3'))): jobs.append((iid,j,passage))
def work(a):
    iid,j,passage=a; o=OUT/f'{iid}_{j}.json'
    if o.exists(): return
    for _ in range(2):
        d=extract_obj(run_coder(P+passage,'claude-opus-5-5'))
        if d and 'p_real' in d: o.write_text(json.dumps(d,ensure_ascii=False)); return
with ThreadPoolExecutor(7) as ex: list(ex.map(work,jobs))
from collections import defaultdict
S=defaultdict(list)
for f in OUT.glob('*.json'):
    iid=f.stem.split('_')[0]; S[k[iid]['batch']].append(json.load(open(f))['p_real'])
for b,v in S.items(): print(b,len(v),round(sum(v)/len(v),1),'>=50:',sum(x>=50 for x in v))
