import sys; from why37 import *; setup()
for z,i in(('R2021_28-30',1),('R2026_16-18',1),('R2026_4-6',1)):
    q=L.SET[z]['items'][i]; m=pull(z,i); a=KL.ky(z)[i]; P=[x for x in re.split(r'(?<=다\.)\s*',' '.join(L.SET[z]['para'])) if len(x)>10]
    print('\n##',z,i+1,q['stem'][:50],'정답',a,m)
    for j in(a-1,max((c for c in range(5) if c+1!=a),key=lambda c:m[c])):
        x=c_(q['ch'][j]); b=bg(re.sub(r'\s','',x)); s=sorted(range(len(P)),key=lambda n:-len(b&bg(re.sub(r'\s','',P[n]))))[:3]; print(' ','정답' if j==a-1 else '끌림',x); [print('     ↳',n,P[n][:150]) for n in sorted(s)]
