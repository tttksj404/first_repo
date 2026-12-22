import tempfile
from pathlib import Path
import go17 as m
m.H=Path(tempfile.mkdtemp()); [(m.H/x).mkdir() for x in('psg','duel','sel','js')]
def fake(p,s):
    if '[번역 작업]' in p: assert len(s)>5000; return '<tr>'+('옮긴 학술 문장이 이어지는 번역문이다. '*300)+'</tr>'
    return '{"problems":[]}' if '"problems"' in p else '<passage>'+('가나다라마바사 아자차카타파하다. '*90)+'</passage>' if '발췌와 연결' in p else '{"p_real":70}' if 'p_real' in p else '{"real":1,"confidence":60,"reasons":[]}'
m.q.FAKE=fake; m.main()
