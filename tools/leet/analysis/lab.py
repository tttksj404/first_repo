"""lab.py dev I E D T : 같은 지문의 진짜 문항과 비교한다."""
import time,collections,statistics as st
from concurrent.futures import ThreadPoolExecutor
from base import *
run_coder,extract_obj,M=g.run_coder,g.extract_obj,I.M
def mk(t): return re.sub('⑦ ?','㉠',t)
GOOD={}
for k,s in SETS.items():
    s['paragraphs']=[mk(p) for p in s['paragraphs']]; t='\n'.join(s['paragraphs'])
    for q in s['questions']: q['stem'],q['bogi'],q['choices']=mk(q['stem']),mk(q['bogi']),[mk(c) for c in q['choices']]
    if not s['figure'] and s['need']<=set(re.findall(MK,t)) and not re.search('<그림|<표|그림 ?\d',t+str(s['questions'])): GOOD[k]=s
o=sorted(GOOD); random.Random(3).shuffle(o); DEV,HOLD=o[:8],o[8:]
ALL={**{('R2027_'+k[1:]):s for k,s in g.R.items()},**GOOD}
REALT={k:I.real(s) for k,s in ALL.items()}
PSG={k:g.strip('\n\n'.join(s['paragraphs'])) for k,s in ALL.items()}
def ex(k,n,tag=''):
    r=random.Random(f'x{k}{tag}'); return r.sample([z for z in sorted(ALL) if z!=k and z not in HOLD],n)
CORE=I.CORE; OUT=I.OUT.split('\n',1)[1]
HEAD='너는 LEET 언어이해 출제위원이다. 완성된 지문에 문항 3개를 붙인다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.\n\n'
sets=lambda K:'[실제 기출]\n'+'\n\n'.join(f'<기출 세트 {i+1}>\n{REALT[z]}\n</기출 세트 {i+1}>' for i,z in enumerate(K))
DES='''[쓰는 순서]
먼저 문항마다 설계를 정하고 "plan"에 적은 뒤 문항을 쓴다.
1. 세 문항은 층위가 다르다. 하나는 지문 여러 곳의 세부를 엮어 맞고 틀림을 가리게 하고, 하나는 지문에 쓰이지 않은 귀결을 이끌어 내게 하며, 하나는 <보기>에 적용하게 한다.
2. <보기>는 지문의 구도를 소재만 바꿔 옮긴 사례가 아니다. 지문에 없는 변수, 조건, 수치, 제도안, 다른 학자의 입장 가운데 하나를 들여와, 지문의 관계를 새로 돌려 봐야 답이 나오게 한다. 어느 부분이 지문의 무엇에 해당하는지 <보기>가 알려 주지 않는다.
3. 정답 선지는 지문 한 문장을 바꿔 쓴 것이 아니라, 떨어진 두 곳을 합쳐야 확정된다.
4. 오답은 대부분 맞는 말이고 고리 하나만 어긋난다(원인과 결과, 조건의 범위, 주체, 정도, 비교 방향). 지문 문장을 부정만 한 것, 지문에 없는 말을 끼워 넣은 것, '모두·반드시' 같은 말로 티가 나는 것은 쓰지 않는다.
5. 선지는 군더더기 없이 짧게 쓰고 길이는 내용에 따라 들쭉날쭉하게 둔다. 선지가 지문 문단이나 밑줄에 하나씩 차례로 대응하지 않게 한다. 밑줄은 꼭 필요할 때만 붙인다.'''
def tpl(k):
    a,b=ex(k,2,'T'); return f'''[본보기 기출]
<기출 세트>
{REALT[a]}
</기출 세트>

[참고 기출]
<기출 세트>
{REALT[b]}
</기출 세트>

[할 일]
본보기 기출의 문항 1, 2, 3을 하나씩 본다. 각 문항이 본보기 지문의 어떤 관계를 골라 어떤 작업(대조, 범위 가리기, 조건 바꾸기, 새 사례에 돌려 보기, 입장 바꿔 평가하기 등)을 시키는지, 정답이 지문의 어디와 어디를 합친 것인지, 오답마다 어느 고리가 어긋났는지, <보기>가 지문에 없던 무엇을 들여왔는지 "plan"에 짧게 적는다. 그런 다음 아래 지문에 같은 작업을 시키는 문항을 같은 순서로 쓴다. 발문의 꼴, 선지의 길이와 들쭉날쭉한 정도, <보기>의 종류와 분량도 본보기를 따른다. 본보기의 내용이나 문장은 가져오지 않는다. 이 지문에 맞지 않는 작업이면 참고 기출의 문항으로 바꾼다.'''
PL=OUT.replace('{"marks"','{"plan":"설계 메모","marks"',1)
def prompt(k,v):
    p=f'\n\n[지문]\n{PSG[k]}\n\n'
    if v=='I':
        z=ex(k,1,'I'); return HEAD+sets(z)+'\n\n[문항 규칙]\n'+I.RULE+p+OUT
    if v=='E': return HEAD+sets(ex(k,6,'E'))+'\n\n'+CORE+p+OUT
    if v=='D': return HEAD+sets(ex(k,3,'D'))+'\n\n'+CORE+'\n\n'+DES+p+PL
    if v=='T': return HEAD+tpl(k)+'\n\n'+CORE+p+PL
