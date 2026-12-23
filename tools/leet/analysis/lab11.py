from code10 import *
def spec(z):
    D={1:'지문 한 문장에 근거가 있다',2:'한 문단 안의 내용을 묶어야 판정된다',3:'떨어진 두 문단을 묶어야 판정된다',4:'지문에 적히지 않은 귀결을 추론해야 판정된다',5:'<보기>에 적용해야 판정된다'}
    EE={'뒤집음':'지문의 말을 반대로 한다','바꿔치기':'주체·대상·개념 하나를 지문의 다른 것으로 바꿔 넣는다','인과':'원인·이유·조건을 잘못 잇는다','넘침':'범위나 정도를 지문보다 넓힌다','근거없음':'지문이 말하지 않은 것을 그럴듯하게 단정한다','적용오류':'<보기>에 원리를 잘못 적용한다','무관':'말은 맞지만 물음의 답이 아니다'}
    P={1:'쉽게 가려진다',2:'한 번은 돌아보게 한다',3:'꽤 헷갈린다',4:'많이 헷갈린다',5:'대부분 헷갈린다'}
    o=[]
    for i,(q,b) in enumerate(zip(cod(f'{z}_R',RT[z])['q'],lab.ALL[z]['questions'])):
        gnd='ㄱ' in ''.join(b['choices']); w=['ㄱ','ㄴ','ㄷ','ㄹ'] if gnd else '①②③④⑤'; L=[n(c) for c in b['choices']]
        o.append(f"문항 {i+1}\n- 발문의 꼴: {b['stem']}\n- <보기>: "+(f"있음, {n(b['bogi'])}자 안팎"+(' (ㄱㄴㄷ 진술)' if gnd else ', 자료의 종류: '+kind(z,i)) if b['bogi'] else '없음')+f"\n- 선지의 주어와 문장 틀을 나눠 쓰는 정도: {q['s']}/5\n"+'\n'.join(f"  {w[j]} {'맞는' if c['t'] else '틀린'} 진술. {D.get(c['d'],'')}. "+(EE.get(c['e'],'')+'. ' if not c['t'] and c['e'] else '')+('지문에 없는 새 개념어로 묶어 말한다' if c['x'] else '지문의 말로 쓴다')+f". {'중심 논지' if c['k'] else '주변 정보'}를 건드린다. {P.get(c['p'],'')}."+('' if gnd else f' {L[j]}자.') for j,c in enumerate(q['c'][:len(w)])))
    return '\n\n'.join(o)
def kind(z,i):
    b=lab.ALL[z]['questions'][i]['bogi']; return '갑·을 같은 가상 인물이나 사례' if re.search('(^|[^가-힣])(갑|을|병|A|B|C|X|Y)(은|는|이|가|의|:|에|와|과|,)',b) else '수치나 조건이 있는 상황' if len(re.findall(r'\d',b))>5 else '지문 밖의 실제 글, 연구, 사건, 작품 가운데 하나'
VP_='''너는 LEET 언어이해 출제위원이다. 지문에 문항 3개를 붙인다. 문항마다 정해진 설계표를 그대로 따른다. 도구를 쓰지 않는다.

[기출의 말투를 볼 본보기]
%s

[지문]
%s

[설계표]
%s

[지킬 것]
- 선지마다 설계표의 맞음과 틀림, 근거의 거리, 틀리는 방식, 글자 수(오차 5자 이내)를 지킨다. 선지 순서도 표와 같다.
- 발문은 표의 꼴을 이 지문에 맞게 바꿔 쓴다. 발문의 고유명과 밑줄 기호는 이 지문의 것으로 바꾼다.
- 다섯 선지는 한 물음에 대한 대답으로 읽혀야 하고 지문의 문단 순서대로 늘어놓지 않는다.
- 정답은 하나뿐이다. '근거없음'인 선지도 지문에 비추어 적절하지 않다고 확정되어야 한다.
- 본보기의 내용과 문장은 가져오지 않는다.

'''
def V(k,j):
    f=H/'q'/f'{k}_V{j}.json'; P=[z for z in sorted(lab.ALL) if '2027' not in z and z not in lab.HOLD and '[그림' not in RT[z] and (H/'cod'/f'{z}_R.json').exists()]; r=random.Random(f'v{k}').sample(P,5); z=r[j-1]; e2=r[3:]
    for _ in range(3):
        if f.exists(): break
        x=lab.extract_obj(lab.run_coder(VP_%('\n\n'.join(RT[a] for a in e2),lab.PSG[k],spec(z))+lab.OUT,M,lite=True))
        try: lab.I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: print('다시',k,j,type(e).__name__,str(e)[:60],flush=True)
    return sq(lab.I.merge(k,json.load(open(f)))) if f.exists() else None
if __name__=='__main__':
    if len(sys.argv)<2: print(spec(sorted(z for z in lab.ALL if (H/'cod'/f'{z}_R.json').exists())[0])); sys.exit()
    import lab9; lab9.W=V; T,B=lab9.full(['V1','V2','V3'],'VT')
    with ThreadPoolExecutor(12) as e: Z=[z for z in e.map(lambda k:cod(f'{k}_V1',T[k,'V1']),Y7) if z]
    C=[c for z in Z for q in z['q'] for c in q['c']]; F=[c for c in C if not c['t']]; print('V1 설계 확인: 새말',round(st.mean(c['x'] for c in C),2),'한 문장',round(sum(c['d']==1 for c in C)/len(C),2),'오류',collections.Counter(c['e'] for c in F).most_common())
