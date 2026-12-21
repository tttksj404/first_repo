import sys,json,os,re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
H=Path(__file__).parent; O=H/'trace'
TRANSFORM_SCHEMA=open(H/'trace.py').read().split("TRANSFORM_SCHEMA='''")[1].split("'''")[0]
S=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT/_sources'))
P='''아래 [원문]은 시험 지문의 출처 문헌을 저장한 텍스트이고 [지문]은 그것으로 만든 LEET 언어이해 지문이다. 출제자가 원문을 지문으로 바꾼 방식을 코딩하라. 원문 파일 끝에 메모나 연산표가 있으면 무시하고 원문 본문만 기준으로 삼는다. sources에는 원문 첫 줄의 서지를 적는다.
JSON 하나만 출력:
'''+TRANSFORM_SCHEMA
items=[i for i in json.load(open(H/'passages.json')) if i['src']=='gen']
def work(it):
    o=O/f"{it['id']}.json"
    if o.exists(): return
    d=int(it['id'][1:]); fs=sorted(S.glob(f'Day{d}_*.md'))
    if not fs: return
    src=fs[0].read_text()
    src=re.split(r'\n#+\s*(발췌·변형 연산표|연산표)',src)[0][:60000]
    for _ in range(2):
        j=extract_obj(run_coder(P+'\n\n[원문]\n'+src+'\n\n[지문]\n'+it['text'],'claude-opus-5-5'))
        if j: o.write_text(json.dumps(j,ensure_ascii=False,indent=1)); return
with ThreadPoolExecutor(6) as ex: list(ex.map(work,items))
print('gen traced',len(list(O.glob('G*.json'))))
