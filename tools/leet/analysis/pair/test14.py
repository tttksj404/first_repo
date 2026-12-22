"""AI 호출 없이 전체 흐름을 가짜 응답으로 끝까지 돌린다. 결과는 임시 폴더에만 쓴다."""
import tempfile,re,collections
from pathlib import Path
import go14 as q
q.H=Path(tempfile.mkdtemp()); [(q.H/x).mkdir() for x in('psg','duel','sel','js')]; n=collections.Counter(); ch=collections.Counter()
def fake(p,s):
    k='적합도' if '"fit"' in p else '초고' if '[설계표]' in p else '설계표' if '"principles"' in p else '검사' if '"problems"' in p else '초고' if '[설계표]' in p else '비교' if '지문 2' in p else '단독' if 'p_real' in p else '기타'; n[k]+=1; ch[k]+=len(p)+len(s)
    return {'적합도':'{"fit":7,"theory":"가"}','설계표':'{"principles":["a"],"conditions":[1]}','검사':'{"problems":[]}','초고':'<passage>'+('가나다라마바사 아자차카타파하다. '*90)+'</passage>','비교':'{"real":1,"confidence":60,"reasons":[]}','단독':'{"p_real":70}','기타':'OK'}[k]
q.FAKE=fake; q.main(); print('호출 수',dict(n)); print('호출당 글자',{k:ch[k]//n[k] for k in n})
