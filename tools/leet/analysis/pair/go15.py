import sys,json,re,random,shutil,collections,time,glob,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair13'),str(C/'pair14')]
import go13 as k13, go14 as q
from go14 import g,y,go8,pm,js,AUD,R7,M
EXC='''

[이번 작성에서 가장 우선하는 규칙: 발췌와 연결]
이 지문은 새로 쓰는 글이 아니라 원문을 발췌해 다듬은 글이다. 앞의 규칙과 부딪치면 이 규칙을 따른다.
1. 쟁점 하나를 따라 원문에서 쓸 문장을 고른다. 지문 문장의 대부분은 원문 문장에서 온다.
2. 고른 문장은 저자의 문장 뼈대와 어휘를 살린다. 허용하는 손질은 각주·인용 표시 삭제, 곁가지 절 잘라 내기, 이웃한 두세 문장을 한 문장으로 합치기, 지시어를 명사로 되돌리기, 전문어에 짧은 풀이 붙이기, 문체를 '-다'로 맞추기다. 뜻이 통하는데도 쉬운 말로 바꿔 쓰거나 짧게 끊지 않는다.
3. 새로 쓰는 문장은 떨어진 대목을 잇는 데 꼭 필요한 것과 도입의 문제 제기로 한정한다. 앞 내용을 정리하거나 다음을 예고하는 문장은 넣지 않는다.
4. 논문의 말버릇(본고는, 필자는, 앞 장에서, 살펴보았다)은 지우고 처음 읽는 사람에게도 뜻이 통하게 한다.'''
n=lambda x:len(re.sub(r'\s','',x)); Zs=lambda x:re.sub(r'[^가-힣A-Za-z0-9]','',x)
def ov(t,s):
    s=Zs(s); z=Zs(t); G={s[i:i+7] for i in range(len(s)-6)}; return st.mean(z[i:i+7] in G for i in range(len(z)-6))
def draft(d,i,p):
    o=H/'psg'/f'{d}_E{i}.txt'
    for _ in range(3):
        if o.exists(): return
        m=re.findall(r'<passage>(.*?)</passage>',q.call(p),re.S)
        if m and 1150<n(m[-1])<1900: o.write_text(m[-1].strip())
    if not o.exists(): raise RuntimeError(f'초고 실패 {d} {i}')
def work(d,p):
    S='[원문]\n'+q.SRC(d); draft(d,0,p)
    with ThreadPoolExecutor(2) as e: list(e.map(lambda i:draft(d,i,p),(1,2)))
    T={i:(H/'psg'/f'{d}_E{i}.txt').read_text() for i in range(3)}; s={i:pm.score(f'{d}_E{i}',T[i],M,H/'sel') for i in T}; b=max(s,key=s.get); t=T[b]; log=[]
    for r in range(3):
        P=js(f'{d}_audit{r}.json',AUD+t,lambda x:isinstance(x['problems'],list),S)['problems']; log.append([x.get('type') for x in P])
        if not P or r==2: break
        for x in P:
            if x.get('sentence') and t.count(x['sentence'])==1 and x.get('fixed'): t=t.replace(x['sentence'],x['fixed'])
    (H/'psg'/f'{d}_E.txt').write_text(t); shutil.copy(C/'pair8/psg'/f'{d}_F.txt',H/'psg'/f'{d}_F.txt')
    return d,b,[round(x) for x in s.values()],'통과' if not log[-1] else '남은 문제',log,'겹침 E',round(ov(t,S),2),'F',round(ov((H/'psg'/f'{d}_F.txt').read_text(),S),2)
def main():
    q.H=H; y.H=H; t0=time.time(); ko=lambda s:len(re.findall('[가-힣]',s))/max(1,len(Zs(s)))
    D=[d for d in sorted(go8.SRC) if (C/'pair8/psg'/f'{d}_F.txt').exists() and ko(q.SRC(d))>.5]; D=[d for d in D if 'all' in sys.argv or any(glob.glob(str(C/p/f'duel/{d}_F__*.json')) for p in('pair13','pair14'))]; PR={d:k13.prompts(d)['W']+EXC for d in D}; assert all(Zs(q.SRC(d))[2000:2100] in Zs(PR[d]) for d in D); print('원문',len(D),D,flush=True); err=0
    with ThreadPoolExecutor(7) as e:
        for d,f in [(d,e.submit(work,d,PR[d])) for d in D]:
            try: print(*f.result(),flush=True)
            except Exception as x: err+=1; print(d,'오류',type(x).__name__,str(x)[:120],flush=True)
    K=[d for d in D if (H/'psg'/f'{d}_E.txt').exists()]; r=random.Random(15); pairs={}
    if len(K)<8: print('미완성: 원문',len(K),'편뿐이라 비교하지 않음'); return
    for d in K:
        old=[];new=[];P=next((p for p in('pair14','pair13') if glob.glob(str(C/p/f'duel/{d}_F__*.json'))),None)
        for f in sorted(glob.glob(str(C/f'{P}/duel/{d}_F__*.json'))) if P else []: k=Path(f).stem.split('__')[1]; (new if '2027' in k else old).append(k)
        pairs[d]=(old or r.sample(g.TE,6))[:6]+(new or r.sample(sorted(R7),2))[:2]
        for k in pairs[d]:
            f=C/f'{P}/duel/{d}_F__{k}.json'
            if f.exists(): shutil.copy(f,H/'duel')
    y.report(K,['E','F'],pairs); w=9/36; Q={}
    for v in 'EF':
        Q[v]={}
        for d in K:
            z={k:json.load(open(H/f'duel/{d}_{v}__{k}.json'))['hit'] for k in pairs[d] if (H/f'duel/{d}_{v}__{k}.json').exists()}
            Q[v][d]=w*st.mean(x for k,x in z.items() if '2027' in k)+(1-w)*st.mean(x for k,x in z.items() if '2027' not in k)
        G=list(Q[v].values()); B=sorted(st.mean(r.choices(G,k=len(G))) for _ in range(4000)); print(v,'들킨 비율(가중)',round(st.mean(G),3),(round(B[100],2),round(B[3900],2)),{d:round(x,2) for d,x in Q[v].items()})
    z=[Q['E'][d]-Q['F'][d] for d in K]; B=sorted(st.mean(r.choices(z,k=len(z))) for _ in range(4000)); print('E-F',round(st.mean(z),3),(round(B[100],2),round(B[3900],2)),'겹침 차이',round(st.mean(ov((H/'psg'/f'{d}_E.txt').read_text(),q.SRC(d))-ov((H/'psg'/f'{d}_F.txt').read_text(),q.SRC(d)) for d in K),3))
    print('미완성' if err else 'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main()
