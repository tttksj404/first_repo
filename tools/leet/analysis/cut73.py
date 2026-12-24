import re
import builtins; builtins.ISO_=open('iso72.py').read(); exec(ISO_[:ISO_.index('JOB=[')])
D17=['변호인이 곁에 있는 것만으로 권리가 충족되는지, 변호의 질까지 따져야 하는지는 여전히 열린 물음으로 남은 것이다.','이 의무는 윤리의 문제이면서 계약의 문제이기도 하다.','변호의 효과를 권리가 아닌 기술의 영역에 둔 판단이다.','판단의 길은 열었으나 문턱은 높게 둔 셈이다.','피의자에게까지 이 권리를 넓힌 미국과 대비된다.']
D26=['임시헌장 제1조는 대한민국의 정체가 민주공화제임을 밝혔다.']
for n,src,D in (('C17','iso_A17',D17),('C26','iso_A26',D26)):
    t=(HD/f'{src}.txt').read_text()
    for d in D: assert t.count(d)==1,d; t=t.replace(d,'')
    (HD/f'iso_{n}.txt').write_text(re.sub(r' {2,}',' ',re.sub(r'\n{3,}','\n\n',t)).strip()+'\n')
JOB=[('C17','f59_r17c_다',None,(1,2)),('C26','f59_r26_다',None,(1,2))]
exec(ISO_[ISO_.index('def run(j)'):])
