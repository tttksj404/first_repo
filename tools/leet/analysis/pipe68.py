import sys,os; P68SRC=sys.argv[1]; F59=open('diag60.py').read().split("tag=lambda")[0]; s_=open('fix62.py').read(); CLIMBTXT_=open("climb67.py").read()
exec(F59); go_=s_[s_.index('def go('):s_.index('with ThreadPoolExecutor(3) as e: R=')]; exec(go_)
TG=f'p68_{P68SRC}'; say=lambda *a:print(P68SRC,*a,flush=True); opus=lambda t:lab.extract_obj(lab.run_coder(t,'claude-opus-5-5',lite=True,effort='high',once=True))
fa=HD/f'{TG}a.txt'
if not fa.exists():
    y=opus('너는 LEET 언어이해 지문을 다듬는 출제위원이다. 도구를 쓰지 않는다. 내용, 순서, 문단은 그대로 두고 말투만 고친다. 격언처럼 짧게 끊은 문장, 글쓴이의 평, 비유, 극적인 전환("답은 단호하다", "~은 아직 끝나지 않았다", "물어야 할 것은 ~이다")을 앞뒤 문장에 이어 붙이거나 건조한 진술로 바꾼다. 새 내용을 더하지 않는다. 논문 쓴 사람의 이름은 뺀다. 기호 ㉠~㉤은 지운다. JSON만: {"passage":"문단은 \\n\\n"}\n\n'+P); fa.write_text(y['passage'].strip()+'\n')
P=fa.read_text().strip(); NM_=TG; x=mk('다'); n,T,D,ok,A,S=x; say('첫 벌 정답확률',D,'풀이',ok)
G=pl(n,T,1); say('첫 벌 들킴',sum(g[2] for g in G),'/',len(G),bt(G)); p=(HD/f'{n}.txt').read_text().strip(); Q=json.load(open(HD/f'{n}.json'))['questions']
why=[f"- [{r['aspect']}] \"{(r.get('fake_quote') or '')[:60]}\" {r['why'][:160]}" for _,_,h_,d in G if h_ for r in d['reasons']][:22]
f=HD/f'{TG}b.json'
if why and not f.exists():
    y=opus('너는 LEET 언어이해 출제위원이다. 아래 세트에 붙은 지적을 읽고 한 번 고친다. 도구를 쓰지 않는다. 여러 번 되풀이된 지적만 받아들이고, 지적된 지문 문장과 선지와 문항만 고친다. 나머지는 한 글자도 바꾸지 않는다.\n- 한 인물의 말만 되묻는 문항은 여러 입장을 견주거나 떨어진 문단을 잇는 문항으로 바꾼다.\n- 지문 한 문장을 그대로 뒤집은 선지는 두 곳을 견줘야 걸러지는 선지로 바꾼다.\n- 25~45자, 판단 하나, 건조한 말. 정답은 하나이며 지문으로 확정된다. 지문의 ㉠, ㉡ 자리는 그대로 둔다.\nJSON만: {"passage":"","questions":[{"stem":"","choices":["","","","",""],"answer":1}]}\n\n<지문>\n'+p+'\n</지문>\n<문항>\n'+json.dumps(Q,ensure_ascii=False)+'\n</문항>\n<지적>\n'+'\n'.join(why)+'\n</지적>'); assert len(y['questions'])==3; json.dump(y,open(f,'w'),ensure_ascii=False,indent=1)
if f.exists(): y=json.load(open(f)); p=y['passage'].strip(); Q=[dict(stem=q['stem'],bogi='',choices=q['choices'],answer=int(q['answer'])) for q in y['questions']]
OUT=f'{TG}c'; GOAL={2:60,1:72}; exec(CLIMBTXT_[CLIMBTXT_.index('def dist('):CLIMBTXT_.index('with ThreadPoolExecutor(2) as e: R=')])
with ThreadPoolExecutor(2) as e: R=list(e.map(climb,(2,1)))
B=Q[:]
for i,cur,log in R: B[i]=cur; say(i+1,'번',log)
json.dump({'marks':[],'questions':B},open(HD/f'{OUT}.json','w'),ensure_ascii=False); (HD/f'{OUT}.txt').write_text(p+'\n'); go(f'{OUT}_v',B,(1,2)); say(round(time.time()-t0),'초')
