import tempfile,collections
from pathlib import Path
import go15 as m
m.H=Path(tempfile.mkdtemp()); [(m.H/x).mkdir() for x in('psg','duel','sel','js')]; n=collections.Counter()
def fake(p,s):
    k='검사' if '"problems"' in p else '초고' if '발췌와 연결' in p else '비교' if '지문 2' in p else '단독' if 'p_real' in p else '기타'; n[k]+=1
    return {'검사':'{"problems":[]}','초고':'<passage>'+('가나다라마바사 아자차카타파하다. '*90)+'</passage>','비교':'{"real":1,"confidence":60,"reasons":[]}','단독':'{"p_real":70}','기타':'x'}[k]
m.q.FAKE=fake; m.main(); print('호출',dict(n))
