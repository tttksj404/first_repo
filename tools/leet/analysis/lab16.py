"""lab16: 기출 선지가 하는 일을 하나씩 옮겨 심는다. K1 한 세트 통째, K2 세 세트에서 고른 세 문항."""
import sys; ARG=sys.argv[1:]
from lab9 import *
from pathlib import Path
import lab14 as L, hard as h, re, statistics as st
from lab15 import cv
for z,s in lab.ALL.items():
    if '2027' in z or z in lab.HOLD or z not in L.LIB or '[그림' in RT.get(z,'[그림'): continue
    L.SET[z]=dict(id=z[1:],year=z[1:5],sub=L.LIB[z]['sub'],para=s['paragraphs'],items=[dict(no=i+1,stem=q['stem'],box=q.get('bogi') or '',ch=q['choices']) for i,q in enumerate(s['questions'])])
KEY={y:({int(a):cv(b) for a,b in x.items()} if isinstance(x,dict) else {i+1:cv(b) for i,b in enumerate(x)}) for y,x in json.load(open(Path.home()/'Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet/answer_keys_official.json'))['keys']['언어'].items()}
KEY['2020']={i+1:int(c) for i,c in enumerate('4422555231'+'2515431533'+'4512234133')}
def pick(k,n):
    a=L.AN(k); r=[]
    for z,s in L.SET.items():
        b=L.AN(z)
        if z not in L.LIB or not b or '2027' in z or int(s['year'])<2016 or len(s['items'])<3 or any(q.get('bad') or max(map(len,q['ch']))>200 for q in s['items']) or (int(s['year'])in(2024,2025) and z not in lab.ALL): continue
        r.append((3*(a['form']==b['form'])+1.5*(a['form']==b['second'])+1.5*(a['second']==b['form'])+2*(L.LIB[k]['sub']==L.LIB[z]['sub'])+.5*(a['open']==b['open'])+.1*(int(s['year'])-2016),z))
    return [z for _,z in sorted(r,reverse=True)[:n]]
def show(z):
    s=L.SET[z]; o=['\n\n'.join(s['para']),'']
    for j,q in enumerate(s['items']): o+=[f"{q['no']}. {q['stem']}"]+([f"<보기> {q['box']}"] if q['box'] else [])+['①②③④⑤'[i]+' '+re.sub(r'\s*\d*\s*언어\s*(이해)?\s*(\d+)?$','',c) for i,c in enumerate(q['ch'])]+([f'(정답 {"①②③④⑤"[a-1]})'] if (a:=KEY.get(s['year'],{}).get(int(z.split('_')[1].split('-')[0])+j if z in lab.ALL else q['no'])) else [])+['']
    return '\n'.join(o)
ASK='''위 기출%s 문항을 아래 지문으로 옮겨 심는다. 새로 짓는 것이 아니라 옮기는 일이다.

[옮기는 법]
- 기출 선지 하나마다, 그 선지가 자기 지문에서 하는 일을 이 지문에서 똑같이 하는 문장으로 바꾼다. 글의 전제를 받아들이지 않는 사람이 어떻게 될지 말한 선지라면 이 지문의 전제로 같은 말을 하고, 글이 견주지 않은 두 가지를 견준 선지라면 이 지문에서도 견주지 않은 둘을 견준다.
- 문장의 꼴과 길이, 단정하는 정도는 기출 선지를 따른다. 짧은 선지는 짧게 둔다. 내용과 소재는 이 지문의 것이고, 기출의 소재나 낱말이 남아서는 안 된다.
- 선지는 소재에 관한 말이다. 글이 어떻게 짜였는지, 어떤 문장이 무슨 구실을 하는지 해설하는 말로 바꾸지 않는다. 기출 선지가 그런 말일 때만 그렇게 쓴다.
- 옳은 선지는 옳은 선지로, 틀린 선지는 틀린 선지로 옮긴다. 글에서 뒷받침되는지 확인하고, 옮긴 뒤 옳고 그름이 흐려지면 이 지문의 다른 대목으로 같은 일을 하게 한다. 다섯 선지 가운데 답은 하나뿐이어야 한다.
- <보기>도 옮긴다. 길이, 형식, 생략하는 정도를 그대로 따르고, 사례가 지문의 어느 개념에 해당하는지 보기 안에서 말해 주지 않는다.
- 표시(㉠ 따위)는 기출 문항이 쓴 자리에만 쓴다. 그림이나 표가 필요한 문항은 글로 된 보기로 바꾼다.%s
도구를 쓰지 않는다.

[지문]
%s

'''
def G(k,v,again=None):
    f=H/'q'/f'{k}_{v}{"" if again is None else "r"}1.json'; Z=pick(k,1 if v=='K1' else 3); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z)); w=f.with_suffix('.raw')
    ex='' if v=='K1' else '\n- 세 세트의 문항 가운데 이 지문으로 가장 자연스럽게 옮겨지는 셋을 고른다. 셋은 물음의 종류가 서로 달라야 하고, 기출 세트에서 놓이는 차례(전체 내용이 앞, 적용이 뒤)를 지킨다.'
    if again: ex+=f'\n\n[앞서 옮긴 결과. {"·".join(str(i+1) for i in again[1])}번 문항은 답이 하나로 정해지지 않았다. 그 문항만 다시 옮기고 나머지는 글자 그대로 둔다]\n'+json.dumps(again[0],ensure_ascii=False)
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try:
            w.exists() or w.write_text(lab.run_coder(ASK%(' 세트의' if v=='K1' else ' 세트들의',ex,lab.PSG[k])+lab.OUT,M,lite=True,shared=sh)); x=lab.extract_obj(w.read_text()); assert len(x['questions'])==3; lab.I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: w.exists() and w.rename(f.with_suffix(f'.bad{int(time.time())}')); print('다시',k,v,type(e).__name__,str(e)[:80],flush=True)
    return None
def full(a):
    k,v=a; x=G(k,v)
    if not x: return None
    bad=lambda x,t:[i for i in range(3) if any(not s or cv(s['answers'][i])!=cv(x['questions'][i]['answer']) for s in [h.solve(f'{k}_{v}{t}',sq(lab.I.merge(k,x)),M,j,ef='medium') for j in range(2)])]
    b=bad(x,''); n=0
    if b: 
        y=G(k,v,(x,b)); n=len(b)
        if y: x=y; b=bad(y,'r')
    (H/'q'/f'{k}_{v}f1.json').write_text(json.dumps(x,ensure_ascii=False)); return sq(lab.I.merge(k,x)),n,len(b)
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); VV=[a for a in ARG if a[0]=='K'] or ['K1','K2']; A=[(k,v) for v in VV for k in Y7]
    for k in Y7: print(k,[(z,L.LIB[z]['sub'],L.AN(z)['form']) for z in pick(k,3)])
    if 'dry' in ARG: print(show(pick(Y7[1],1)[0])[-700:]); sys.exit()
    with ThreadPoolExecutor(16) as e: R={a:x for a,x in zip(A,e.map(full,A)) if x}
    print('작성',len(R),'/',len(A),'답 어긋난 문항(처음→나중)',{v:(sum(x[1] for a,x in R.items() if a[1]==v),sum(x[2] for a,x in R.items() if a[1]==v)) for v in VV},round((time.time()-t0)/60,1),'분',flush=True)
    score({a:x[0] for a,x in R.items()},VV,B=False); print('DONE',round((time.time()-t0)/60,1),'분')
