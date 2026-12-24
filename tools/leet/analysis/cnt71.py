"""cnt71: 기출 지문에서 필자의 주장과 물음 내걸기를 센다(호출 없음)."""
import sys,re,collections; sys.path.insert(0,'../jb'); import lib as Lb
Z=lambda t:re.sub(r'\s','',t)
OUGHT=r'(해야\s*한다|되어야\s*한다|하여야\s*한다|어야\s*한다|아야\s*한다|있어야\s*한다|할\s*필요가\s*있다|필요하다|바람직하다|마땅하다|과제이다|의무이기)'
HEDGE=r'(것이다|라고\s*(본다|한다|주장한다|보았다|하였다|평가)|지적|평가된다|볼\s*수\s*있다|수\s*있을\s*것|보여\s*준다|셈이다)'
Q=r'\?'; ANN=r'((물음|질문|문제|쟁점|관건|논점)(은|는|이)[^.?]{0,60}(인가|는가|은가|느냐|인지|는지)(이다|하는|라는|의 문제|에 있다|\.)|(인가|는가|은가)(이다|라는 (물음|질문|문제)|하는 (물음|질문|문제)))'
def ft(P):
    s=[x.strip() for x in re.split(r'(?<=[다까]\.)\s*|(?<=\?)\s*',P) if len(Z(x))>5]; para=[p for p in re.split(r'\n\s*\n',P) if len(Z(p))>40]; last=s[-3:]
    return dict(물음표=any('?' in x for x in s),내건물음=[x for x in s if re.search(ANN,x)],끝주장=[x for x in last if re.search(OUGHT+r'?[^.]{0,6}\.?$',x) and re.search(OUGHT,x)],전체당위=sum(bool(re.search(OUGHT,x)) for x in s),끝=s[-1])
seen={}; 
for k,v in Lb.LIB.items():
    m=re.match(r'R(20\d\d)_(\d+)',k); 
    if not m or not v.get('text') or len(Z(v['text']))<900 or m[1]=='2025': continue
    h=Z(v['text'])[:80]; 
    if h in seen.values(): continue
    seen[k]=h
F={k:ft(Lb.LIB[k]['text']) for k in seen}; n=len(F)
def rep(ks,t): print(t,len(ks),'편 | 물음표',round(100*sum(F[k]['물음표'] for k in ks)/len(ks)),'% | 물음 내걸기',round(100*sum(bool(F[k]['내건물음']) for k in ks)/len(ks)),'% | 끝 세 문장에 필자식 당위',round(100*sum(bool(F[k]['끝주장']) for k in ks)/len(ks)),'%')
rep(list(F),'전체'); rep([k for k in F if int(k[1:5])>=2022],'2022~2027'); rep([k for k in F if int(k[1:5])<=2017],'2009~2017')
print('--물음 내걸기'); [print(k,x[-75:]) for k in F for x in F[k]['내건물음'][:1] if int(k[1:5])>=2018][:0]
for k in [k for k in F if F[k]['내건물음'] and int(k[1:5])>=2018][:9]: print(k,F[k]['내건물음'][0][-80:])
print('--끝 당위'); 
for k in [k for k in F if F[k]['끝주장'] and int(k[1:5])>=2017][:9]: print(k,F[k]['끝주장'][-1][-80:])
