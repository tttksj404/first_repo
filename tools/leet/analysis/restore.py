import re,json,difflib,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path[:0]=['/Users/tttksj/first_repo/scripts']
from leet_option_profile import run_coder,extract_obj
H=Path(__file__).resolve().parent; O=H.parent/'ocr/txt'; (H/'st').mkdir(exist_ok=True); S=lambda t:re.sub(r'[^가-힣A-Za-z0-9]','',t); J=[]
for y in('2022','2023','2025','2026'):
    T='\n'.join(l.split('\t')[-1].strip() for f in sorted(O.glob(f'{y}-*.txt')) for l in f.read_text().splitlines()); M=[(int(m[1]),m.start()) for m in re.finditer(r'\[\s*(\d+)\s*[~～∼\-–]\s*(\d+)\s*\]',T) if int(m[2])-int(m[1])==2]
    for i,(a,p) in enumerate(M): J.append((f'R{y}_{a}-{a+2}',a,T[p:M[i+1][1] if i+1<len(M) else p+9000]))
PR='''아래는 시험지 한 지문과 문항 3개를 기계로 읽은 글이다. 문항 %d, %d, %d번만 그대로 옮겨 적는다. 단어를 바꾸거나 빼거나 보태지 않는다. 줄 끝에서 끊긴 단어를 잇고, 명백한 글자 인식 오류와 띄어쓰기만 바로잡는다. 선지 순서가 섞여 읽혔으면 ①~⑤ 순서로 놓는다. 보기가 없으면 빈 문자열로 둔다. 보기 안의 항목(ㄱ. A: 등)은 줄을 바꾼다. 읽을 수 없는 그림이나 표에 기대는 문항은 "figure"를 true로 한다. 도구를 쓰지 않는다.

%s

JSON 하나로만 답한다: {"questions":[{"stem":"번호 없이","bogi":"","choices":["번호 없이 다섯 개"],"figure":false}]}'''
def go(j):
    k,a,t=j; f=H/'st'/f'{k}.json'
    for _ in range(2):
        if f.exists(): break
        x=extract_obj(run_coder(PR%(a,a+1,a+2,t),'claude-sonnet-5-6',lite=True,effort='low'))
        if x and len(x.get('questions',[]))==3: f.write_text(json.dumps(x,ensure_ascii=False))
    if not f.exists(): return k,None
    q=json.loads(f.read_text())['questions']; src=S(t); g={src[i:i+4] for i in range(len(src)-3)}; o=S(' '.join(z['stem']+z['bogi']+''.join(z['choices']) for z in q)); return k,(round(sum(o[i:i+4] in g for i in range(len(o)-3))/max(1,len(o)-3),3),all(len(z['choices'])==5 for z in q),any(z['figure'] for z in q),q)
print('구간',len(J))
with ThreadPoolExecutor(12) as e: R=list(e.map(go,J))
out={k:dict(q=v[3],figure=v[2],match=v[0]) for k,v in R if v and v[0]>=.93 and v[1]}; json.dump(out,open(H/'real_items.json','w'),ensure_ascii=False,indent=1)
print('쓸 수 있음',len(out),'그림 없음',sum(not v['figure'] for v in out.values())); print('버림',[(k,v and v[:3]) for k,v in R if k not in out])
b=[q for v in out.values() for q in v['q']]; print('보기',sum(bool(q['bogi']) for q in b),'ㄱㄴㄷ',sum('ㄱ' in ''.join(q['choices']) for q in b),len(b))
