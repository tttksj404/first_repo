"""사후 분석: 옆 조각까지 맞은 것으로 치고, 같은 개수를 흩어서 무작위로 고른 경우와도 견준다."""
import sys; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from pick52 import *
random.seed(1)
def ev(sel,A,N,t):
    f=lambda s:sum(any(abs(a-c)<=t for c in s) for a in A)/len(A); g=lambda s:sum(any(abs(a-c)<=t for a in A) for c in s)/len(s)
    sel=[c for c in set(sel) if 0<=c<N]; h=lambda s:2*f(s)*g(s)/max(1e-9,f(s)+g(s)); R=sorted(h(random.sample(range(N),len(sel))) for _ in range(2000)); x=h(sel); return round(f(sel),2),round(g(sel),2),round(x,2),f'무작위 {R[1000]:.2f}/{R[1800]:.2f} 순위 {sum(r<x for r in R)/20:.0f}%'
old={'R2021_7-9':'o06','R2019_4-6':'o02','R2020_1-3':'o21'}
for k in list(SETS):
    C,r=gold(k); A=[y[0] for y in r if y[1]>=.22]; N=len(C); M={}
    if os.path.exists(f'orig52/pick_{k}.json'): x=json.load(open(f'orig52/pick_{k}.json')); M['각도(52)']=x['candidates'][x['rank'][0]-1]['chunks']
    if k in old: F.TX['_']=open(f'pair47/hand/{old[k]}.txt').read(); SETS_={**SETS}; SETS['_']=SETS[k]; M['orig51']=[y[0] for y in gold('_')[1] if y[1]>=.22]; del SETS['_']
    if os.path.exists(f'orig52/pick53_{k}.json'): M['본줄기(53)']=[c for s in json.load(open(f'orig52/pick53_{k}.json'))['stages'] for c in s['chunks']]
    print('##',k,N)
    for n,s in M.items(): print('  ',n,'정확',*ev(s,A,N,0),'| ±1',*ev(s,A,N,1))
