"""cmp51: 새 방식·예전 방식 지문을 같은 원본의 실제 기출과 비교. 인자: overlap | duel"""
import os,sys,re,json,math,collections; os.chdir(os.path.expanduser('~/.cache/leet_work')); sys.path[:0]=['.','item3']
from align51 import *; from orig51 import lab,SRC,O; from concurrent.futures import ThreadPoolExecutor
RK={'o06':('R2021_7-9','g06_0'),'o02':('R2019_4-6','g02_0'),'o21':('R2020_1-3','g21_0'),'oiu':('R2023_1-3',None)}
def T(k):
    r,g=RK[k]; d={'기출':Lb.LIB[r]['text'] if r in Lb.LIB else open('item3/R2023_1-3.txt').read()}
    if (O/f'{k}.txt').exists(): d['새']=(O/f'{k}.txt').read_text()
    if g: d['예전24']=open(f'pair24/psg/{g}.txt').read(); d['예전28']=open(f'pair28/psg/{g}.txt').read()
    return d
def overlap():
    BG=collections.Counter(g for v in Lb.LIB.values() for g in G(Z(v['text']),4)); w=lambda g:math.log(1+len(Lb.LIB)/(1+BG[g]))
    for k in RK:
        d=T(k); src=open(SRC[k],errors='ignore').read(); R=G(Z(d['기출']),4); zs=Z(src); tot=sum(map(w,R))
        for n,t in d.items():
            if n=='기출' : print(k,RK[k][0],'글자',len(Z(t)),'문장당',round(len(Z(t))/max(1,len(S(t)))),'명') if t else print(k,'기출 본문 없음'); continue
            q=G(Z(t),4); a=Z(t); b=Z(d['기출']); m=5; best=''
            for i in range(len(a)):
                j=i+m+1
                while j<=len(a) and a[i:j] in b:
                    if a[i:j] not in zs: m=j-i; best=a[i:j]
                    j+=1
            print('  ',n,'기출 내용과 겹침 %.1f%%'%(100*sum(map(w,q&R))/tot),'문장당',round(len(a)/max(1,len(S(t)))),'논문에 없고 기출에만 있는 최장 일치',m,best)
DP='''두 글은 같은 논문을 재료로 쓴 LEET 언어이해 지문이다. 하나는 실제 기출이고 하나는 AI가 썼다. 도구를 쓰지 않는다. 내용의 옳고 그름이 아니라 재료를 고르고 엮은 솜씨와 문장을 보고, 실제 기출이 어느 쪽인지 고른다. 글을 기억해서 알아본 것이면 그렇다고 밝힌다.

[가]
%s

[나]
%s

JSON 하나로만 답한다: {"real":"가 또는 나","confidence":50~100,"remembered":true/false,"why":"결정적인 차이 한 문장"}'''
def one(a):
    k,n,o,j=a; f=O/f'd51_{k}_{n}_{o}_{j}.json'; d=T(k)
    if not f.exists():
        x,y=(d['기출'],d[n]) if o==0 else (d[n],d['기출'])
        try: r=lab.extract_obj(lab.run_coder(DP%(x.strip(),y.strip()),'claude-opus-5-5',lite=True,effort='low',once=True)); f.write_text(json.dumps(r,ensure_ascii=False))
        except Exception as e: return a,None
    r=json.loads(f.read_text()); return a,(('가' in r['real'])==(o==0),r)
if __name__=='__main__':
    if sys.argv[1]=='overlap': overlap()
    else:
        J=[(k,n,o,j) for k in RK for n in T(k) if n in('새','예전28') and T(k)['기출'] for o in(0,1) for j in(0,1)]
        with ThreadPoolExecutor(16) as e: R=[x for x in e.map(one,J) if x[1]]
        for n in('새','예전28'):
            for k in RK:
                v=[r for a,r in R if a[0]==k and a[1]==n]
                if v: print(n,k,'들킴',sum(x[0] for x in v),'/',len(v),'기억',sum(bool(x[1].get('remembered')) for x in v),'|',v[0][1]['why'][:170])
