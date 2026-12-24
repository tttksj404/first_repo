import sys; s_=open('fix62.py').read(); exec(open('diag60.py').read().split("tag=lambda")[0]); exec(s_[s_.index('def go('):s_.index('with ThreadPoolExecutor(3) as e: R=')])
OUT=sys.argv[2] if len(sys.argv)>2 else 'c67_k26'; Q=json.load(open(HD/'f62_k26.json'))['questions']; p=(HD/'f62_k26.txt').read_text().strip(); GOAL={2:60,1:72}
def dist(i,it,tag):
    qs=[it if j==i else Q[j] for j in range(3)]; N=f'{OUT}_{tag}'; lab.PSG[N]=p; T=text(N,{'marks':[],'questions':qs})
    def hq(j):
        try: return [num(v) for v in lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True))['p'][i]]
        except Exception: return None
    with ThreadPoolExecutor(8) as e: W=[x for x in e.map(hq,range(8)) if x]
    return N,T,[round(st.mean(w[c] for w in W)) for c in range(5)]
PR_='''너는 LEET 언어이해 출제위원이다. 아래 문항은 너무 쉽다. 수험자가 선지마다 고른 비율을 보고 고친다. 도구를 쓰지 않는다. 서로 다른 고친 안 셋을 낸다.
실제 어려운 기출의 짜임
- 정답: 지문이 직접 말하지 않은 귀결이다. 지문의 조건이나 근거를 다른 대목에 적용해야 나온다. 흔히 '~할 필요는 없다, ~로 볼 수 없다, ~는 아니다'처럼 한정하는 말이라 처음 읽으면 근거가 없어 보인다. 그러나 두 곳을 이으면 다툼 없이 맞다.
- 끌리는 오답 하나: 지문의 중심 내용처럼 들린다. 지문의 말과 같은 화제를 다루되 관계의 방향, 정도, 조건, 누구의 근거인지 가운데 하나가 지문을 넘어선다. 그 하나를 놓치면 정답으로 고른다. 지문으로 틀렸음이 확정된다.
- 나머지 셋은 보통이다. 사실을 정면으로 뒤집거나 지문에 없는 일을 지어내지 않는다.
- '적절하지 않은 것'을 묻는다면 거꾸로다. 정답은 지문의 중심 내용처럼 들리는 틀린 진술이고, 끌리는 선지는 맞지만 지문이 직접 말하지 않아 근거가 없어 보이는 진술이다.
- 말투는 건조하게, 25~45자, 판단 하나. 숫자, 꾸민 말, 비유, 억지로 꼰 문장을 쓰지 않는다. 어려움은 말이 아니라 판단에서 나온다. 발문의 갈래와 지문의 ㉠, ㉡은 그대로 둔다. 다른 문항과 묻는 곳이 겹치지 않는다.

<지문>
%s
</지문>
<다른 문항>
%s
</다른 문항>
<고칠 문항>
%s
정답 %d번. 고른 비율(1~5번): %s
</고칠 문항>
%s
JSON 하나로만: {"items":[{"stem":"","choices":["","","","",""],"answer":1,"why":"정답과 끌리는 오답이 갈리는 지문의 두 곳"}]}'''
def climb(i):
    cur=Q[i]; N,T,w=dist(i,cur,f'{i}s'); c=w[cur['answer']-1]; log=[(c,'시작')]; note=''
    for r in range(3):
        if c<=GOAL[i]: break
        try: y=lab.extract_obj(lab.run_coder(PR_%(p,json.dumps([Q[j] for j in range(3) if j!=i],ensure_ascii=False),json.dumps(cur,ensure_ascii=False),cur['answer'],w,note),'claude-opus-5-5',lite=True,effort='high',once=True))['items']
        except Exception as x: log.append(('오류',repr(x)[:60])); continue
        C=[dict(stem=q['stem'],bogi='',choices=q['choices'],answer=int(q['answer'])) for q in y if len(q['choices'])==5]
        with ThreadPoolExecutor(3) as e: D=list(e.map(lambda k:(k,)+dist(i,C[k],f'{i}{r}{k}'),range(len(C))))
        D.sort(key=lambda d:d[3][C[d[0]]['answer']-1]); log.append([d[3][C[d[0]]['answer']-1] for d in D]); note=''
        for k,N,T,v in D:
            a=C[k]['answer']
            if v[a-1]>=c: break
            with ThreadPoolExecutor(2) as e: s=[z and z['answers'][i] for z in e.map(lambda j:h.solve(f'{N}_H',T,M,j,ef='medium'),range(2))]
            if s==[a,a]: cur,c,w=C[k],v[a-1],v; log.append(('받음',c)); break
            log.append(('풀이 다름',v[a-1],s,a)); note='앞서 낸 한 안은 정답이 갈려 버렸다. 정답이 지문으로 확정되게 한다.'
    return i,cur,log
with ThreadPoolExecutor(2) as e: R=list(e.map(climb,(2,1)))
B=Q[:]
for i,cur,log in R: B[i]=cur; print(i+1,'번',log,flush=True)
json.dump({'marks':[],'questions':B},open(HD/f'{OUT}.json','w'),ensure_ascii=False); (HD/f'{OUT}.txt').write_text(p+'\n'); go(f'{OUT}_v',B,(1,2))
for q in B[1:]: print(q['stem'],q['answer'],q['choices'])
print(round(time.time()-t0),'초')
