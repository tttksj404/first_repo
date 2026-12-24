import sys; exec(open('diag60.py').read().split("tag=lambda")[0]); n='f59_k26_다'; x=json.load(open(HD/f'{n}.json')); p=(HD/f'{n}.txt').read_text().strip(); N='c61k26'; lab.PSG[N]=p; T=text(N,x); A=[q['answer'] for q in x['questions']]
def hq(j):
    try: return lab.extract_obj(lab.run_coder(KL.D.OUTP%T,'claude-haiku-5-5',lite=True,effort='low',once=True))['p']
    except Exception: return None
with ThreadPoolExecutor(12) as e:
    a=[e.submit(hq,j) for j in range(8)]; v=[e.submit(h.solve,f'{N}_H',T,M,j,ef='medium') for j in range(3)]; g=[e.submit(pl,N,T,z) for z in(1,2)]
    W=[u.result() for u in a if u.result()]; S=[u.result() for u in v]; G=sum((u.result() for u in g),[])
D=[round(st.mean(num(w[i][A[i]-1]) for w in W)) for i in range(3)]
print('정답확률',D,round(st.mean(D)),len(W),'회','풀이',[z and z['answers'] for z in S],A); print('들킴',sum(i[2] for i in G),'/',len(G),bt(G),collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:26]) for _,_,h_,d in G if h_ for r in d['reasons']).most_common(5))
