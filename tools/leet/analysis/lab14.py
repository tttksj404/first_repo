"""lab14: 같은 제재·같은 논증 유형의 실제 세트 + 그 문항 분석을 본보기로 문항을 쓴다. G1 본보기+규칙, G2 = G1 + 먼저 모은 '통념·이어지는 자리'."""
from lab9 import *
sys.path.insert(0,str(H.parent/'jb')); import importlib.util as iu
from lib import LIB,J
AN=lambda k:json.load(open(J/'ann1'/f'{k}.json')) if (J/'ann1'/f'{k}.json').exists() else None
SET={'R'+s['id']:s for s in json.load(open(J/'sets2.json'))}; PT=collections.defaultdict(dict)
for o in json.load(open(J/'pts.json')): PT[o['y']][o['n']]=o
def show(k):
    s=SET[k]; y=s['year']; o=['\n\n'.join(s['para']) if k not in lab.ALL else '\n\n'.join(lab.ALL[k]['paragraphs']),'']
    for q in s['items']:
        o+=[f"{q['no']}. {q['stem']}"]+([f"<보기> {q['box']}"] if q['box'] else [])+['①②③④⑤'[i]+' '+c for i,c in enumerate(q['ch'])]
        n=PT.get(y,{}).get(q['no'],{}).get('s','') if int(y)<=2023 else ''
        if n: o.append(f'(선지 분석 메모: {n})')
        o.append('')
    return '\n'.join(o)
def pick(k,n=3):
    a=AN(k); r=[]
    for z,s in SET.items():
        b=AN(z); 
        if z not in LIB or not b or '2027' in z or int(s['year'])<2016 or len(s['items'])<3 or any(q.get('bad') or max(map(len,q['ch']))>200 for q in s['items']) or int(s['year']) in(2024,2025): continue
        r.append((3*(a['form']==b['form'])+1.5*(a['form']==b['second'])+1.5*(a['second']==b['form'])+2*(LIB[k]['sub']==LIB[z]['sub'])+.5*(a['open']==b['open'])+.01*(int(s['year'])-2016),z))
    return [z for _,z in sorted(r,reverse=True)[:n]]
RULE='''[기출 493문항을 세고 읽어 얻은 것]
- 다섯 선지는 한 물음에 대한 다섯 대답이다. 같은 대상을 두고 서로 견줄 만한 말을 한다.
- 오답은 문장 하나를 뒤집은 말이 아니다. 글의 핵심을 반만 따라온 사람이 정말로 품을 생각이다. 글이 고치려는 통념, 원인과 결과를 급히 이은 생각, 부분 비판을 전면 비판으로 읽은 생각, 두 구분을 억지로 일대일로 맞춘 생각, 'A뿐 아니라 B'에서 A를 지운 생각, 어떤 이론에 없는 개념을 그 이론의 말로 여긴 생각, 걱정을 이미 일어난 일로 읽은 생각, 회복을 처음 생긴 일로 읽은 생각이 여기 든다.
- 옳은 선지는 문장을 바꿔 쓴 말이 아니다. 일반 진술을 글에 없는 경우로 옮기거나, 어떤 자료가 무엇을 뒷받침하는지 말하거나, 떨어진 두 문단을 이어야 나오는 말이다.
- 다섯 가운데 셋 이상은 두 곳 이상을 함께 보아야 옳고 그름이 정해진다. 글에 직접 나오지 않은 두 양이나 두 입장을 견주는 선지가 섞인다.
- 선지마다 근거를 달아 주지 않는다. '때문·므로·면서도'로 이유까지 말한 선지는 열에 하나도 안 된다. 짧고 단정하게 말한다. 길이는 20자에서 50자까지 고르지 않다.
'''
MAP='''아래 지문으로 LEET 문항을 내기 전에 물을 만한 자리를 모은다. JSON만 낸다. 도구를 쓰지 않는다.
{"beliefs":[{"belief":"이 글을 성실히 읽었지만 핵심을 반만 따라온 사람이 품을 생각(짧고 자연스러운 한 문장)","truth":"글이 실제로 말하는 것","where":[문단 번호]}],"links":[{"claim":"글에 그대로는 없지만 떨어진 두 문단을 이으면 반드시 나오는 말","where":[문단 번호들]}],"cases":[{"claim":"글의 일반 진술을 글에 없는 경우로 옮긴 말","where":[문단 번호]}]}
beliefs는 10개, links는 6개, cases는 5개. 주변 사실 하나를 반대로 적은 말은 넣지 않는다.

[지문]
'''
def G(k,v):
    f=H/'q'/f'{k}_{v}1.json'; Z=pick(k); sh='[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{show(z)}\n</기출 세트 {i+1}>' for i,z in enumerate(Z))
    for _ in range(3):
        if f.exists(): break
        try:
            mp=''
            if v[:2]=='G2':
                m=H/'q'/f'{k}_map.json'
                if not m.exists(): x=lab.extract_obj(lab.run_coder(MAP+lab.PSG[k],M,lite=True)); assert len(x['beliefs'])>5; m.write_text(json.dumps(x,ensure_ascii=False))
                mp='\n[먼저 모은 자리. 좋은 것만 골라 쓰고 문장은 기출 말투로 다시 쓴다]\n'+m.read_text()+'\n'
            x=lab.extract_obj(lab.run_coder(lab.CORE+'\n\n'+RULE+mp+f'\n위 실제 기출 세트들은 아래 지문과 제재나 논증 유형이 같다. 각 세트에서 어떤 발문이 글의 어느 대목을 겨누고 오답이 왜 그럴듯한지 보고, 섞어 놓아도 가려낼 수 없는 문항 3개를 아래 지문에 붙인다. 내용과 문장은 가져오지 않는다. 도구를 쓰지 않는다.\n\n[지문]\n{lab.PSG[k]}\n\n'+lab.OUT,M,lite=True,shared=sh))
            lab.I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: print('다시',k,v,type(e).__name__,str(e)[:80],flush=True)
    return sq(lab.I.merge(k,json.load(open(f)))) if f.exists() else None
if __name__=='__main__':
    t0=time.time(); g.H=H/'duel9'; lab.REALT.update(RT); VV=sys.argv[1:] or ['G1','G2']; A=[(k,v) for v in VV for k in Y7]
    for k in Y7: print(k,LIB[k]['sub'],AN(k)['form'],[(z,LIB[z]['sub'],AN(z)['form']) for z in pick(k)])
    if VV==['dry']: print(len(show(pick(Y7[0])[0]))); print(show(pick(Y7[0])[0])[-900:]); sys.exit()
    with ThreadPoolExecutor(12) as e: T={a:t for a,t in zip(A,e.map(lambda a:G(*a),A)) if t}
    print('작성',len(T),'/',len(A),round((time.time()-t0)/60,1),'분',flush=True); score(T,VV,B=False)
    import hard as h; cv=lambda s:int(re.sub(r'\D','',str(s).translate(str.maketrans('①②③④⑤','12345'))) or 0)
    with ThreadPoolExecutor(12) as e: Z=list(e.map(lambda a:(a[:2],h.solve(f'{a[0]}_K{a[1]}',T[a[:2]],'claude-haiku-5-5',a[2])),[(*a,j) for a in T for j in range(3)]))
    for v in VV: print(v,'Haiku',round(st.mean(cv(x['answers'][i])==cv(json.load(open(H/'q'/f'{a[0]}_{v}1.json'))['questions'][i]['answer']) for a,x in Z if x and a[1]==v for i in range(3)),3))
    print('DONE',round((time.time()-t0)/60,1),'분')
