# 받은 논문 전부를 모든 기출과 대조해 가장 많이 겹치는 세트를 찾는다
import sys,glob,os; sys.argv=['x']; sys.path.insert(0,'orig52'); sys.path.insert(0,'.')
import find52 as F; from align51 import *
from multiprocessing import Pool
def g(s,n=10): s=Z(s); return {s[i:i+n] for i in range(len(s)-n+1)}
def one(f):
    s=open(f).read(); G=g(s); c=sorted(((len(g(t)&G),k) for k,t in F.TX.items() if not k.startswith('R2025')),reverse=True)[:2]; o=[]
    for n,k in c:
        r,L=align(F.TX[k],s); o.append((k,n,round(sum(x[2]>=.3 for x in r)/len(r),2),sorted((x[4] for x in r),reverse=True)[:3]))
    return os.path.basename(f)[:-4],len(s),o
if __name__=='__main__':
    with Pool(4) as p:
        for x in p.imap(one,sorted(glob.glob('orig52/full/FI*.txt'))): print(*x)
