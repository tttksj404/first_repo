"""swap57: 기출 세트에 내 문항을 하나씩만 끼워 어느 문항이 들키게 하는지 본다 + 심판이 기출을 외우는지 본다."""
import os,sys,time; os.environ['PSGT']='../pair47/one p47'; sys.argv=['x','../pair47/tpl.json']
from set48 import *
setup(); HD=H.parent/'pair47/hand'; t0=time.time(); L=lambda n:json.load(open(HD/f'{n}.json'))['questions']; P=(HD/'r26.txt').read_text().strip(); R,Mi=L('r26'),L('m26')
nomark=re.sub(r'[㉠㉡] ?','',P); V={}
for i in range(3): V[f's26_{i+1}']=(nomark if i==2 else P,[Mi[j] if j==i else R[j] for j in range(3)])
def one(n):
    p,q=V[n]; lab.PSG[n]=p; T=text(n,{'marks':[],'questions':q}); G=play([(f'{n}_D',T,R7(o),K25.RT[R7(o)],z,'') for o in SEL+CON for z in(1,2)]); s=B46.bt([('u',o,h_) for _,o,h_,_ in G],BT)['u']
    return n,'들킴',sum(x[2] for x in G),'/',len(G),'세기',round(float(s),2),collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:22]) for _,_,h_,d in G if h_ for r in d['reasons']).most_common(4)
def know(k,t):
    y=lab.extract_obj(lab.run_coder('다음 글의 앞부분이다. 도구를 쓰지 않는다. 이 글이 실제 LEET 언어이해 기출 지문이라고 기억하는지, 기억한다면 학년도를 답한다. 짐작이면 known을 false로 한다. JSON만: {"known":true,"year":0,"conf":0}\n\n'+t[:500],'claude-opus-5-5',lite=True,effort='low',once=True)); return k,y
def body(t): i=t.find('문항 1'); return re.sub(r'\[지문\]','',t[:i]).strip()
KS={'r26':P,'r17':(HD/'r17.txt').read_text(),'n26':(HD/'n26.txt').read_text()}; KS.update({R7(o)[-10:]:body(K25.RT[R7(o)]) for o in SEL+CON})
with ThreadPoolExecutor(6) as e:
    a=[e.submit(one,n) for n in V]; b=[e.submit(know,k,t) for k,t in KS.items()]
    for u in b:
        try: print(u.result(),flush=True)
        except Exception as x: print('오류',repr(x)[:80])
    for u in a: print(*u.result(),flush=True)
print(round(time.time()-t0),'초')
