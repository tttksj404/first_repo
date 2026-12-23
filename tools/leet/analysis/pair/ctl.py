"""글자쌍 분류기가 주제를 재는지 본다: 단어 첫 글자(' 타')를 빼고 다시 잰다."""
import go28 as z,re,random,statistics as st
K=z.K; N=list(z.sty.N.values()); O=[z.sty.G[k] for k in K]; S=[z.g.norm((z.H/'psg'/f'{k}.txt').read_text()) for k in K]; NM=list(z.sty.N)
law=[t for t in N if len(re.findall('법|판결|권리',t))>=12]; rest=[t for t in N if t not in law]; print('기출 법',len(law),'법 대 나머지 기출 AUC(글자쌍)',round(z.ng(law,rest),2))
import collections,math
def ng2(A,B):
    keep=lambda x:x in z.FW or not re.search('[가-힣]',x[0]+x[1]) or (re.search('[가-힣]',x[0]) and x[1] in ' ,.' and x[0] in '은는이가을를의에도와과로고며지면서만여해')
    G=lambda t:collections.Counter(x for x in (t[i:i+2] for i in range(len(t)-1)) if keep(x)); D=[(G(re.sub(r'\s+',' ',t)),1) for t in A]+[(G(re.sub(r'\s+',' ',t)),0) for t in B]; o=[]
    for i in range(len(D)):
        c={0:collections.Counter(),1:collections.Counter()}; [c[y].update(d) for j,(d,y) in enumerate(D) if j!=i]; V=len(set(c[0])|set(c[1])); T={y:sum(c[y].values()) for y in c}; o.append(sum(n*(math.log((c[1][x]+.5)/(T[1]+.5*V))-math.log((c[0][x]+.5)/(T[0]+.5*V))) for x,n in D[i][0].items())/sum(D[i][0].values()))
    a=o[:len(A)]; b=o[len(A):]; return st.mean((x>y)+.5*(x==y) for x in a for y in b)
print('조사·어미만: 전',round(ng2(O,N),3),'후',round(ng2(S,N),3),'법 대 나머지 기출',round(ng2(law,rest),3)); r=random.Random(5); b=[]
for _ in range(12): x=N[:]; r.shuffle(x); b.append(round(ng2(x[:14],x[14:]),2))
print('기출끼리',sorted(b))
