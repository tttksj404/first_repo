"""기출과 내 세트의 꼴을 잰다(LLM 없음)."""
import os,sys; sys.path.insert(0,'.'); os.environ['PSGT']='../pair47/one p47'; MY=sys.argv[1:]; sys.argv=['x','../pair47/tpl.json']
from set48 import *
Z=lambda t:re.sub(r'[^가-힣A-Za-z0-9]','',t); n3=lambda t,n=3:{Z(t)[i:i+n] for i in range(len(Z(t))-n+1)}
def m(P,C):
    s=[x for x in re.split(r'(?<=[다까]\.)\s*',P) if len(Z(x))>5]; g=n3(P); L=[len(Z(x)) for x in s]
    return dict(지문숫자=len(re.findall(r'\d+',P))/len(Z(P))*1000,문장길이=st.mean(L),문장편차=st.pstdev(L),연결어=sum(bool(re.match(r'(그러나|하지만|그런데|따라서|그러므로|즉|또한|그래서|이는|이런|이러한|이처럼|반면|다만|물론|실제로|결국|왜냐하면|이에|예를)',x)) for x in s)/len(s)*100,선지길이=st.mean(len(Z(c)) for c in C),선지숫자=100*st.mean(bool(re.search(r'\d',c)) for c in C),선지겹침=100*st.mean(len(n3(c)&g)/max(1,len(n3(c))) for c in C),절둘=100*st.mean(bool(re.search(r'(고|며|지만|으나|으므로|므로),? ',c)) for c in C))
def parse(t):
    i=t.find('문항 1'); P=t[:i]; C=re.findall(r'[①②③④⑤]\s*([^\n]+)',t[i:]); return re.sub(r'\[지문\]','',P),[c for c in C if len(Z(c))>12]
R={k:m(*parse(t)) for k,t in K25.RT.items() if '문항 1' in t and len(parse(t)[1])>=9 and int(re.search(r'20\d\d',k).group())>=2018}
def med(ks): return {a:(round(float(np.quantile([R[k][a] for k in ks],.1))),round(float(np.median([R[k][a] for k in ks]))),round(float(np.quantile([R[k][a] for k in ks],.9)))) for a in next(iter(R.values()))}
if __name__=='__main__':
    print('기출',len(R),'10/50/90%',med(R)); print('2027',{k[-5:]:{a:round(v) for a,v in x.items()} for k,x in R.items() if '2027_7-9' in k})
    for n in MY: d=json.load(open(H.parent/f'pair47/hand/{n}.json')); v=m((H.parent/f'pair47/hand/{n}.txt').read_text(),[c for q in d['questions'] for c in q['choices']]); print(n,{a:round(x) for a,x in v.items()})
