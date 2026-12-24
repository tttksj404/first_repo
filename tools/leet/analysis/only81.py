import sys; sys.argv=['x','v17a']; exec(open('diag60.py').read().split("tag=lambda")[0])
cl=lambda t:re.sub(r'[㉠-㉭ⓐ-ⓩ] ?','',t).strip(); D81=HD/'only81'; D81.mkdir(exist_ok=True); REF=[R7(o) for o in SEL+CON]
def j81(a):
    n,t,o,z=a; f=D81/f'{n}__{o}_{z}.json'
    if not f.exists():
        A,B=(t,cl(Lb.LIB[o]['text'])); A,B=(A,B) if z==1 else (B,A)
        for _ in range(3):
            try:
                y=lab.extract_obj(lab.run_coder('지문 둘 가운데 하나는 실제 법학적성시험 언어이해 기출 지문이고 하나는 AI가 기출을 흉내 내어 쓴 지문이다. 소재가 아니라 글의 짜임과 문장을 보고 실제 기출을 고른다. 도구를 쓰지 않는다. JSON만: {"real":1,"confidence":50~100,"quote":"AI 글에서 가장 티 나는 구절 10~30자","why":"한 문장"}\n\n<지문 1>\n'+A+'\n</지문 1>\n\n<지문 2>\n'+B+'\n</지문 2>','claude-opus-5-5',lite=True,effort='medium',once=True)); assert int(y['real']) in (1,2); y['hit']=(int(y['real'])==2)==(z==1); json.dump(y,open(f,'w'),ensure_ascii=False); break
            except Exception: pass
        else: return n,None
    return n,json.load(open(f))
NS=['r17c','r26','iso_C17','u17a','v17a','v17b']; W=[(n,cl((HD/f'{n}.txt').read_text()),o,z) for n in NS for o in REF for z in (1,2)]
with ThreadPoolExecutor(16) as e: G=list(e.map(j81,W))
for n in NS:
    g=[r for m,r in G if m==n and r]; h_=[r for r in g if r['hit']]; print(n,f'{len(h_)}/{len(g)}','확신',round(st.mean(r['confidence'] for r in g)),collections.Counter(r['quote'][:26] for r in h_).most_common(3)); [print('   ',r['why'][:140]) for r in h_[:3]]
print(round(time.time()-t0),'초')
