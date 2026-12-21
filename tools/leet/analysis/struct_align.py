"""원문↔지문 문장 정렬·이음 자리 코딩. 기출(원출처 확보분)과 생성 지문에 같은 프롬프트를 쓴다."""
import sys,json,os,re,glob
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
H=Path(__file__).parent; O=H/'align'
S=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT/_sources'))
P='''[원문]은 연구 문헌 발췌이고 [지문]은 그것을 바탕으로 만든 시험 지문이다. 지문의 문장을 하나씩 원문과 정렬해, 출제자가 원문을 지문으로 바꾼 연산을 코딩하라. 원문에 저장자의 메모·연산표가 있으면 무시한다.
문장마다:
- op: "직접차용"(원문 문장을 거의 그대로, 어순·어미만 조정) | "압축"(원문 1문장을 줄임) | "병합"(원문 2문장 이상을 1문장으로) | "일반화"(원문 세부를 상위 진술로) | "재진술"(같은 내용을 다른 표현으로) | "출제자연결"(원문에 없는 연결·전환·예고·정리 문장) | "출제자설명"(원문에 없는 개념 풀이) | "출제자평가" | "원문외"(원문에 없는 내용)
- n_src: 대응하는 원문 문장 수(출제자 문장은 0)
- src_loc: 대응 원문 위치를 앞 문장 대비 "인접"|"같은절_떨어짐"|"다른절"|"다른문헌"|"없음"
- terms_kept: 원문 용어를 그대로 쓴 개수, terms_changed: 원문 용어를 다른 말로 바꾼 개수
- junction: 이 문장이 앞 문장과 원문상 떨어진 내용을 잇는다면 잇는 수단 목록(["용어반복","지시어","대비어","인과어","상위개념","질문","병렬","없음"] 중), 아니면 []
- marker: 문장 첫머리 연결 표현(없으면 "")
- clause_insert: 원문 문장에 출제자가 덧붙인 절(예: 이유·정의·한정)이 있으면 그 기능("이유","정의","한정","대비","없음")
JSON 하나만 출력: {"sentences":[{"i":1,"op":"","n_src":1,"src_loc":"","terms_kept":0,"terms_changed":0,"junction":[],"marker":"","clause_insert":"없음"}],
 "src_span": "지문이 사용한 원문 범위 요약(예: 2절 일부+4절)", "order_note": "원문 순서 대비 재배열 방식 한 줄", "stitch_note": "떨어진 원문 대목을 자연스럽게 이은 방식의 특징 2줄"}

'''
def src_for(it):
    if it['src']=='real':
        f=H/'trace'/f"{it['id']}_source.md"
        return f.read_text() if f.exists() and f.stat().st_size>=6000 else None
    d=int(it['id'][1:]); fs=sorted(S.glob(f'Day{d}_*.md'))
    return re.split(r'\n#+\s*(발췌·변형 연산표|연산표)',fs[0].read_text())[0][:60000] if fs else None
def work(it):
    o=O/f"{it['id']}.json"
    if o.exists(): return
    src=src_for(it)
    if not src: return
    for _ in range(2):
        j=extract_obj(run_coder(P+'[원문]\n'+src+'\n\n[지문]\n'+it['text'],'claude-opus-5-5'))
        if j and j.get('sentences'): o.write_text(json.dumps(j,ensure_ascii=False,indent=0)); return
ids=os.environ.get('IDS','').split(',')
items=[i for i in json.load(open(H/'passages.json')) if i['id'] in ids or (i['src']=='real' and 'real' in ids)]
with ThreadPoolExecutor(7) as ex: list(ex.map(work,items))
print('aligned',len(list(O.glob('*.json'))))
