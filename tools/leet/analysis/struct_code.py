import sys,json,os,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
H=Path(__file__).parent; O=H/'coded'; O.mkdir(exist_ok=True)
P='''너는 LEET 언어이해 지문의 논리 구조 분석가다. 아래 지문 하나의 구조를 정해진 어휘로 코딩한다. 출처를 추측하지 말고 구조만 기록한다.
JSON 하나만 출력:
{"field": "법학|정치학|경제학|사회학|역사|철학|윤리학|생명과학|물리·화학·지구과학|공학·기술|예술|문학·국어학|기타",
 "macro": "견해대립·평가|통설비판·대안|개념원리→적용|메커니즘설명|역사전개·변천|법리·제도분석|문제→해결모색|사상가논지재구성|작품·텍스트해석",
 "macro_secondary": "위 목록 중 하나 또는 null",
 "paragraph_roles": ["문단마다 하나: 화제도입|문제제기|통념·선행설|개념정의|견해A제시|견해B제시|견해C제시|견해비판|근거·논증|사례·예시|메커니즘·과정|비교·대조|역사적전개|반론|재반론|한계지적|종합·평가|함의·적용|심화·확장"],
 "n_positions": 지문에 등장하는 서로 다른 입장·이론 수(정수),
 "position_relation": "대립|보완|계승·발전|비판·대안|없음",
 "author_voice": "중립서술|평가개입|입장주장",
 "examples": 구체 사례·예시 개수(정수),
 "quant": 수치·수식 개수(정수),
 "opening": "화제제시|통념제시|문제제기|개념정의|사례제시|역사적배경|인물소개",
 "ending": "평가확정|종합정리|한계·남은문제|함의·적용|새견해제시|사례·세부로끝",
 "key_devices": ["개념쌍구분|조건·요건분석|반례|사고실험|비유|인과사슬|수식·계산|표·그래프참조|인용|사례비교|시간순 중 해당하는 것 모두"],
 "abstraction": 1~5 (5=매우 추상적),
 "inference_load": 1~5 (독자가 문단 사이를 스스로 이어야 하는 정도),
 "logic_chain": "핵심 논증 흐름을 화살표로 한 줄(40자 이내)"}

[지문]
'''
items=json.load(open(H/'passages.json'))
import os
if os.environ.get('IDS'): items=[i for i in items if i['id'] in os.environ['IDS'].split(',')]
def work(it):
    o=O/f"{it['id']}.json"
    if o.exists(): return
    for _ in range(2):
        d=extract_obj(run_coder(P+it['text'],'claude-opus-5-5'))
        if d and 'macro' in d: o.write_text(json.dumps(d,ensure_ascii=False)); return
random.seed(1); random.shuffle(items)
with ThreadPoolExecutor(7) as ex: list(ex.map(work,items))
print('coded',len(list(O.glob('*.json'))),'/',len(items))
