import sys; sys.argv=['x','n17']; exec(open('diag60.py').read().split("tag=lambda")[0]); W55=open('../orig52/write55.py').read(); RULE=W55[W55.index('지문에서 지킬 것'):W55.index('문항에서 지킬 것')]
opus=lambda t:lab.extract_obj(lab.run_coder(t,'claude-opus-5-5',lite=True,effort='high',once=True)); zz=lambda t:len(re.sub(r'\s','',t))
def save(n,src,mk_):
    f=HD/f'iso_{n}.txt'
    if not f.exists():
        for _ in range(2):
            p=mk_((HD/f'{src}.txt').read_text().strip()).strip(); a=set(re.findall('[㉠-㉭]',(HD/f'{src}.txt').read_text()))
            if set(re.findall('[㉠-㉭]',p))==a: break
        f.write_text(p+'\n')
    return f'iso_{n}',f.read_text().strip(),json.load(open(HD/f'{src}.json'))
def A_(t):
    y=opus('아래 글을 명제 목록으로 푼다. 도구를 쓰지 않는다. 글의 문장을 옮기지 않고 뜻만 짧은 메모로 적는다. 빠뜨리지 않고 차례와 문단 번호를 지킨다. ㉠ 같은 기호가 붙은 대상은 그 기호를 함께 적는다. JSON만: {"paras":[["메모","메모"]]}\n\n'+t)
    return opus('너는 LEET 언어이해 출제위원이다. 아래 메모만으로 지문을 쓴다. 메모의 내용을 모두 담고 더하지 않는다. 차례와 문단을 지키고 ㉠ 같은 기호를 그 대상 앞에 한 번씩 단다. 공백 빼고 %d자 안팎. 도구를 쓰지 않는다. 기억하는 글이 있어도 가져오지 않는다.\n%s\nJSON만: {"passage":"문단은 \\n\\n"}\n\n'%(zz(t),RULE.replace('(공백 빼고 1,450~1,700자, 4~6문단)','').replace('필요하면 ㉡도 단다.',''))+json.dumps(y['paras'],ensure_ascii=False))['passage']
EX3='\n\n=====\n\n'.join(Lb.LIB[k]['text'] for k in ('R2020_1-3','R2021_28-30','R2021_7-9'))
def B_(t):
    return opus('너는 LEET 언어이해 지문을 다듬는 출제위원이다. 아래 [고칠 글]의 내용, 차례, 문단, 기호 자리는 그대로 두고 문장만 실제 기출의 문장으로 바꾼다. 먼저 [기출] 셋에서 문장이 어떻게 시작하고 이어지고 끝나는지, 개념을 어떻게 들여오는지, 필자의 생각을 어떻게 드러내는지 살핀다. 도구를 쓰지 않는다.\n- 사실을 더하거나 빼지 않는다. 기출의 내용이나 구절을 가져오지 않는다.\n- 물음을 대놓고 내걸지 않는다. 다툼이 있다는 사실이나 견해의 차이로 드러낸다.\n- 필자가 주장한다는 것이 바로 보이지 않게 한다. 제도의 성격, 견해의 귀결, 남은 한계를 서술하는 말로 뜻이 드러나게 한다.\n- 당연한 말을 짧은 문장으로 하나씩 풀지 않는다. 바탕 설명은 쟁점을 말하는 문장 안에 꾸밈말로 넣는다.\nJSON만: {"passage":"문단은 \\n\\n"}\n\n[기출]\n'+EX3+'\n\n[고칠 글]\n'+t)['passage']
JOB=[('A17','f59_r17c_다',A_,(1,2)),('A26','f59_r26_다',A_,(1,2)),('B17','f59_p68_n17_다',B_,(1,2)),('B21','f59_p68_n21_다',B_,(1,2)),('기준17','f59_p68_n17_다',lambda t:t,(1,2)),('기준21','f59_p68_n21_다',lambda t:t,(1,2))]
def run(j):
    n,src,fn,zs=j; N,p,x=save(n,src,fn); lab.PSG[N]=p; T=text(N,x); A=[q['answer'] for q in x['questions']]
    with ThreadPoolExecutor(4) as e: g=[e.submit(pl,N,T,z) for z in zs]; v=[e.submit(h.solve,f'{N}_H',T,M,k,ef='medium') for k in range(2)]; G=sum((u.result() for u in g),[]); S=[u.result() for u in v]
    return n,sum(i[2] for i in G),len(G),bt(G),zz(p),[z and z['answers']==A for z in S],collections.Counter((r['aspect'],(r.get('fake_quote') or '')[:24]) for _,_,h_,d in G if h_ for r in d['reasons'] if r['aspect']=='지문').most_common(3)
with ThreadPoolExecutor(6) as e:
    for o in e.map(run,JOB): print(*o,flush=True)
print(round(time.time()-t0),'초')
