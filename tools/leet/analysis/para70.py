import sys; NEW='q17'; KEY_='R2017_33-35'; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from write55 import *
f=O+NEW+'.raw.json'
if not os.path.exists(f):
    C=chunks(paper(SETS[KEY_])); g_,c=sel(KEY_)
    def exp(k):
        CC,r=gold(k); u=sorted({x[0] for x in r if x[1]>=.22}); return '[원문 조각]\n'+'\n…\n'.join(CC[i] for i in u)[:9000]+'\n\n[실제 지문]\n'+Lb.LIB[k]['text']
    R='''너는 LEET 언어이해 출제위원이다. 실제 시험이 논문을 지문으로 바꾼 짝 둘을 보고, 무엇을 버리고 무엇을 남겼는지 확인한 뒤 새 원문 조각에서 지문 하나를 쓴다. 문항은 쓰지 않는다. 본보기의 내용이나 기억하는 기출은 가져오지 않는다. 도구를 쓰지 않는다.

먼저 정한다
- 물음: 원문이 다루는 여러 문제 가운데 하나만 고른다. 입장들이 서로 갈리는 물음이어야 한다.
- 답들: 그 물음에 답하는 판결이나 학자나 제도를 셋에서 다섯 고른다. 저마다 답 하나와 그 까닭 하나만 남긴다. 다른 문제에 관한 세부(절차의 곁가지, 사건의 사정, 예외, 다른 쟁점)는 중요해 보여도 버린다.
쓴다 (공백 빼고 1,350~1,600자, 5~6문단)
- 첫 문단은 왜 이것이 문제가 되는지를 바탕 사정에서 끌어낸다. 필요하면 문제를 둘로 나누고 다툼이 없는 쪽을 치운 뒤 남은 쪽으로 들어간다.
- 가운데 문단들은 한 문단에 답 하나나 둘을 놓는다. 다음 답이 앞의 답과 어디서 갈라지는지가 드러나게 '하지만, 더구나, 따라서, 다만, 나아가' 같은 말로 잇는다. 앞 문단에서 쓴 말로 다음 문단의 쟁점을 받는다.
- 마지막 문단은 같은 물음을 우리 사정이나 남은 과제에 대고, 원문 필자의 판단은 직접 주장하지 않고 견해의 귀결이나 제도의 한계를 서술해 드러낸다.
- 한 문장에는 판단 하나를 담고, 구체적인 주어(사람, 법원, 제도)로 시작한다. 명사로 뭉친 추상어를 줄줄이 잇지 않는다. 격언이나 비유, 글의 계획, 논문 쓴 사람의 이름은 쓰지 않는다. 숫자는 연도 몇 개만 둔다. 물음을 대놓고 내걸지 않고, 앞말을 정리하거나 평하는 문장과 한 문장짜리 문단을 두지 않는다. 당연한 말을 짧은 문장으로 하나씩 풀지 않는다.
JSON 하나로만 답한다: {"question":"고른 물음","answers":["누가: 답 / 까닭"],"dropped":["버린 것"],"passage":"문단은 \\n\\n"}
'''
    y=lab.extract_obj(lab.run_coder(R+''.join(f'\n\n<짝 {i}>\n{exp(e)}\n</짝 {i}>' for i,e in enumerate(EXS[KEY_],1))+'\n\n<새 원문 조각>\n'+'\n…\n'.join(C[i] for i in c)+'\n</새 원문 조각>','claude-opus-5-5',lite=True,effort='high',once=True)); json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
y=json.load(open(f)); open(O+NEW+'.txt','w').write(y['passage'].strip()+'\n'); print('글자',z(y['passage']),'물음',y['question'],'\n답',y['answers'],'\n버림',y['dropped'])
t=open(O+'f59_r17_다.txt').read()
for a,b in [('배 상 책임','배상 책임'),('사 후에','사후에'),('받는 다고','받는다고'),('확대 해야','확대해야'),('임기응변적기술','임기응변적 기술'),('미치면형사','미치면 형사')]: t=t.replace(a,b)
open(O+'f59_r17c_다.txt','w').write(t); open(O+'f59_r17c_다.json','w').write(open(O+'f59_r17_다.json').read()); print('길이 비교',{n:z(open(O+n+'.txt').read()) for n in('r17','p68_n17a','c67_k26')})
