import sys,json,re,difflib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=['/Users/tttksj/first_repo/scripts']; from leet_option_profile import run_coder
O=json.load(open('../ocr/real_ocr.json')); S=lambda t:re.sub(r'\s','',t); Path('real').mkdir(exist_ok=True)
BAD={'R2023_1-3','R2022_19-21','R2022_16-18','R2022_28-30','R2023_16-18','R2026_19-21','R2026_4-6','R2026_22-24'}
C={k:v['text'] for k,v in O.items() if k not in BAD and 3<=v['text'].count('\n\n')+1<=9 and 1250<=len(S(v['text']))<=1800 and '그림' not in v['text']}
def f(a):
    k,t=a; o=Path('real')/f'{k}.txt'
    if o.exists(): return k,'있음'
    for _ in range(2):
        r=run_coder('아래는 사용자가 가진 시험지를 글자 인식으로 읽은 글이다. 줄이 바뀌는 자리에서 낱말 중간에 들어간 빈칸을 없애고, 잘못된 띄어쓰기와 명백한 글자 인식 오류만 바로잡는다. 표현·문장·문단 나눔(빈 줄)은 바꾸지 않는다. 글 뒤에 문항이나 쪽 표시가 섞여 있으면 그 부분만 뺀다. 고친 글만 출력한다.\n\n'+t,'claude-opus-5-5',lite=True).strip()
        q=difflib.SequenceMatcher(None,S(r),S(t),autojunk=False).ratio() if r else 0
        if q>=.985: o.write_text(r); return k,round(q,4),r.count('\n\n')+1,len(S(r))
    return k,'실패',round(q,3),len(r),r[:60]
with ThreadPoolExecutor(16) as e: R=list(e.map(f,C.items()))
print(len(C),'후보, 성공',len(list(Path('real').glob('*.txt')))); [print(*x) for x in R]
