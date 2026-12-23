"""hand50: 손으로 쓴 세트를 같은 자로 잰다(난이도 8, 풀이 3, 2027년 8세트와 두 번씩)."""
import os,sys; os.environ['PSGT']='../pair47/one p47'; N_=sys.argv[1]; sys.argv=['x','../pair47/tpl.json']
from set48 import *
import set48 as Z
setup(); P0=(H.parent/'pair47/hand'/f'{N_}.txt').read_text().strip(); x=json.load(open(H.parent/'pair47/hand'/f'{N_}.json')); lab.PSG[N_]=P0; T=text(N_,x); A=[q['answer'] for q in x['questions']]; print('관문',[g.item(q,q['answer']) for q in x['questions']],'글자',len(re.sub(r'\s','',P0)))
if 'dry' in sys.argv or os.environ.get('DRY'): print(T[-700:]); sys.exit()
def hq(j):
    for _ in range(3):
        try: y=lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(z) for z in y['p']]==[5]*3; return y['p']
        except Exception: pass
with ThreadPoolExecutor(12) as e: a=[e.submit(hq,j) for j in range(8)]; s=[e.submit(h.solve,f'{N_}_H',T,M,j,ef='medium') for j in range(3)]; Pp=[p for p in(u.result() for u in a) if p]; S=[u.result() for u in s]
W=[[round(st.mean(num(p[i][c]) for p in Pp)) for c in range(5)] for i in range(3)]; print('난이도',[W[i][A[i]-1] for i in range(3)],W,'풀이',[v and v['answers'] for v in S],A,flush=True)
if os.environ.get("NOPLAY"): sys.exit()
G2_=play([(f'{N_}_D',T,R7(o),K25.RT[R7(o)],z,'') for o in SEL+CON for z in(1,2)]); s_=B46.bt([('u',o,h_) for _,o,h_,_ in G2_],BT)['u']; o=collections.defaultdict(list); [o[b[6:]].append(h_) for _,b,h_,_ in G2_]
print('들킴',sum(h_ for _,_,h_,_ in G2_),'/',len(G2_),'세기',round(float(s_),2),'환산',round(float(ex(s_)),2),dict(o)); print(collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:24]) for _,_,h_,d in G2_ if h_ for r in d['reasons']).most_common(5))
