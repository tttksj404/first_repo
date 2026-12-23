"""지문을 고정하고 문항만 두 벌 낸다. 다른 해 기출 문항을 본보기로 보인다(2027년과 해당 세트는 제외)."""
import sys; A=sys.argv[1:]; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from pick52 import *; import lib as Lb
O='pair47/hand/'
box=lambda q:len(str(q['box'] or ''))>20
EX=[k for k,v in Lb.LIB.items() if 2018<=v['year']<=2024 and len(v['items'])==3 and v['clean'] and not box(v['items'][1]) and k not in SETS]
EX=[k for k in EX if re.search('㉠|추론',' '.join(q['stem'] for q in Lb.LIB[k]['items'][1:]))]
P4='''너는 LEET 언어이해 출제위원이다. 먼저 실제 기출 두 세트를 보고, 선지 하나하나가 지문의 어느 문장들을 이어야 가려지는지 확인한다. 그다음 새 지문에 문항을 낸다. 도구를 쓰지 않는다. 본보기의 내용은 가져오지 않는다.

기출 선지가 하는 일:
- 묻는 대상을 지문의 다른 주체, 시기, 제도와 엮는다. 예: ㉠과 ㉡만 견주지 않고, 멀리 떨어진 문단의 셋째 주체와 같은 점이나 다른 점을 말한다.
- 한 선지는 하나의 주장만 짧게 한다. 'ㄱ은 이렇고 ㄴ은 저렇다'로 지문을 정리해 주지 않는다.
- 정답은 지문의 문장을 되풀이하지 않고, 두세 문장을 합쳐야 나오는 한 단계 위의 말이다.
- 오답은 지문의 한 문장과 정면으로 부딪히지 않는다. 지문에 실제로 나오는 사실 둘을 그럴듯하게 이은 것인데, 까닭이나 조건이나 범위 하나가 어긋난다. 급하게 읽은 사람은 맞다고 여긴다.
- 그래도 정답은 하나이고, 오답이 틀린 까닭은 지문 문장으로 댈 수 있다.

새 지문에 1번(내용 일치), 2번, 3번을 두 벌씩 낸다. 두 벌은 묻는 대목이 다르다. 2번과 3번은 추론, ㉠과 ㉡에 관한 설명, <보기> 적용 중 재료에 맞는 것으로 하되 한 벌 안에서 유형이 겹치지 않는다. 지문에 이미 붙은 ㉠, ㉡의 자리는 바꾸지 않는다. 선지는 공백을 빼고 30~50자, 다섯 개의 길이와 어투가 고르다. 한 벌 안의 정답 번호는 서로 다르다. 냈으면 정답과 헷갈릴 만한 오답이 문항마다 둘 이상 있는지 스스로 풀어 확인하고 없으면 고친다.

JSON 하나로만 답한다.
{"sets":[{"questions":[{"stem":"","bogi":"","choices":["","","","",""],"answer":1,"why":"선지마다 근거 문장"}]}]}

'''
def sh(k): d=Lb.LIB[k]; return d['text']+'\n\n'+'\n\n'.join(f"{q['stem']}\n{q['box'] or ''}\n"+'\n'.join(f'{i}. {c}' for i,c in enumerate(q['ch'],1)) for q in d['items'])
def go(n):
    f=O+n+'.items.json'
    if not os.path.exists(f):
        e=random.Random(n).sample(EX,2); print(n,'본보기',e,flush=True)
        y=lab.extract_obj(lab.run_coder(P4+'\n\n'.join(f'<기출 {i+1}>\n{sh(k)}\n</기출 {i+1}>' for i,k in enumerate(e))+'\n\n<새 지문>\n'+open(O+n+'.txt').read()+'\n</새 지문>','claude-opus-5-5',lite=True,effort='high',once=True)); assert len(y['sets'])==2; json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
    y=json.load(open(f))
    for t,s in zip('ab',y['sets']):
        assert len(s['questions'])==3; open(O+n+t+'.txt','w').write(open(O+n+'.txt').read()); json.dump({'marks':[],'questions':[{a:q.get(a,'') for a in('stem','bogi','choices','answer')} for q in s['questions']]},open(O+n+t+'.json','w'),ensure_ascii=False)
    return n
if __name__=='__main__':
    print(len(EX))
    with ThreadPoolExecutor(3) as e: print(list(e.map(go,A)))
