"""orig56 진단: 실제 기출(r), 기출 지문+내 문항(m)을 내 세트(n)와 같은 자로 잰다."""
import sys; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from write55 import *
FIX=[(r'([가-힣]) ([가-힣]{1,2}(?=[은는이가을를에의]))',None)]
def clean(t): return re.sub(r'\s*\* 확인 사항.*','',re.sub(r'\s*이해\s*\d+\s*$','',re.sub(r'\s*홀수형.*$','',t))).strip()
Q=P.split('문항에서 지킬 것')[1].split('JSON 하나로만')[0]
for k,s in (('R2026_28-30','26'),('R2017_33-35','17')):
    d=Lb.LIB[k]; t=re.sub(r'검 사에','검사에',d['text']); t=t.replace('기소된피고인','기소된 피고인')
    open(O+f'r{s}.txt','w').write(t+'\n'); json.dump({'marks':[],'questions':[{'stem':q['stem'],'bogi':clean(str(q['box'] or '')),'choices':[clean(c) for c in q['ch']],'answer':1} for q in d['items']]},open(O+f'r{s}.json','w'),ensure_ascii=False)
    f=O+f'm{s}.raw.json'
    if not os.path.exists(f):
        y=lab.extract_obj(lab.run_coder('너는 LEET 언어이해 출제위원이다. 실제 기출 짝 하나를 보고 선지가 지문의 사실을 어떻게 풀어 묻는지 확인한 뒤, 새 지문에 문항 셋을 낸다. 지문은 고치지 않고 이미 붙은 기호를 쓴다. 기억하는 기출 문항이 있으면 쓰지 않는다. 도구를 쓰지 않는다.\n\n문항에서 지킬 것'+Q+'\nJSON 하나로만 답한다.\n{"questions":[{"stem":"","bogi":"","choices":["","","","",""],"answer":1,"why":""}]}\n\n<짝>\n'+ex(EXS[k][0])+'\n</짝>\n\n<새 지문>\n'+t+'\n</새 지문>','claude-opus-5-5',lite=True,effort='high',once=True)); assert len(y['questions'])==3; json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
    y=json.load(open(f)); open(O+f'm{s}.txt','w').write(t+'\n'); json.dump({'marks':[],'questions':[{a:q.get(a,'') for a in('stem','bogi','choices','answer')} for q in y['questions']]},open(O+f'm{s}.json','w'),ensure_ascii=False)
print(open(O+'r17.txt').read()[:420])
