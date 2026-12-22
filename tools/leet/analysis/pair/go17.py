import sys,json,re,random,shutil,time,glob,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair15'),str(C/'pair14')]
import go15 as m, go14 as q, leet_option_profile as lop
D=[113,126,144,145,159,205]; n=m.n
def call(p,shared='',once=False):
    if q.FAKE: return q.FAKE(p,shared)
    return lop.run_coder(p,q.M,lite=True,shared=shared,once=once,effort='low' if '[번역 작업]' in p else 'medium' if '발췌와 연결' in p else '')
q.call=call
TR='''[번역 작업]
위 외국어 논문에서 LEET 언어이해 지문의 바탕이 될 대목을 골라 한국어로 옮긴다.
- 쟁점 하나를 두고 문제 제기, 핵심 개념의 정의, 논증, 반론이나 맞서는 견해가 모두 들어가도록 이어진 문단들을 고른다. 떨어져 있어도 된다.
- 고른 문단은 요약하지 않고 문장마다 충실히 옮긴다. 한정과 유보, 주장의 주체를 그대로 둔다.
- 한국어로 처음부터 쓰인 인문·사회·자연과학 학술지 논문의 문체로 옮긴다. 원문의 어순과 구문을 따라가지 말고, 이유·조건·양보·대조를 이음씨끝과 관형절로 엮은 자연스러운 긴 문장을 쓴다. 전문어는 국내 학계에서 쓰는 역어를 쓴다.
- 각주, 인용 표시, 절 번호는 뺀다.
공백 제외 5,000~8,000자로 옮긴다. 번역문만 <tr>과 </tr> 사이에 적는다.'''
def tr(d):
    f=H/'js'/f'{d}_tr.txt'
    for _ in range(3):
        if f.exists(): break
        x=re.findall(r'<tr>(.*?)</tr>',call(TR,'[원문]\n'+q.SRC(d)),re.S)
        if x and n(x[-1])>3500: f.write_text(x[-1].strip())
    if not f.exists(): raise RuntimeError(f'번역 실패 {d}')
    return f.read_text()
def work(d,p): return m.work(d,p)[:5]
def main():
    m.H=H; q.H=H; q.y.H=H; t0=time.time(); err=0
    with ThreadPoolExecutor(6) as e: X=dict(zip(D,e.map(tr,D)))
    print('번역 글자',{d:n(t) for d,t in X.items()},flush=True); old=m.k13.g.src; m.k13.g.src=lambda d:X[d]; PR={d:m.k13.prompts(d)['W']+m.EXC for d in D}; m.k13.g.src=old
    assert all(m.Zs(X[d])[500:600] in m.Zs(PR[d]) for d in D),'번역문이 프롬프트에 없음'
    with ThreadPoolExecutor(6) as e:
        for d,f in [(d,e.submit(work,d,PR[d])) for d in D]:
            try: print(*f.result(),flush=True)
            except Exception as x: err+=1; print(d,'오류',type(x).__name__,str(x)[:120],flush=True)
    K=[d for d in D if (H/'psg'/f'{d}_E.txt').exists()]; r=random.Random(17); pairs={}
    if len(K)<5: print('미완성: 원문',len(K),'편뿐이라 비교하지 않음'); return
    for d in K:
        shutil.copy(H/'psg'/f'{d}_E.txt',H/'psg'/f'{d}_L.txt'); P=next((p for p in('pair14','pair13') if glob.glob(str(C/p/f'duel/{d}_F__*.json'))),None); a=[];b=[]
        for f in sorted(glob.glob(str(C/f'{P}/duel/{d}_F__*.json'))) if P else []: k=Path(f).stem.split('__')[1]; (b if '2027' in k else a).append(k)
        pairs[d]=(a or r.sample(m.g.TE,6))[:6]+(b or r.sample(sorted(q.R7),2))[:2]
        for k in pairs[d]:
            f=C/f'{P}/duel/{d}_F__{k}.json'
            if f.exists(): shutil.copy(f,H/'duel')
    q.y.report(K,['L','F'],pairs); w=9/36; Q={}; ci=lambda z:(lambda B:(round(st.mean(z),3),round(B[100],2),round(B[3900],2)))(sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)))
    for v in 'LF':
        Q[v]={}
        for d in K:
            z={k:json.load(open(H/f'duel/{d}_{v}__{k}.json'))['hit'] for k in pairs[d] if (H/f'duel/{d}_{v}__{k}.json').exists()}; Q[v][d]=w*st.mean(x for k,x in z.items() if '2027' in k)+(1-w)*st.mean(x for k,x in z.items() if '2027' not in k)
        print(v,'들킨 비율(가중)',ci(list(Q[v].values())),{d:round(x,2) for d,x in Q[v].items()})
    print('L-F',ci([Q['L'][d]-Q['F'][d] for d in K])); print('미완성' if err else 'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
