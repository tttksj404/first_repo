"""orig51: 기출의 원본 논문 + 추상 규칙만으로 지문·문항을 새로 쓴다. 기출은 보여 주지 않는다."""
import sys,re,json,os; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.expanduser('~/first_repo/scripts')); import leet_option_profile as lab
W=Path(__file__).resolve().parent.parent; O=W/'pair47/hand'
SRC={'o06':'gn/txt/g06_0.txt','o02':'gn/txt/g02_0.txt','o21':'gn/txt/g21_0.txt','oiu':'sources/iuliano.txt'}
P='''너는 LEET 언어이해 출제위원이다. 아래 논문을 재료로 지문 하나와 문항 셋을 낸다. 도구를 쓰지 않는다. 실제 기출을 떠올려 옮기지 말고 논문에서만 만든다.

출제위원은 논문을 요약하지 않는다. 다음 순서로 일한다.
1. 재료 고르기. 논문에서 하나의 물음이나 하나의 개념을 두고 서로 다르게 답하거나 다르게 변해 온 항목들(입장, 단계, 시기, 제도, 사례)을 찾는다. 논문의 주장을 담은 부분보다 배경이나 검토를 담은 부분에 이런 재료가 많다. 후보 계열을 둘 이상 적고, 같은 기준으로 견줄 수 있고 뒤 항목이 앞 항목의 난점이나 달라진 상황에 답하는 계열을 고른다.
2. 버리기. 논문의 결론, 저자만의 주장과 반박, 연구사, 방법 설명을 버린다. 지문의 끝은 고른 계열의 마지막 항목이나 그 계열이 보여 주는 바에서 멈춘다. 저자의 이름은 쓰지 않는다.
3. 하나 빼기. 고른 계열에 속하는 항목이나 1차 자료 하나를 지문에서 빼 둔다. 이것이 3번 <보기>의 재료이다. 논문에 실린 실제 자료를 쓰고, 마땅한 것이 없으면 지문의 기준들이 엇갈려 걸리는 경우 두셋을 짧게 만든다.
4. 지문 쓰기. 공백을 뺀 1,350~1,500자, 네댓 문단.
 - 첫 문단은 배경지식이 없는 사람이 물음을 알아듣게 한다.
 - 항목마다 무엇을 주장하는지, 왜 그런지, 무엇이 문제로 남는지를 쓴다. 항목마다 분량은 내용이 정한다.
 - 새 용어는 나오자마자 쉬운 말로 풀고, 추상적인 것에는 짧은 예를 붙인다. 논문에 풀이나 예가 없으면 일반 상식 범위에서 보충한다. 한 번 쓰고 버릴 용어, 인명, 원어, 연도, 조문 번호는 넣지 않는다.
 - 한 문장에 한 가지만 말한다. 문장은 공백을 빼고 평균 40~50자이다. 논문의 문장을 그대로 가져와도 된다.
 - 필자의 평가나 격언 같은 맺음을 넣지 않는다.
5. 문항 쓰기.
 - 1번: 지문 여러 곳의 사실을 확인한다. 선지는 지문 문장을 뒤집은 것이 아니라 두 정보를 이어야 가릴 수 있는 진술로 쓴다.
 - 2번: 고른 항목들을 같은 기준으로 견주거나, 한 대목의 뜻을 묻는다. 지문에 나란히 적혀 있지 않은 공통점과 차이를 묻는다.
 - 3번: <보기>에 지문의 기준을 적용한다. 선지마다 <보기>의 어느 대목을 근거로 어느 항목과 이어지는지 드러낸다. 오답은 <보기>의 표현이 어떤 항목과 겉으로 닮았으나 그 항목의 핵심 기준에는 맞지 않는 경우로 만든다.
 - 정답은 하나뿐이고 지문과 <보기>만으로 확정된다. 다섯 선지의 길이와 어투를 고르게 한다. 정답만 조심스럽거나 오답에만 '모두, 오직, 반드시' 같은 말이 들어가지 않게 한다. 세 문항의 정답 번호는 서로 다르게 한다.

JSON 하나로만 답한다. 줄바꿈은 \\n으로 쓴다.
{"candidates":["계열 후보와 고르거나 버린 까닭"],"series":"물음과 항목들","dropped":"버린 논문의 결론","held_out":"빼 둔 항목","passage":"문단을 \\n\\n으로 나눈 지문","questions":[{"stem":"","bogi":"","choices":["","","","",""],"answer":1,"why":"정답과 오답의 근거 한두 문장"}]}

논문:
'''
def go(k):
    f=O/f'{k}.raw.json'
    if not f.exists():
        s=re.sub(r'[ \t]+',' ',(W/SRC[k]).read_text(errors='ignore'))[:150000]
        for _ in range(2):
            try: x=lab.extract_obj(lab.run_coder(P+s,'claude-opus-5-5',lite=True,effort='high',once=True)); assert len(x['questions'])==3 and all(len(q['choices'])==5 for q in x['questions']); break
            except Exception as e: print(k,type(e).__name__,str(e)[:120],flush=True); x=None
        if not x: return k,None
        f.write_text(json.dumps(x,ensure_ascii=False,indent=1))
    x=json.loads(f.read_text()); (O/f'{k}.txt').write_text(x['passage'].strip()+'\n'); (O/f'{k}.json').write_text(json.dumps({'marks':[],'questions':[{a:q.get(a,'') for a in('stem','bogi','choices','answer')} for q in x['questions']]},ensure_ascii=False)); return k,x
if __name__=='__main__':
    with ThreadPoolExecutor(4) as e:
        for k,x in e.map(go,sys.argv[1:] or SRC):
            if x: n=lambda t:len(re.sub(r'\s','',t)); print(k,n(x['passage']),[n(p) for p in x['passage'].split('\n') if p.strip()],[q['answer'] for q in x['questions']],'|',x['series'][:230],'| 뺀 것:',x['held_out'][:130],flush=True)
