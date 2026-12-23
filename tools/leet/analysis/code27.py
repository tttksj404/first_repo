"""code27: 지문 손질과 킬러 문항을 한꺼번에 쓴다. kill25(지문 고정)와 비교."""
import sys; sys.argv=['x','../pair32/psg','p32']
import kill26 as B6; from kill26 import *
sys.path[:0]=[str(H.parent/'pair32')]
import go32 as G2
CP='''위 기출들은 정답률이 가장 낮았던 문항과 그 지문이다. 지문 어디에 판단을 가르는 조건이 놓여 있고 문항이 그것을 어떻게 겨누는지 보라. 출제자는 지문과 문항을 함께 만든다.

아래 [지문]은 맨 위 [원문]으로 만든 것이다. 이 지문을 조금 손질하면서 어려운 문항 둘을 함께 만든다.
- 손질은 세 곳까지다. 원문에 있는 조건, 범위, 예외, 누구의 생각인지, 어느 단계의 일인지를 지문의 알맞은 자리에 짧게 놓는다. 앞뒤 문장과 자연스럽게 이어져야 하고, 함정으로 넣은 티가 나면 안 된다. 지문의 논지와 문체는 그대로 둔다. 원문에 없는 내용은 넣지 않는다.
- 문항은 서로 떨어진 두 대목(그중 하나는 손질한 자리여도 좋다)을 이어야 풀린다. 큰 흐름만 기억하면 끌리는 오답이 하나 있고, 정답은 낯설어서 지나치기 쉽다. 나머지 셋은 보통이다. 꼼꼼히 확인하면 누구나 같은 답에 이르러야 한다.
- 문항 하나는 <보기> 없이, 하나는 <보기>가 있거나 특정 대상을 묻게 한다. 표시(㉠ 따위)는 쓰지 않는다. 문장 꼴과 길이는 기출 문항을 따르고 내용은 가져오지 않는다. 선지는 소재에 관한 말이지 글을 해설하는 말이 아니다.
도구를 쓰지 않는다. JSON만 낸다: {"edits":[{"old":"지문의 문장 그대로","new":"바꾼 글"}],"questions":[{"stem":"","bogi":"","choices":[5개],"answer":1~5,"explain":""} 2개]}

[지문]
%s'''
def co(a):
    k,b=a; key=k.split('_')[1]; n=f'{k}x{b}'; f=H/'q'/f'{n}_CO.json'; w=f.with_suffix('.raw'); r=random.Random(f'co{k}'); c=LIBK[:]; r.shuffle(c); Z=c[b*3:b*3+3]
    sh='[원문]\n'+G2.y.src(key)[:60000]
    t0=re.sub('[㉠-㉭]','',lab.PSG[k])
    for _ in range(3):
        if f.exists(): break
        try:
            w.exists() or w.write_text(lab.run_coder('\n\n'.join(f'<기출 {i+1}>\n{kshow(*x)}\n</기출 {i+1}>' for i,x in enumerate(Z))+'\n\n'+CP%t0,M,lite=True,shared=sh)); y=lab.extract_obj(w.read_text()); assert len(y['questions'])==2 and all(len(q['choices'])==5 and cv(q['answer']) for q in y['questions']); t,d=G2.v.apply_edits(t0,y['edits']); assert d>0; f.write_text(json.dumps(dict(text=t,done=d,questions=[dict(q,answer=cv(q['answer'])) for q in y['questions']]),ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,b,type(e).__name__,str(e)[:70],flush=True)
    if not f.exists(): return []
    y=json.load(open(f)); lab.PSG[n]=y['text']; base=next(q for q in json.load(open(H/'q'/f'{k}_S21.json'))['questions'] if not re.search('[㉠-㉭]',q['stem']+' '.join(q['choices'])))
    return [dict(t,k=n,done=y['done']) for t in meas(n,'CO',dict(marks=[],questions=[dict(base,answer=cv(base['answer']))]+y['questions'])) if t['q']['stem']!=base['stem'] or t['q']['choices']!=base['choices']]
if __name__=='__main__':
    t0=time.time(); K=setup(); [lab.PSG.__setitem__(f'{U.TAG}_{p.stem}',p.read_text().strip()) for p in U.DIR.glob('*.txt')]
    with ThreadPoolExecutor(7) as e: R=list(e.map(co,[(k,b) for k in K for b in(0,1)]))
    v=[t for r in R for t in r]; print('묶음',sum(bool(r) for r in R),'답 일치 문항',len(v),'/ 40 정답 확률',round(st.mean(t['d'] for t in v)),'50 이하',sum(t['d']<=50 for t in v),'단독 점수',round(st.mean(t['p'] for t in v)))
    for k in K: print(k,[(round(t['d']),round(t['p'])) for t in v if t['k'][:-2]==k])
    print('DONE',round((time.time()-t0)/60,1),'분')
