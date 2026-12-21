"""실제 기출 지문의 원출처를 찾아 발췌·변형 연산을 코딩한다 (headless claude, 웹 검색)."""
import sys,json,os,subprocess,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).parent; O=H/'trace'
TRANSFORM_SCHEMA='''{"found": true|false, "sources": [{"cite":"저자, 제목, 출처, 연도","url":"...","type":"학술논문|단행본|개론서·교과서|원전|보고서","confidence":"high|mid|low"}],
 "n_sources": 정수, "coverage": "원문에서 쓴 부분(예: 2장 이론 + 4장 결론)", "order": "원문순서유지|부분재배열|전면재구성",
 "compression": "원문 사용 분량 대비 지문 분량 비율 추정(예: 1/8)",
 "added_by_writer": {"연결문":0,"개념설명보충":0,"대비견해추가":0,"사례추가":0,"평가문":0,"기타":0},
 "omitted": ["선행연구|방법론|수치·통계|각주|반론|사례|역사적배경|결론 중 지운 것"],
 "terms_preserved": "high|mid|low", "examples": "원문사례유지|일부교체|새사례",
 "stance": "원저자입장유지|중립화|다른입장과병치", "generalization": "개별연구→일반진술 전환 여부와 정도(없음|일부|강함)",
 "ending_from": "원문결론|원문중간|출제자작성", "numbers": "원문 수치 중 지문에 남긴 비율(없음|일부|대부분)",
 "notes": "출제자가 원문을 지문으로 바꾼 방식의 특징 2~3줄"}'''
P_REAL='''아래는 LEET 언어이해 기출 지문이다. 이 지문의 원출처(학술논문·단행본 등)를 웹 검색으로 찾아라. 한국어 논문이면 KCI·RISS·DBpia·대학 리포지터리, 외국 문헌이면 Google Scholar·출판사·PhilPapers 등을 찾는다. 찾으면 원문 본문을 WebFetch로 읽고(가능한 범위에서), 출제자가 원문을 지문으로 바꾼 방식을 코딩한다. 원문을 못 찾으면 가장 가까운 후보를 confidence low로 적고, 코딩은 지문에서 추정 가능한 범위만 한다.
찾은 원문 본문(지문과 대응하는 부분, 최대 15,000자)은 {SAVE} 파일에 저장하라(첫 줄에 서지와 URL).
마지막 출력은 JSON 하나:
'''+TRANSFORM_SCHEMA+'''

[기출 지문]
'''
def run(prompt,budget='4'):
    env={k:v for k,v in os.environ.items() if k!='CLAUDECODE'}
    try:
        r=subprocess.run([str(Path.home()/'.local/bin/claude'),'-p','--model','claude-opus-5-5','--max-budget-usd',budget,'--output-format','json','--dangerously-skip-permissions'],
                         input=prompt,capture_output=True,text=True,env=env,timeout=1800,cwd=str(O))
        return json.loads(r.stdout).get('result','')
    except Exception as e: return ''
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import extract_obj
def work(it):
    o=O/f"{it['id']}.json"
    if o.exists(): return
    save=O/f"{it['id']}_source.md"
    d=extract_obj(run(P_REAL.replace('{SAVE}',str(save))+it['text']))
    if d: o.write_text(json.dumps(d,ensure_ascii=False,indent=1))
items=[i for i in json.load(open(H/'passages.json')) if i['src']=='real']
ids=os.environ.get('IDS')
if ids: items=[i for i in items if i['id'] in ids.split(',')]
with ThreadPoolExecutor(int(os.environ.get('PAR','5'))) as ex: list(ex.map(work,items))
print('traced',len(list(O.glob('R*.json'))))
