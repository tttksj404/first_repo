import sys; sys.argv=['x']; src=open('kill24.py').read(); exec(src[:src.index('def body')]); import json,glob
num=lambda x:float(re.sub(r'[^0-9.]','',str(x)) or 0); N=lambda x:re.sub(r'\W','',x); g=lambda x:{N(x)[a:a+2] for a in range(len(N(x))-1)}
for z,i in (('R2020_1-3',2),('R2020_7-9',1),('R2021_28-30',1),('R2026_4-6',1),('R2026_10-12',0),('R2026_16-18',1),('R2026_19-21',2),('R2026_22-24',1),('R2020_28-30',0)):
    s=L.SET[z]; q=s['items'][i]; a=ky(z)[i]-1; P=[json.load(open(f))['p'] for f in glob.glob(f'kl/{z}_*.json')]; m=[round(st.mean(num(p[i][c]) for p in P)) for c in range(5)]; d=max((c for c in range(5) if c!=a),key=lambda c:m[c])
    S=[x for x in re.split(r'(?<=[다까]\.)\s*',' '.join(s['para'])) if len(x)>8]
    ev=lambda c:' // '.join(x[:150] for x in sorted(S,key=lambda x:-len(g(x)&g(c))/len(g(x))**.5)[:2])
    print(f'## {z} {i+1}번',q['stem'][:60],m); print(' 정답:',q['ch'][a][:130],'\n   근거:',ev(q['ch'][a])); print(' 끌림:',q['ch'][d][:130],'\n   근거:',ev(q['ch'][d]))
