"""기출 지문마다 논증 유형과 문단 기능을 붙인다(분석용, Sonnet). 원문 문장은 옮기지 않게 한다."""
import sys,json,time,collections
from concurrent.futures import ThreadPoolExecutor
from lib import LIB,J
sys.path.insert(0,str(J.parent.parent.parent/'first_repo/scripts')); from leet_option_profile import extract_obj,run_coder
F=['학설비교','이론비판','패러다임대립','개념재규정','변화추적','제도예외','기제설명','절차기술','모형수식','사례해석','실험검증','비평']
ASK='''아래는 LEET 언어이해 실제 지문이다. 글의 형식을 분석해 JSON만 낸다. 원문 문장을 옮기지 말고 네 말로 짧게 쓴다. 도구를 쓰지 않는다.
{"form":"'''+'|'.join(F)+''' 중 하나","second":"둘째로 가까운 유형 또는 빈 문자열","naive":"이 글을 반만 읽은 사람이 믿기 쉬운 생각 한 문장","turn":"글이 그 생각을 고치는 핵심 한 문장","open":"첫 문단이 여는 방식(통념·사건·정의·쟁점·역사·물음·현상 중 하나)","close":"마지막 문단이 닫는 방식(평가·한계·전망·확장 사례·반론 남김·종합·적용 중 하나)","outline":[{"role":"이 문단이 하는 일(예: 견해 A의 근거를 대고 곧바로 그 약점을 든다)","ties":"앞의 어느 문단 내용을 다시 불러 쓰는가"}],"cross":"서로 다른 두 구분이 엇갈리는 자리가 있으면 한 문장, 없으면 빈 문자열","voice":"필자가 판단을 드러내는 정도(없음·약함·강함)"}

[지문]
'''
(J/'ann1').mkdir(exist_ok=True)
def one(k):
    f=J/'ann1'/f'{k}.json'
    for _ in range(3):
        if f.exists(): return json.load(open(f))
        try:
            x=extract_obj(run_coder(ASK+LIB[k]['text'],'claude-sonnet-5-6',lite=True,effort='low')); assert x['form'] in F and len(x['outline'])>1; f.write_text(json.dumps(x,ensure_ascii=False))
        except Exception as e: err=f'{type(e).__name__} {str(e)[:90]}'
    if f.exists(): return json.load(open(f))
    print('실패',k,err,flush=True)
if __name__=='__main__':
    t0=time.time(); K=sorted(LIB)[:int(sys.argv[1]) if len(sys.argv)>1 else None]
    with ThreadPoolExecutor(12) as e: R=dict(zip(K,e.map(one,K)))
    R={k:v for k,v in R.items() if v}; print(len(R),'/',len(K),round((time.time()-t0)/60,1),'분'); c=collections.defaultdict(collections.Counter)
    for k,v in R.items(): c[LIB[k]['sub']][v['form']]+=1
    for u in c: print(u,dict(c[u].most_common(6)))
