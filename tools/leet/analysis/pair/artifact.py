"""추출 흔적(OCR·PDF·도표 글자)이 판정 근거로 쓰였는지, 그런 기출을 빼면 결과가 어떻게 바뀌는지."""
import json,glob,re,collections,statistics as st,sys
from pathlib import Path
C=Path.home()/'.cache/leet_work'; sys.path[:0]=[str(C/'pair14')]; import go14 as q
W=re.compile(r'PDF|OCR|스캔|추출|옮길 때|옮기는 과정|그림 축|축 이름|도표|깨진|오탈자|오타|띄어쓰기|편집 흔적|조판|흔적이므로|판독')
print('판정 형식',{k:(v if not isinstance(v,list) else v[:1]) for k,v in json.load(open(glob.glob(str(C/'hold/duel/*.json'))[0])).items()} .__str__()[:330])
R=[]
for p,v in(('hold','H'),('pair16','G'),('pair16','F'),('pair17','L'),('ref',None)):
    for f in glob.glob(str(C/p/'duel'/(f'*_{v}__*.json' if v else '*.json'))):
        a,k=Path(f).stem.split('__'); d=json.load(open(f)); t=json.dumps(d,ensure_ascii=False); R.append((p+(v or ''),a,k,d['hit'],bool(W.search(t)),W.findall(t)))
c=collections.defaultdict(list); [c[r[0]].append(r) for r in R]
for s,X in c.items(): a=[r for r in X if r[4]]; print(s,'비교',len(X),'흔적 언급',len(a),'그때 정답률',round(st.mean(r[3] for r in a),2) if a else '-','| 언급 없을 때',round(st.mean(r[3] for r in X if not r[4]),3))
k=collections.Counter(r[2] for r in R if r[4] and r[0]!='ref'); print('언급된 기출',k.most_common(12))
# 본문을 직접 본다: 도표 글자·홀로 남은 기호·문장이 아닌 줄
def art(t):
    o=[]
    for l in re.split(r'\n+',t):
        for s in re.split(r'(?<=[다까요]\.)\s*|(?<=\?)\s*',l):
            s=s.strip()
            if len(s)>6 and not re.search(r'[다까요임음][.?!”’")\]]*$',s): o.append(s[:60])
    return o
B={k:art(t) for k,t in q.y.N.items()}; print('문장으로 끝나지 않는 조각이 있는 기출',sum(bool(v) for v in B.values()),'/',len(B)); [print(' ',k,len(v),v[:2]) for k,v in sorted(B.items()) if v]
