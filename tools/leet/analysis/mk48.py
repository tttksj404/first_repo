"""mk48: <보기>의 재료와 오답 제작법을 기출과 우리 문항에서 같은 분류로 센다."""
import sys; from set47 import *
B8='''아래는 시험 문항의 <보기>다. 재료를 하나로 분류한다.
"실제": 실제 인물·학자의 견해, 실제 작품·역사·판례·제도·연구를 가져온 것 / "자료": 실험, 수치, 그래프, 계산 조건 / "설정": 갑·을, X국처럼 조건을 정해 준 사안이나 가상의 상황 / "진술": ㄱㄴㄷ 진술 모음
echo: 아래 [지문]의 개념어나 단계를 거의 그대로 옮겨 넣은 정도 1(전혀) ~ 5(그대로)
도구를 쓰지 않는다. JSON만 낸다: {"kind":"","echo":1}

[지문]
%s

[보기]
%s'''
W8='''아래는 언어이해 지문과 문항이다. 정답은 %s번이다. '적절한 것'을 묻는 문항이면 틀린 선지 넷, '적절하지 않은 것'을 묻는 문항이면 틀린 선지 하나(정답)를 각각 분류한다. 틀리게 만든 방법:
"이름": 나란히 나온 개념이나 사람의 이름표를 서로 바꿈 / "순서": 앞뒤나 단계, 원인과 결과의 차례를 뒤집음 / "정면": 어떤 입장이나 사실을 그대로 반대로 말함 / "넓힘": 맞는 말을 다른 범위·대상·정도로 넓히거나 좁힘 / "이음": 지문의 맞는 말 둘을 이었는데 이은 관계가 틀림 / "없음": 지문에서 끌어낼 수 없는 그럴듯한 말
도구를 쓰지 않는다. JSON만 낸다: {"wrong":[{"n":선지 번호,"how":""}]}

[지문]
%s

[문항]
%s'''
def c1(n,p,key):
    f=H/'mk'/f'{n}.json'; f.parent.mkdir(exist_ok=True)
    for _ in range(2):
        if f.exists(): return json.load(open(f))
        try: y=lab.extract_obj(lab.run_coder(p,M,lite=True,effort='low',once=True)); assert key in y; f.write_text(json.dumps(y,ensure_ascii=False))
        except Exception as e: print('다시',n,type(e).__name__,flush=True)
if __name__=='__main__':
    t0=time.time(); setup(); r=random.Random(48); RB=[(z,i,q) for z,s in L.SET.items() if '2020'<=s['year'][:4]<='2026' for i,q in enumerate(s['items']) if q['box'] and len(q['ch'])==5]; r.shuffle(RB); RB=RB[:24]
    RW=[(z,i,L.SET[z]['items'][i]) for z in KT for i in(1,2) if len(L.SET[z]['items'])==3 and len(c_(L.SET[z]['items'][i]['ch'][0]))>15]; r.shuffle(RW); RW=RW[:18]; J=[]
    for z,i,q in RB: J.append(('기출','B',f'{z}_{i}_B',B8%('\n\n'.join(L.SET[z]['para']),q['box']),'kind'))
    for z,i,q in RW: J.append(('기출','W',f'{z}_{i}_W',W8%(KL.ky(z)[i],'\n\n'.join(L.SET[z]['para']),q['stem']+'\n'+(q['box'] or '')+'\n'+'\n'.join(f'{j+1} {c_(c)}' for j,c in enumerate(q['ch']))),'wrong'))
    OI=[]
    for nm in('LG0','LG1','CLF'):
        for f in sorted((H/'q').glob(f'p32_*_{nm}1.json')): k=f.stem.split(f'_{nm}')[0]; OI+=[(k,nm,i,q) for i,q in enumerate(json.load(open(f))['questions']) if i]
    r.shuffle(OI)
    for k,nm,i,q in [o for o in OI if o[3].get('bogi')][:24]: J.append(('우리','B',f'{k}_{nm}_{i}_B',B8%(lab.PSG[k] if k in lab.PSG else '',q['bogi']),'kind'))
    for k,nm,i,q in [o for o in OI if len(o[3]['choices'][0])>15][:18]: J.append(('우리','W',f'{k}_{nm}_{i}_W',W8%(cv(q['answer']),lab.PSG.get(k,''),q['stem']+'\n'+(q.get('bogi') or '')+'\n'+'\n'.join(f'{j+1} {c}' for j,c in enumerate(q['choices']))),'wrong'))
    with ThreadPoolExecutor(16) as e: R=list(e.map(lambda a:(a[0],a[1],c1(*a[2:])),J))
    for s in('기출','우리'):
        b=[y for a,t,y in R if a==s and t=='B' and y]; w=[x['how'] for a,t,y in R if a==s and t=='W' and y for x in y['wrong']]; print(s,'보기',len(b),{a:round(100*n/len(b)) for a,n in collections.Counter(y['kind'] for y in b).most_common()},'옮겨 넣은 정도',round(st.mean(float(y['echo']) for y in b),2),'| 오답',len(w),{a:round(100*n/len(w)) for a,n in collections.Counter(w).most_common()})
    print(round((time.time()-t0)/60,1),'분')
