"""orig52: 고르기 단계만 시험한다. 논문 조각에 번호를 붙여 뼈대 후보를 내게 하고 실제 기출이 쓴 조각과 맞춘다."""
import sys,os,json,re,random; ARG=sys.argv[1:]; sys.argv=sys.argv[:1]; sys.path.insert(0,'orig52'); from map52 import *
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.expanduser('~/first_repo/scripts')); import leet_option_profile as lab
P='''너는 LEET 언어이해 출제위원이다. 아래는 번호를 붙여 나눈 논문이다. 지문을 쓰기 전에 무엇을 뼈대로 삼을지만 정한다. 글은 쓰지 않는다. 도구를 쓰지 않는다. 기억하는 기출이 있어도 쓰지 말고 논문만 보고 정한다.

뼈대 후보를 다섯 개 낸다. 형식이 서로 달라야 한다. 쓸 수 있는 형식의 예: 나란한 항목 견주기, 시기에 따른 변화, 주장과 반론과 재반론, 한 개념의 뜻과 조건을 차례로 좁히기, 사건의 배경과 전개와 책임, 원칙과 그 적용 기준, 작동 원리.
후보마다 지문(공백 빼고 1,400자 안팎, 25~35문장)에 실제로 옮겨 쓸 조각 번호를 고른다. 배경 문장 한둘만 가져올 조각도 넣되, 안 쓸 조각은 넣지 않는다.
그다음 출제위원으로서 하나를 고른다. 기준: (1) 정보가 촘촘해 서로 이어 읽어야 답이 나오는 문항 셋을 만들 수 있다. (2) 논문의 연구사, 방법 설명, 저자의 학계 비판이 없어도 글이 선다. (3) 배경지식이 없어도 처음부터 따라갈 수 있다.

JSON 하나로만 답한다.
{"candidates":[{"form":"형식","gist":"뼈대 한두 문장","chunks":[번호]}],"rank":[좋은 순서대로 후보 번호 1~5],"why":"1등을 고른 까닭 한 문장"}

논문:
'''
TEST=['R2026_28-30','R2021_13-15','R2017_33-35','R2027_7-9']
def score(sel,r,N):
    A=[x[0] for x in r if x[1]>=.22]; sel=set(sel)&set(range(N)); rec=sum(a in sel for a in A)/len(A); u=set(A); pr=len(sel&u)/max(1,len(sel)); n=len(sel)
    rnd=sorted(sum((a-s)%N<n for a in A)/len(A) for s in range(N)); return round(rec,2),round(pr,2),n,round(sum(rnd)/N,2),round(rnd[int(.9*N)],2)
def go(k):
    f=f'orig52/pick_{k}.json'; C,r=gold(k)
    if not os.path.exists(f):
        x=lab.extract_obj(lab.run_coder(P+'\n'.join(f'[{i}] {c}' for i,c in enumerate(C)),'claude-opus-5-5',lite=True,effort='medium',once=True)); assert len(x['candidates'])>=4; json.dump(x,open(f,'w'),ensure_ascii=False,indent=1)
    return k,json.load(open(f)),r,len(C)
if __name__=='__main__':
    if ARG==['old']:
        for k,g in(('R2021_7-9','o06'),('R2019_4-6','o02'),('R2020_1-3','o21')):
            C,r=gold(k); t=open(f'pair47/hand/{g}.txt').read(); F.TX['_']=t; SETS['_']=SETS[k]; _,q=gold('_'); sel={x[0] for x in q if x[1]>=.22}; print(k,'예전 지문이 고른 조각',sorted(sel),'| 기출',sorted({x[0] for x in r if x[1]>=.22}),'| 재현율,정밀도,개수,무작위 평균,상위10%',score(sel,r,len(C)))
        sys.exit()
    with ThreadPoolExecutor(4) as e:
        for k,x,r,N in e.map(go,ARG or TEST):
            print('##',k,'기출 조각',sorted({y[0] for y in r if y[1]>=.22}),'/',N,'순위',x['rank'],x['why'][:120])
            for i,c in enumerate(x['candidates'],1): print('  ',i,'*' if i==x['rank'][0] else ' ',score(c['chunks'],r,N),c['form'][:22],'|',c['gist'][:95],c['chunks'])
