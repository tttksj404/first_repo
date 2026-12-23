import sys; from why37 import *; import collections as C; setup()
def bf(b,st_,ch):
    b=b or ''; n=len(re.sub(r'\s','',b)); gk=len(set(re.findall(r'(?:^|\s|\n)([ㄱ-ㅁ])\s*[.．]',b))); ab=len(set(re.findall(r'\b([A-F가-하]국|[A-E](?=[는은이가의를와과 ,:)\]])|\((?:가|나|다|라)\)|[갑을병정](?=[은는이의:,\s]))',b))); return dict(길이=n,ㄱㄴㄷ=100*(gk>=3),나란한사례둘이상=100*(gk<3 and ab>=2),한상황=100*(gk<3 and ab<2),선지가조합=100*bool(re.match(r'\s*[ㄱ-ㅁ]\s*(,|$|·)',ch[1])))
def rw(n,V): print(n,len(V),{a:round(st.mean(v[a] for v in V)) for a in V[0]})
R=[]; RS=[]
for z,s in L.SET.items():
    if int(s['year'][:4])<2020: continue
    it=s['items']; RS.append(it); R+=[bf(q['box'],q['stem'],q['ch']) for q in it if q['box'] and len(q['ch'])==5]
rw('기출 2020~',R); 
r27=[bf(q['box'],'',q['ch']) for z,s in L.SET.items() if int(s['year'][:4])==2027 for q in s['items'] if q['box'] and len(q['ch'])==5]; r27 and rw('기출 2027',r27)
def os_(gl): return [json.load(open(f))['questions'] for f in sorted((H/'q').glob(gl))]
for n,gl in(('K3c','p32_*_K3c?1.json'),('LG','p32_*_LG?1.json'),('NA','p32_*_NA?1.json'),('F40','p32_*_F401.json')):
    V=[bf(q['bogi'],'',q['choices']) for S in os_(gl) for q in S if q.get('bogi')]; rw('우리 '+n,V)
nm=lambda s:re.sub(r'\s|[<>＜＞]','',s)
print('한 세트에 보기 있는 문항 수: 기출',C.Counter(sum(bool(q['box']) for q in it) for it in RS if len(it)==3),'우리 LG',C.Counter(sum(bool(q.get('bogi')) for q in S) for S in os_('p32_*_LG?1.json')),'F40',C.Counter(sum(bool(q.get('bogi')) for q in S) for S in os_('p32_*_F401.json')))
