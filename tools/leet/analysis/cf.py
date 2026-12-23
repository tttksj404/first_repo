from lab import *
z=lambda s:re.sub(r'[^가-힣A-Za-z0-9]','',s); gr=lambda s,n=4:{s[i:i+n] for i in range(len(s)-n+1)}
def F(k,Qs):
    ps=[x for x in PSG[k].split('\n\n') if len(x)>60]; se=[s for s in re.split(r'(?<=[.?!])\s+',PSG[k]) if len(s)>15]; o=collections.defaultdict(list)
    for q in Qs:
        T=[]; L=[]
        for c in q['choices']:
            g_=gr(z(c)); L.append(len(z(c))); s=[len(g_&gr(z(x)))/max(1,len(g_)) for x in se]; m=max(s); o['최고 문장 겹침'].append(m); o['둘째 문장 겹침'].append(sorted(s)[-2]); T.append(s.index(m)); o['지문 전체 겹침'].append(len(g_&gr(z(PSG[k])))/max(1,len(g_)))
            for n,p in(('조건 라면/다면',r'라면|다면|으면'),('이유 므로/때문',r'므로|때문|어서 |아서 '),('부정 않/없/아니',r'않|없|아니'),('다르다·달리',r'달리|다르|차이'),('비교 보다·일수록',r'보다|일수록|할수록'),('할 수 있',r'수 있'),('주어 앞머리 은/는',r'^\S*(은|는) '),('고 본다',r'본다|볼 것|보는군|주장'),('쉼표',','),('인용 따옴표',"['‘“\"]"),('지만·면서',r'지만|면서|으나|는데')): o[n].append(bool(re.search(p,c)))
        o['길이'].append(st.mean(L)); o['길이편차'].append(st.pstdev(L)); o['겨냥 문장 종류수'].append(len(set(T))); o['겨냥 순서대로'].append(T==sorted(T)); o['선지끼리 겹침'].append(st.mean(len(gr(z(a))&gr(z(b)))/max(1,len(gr(z(a)))) for a in q['choices'] for b in q['choices'] if a!=b)); w=[re.split(r'\s+',c)[0] for c in q['choices']]; o['첫 낱말 같은 선지'].append(5-len(set(w)))
    return o
def agg(P):
    a=collections.defaultdict(list)
    for k,q in P:
        for n,v in F(k,q).items(): a[n]+=v
    return a
R=agg([(k,ALL[k]['questions']) for k in ALL if 'R2022_28' not in k]); D7=[k for k in DEV if k!='R2022_28-30']; R7=agg([(k,ALL[k]['questions']) for k in D7])
def G(v): return agg([(k,json.load(open(H/'q'/f'{k}_{v}1.json'))['questions']) for k in D7])
Cc,D_,S_=G('C'),G('D'),G('S')
for n in R: print(f'{n:14s} 진짜전체 {st.mean(R[n]):6.2f} 진짜7 {st.mean(R7[n]):6.2f} | C {st.mean(Cc[n]):6.2f} D {st.mean(D_[n]):6.2f} S {st.mean(S_[n]):6.2f}')
