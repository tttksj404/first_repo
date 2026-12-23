"""orig54: 고른 단계(pick53)와 그 조각 본문만 주고 지문과 세 문항을 쓴다. 기출은 보여 주지 않는다."""
import sys; A=sys.argv[1:]; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from pick52 import *
O='pair47/hand/'; NAME={'R2026_28-30':'k26','R2027_7-9':'k27','R2017_33-35':'k17','R2021_13-15':'k21'}
P3='''너는 LEET 언어이해 출제위원이다. 아래는 논문에서 고른 단계와 그 단계의 원문 조각이다. 이것만으로 지문 하나와 문항 셋을 낸다. 도구를 쓰지 않는다. 기억하는 기출이 있어도 쓰지 않는다.

[지문]
- 공백을 빼고 1,450~1,550자, 28~34문장, 4~6문단. 한 문단에 단계 하나나 둘을 담고, 문단 길이는 내용의 양에 따라 고르지 않게 둔다.
- 소재를 처음 듣는 사람에게 일이 어떻게 흘러왔는지, 누가 무엇을 왜 주장했는지를 알려 주는 글이다. 첫 문장부터 소재로 들어간다. 글의 계획을 알리는 문장, 앞을 정리하는 문장, 필자의 감상, 교훈을 쓰지 않는다. 마지막 문장도 줄기의 마지막 사실이나 주장에서 멈춘다.
- 거의 모든 문장이 새 사실, 새 주장, 새 까닭 중 하나를 준다. 까닭은 앞이나 뒤 문장에 한 번만 밝힌다. 사람, 단체, 사건, 문서의 이름과 필요한 연도를 그대로 쓴다. 용어는 줄기를 따라가는 데 꼭 필요한 것만 짧게 푼다.
- 서로 이어지는 사실을 한자리에 모아 정리해 주지 않는다. 한 주체의 입장과 그 까닭, 뒤에 나온 주체와의 같은 점과 다른 점은 독자가 떨어진 문장을 이어야 알 수 있게 둔다.
- 논문의 낱말과 서술 방식을 따르되 문장은 줄여서 새로 짠다. 논문에 없는 사실을 보태지 않는다. 추상 명사를 주어로 세워 멋을 내지 않는다.
[문항]
- 세 문항의 유형은 재료가 정한다. 내용 확인 하나, 추론 하나를 두고, 나머지는 지문의 두 대상(㉠, ㉡으로 표시) 견주기나 밑줄 친 대목의 까닭이나 <보기> 적용 중 이 재료에 가장 맞는 것으로 한다. <보기>는 꼭 필요할 때만 쓴다.
- 선지는 지문의 한 문장을 바꿔 말한 것이 아니라 떨어진 두세 문장을 이어야 가릴 수 있는 진술이다. 오답은 주체, 까닭, 시기, 조건 가운데 하나가 어긋난 것이고, 그 어긋남은 지문의 특정 문장으로 확인된다. 정답도 지문의 말과 다른 말로 쓴다.
- 정답은 하나뿐이다. 다섯 선지의 길이와 어투가 고르다. 세 정답 번호는 서로 다르다. 발문은 '윗글의 내용과 일치하는/일치하지 않는 것은?', '윗글에서 추론한 내용으로 가장 적절한 것은?', '㉠과 ㉡에 관한 설명으로 가장 적절한 것은?' 같은 시험 발문이다.

JSON 하나로만 답한다. 줄바꿈은 \\n으로 쓴다.
{"passage":"문단을 \\n\\n으로 나눈 지문","questions":[{"stem":"","bogi":"","choices":["","","","",""],"answer":1,"why":"정답과 오답의 근거"}]}

재료:
'''
def go(k):
    n=NAME[k]; f=O+n+'.raw.json'; C,r=gold(k); x=json.load(open(f'orig52/pick53_{k}.json'))
    if not os.path.exists(f):
        m='\n\n'.join(f"### 단계 {i}: {s['what']}\n"+'\n'.join(C[c] for c in sorted(s['chunks'])) for i,s in enumerate(x['stages'],1))
        y=lab.extract_obj(lab.run_coder(P3+m,'claude-opus-5-5',lite=True,effort='high',once=True)); assert len(y['questions'])==3 and all(len(q['choices'])==5 for q in y['questions']); json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
    y=json.load(open(f)); open(O+n+'.txt','w').write(y['passage'].strip()+'\n'); json.dump({'marks':[],'questions':[{a:q.get(a,'') for a in('stem','bogi','choices','answer')} for q in y['questions']]},open(O+n+'.json','w'),ensure_ascii=False)
    z=lambda t:len(re.sub(r'\s','',t)); F.TX['_']=y['passage']; return k,n,z(y['passage']),[z(p) for p in y['passage'].split('\n') if p.strip()],[q['answer'] for q in y['questions']],[bool(q['bogi']) for q in y['questions']]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as e:
        for o in e.map(go,A or ['R2026_28-30','R2027_7-9']): print(*o)