I.P=PSG
def write(a):
    k,v,j=a; f=H/'q'/f'{k}_{v}{j}.json'
    for _ in range(3):
        if f.exists(): break
        x=extract_obj(run_coder(prompt(k,v),M,lite=True))
        try: I.merge(k,x); f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: print('다시',k,v,type(e).__name__,str(e)[:60],flush=True)
    return I.merge(k,json.load(open(f))) if f.exists() else None
NOTE='지문은 두 세트가 같고 실제 기출 지문이다. 문항만 본다. '
g.H=H
def main(D,V):
    t0=time.time()
    with ThreadPoolExecutor(16) as e: T=dict(zip([(k,v) for v in V for k in D],e.map(write,[(k,v,1) for v in V for k in D])))
    print('작성',sum(bool(t) for t in T.values()),'/',len(T),round((time.time()-t0)/60,1),'분',flush=True)
    W=[(f'{k}_{v}1',t,k,REALT[k],o,NOTE) for (k,v),t in T.items() if t for o in(1,2)]
    with ThreadPoolExecutor(18) as e: R=list(e.map(g.duel,W))
    z=lambda s:re.sub(r'\W','',s); gr=lambda s:{s[i:i+12] for i in range(len(s)-11)}
    for v in V:
        h={k:st.mean([r['hit'] for n,r in R if n==f'{k}_{v}1' and r]) for k in D if T[k,v]}; cf=st.mean([r['confidence'] if r['hit'] else 100-r['confidence'] for n,r in R if n.endswith(f'_{v}1') and r])
        mem={k:len((set().union(*(gr(z(c)) for q in json.load(open(H/'q'/f'{k}_{v}1.json'))['questions'] for c in q['choices']))&set().union(*(gr(z(c)) for q in ALL[k]['questions'] for c in q['choices'])))-gr(z(PSG[k]))) for k in h}
        print(v,'들킨 비율',round(st.mean(h.values()),3),'확신',round(cf,1),{k[1:]:x for k,x in h.items()},'진짜 문항 겹침',{k:x for k,x in mem.items() if x},'까닭',collections.Counter(x['aspect'] for n,r in R if n.endswith(f'_{v}1') and r and r['hit'] for x in r['reasons']).most_common(4),flush=True)
    print('누락',sum(r is None for _,r in R),'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__':
    a=sys.argv[1:]
    if not a: print(len(GOOD),DEV,len(HOLD)); print({v:len(prompt(DEV[0],v)) for v in 'IEDT'}); print(REALT[DEV[0]][-700:]); sys.exit()
    main(DEV if a[0]=='dev' else HOLD,a[1:])
