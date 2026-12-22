import sys,json,re,random,collections,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair6'),'/Users/tttksj/first_repo/scripts']
import duel; from duel import b,ex,norm; from duel import P as DP
from leet_option_profile import run_coder
import leet_passage_make as pm
rnd=random.Random(10); N={p.stem:norm(p.read_text()) for p in sorted((C/'pair9/real').glob('*.txt'))}; ks=list(N); rnd.shuffle(ks); EX,TE=sorted(ks[:8]),sorted(ks[8:])
D=sorted(rnd.sample(range(301,319),12)); FI=['law','law','society','society','humanities','humanities','science','science','art']
src=lambda d:(C/'new3/src'/f'{d}.md').read_text()[:90000]
RU=pm.rules(pm.SKILL.read_text()); L=RU.split('\n'); V=[]
for l in L:
    if l.startswith('- **문단 수**'): l='- **문단 수**: 3~7문단. 문단 길이는 그 문단이 맡은 일에 따라 정한다. 기출은 한 지문 안에서도 120자 문단과 500자 문단이 섞인다.'
    if l.startswith('- **문장 수**'): l='- **문장**: 한 문장에 두세 명제를 담은 긴 문장과 30자가 안 되는 짧은 문장이 섞인다.'
    if re.match(r"\s+- (기출이 쓰고 생성이 안 쓰는|생성이 남발하는|짧은 단문을|\(v9\.3\) \*\*'-며)",l): continue
    if l.startswith('- **문체 (v8.1'): l='- **문체**: 학술 논문·교과서의 문어체. 아래 기출 예시의 문체를 따른다.'
    V.append(l)
VR='\n'.join(V); HEAD='너는 LEET 언어이해 출제위원이다. 아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.\n\n'
TAIL="\n먼저 '지문 문단 n ← 원문 위치' 대응표를 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다."
def prompt(d,v):
    one=re.split(r"\n(?:#+ *)?(?:\*\*)?(?:문항|문제|1\.|Q1)",(pm.REF/pm.EXEMPLAR[FI[(d-301)//2]]).read_text())[0][:4500]
    if v in 'WV': return HEAD+f"[작성 규칙]\n{RU if v=='W' else VR}\n\n[같은 분야 2027 기출 예시: 서술 밀도와 문체만 참고하고 내용·문장은 가져오지 않는다]\n{one}\n\n[원문]\n{src(d)}\n"+TAIL
    e='\n\n'.join(f'<기출 {i+1}>\n{N[k]}\n</기출 {i+1}>' for i,k in enumerate(random.Random(d).sample(EX,3)))
    return HEAD+f"[실제 기출 지문]\n{e}\n\n[원문]\n{src(d)}\n\n위 기출들이 문제를 세우고, 개념을 풀고, 사례를 쓰고, 문단을 나누고 잇고, 글을 닫는 방식을 그대로 따른다. 문체와 문장의 호흡, 문단 길이의 들쭉날쭉함도 기출을 따른다. 기출의 내용·문장은 가져오지 않는다.\n원문에서 쟁점 하나를 골라 그 분야를 모르는 수험생이 글만 읽고 따라올 수 있게 다시 짠다. 원문에 없는 사실·주장·수치를 더하지 않고, 원문의 논거와 주체를 바꾸지 않는다. ㉠, ㉡ 표지는 필요할 때만 나오는 순서대로 한 번씩 붙인다.\n"+TAIL
def write(a):
    d,v=a; o=Path('psg')/f'{d}_{v}.txt'
    for _ in range(3):
        if o.exists(): return
        m=re.findall(r'<passage>(.*?)</passage>',run_coder(prompt(d,v),b.M,lite=True),re.S)
        if m and len(re.sub(r'\s','',m[-1]))>900: o.write_text(m[-1].strip())
def one(a):
    d,v,k,o,x,y=a; f=Path('duel')/f'{d}_{v}__{k}.json'
    for _ in range(3):
        if f.exists(): break
        r=ex(run_coder(DP%((x,y) if o==1 else (y,x)),b.M,lite=True))
        if r and str(r.get('real')) in '12': r['hit']=int(int(r['real'])==o); f.write_text(json.dumps(r,ensure_ascii=False))
    return d,v,k,(json.load(open(f))['hit'] if f.exists() else None)
if __name__=='__main__':
    t0=time.time(); print('원문',D,'예시',EX,'규칙 글자',len(RU),len(VR),flush=True)
    for d in D: (Path('psg')/f'{d}_A.txt').write_text((C/'pair7/psg'/f'{d}_A.txt').read_text())
    with ThreadPoolExecutor(12) as e: list(e.map(write,[(d,v) for d in D for v in 'XVW']))
    J=[]; pool=[]
    for d in D:
        s=[]
        while len(s)<6:
            if not pool: pool=TE[:]; rnd.shuffle(pool)
            k=next((z for z in pool if z not in s),None)
            if k is None: pool=TE+pool; continue
            pool.remove(k); s.append(k)
        o=[1,1,1,2,2,2]; rnd.shuffle(o)
        for v in 'AWVX':
            p=Path('psg')/f'{d}_{v}.txt'
            if p.exists(): J+=[(d,v,k,q,N[k],norm(p.read_text())) for k,q in zip(s,o)]
    with ThreadPoolExecutor(20) as e: Z=list(e.map(one,J))
    print('지문 누락',[f'{d}_{v}' for d in D for v in 'AWVX' if not (Path('psg')/f'{d}_{v}.txt').exists()],'판정 누락',sum(z[3] is None for z in Z),'/',len(Z))
    n=lambda x:len(re.sub(r'\s','',x)); h={v:{d:st.mean(z[3] for z in Z if z[0]==d and z[1]==v and z[3] is not None) for d in D} for v in 'AWVX'}
    G8={k:re.sub(r'\s','',N[k]) for k in EX}
    for v in 'AWVX':
        z=[h[v][d]-h['A'][d] for d in D]; B=sorted(st.mean(rnd.choices(z,k=12)) for _ in range(4000)); T=[norm((Path('psg')/f'{d}_{v}.txt').read_text()) for d in D]
        ov=sum(any(re.sub(r'\s','',t)[i:i+14] in g for g in G8.values() for i in range(0,n(t)-14)) for t in T)
        print(v,'정답률',round(st.mean(h[v].values()),3),'-A',round(st.mean(z),3),(round(B[100],2),round(B[3900],2)),'글자',round(st.mean(map(n,T))),'문단SD',round(st.mean(st.pstdev([n(q) for q in t.split('\n\n')]) for t in T)),'겹침',ov,{d:round(x,1) for d,x in h[v].items()})
    print('DONE',round((time.time()-t0)/60,1),'min')
