import sys,json,re,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).parent; C=H.parent; sys.path[:0]=[str(C/'pair3'),str(C/'pair6')]
import run as p3
b=p3.R['pair2']; b.H=H
_rc=b.run_coder
b.run_coder=lambda q,m,lite=False:_rc(q,m,lite=lite,tools=False)   # 쓰기도 도구 목록은 싣지 않는다
F=['law','law','society','society','humanities','humanities','science','science','art']   # fetch.py 분야 순서: 법·정치·경제·사회·역사·철학·생명·공학·예술
D=[d for d in range(301,319) if (C/'new3/src'/f'{d}.md').exists()]
b.SRC={d:F[(d-301)//2] for d in D}; b.source=lambda d:(C/'new3/src'/f'{d}.md').read_text()[:90000]
def sj(name,t,n=3):   # 선별 판정(평가에 쓰지 않는다)
    out=[]
    for j in range(n):
        o=H/'sel'/f'{name}_{j}.json'
        if not o.exists():
            for _ in range(2):
                r=b.extract_obj(b.run_coder(b.JP+t,b.M,lite=True))
                if r and 'p_real' in r: o.write_text(json.dumps(r,ensure_ascii=False)); break
        if o.exists(): out.append(json.load(open(o)))
    return st.mean(float(x['p_real']) for x in out),out
def draft(a):
    d,k=a; o=H/'psg'/f'{d}_{k}.txt'
    if not o.exists(): b.write(d,k)   # C·D가 아닌 이름은 v9.4b 프롬프트 그대로 쓴다
    return d,k,sj(f'{d}_{k}',o.read_text())
def revise(d,t,js):
    q='\n'.join(f"- \"{c.get('quote','')}\": {c.get('why','')}" for x in js for c in x.get('cues',[]))
    return p3.get(b,f'''너는 LEET 언어이해 출제위원이다. 네가 쓴 지문을 검토위원 세 명이 읽고, 실제 기출답지 않거나 기출다운 대목을 적었다. 지문을 고쳐 쓴다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[작성 규칙]
{b.RULES}

[원문]
{b.source(d)}

[지문]
{t}

[검토 의견]
{q}

기출답지 않다는 의견 가운데 타당한 것만 받아들인다. 표현 하나를 바꾸는 데 그치지 말고, 지적이 글의 전개에서 온 것이면 그 문단의 전개를 원문에 근거해 다시 짠다. 기출답다고 한 대목과 지적받지 않은 대목은 그대로 둔다. 원문에 없는 사실·사례·수치를 더하지 않는다. 구어체, 경구 같은 대구, 되풀이하는 요약을 새로 만들지 않는다.
받아들인 의견과 고친 방법을 짧게 적고, 이어서 완성된 지문 전체만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다.''')
def work(d):
    with ThreadPoolExecutor(3) as e: R={k:s for _,k,s in e.map(draft,[(d,k) for k in('A','A2','A3')])}
    best=max(R,key=lambda k:R[k][0]); (H/'psg'/f'{d}_S.txt').write_text((H/'psg'/f'{d}_{best}.txt').read_text())
    t=(H/'psg'/f'{d}_A.txt').read_text(); s,js=R['A']; log=[round(s)]
    for i in range(3):
        o=H/'psg'/f'{d}_r{i}.txt'
        if not o.exists():
            n=revise(d,t,js)
            if not n: log.append(None); continue
            o.write_text(n)
        n=o.read_text(); s2,j2=sj(f'{d}_r{i}',n); log.append(round(s2))
        if s2>s: t,s,js=n,s2,j2
    (H/'psg'/f'{d}_R.txt').write_text(t)
    return d,{k:round(v[0]) for k,v in R.items()},best,log
def main():
    if 'OK' not in b.run_coder('OK 두 글자만 답하라',b.M): sys.exit('모델 호출 불가(로그인 또는 한도)')
    t0=time.time()
    with ThreadPoolExecutor(12) as e:
        for r in e.map(work,D): print(*r,flush=True)
    J=[(f'{d}_{v}',j) for d in D for v in 'ASR' for j in range(2)]
    with ThreadPoolExecutor(20) as e: list(e.map(lambda a:b.judge(a[0],(H/'psg'/f'{a[0]}.txt').read_text(),a[1]),J))
    miss=[a for a in J if not (H/'jdg'/f'{a[0]}_{a[1]}.json').exists()]
    print('미완성' if miss else 'DONE','원문',len(D),'판정 누락',len(miss),round((time.time()-t0)/60,1),'min')
if __name__=='__main__': main()
