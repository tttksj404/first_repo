import json,glob,re,pathlib,shutil
H=pathlib.Path.home(); V=H/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note'; R='03. Knowledge/LEET 200일 읽기'; B=V/R; C=H/'.cache/leet_work'
I=json.load(open('/private/tmp/claude-501/s/085488823648/scratchpad/sand/intro.json')); LAW='h01 h05 h07 h09 h10 h11 h15 h17 h18 h20 h24 h25 h27 h28 h34 h36 h37 h42 h46 h48 h49 h53 h54 h61 h62 h63 h69 h72 h75'.split()
G=sorted([y for y in (json.load(open(f)) for f in glob.glob(str(C/'long96s/out/*.json'))) if y['ok']],key=lambda y:(y['h'],y['id'])); out=[]
gr=lambda t:(lambda u:{u[i:i+12] for i in range(len(u)-11)})(''.join(t.split())); X={y['id']:gr(y['psg']) for y in G}
def worst(): return max((len(X[a['id']]&X[b['id']])/min(len(X[a['id']]),len(X[b['id']])),min((a,b),key=lambda y:y['p'])['id']) for i,a in enumerate(G) for b in G[i+1:] if a['doc']==b['doc'])
while len(G)>145: w=worst(); print('뺀 것',w); G=[y for y in G if y['id']!=w[1]]
print('남은 것 가운데 가장 많이 겹치는 짝',worst())
import random; random.seed(1); out=G[:]; n_=len(out)
def bad_at(p): return sum(max(0,15-abs(p-q))**2 for q in range(max(0,p-14),min(n_,p+15)) if q!=p and out[q]['doc']==out[p]['doc'])
for _ in range(400000):  # 난도 차례를 되도록 지키면서 같은 논문을 15일 넘게 벌린다
    a,b=random.randrange(n_),random.randrange(n_)
    if abs(a-b)>35: continue
    c0=bad_at(a)+bad_at(b)+(0 if (out[a]['h']<=out[b]['h'])==(a<=b) else 120*abs(out[a]['h']-out[b]['h'])*abs(a-b)/10)
    out[a],out[b]=out[b],out[a]
    c1=bad_at(a)+bad_at(b)+(0 if (out[a]['h']<=out[b]['h'])==(a<=b) else 120*abs(out[a]['h']-out[b]['h'])*abs(a-b)/10)
    if c1>c0: out[a],out[b]=out[b],out[a]
N=sorted((B/'일별').glob('읽기*.md'))[:len(out)]; bk=C/'obs_backup_1226'
if not bk.exists(): shutil.copytree(B/'일별',bk); shutil.copy(B/'01. 200일 계획표.md',bk/'plan.md'); shutil.copy(B/'00. 오늘 읽기.md',bk/'home.md')
for f in sorted((B/'일별').glob('*.md')):
    t=f.read_text(); q=re.search(r'## 기록\n(.*?)(?=\n## |\n> \[!tip|\Z)',t,re.S)
    if '완료: true' in t or re.search(r'^초: *\S',t,re.M) or (q and re.search(r'^- [^\n]*?: *\S[^\n]*$',re.sub(r'\([^)]*\)','',q[1]),re.M)): raise SystemExit('적은 기록이 있다: '+f.name)
plan=(B/'01. 200일 계획표.md').read_text(); sq=lambda t:len(re.sub(r'\s','',t))
for n,(f,y) in enumerate(zip(N,out),1):
    t=f.read_text(); a='법·법철학' if y['doc'] in LAW else '철학·사회'; ti=f'지문 {n:02d} ({a})'; P=y['psg'].split('\n\n'); c=j=0
    for q in P:
        c+=sq(q); j+=1
        if c>=1515: break
    head=t[:t.index('\n---\n',4)+5]
    for k_,v in (('출처','논문으로 만든 지문'),('분야',a),('제목',ti)): head=re.sub(rf'^{k_}: .*$',f'{k_}: "{v}"',head,flags=re.M)
    head=re.sub(r'^sources: .*$',lambda _:'sources: ["'+re.sub(r'[\U000F0000-\U0010FFFF"]','',I[y['doc']]['title'])+'"]',head,flags=re.M); m=I[y['doc']]
    rec=re.search(r'## 기록\n.*?(?=\n## |\n> \[!tip|\Z)',t,re.S)[0].strip(); L=lambda x:''.join(f'> - {e}\n' for e in x)
    f.write_text(f'{head}\n# {ti}\n\n공백 빼고 {sq(y["psg"]):,}자다. 기출 한 지문은 보통 1,515자이고, 이 글에서는 {j}번째 문단 끝쯤이다.\n\n타이머 4분 30초를 켜고 읽는다. 다 못 읽어도 멈추고 그 자리를 적는다.\n\n## 지문\n\n{y["psg"]}\n\n{rec}\n\n> [!tip]- 다 읽은 뒤 펼쳐서 맞춰 보기\n> **이 글이 따라가는 물음**: {y["axis"]}\n>\n> **어렵게 만든 관계**\n{L(y["hard"])}>\n> **지문에 적지 않은, 스스로 내릴 수 있는 판단**\n{L(y["moved"])}>\n> **바탕 논문**: {m["title"]} ({m["author"]}, {m["journal"]})\n')
    plan,z=re.subn(rf'^(\| \[\[[^\n]*?/{re.escape(f.stem)}\\\|[^\]]*\]\] \|)[^\n]*$',lambda q:f'{q[1]} {ti} | 논문으로 만든 지문 |',plan,flags=re.M); assert z==1,f.stem
(B/'01. 200일 계획표.md').write_text(plan)
h=(B/'00. 오늘 읽기.md').read_text(); a=h.index('## 요일'); b=h.index('- [[',a)
h=h[:a]+"""## 요일

| 요일 | 읽을 것 |
|---|---|
| 월~금 | 논문으로 만든 기출형 지문 한 편. 기출보다 조금 길고, 뒤로 갈수록 어려워진다 |
| 토 | 책 한 장 |
| 일 | 기출 2~3지문 |

보고서와 논문 발췌를 더 읽고 싶으면 자료 목록에서 고른다.

"""+h[b:]; (B/'00. 오늘 읽기.md').write_text(h)
l=(B/'02. 자료 목록.md'); q=l.read_text().replace('계획표에 넣지 않은 글이다. 읽기 싫은 날 바꿔 읽거나 하루 두 편 읽을 때 쓴다.','평일 지문을 읽고 더 읽고 싶을 때 쓴다.').replace('# 계획표에 넣은 글','# 더 읽을 보고서와 논문'); l.write_text(q)
g=V/'03. Knowledge/_log.md'; u=g.read_text()
if '평일 지문 145편' not in u: g.write_text(u.rstrip('\n')+'\n\n## [2026-12-26] leet-2 | 평일 지문 145편으로 교체\n- 평일 노트를 논문으로 만든 기출형 지문으로 바꿈(문항 없음). 전에 넣은 보고서·논문 발췌는 자료 목록에 남김\n')
bad=[f.name for f,y in zip(N,out) if y['psg'] not in f.read_text() or '## 기록' not in f.read_text() or f.read_text().count('\n---\n')!=1]
print('넣은 지문',len(out),N[0].stem,N[-1].stem,'어긋남',bad,'달마다 난도',[round(sum(y['h'] for y in out[i:i+21])/len(out[i:i+21]),1) for i in range(0,145,21)],'같은 논문 가장 가까운 간격',min(j-i for i in range(145) for j in range(i+1,145) if out[i]['doc']==out[j]['doc']))
