"""선지가 지문의 어떤 문장에서 나왔나: 기출 전체 vs 우리 것(모델 호출 없음)."""
import re,statistics as S,json,sys,random
import shape as Z
T={'반전(그러나·하지만·오히려)':r'그러나|하지만|그런데|오히려|도리어|정작|불구하고','아니라/달리/반면':r'아니라|아닌|달리|반면|대조|비해','뿐만 아니라·또한':r'뿐만|뿐 아니|또한|아울러|더하여|도 ?함께','한계·비판·문제':r'한계|비판|문제|난점|반론|반박|비난|의문','조건·예외':r'경우|한하여|조건|예외|다만|단,|않는 한|때에만|만약|만일|라면','따라서·결국(결론)':r'따라서|그러므로|결국|즉|요컨대|이처럼|이렇듯','이름·입장(에 따르면·주장)':r'따르면|주장|보았다|본다|간주|여긴|여겼','정의(이란·라 한다)':r'이란|란 |라 한다|라고 한다|부른다|일컫|뜻한|의미한'}
bi=lambda s:{s[i:i+2] for i in range(len(s)-1)}
def rec(q,P):
    PS=[s for s in re.split(r'(?<=다\.)\s',P) if len(s)>12]; B=[bi(re.sub(r'\s','',s)) for s in PS]; df={}
    for b in B:
        for x in b: df[x]=df.get(x,0)+1
    import math; w=lambda x:math.log((len(B)+1)/(df.get(x,0)+.5)) if x in df else 0
    out=[]
    for c in q['ch']:
        b=bi(re.sub(r'\s','',c)); sc=[sum(w(x) for x in b&p)/math.sqrt(len(p)+20) for p in B]; i=max(range(len(sc)),key=sc.__getitem__); srt=sorted(sc,reverse=True)
        out.append(dict(pos=i/max(1,len(PS)-1),gap=srt[1]/srt[0] if srt[0] else 1,**{k:bool(re.search(r,PS[i])) for k,r in T.items()},base={k:S.mean(bool(re.search(r,s)) for s in PS) for k,r in T.items()}))
    return out
def grp(L): return [y for q,P in L if len(re.findall(r'다\.\s',P))>=10 for y in rec(q,P)]
A=[(q,' '.join(s['para'])) for s in json.load(open('../jb/sets.json')) for q in s['items'] if not q.get('bad') and all(q['ch']) and max(map(Z.n,q['ch']))<=160 and Z.kind(q) in('일반','표지')]
def mine(v):
    o=[]
    for f in Z.Path('q').glob(f'*2027*_{v}1.json'):
        k=f.stem.rsplit('_',1)[0]
        for a,r in zip(json.load(open(f))['questions'],Z.lab.ALL[k]['questions']):
            q=dict(stem=a.get('stem') or r['stem'],box=a.get('bogi') or ('' if 'stem' in a else r.get('bogi') or ''),ch=a['choices'])
            if len(q['ch'])==5 and all(q['ch']) and Z.kind(q) in('일반','표지'): o.append((q,' '.join(Z.lab.ALL[k]['paragraphs'])))
    return o
r27=[(q,' '.join(Z.lab.ALL[k]['paragraphs'])) for k in Z.lab.ALL if '2027' in k for a in Z.lab.ALL[k]['questions'] for q in [dict(stem=a['stem'],box=a.get('bogi') or '',ch=a['choices'])] if len(q['ch'])==5 and Z.kind(q) in('일반','표지')]
G={'기출':grp(A),'2027':grp(r27),**{v:grp(mine(v)) for v in('I','W','N','V','LZ','PZ')}}; print({k:len(v) for k,v in G.items()})
for k in T: print(k.ljust(20),*[f"{g}:{S.mean(x[k] for x in v):.2f}/{S.mean(x['base'][k] for x in v):.2f}" for g,v in G.items()])
print('위치',*[f"{g}:{S.mean(x['pos'] for x in v):.2f}" for g,v in G.items()]); print('2위 문장과의 비',*[f"{g}:{S.mean(x['gap'] for x in v):.2f}" for g,v in G.items()])
