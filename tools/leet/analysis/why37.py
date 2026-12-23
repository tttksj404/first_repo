"""why37: 난이도를 가르는 선지의 성질(호출 없음)과 기출의 쉬운 문항 대조군(호출 있음)."""
import sys; A37=sys.argv[1:]; sys.argv=['x','../pair32/psg','p32']
from logic35 import *; import logic35 as LG
c_=lambda s:re.sub(r'\s*\d*\s*언어\s*(이해)?\s*(\d+)?$','',s).strip()
bg=lambda s:{s[i:i+2] for i in range(len(s)-1)}
def feat(P,ch,a):
    ch=[c_(x) for x in ch]; S=[bg(re.sub(r'\s','',x)) for x in re.split(r'(?<=다\.)\s*|\n',P) if len(x)>15]; ov=[max(len(bg(re.sub(r'\s','',x))&s)/max(1,len(bg(re.sub(r'\s','',x)))) for s in S) for x in ch]; L_=[len(x) for x in ch]; w=[j for j in range(5) if j!=a-1]
    return dict(길이=st.mean(L_),정답길이비=L_[a-1]/st.mean(L_[j] for j in w),까닭=100*st.mean(bool(re.search('므로|때문|이상 |따라서|니까|아서 ',x)) for x in ch),단정=100*st.mean(bool(re.search('모두|만을|만이|언제나|반드시|전혀|없었다|일관되게|만으로',ch[j])) for j in w),정답겹침=100*ov[a-1],오답겹침=100*st.mean(ov[j] for j in w))
Rr=[]; 
for z,v in json.load(open('kill.json')).items():
    for i,x in enumerate(v):
        s=L.SET[z]; q=s['items'][i]
        if len(q['ch'])==5 and st.mean(len(c_(t)) for t in q['ch'])>15: Rr.append((z,i,x,feat('\n'.join(s['para']),q['ch'],KL.ky(z)[i])))
def ours(tag):
    o=[]
    for f in (H/'q').glob(f'p32_*_{tag}[0-9]1.json'):
        k=f.stem[:7]; n=f.stem[8:-1]; x=json.load(open(f)); P=[json.load(open(p))['p'] for p in (H/'pp').glob(f'{k}_{n}_[0-9].json')]
        for i,q in enumerate(x['questions']):
            if P: o.append((k,i,st.mean(num(p[i][int(cv(q['answer']))-1]) for p in P),feat(lab.PSG[k],q['choices'],int(cv(q['answer'])))))
    return o
def row(n,V): print(n,len(V),'난이도',round(st.mean(v[2] for v in V)),{a:round(st.mean(v[3][a] for v in V),2 if a=='정답길이비' else 0) for a in V[0][3]})
if __name__=='__main__':
    U.setup() if hasattr(U,'setup') else setup()
    r=[v for v in Rr if v[1]>0]; row('기출 2·3번 어려움',[v for v in r if v[2]<=60]); row('기출 2·3번 쉬움',[v for v in r if v[2]>75])
    for t in('MI','NA','K3c','KI'):
        v=[x for x in ours(t) if x[1]>0]
        if v: row('우리 '+t,v)
    if 'call' in A37:
        t0=time.time(); E=[]
        for z,v in json.load(open('kill.json')).items():
            for i,x in enumerate(v):
                if i>0 and x>=78: m=pull(z,i); a=KL.ky(z)[i]; E.append(('R',z,i,a,max((c for c in range(5) if c+1!=a),key=lambda c:m[c])+1,setR(z)))
        random.Random(37).shuffle(E); E=E[:20]
        with ThreadPoolExecutor(12) as e: Y=[r[3] for r in e.map(LG.go,[(t,j) for t in E for j in(0,1)]) if r[3]]
        N=len(Y); print('기출 쉬운 2·3번',len(E),'중심오해',round(100*sum(y['decoy']=='중심오해' for y in Y)/N),'대목오독',round(100*sum(y['decoy']=='대목오독' for y in Y)/N),'옮김',round(100*sum(int(y['transfer']) for y in Y)/N),'다툼',round(st.mean(float(y['dispute']) for y in Y),2))
        K_=[json.load(open(p)) for s,z,i,a,d,x in LG.J if s=='R' and i>0 for p in (H/'lg').glob(f'{z}_{i}_*.json')]; N=len(K_); print('기출 어려운 2·3번',N//2,'중심오해',round(100*sum(y['decoy']=='중심오해' for y in K_)/N),'옮김',round(100*sum(int(y['transfer']) for y in K_)/N),'다툼',round(st.mean(float(y['dispute']) for y in K_),2),round((time.time()-t0)/60,1),'분')
