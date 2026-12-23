"""최종 확인 되풀이. go27.py [2] : 2면 두 번째 시도(쟁점 바꾸기)를 붙인다."""
import sys,json,random,time,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent; C=H.parent; sys.path[:0]=[str(C/'pair25')]; _a=sys.argv; sys.argv=['x']
import go25 as z; a,b,v,q,X,norm=z.a,z.b,z.v,z.q,z.X,z.norm
KEEP=sorted(json.load(open(C/'gn2/keep.json'))); S=sorted(random.Random(27).sample(KEEP,26))
LAW='h01 h07 h09 h10 h11 h15 h16 h20 h24 h25 h27 h28 h31 h35 h37 h42 h46 h48 h49 h54 h61 h62 h69 h72 h75 h36 h05 h38 h53'.split(); SOC='h06 h08 h12 h18 h30 h34 h40 h43 h66 h67 h71 h73 h02 h47'.split(); SCIF='h23'.split(); ART='h41 h76'.split()
fld=lambda k:'law' if k in LAW else 'society' if k in SOC else 'science' if k in SCIF else 'art' if k in ART else 'humanities'
src=lambda k:(C/'gn2/src'/f'{k}.md').read_text()
b.H=H; b.src=src; b.field=fld; b.prev=lambda k:(Path.home()/f'.cache/leet_make11/p27_{k}/draft0.txt').read_text()
def make(k,two):
    m=H/'js'/f'{k}.json'
    if not m.exists():
        for _ in range(2):
            try: c,t,l=v.make(src(k),fld(k),'claude-opus-5-5',Path.home()/'.cache/leet_make11'/f'p27_{k}')
            except v.v10.CallError as e: l=str(e)[:160]; continue
            m.write_text(json.dumps([c,l],ensure_ascii=False)); c==0 and (H/'psg'/f'{k}_1.txt').write_text(t); break
        else: return k,2,l
    c,l=json.loads(m.read_text())
    if c and two: r=b.safe(k); l+=f' || 2차 {r[1]} {r[2]}'
    return k,c,l
def main(two):
    t0=time.time(); print('논문',len(KEEP),'중',S,flush=True)
    with ThreadPoolExecutor(8) as e:
        for x in e.map(lambda k:make(k,two),S): print(*x,flush=True)
    G={(k,s):norm((H/'psg'/f'{k}_{s}.txt').read_text()) for k in S for s in('1','P') if (H/'psg'/f'{k}_{s}.txt').exists()}; q.y.H=H
    TE=sorted(k for k in q.y.N if '2027' not in k); R7=sorted(k for k in q.y.N if '2027' in k); J=[]
    for g in G: r=random.Random(f'270{g}'); J+=[(g,x,1+i%2) for i,x in enumerate(r.sample(TE,6)+r.sample(R7,2))]
    with ThreadPoolExecutor(16) as e: Z=list(e.map(lambda j:(j,q.y.vs(G[j[0]],j[1],j[2],H/'duel'/f'{j[0][0]}{j[0][1]}__{j[1]}.json')),J))
    with ThreadPoolExecutor(12) as e: E=dict(zip(G,e.map(lambda g:X.look(f'p27_{g[0]}{g[1]}',G[g]),G)))
    h={g:st.mean([x['hit'] for j,x in Z if j[0]==g and x]) for g in G}
    for n,K in(('전체',list(G)),('첫 시도',[g for g in G if g[1]=='1']),('두 번째 시도',[g for g in G if g[1]=='P'])):
        if K: print(n,'완성',len(K),'/',len(S),'들킨 비율',a.ci([h[g] for g in K],random.Random(1)),'출제위원',sum(bool(E[g] and v.passes(E[g])) for g in K),'/',len(K),{g[0]:round(h[g],2) for g in K})
    for f in('law','society','humanities','science','art'): K=[g for g in G if fld(g[0])==f]; print(' ',f,len(K),'/',sum(fld(k)==f for k in S),round(st.mean(h[g] for g in K),2) if K else '')
    print('누락',sum(x is None for _,x in Z),'DONE',round((time.time()-t0)/60,1),'분')
if __name__=='__main__': main('2' in _a[1:])
