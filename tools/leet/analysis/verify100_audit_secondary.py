"""S1 원문 충실도 감사(Opus, 독립 호출) + S2 형식 + S3 문체 게이트."""
import sys,json,os,re,subprocess,statistics as st
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
from leet_blind_eval import parse_mc_markdown
H=Path(__file__).parent; B=H.parent
V=Path(os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT'))
P='''너는 원문 대조 감사관이다. [원문]은 연구 문헌에서 발췌·저장한 텍스트이고 [지문]은 이를 바탕으로 쓴 시험 지문이다.
지문의 문장을 하나씩 원문과 대조해 분류하라.
- supported: 원문에 같은 내용이 있다(번역·압축·재배열 허용).
- connector: 앞뒤 문장을 잇거나 개념을 정리하는 문장으로, 새로운 사실 주장이 없다.
- unsupported: 원문에 없는 사실·수치·인물·연구 결과·인과 주장이 들어 있다.
- distorted: 원문 내용과 어긋나거나 범위·방향·주체를 바꿨다.
엄격하게 판정한다. 원문 저장본에 연산표나 메모가 섞여 있으면 그것은 근거로 쓰지 않는다.
JSON 하나만 출력: {"n_sentences": 정수, "counts": {"supported":0,"connector":0,"unsupported":0,"distorted":0}, "problems": [{"sentence":"지문 문장 앞 30자","type":"unsupported|distorted","why":"한 줄"}]}

'''
def src_of(day):
    fs=sorted((V/'_sources').glob(f'Day{day}_*.md')); return fs[0] if fs else None
def audit(day):
    o=H/'audit'/f'Day{day}.json'
    if o.exists(): return
    fs=sorted(V.glob(f'LEET_언어_Day{day}_*.md')); s=src_of(day)
    if not fs or not s: o.write_text(json.dumps({'error':'missing','file':bool(fs),'source':bool(s)})); return
    psg=parse_mc_markdown(fs[0])['passage']
    for _ in range(2):
        d=extract_obj(run_coder(P+'[원문]\n'+s.read_text()[:150000]+'\n\n[지문]\n'+psg,'claude-opus-5-5'))
        if d and 'counts' in d: o.write_text(json.dumps(d,ensure_ascii=False,indent=1)); return
(H/'audit').mkdir(exist_ok=True)
with ThreadPoolExecutor(5) as ex: list(ex.map(audit,range(143,152)))
# S2: format vs real range
ns=lambda s: re.sub(r'\s','',s)
def fmt(paras):
    t=''.join(paras); return {'chars':len(ns(t)),'paras':len(paras),'sents':len(re.findall(r'다\.',ns(t)))}
real=[]
for s in json.load(open(B/'real/verbal_2027_clean.json'))['sets']: real.append(fmt(s['paragraphs']))
for f in sorted((B/'verify93'/'real_clean').glob('*.json')):
    r=json.load(open(f))
    if r['ratio']>=0.99 and len(r['paragraphs'])<=9: real.append(fmt(r['paragraphs']))
rng={k:(min(x[k] for x in real),max(x[k] for x in real)) for k in real[0]}
out={'real_range':rng,'gen':{}}
for day in range(143,152):
    fs=sorted(V.glob(f'LEET_언어_Day{day}_*.md'))
    if not fs: continue
    paras=[p for p in re.split(r'\n\s*\n',parse_mc_markdown(fs[0])['passage']) if p.strip()]
    f2=fmt(paras); a=json.load(open(H/'audit'/f'Day{day}.json'))
    c=a.get('counts',{})
    sg=subprocess.run(['/usr/local/bin/python3','/Users/tttksj/first_repo/scripts/leet_style_profile.py','--passage-only',str(fs[0])],capture_output=True,text=True)
    out['gen'][fs[0].name]={**f2,'S2':all(rng[k][0]<=f2[k]<=rng[k][1] for k in f2),
        'audit':c,'S1':c.get('unsupported',9)+c.get('distorted',9)==0 and c.get('connector',9)<=3,
        'problems':a.get('problems',[]),'S3':sg.returncode==0}
import statistics as _st
_rm=_st.mean([x['chars'] for x in real]); _gm=_st.mean([v['chars'] for v in out['gen'].values()])
out['S2b']={'real_mean':round(_rm),'gen_mean':round(_gm),'pass':abs(_gm-1545)<=120}
json.dump(out,open(H/'result_secondary.json','w'),ensure_ascii=False,indent=1)
print('S2b',out['S2b'])
print('real range',rng)
for k,v in out['gen'].items(): print(k[8:24],{x:v[x] for x in ['chars','paras','sents','S1','S2','S3']},v['audit'])
