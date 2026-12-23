"""기출 2020~2026의 문항별 Haiku 정답 확률: 킬러 문항 찾기, 사용자 난이도와 대조."""
import sys; sys.argv=['x']; import diff15 as D; from lab16 import *
num=lambda s:float(re.sub(r'[^0-9.]','',str(s)) or 0); (H/'kl').mkdir(exist_ok=True)
Z=[z for z,s in L.SET.items() if s['year'] in KEY and '2027' not in z and len(s['items'])==3 and not any(q.get('bad') or max(map(len,q['ch']))>220 for q in s['items']) and (z in lab.ALL or s['year'] in('2020','2021','2026'))]
def ky(z): return [KEY[L.SET[z]['year']].get(int(z.split('_')[1].split('-')[0])+j if z in lab.ALL else q['no']) for j,q in enumerate(L.SET[z]['items'])]
def body(z): return re.sub(r'\(정답 .\)\n?','',show(z))
def one(a):
    z,j=a; f=H/'kl'/f'{z}_{j}.json'
    for _ in range(3):
        if f.exists(): return a,json.load(open(f))['p']
        try: x=lab.extract_obj(lab.run_coder(D.OUTP%body(z),'claude-haiku-5-5',lite=True,effort='low',once=True)); assert [len(p) for p in x['p']]==[5]*3; f.write_text(json.dumps(x))
        except Exception: pass
    return a,None
def table(n=4):
    with ThreadPoolExecutor(20) as e: R={}; [R.setdefault(a[0],[]).append(p) for a,p in e.map(one,[(z,j) for z in Z for j in range(n)]) if p]
    return {z:[round(st.mean(num(p[i][ky(z)[i]-1]) for p in P)) for i in range(3)] for z,P in R.items() if all(ky(z))}
if __name__=='__main__':
    t0=time.time(); T=table(); (H/'kill.json').write_text(json.dumps(T)); V=list(T.values()); print('세트',len(T),'평균',round(st.mean(b for v in V for b in v)),'가장 어려운/중간/쉬운 문항 평균',[round(st.mean(sorted(v)[i] for v in V)) for i in range(3)],'50 이하 문항이 있는 세트',round(st.mean(min(v)<=50 for v in V),2),'자리별 평균',[round(st.mean(v[i] for v in V)) for i in range(3)])
    P={(o['y'],o['n']):o.get('d') for o in json.load(open(H.parent/'jb/pts.json'))}; G=collections.defaultdict(list)
    for z,v in T.items():
        for j,b in enumerate(v):
            d=P.get((z[1:5],int(z.split('_')[1].split('-')[0])+j)); d and G[d].append(b)
    print('사용자 난이도별 정답 확률',{d:(len(G[d]),round(st.mean(G[d]))) for d in sorted(G)}); print({y:round(st.mean(b for z,v in T.items() if z[1:5]==y for b in v)) for y in sorted({z[1:5] for z in T})}); print(round(time.time()-t0),'초')
