import sys,json,os,re,random,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
import leet_structure_gate as sg
H=Path(__file__).parent; C=H.parent; M='claude-opus-5-5'
(H/'psg').mkdir(exist_ok=True); (H/'jdg').mkdir(exist_ok=True); (H/'sel').mkdir(exist_ok=True)
REF=Path.home()/'.claude/skills/leet-verbal-generate/references/official_2027'
SRC={125:'law',126:'society',127:'society',130:'humanities',135:'law',139:'humanities',140:'science',143:'law',144:'humanities',145:'society',147:'humanities',149:'science',150:'science',151:'art',154:'society',157:'humanities',160:'art'}
EX={'law':'V1-3_law.md','society':'V4-6_society.md','humanities':'V13-15_humanities.md','science':'V10-12_science.md','art':'V22-24_art.md'}
skill=(C/'v94b.md').read_text()
def cut(a,b):
    i=skill.index(a); return skill[i:skill.index(b,i)]
RULES=cut('3. **발췌·변형 연산표**','5. 파일 frontmatter')+'\n'+cut('#### 지문 규격','#### 문항 규격')
JP=re.search(r"P='''(.*?)'''",(Path.home()/'Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet_2027_quality/diag/passage_only_n.py').read_text(),re.S).group(1)
def source(d):
    t=next((C/'sources').glob(f'Day{d}_*')).read_text(); m=re.search(r'\n#+ [^\n]*(연산표|대응표)',t); return (t[:m.start()] if m else t)[:90000]
def exemplar(f):
    t=(REF/EX[f]).read_text(); return re.split(r'\n(?:#+ *)?(?:\*\*)?(?:문항|문제|1\.|Q1)',t)[0][:4500]
sk=[s for s in json.load(open('/Users/tttksj/first_repo/scripts/data/leet_structure_profile.json'))['skeletons'] if s['id'][1:5] in('2024','2025','2026') and s['id']!='R2026_19-21']
real={p['id']:p['text'] for p in json.load(open(C/'passages.json')) if p['src']=='real'}
def select(d):
    o=H/'sel'/f'{d}.json'
    if o.exists(): return json.load(open(o))['id']
    lines='\n'.join(f"{s['id']} [{s['group']}] {s['macro']} | 도입 {s['opening']} | {' > '.join(s['paragraph_roles'])} | 결말 {s['ending']} | 장치 {', '.join(s['key_devices'])}" for s in sk)
    q=f'''너는 LEET 언어이해 출제자다. 아래 원문으로 지문을 만들려고 한다. 원문의 쟁점이 스스로 요구하는 논리 전개를 먼저 파악한 다음, 기출 골격 목록에서 그 전개와 가장 잘 맞는 것 하나를 고른다. 억지로 끼워 맞춰야 하는 골격은 피하고, 분야가 같은 것을 우선한다.
JSON 하나만 출력: {{"issue":"지문으로 쓸 쟁점 하나","logic":"원문 논리의 전개를 한 문장으로","id":"골격 id","why":"한 줄"}}

[기출 골격 목록]
{lines}

[원문]
{source(d)}'''
    for _ in range(2):
        r=extract_obj(run_coder(q,M))
        if r and r.get('id') in real: o.write_text(json.dumps(r,ensure_ascii=False)); return r['id']
def write(d,v):
    o=H/'psg'/f'{d}_{v}.txt'
    if o.exists(): return o.read_text()
    p=f'''너는 LEET 언어이해 출제위원이다. 아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[작성 규칙]
{RULES}

[같은 분야 2027 기출 예시: 서술 밀도와 문체만 참고하고 내용·문장은 가져오지 않는다]
{exemplar(SRC[d])}
'''
    if v in 'CD':
        i=select(d); s=dict(next(x for x in sk if x['id']==i)); s['skeleton_id']=i
        p+=f'''
[이 원문의 논리와 맞는 기출의 전개 방식]
{sg.plan_text(s)}
이 전개는 길잡이다. 원문의 논증이 자연스럽게 흐르는 것이 먼저고, 원문에 없는 역할의 문단은 만들지 않는다. 문단을 합치거나 순서를 바꾸어도 된다.
'''
    if v=='D':
        p+=f'''
[위 전개를 쓴 실제 기출 지문 전문(추출 과정에서 띄어쓰기가 빠져 있다)]
{real[i]}
쓰기 전에 이 기출이 (1) 첫 문단에서 무엇을 문제로 세우는지 (2) 한 문단의 끝과 다음 문단의 처음을 무엇으로 잇는지 (3) 원문의 개념을 어떤 순서로 풀어 주고 무엇을 설명 없이 남기는지 (4) 마지막 문단이 무엇을 하는지 살펴보고, 같은 솜씨로 이번 원문을 다룬다. 내용·문장·표현은 가져오지 않는다.
'''
    p+=f'''
[원문]
{source(d)}

먼저 '지문 문단 n ← 원문 위치' 대응표를 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다.'''
    for _ in range(2):
        m=re.findall(r'<passage>(.*?)</passage>',run_coder(p,M),re.S)
        if m and len(re.sub(r'\s','',m[-1]))>900: o.write_text(m[-1].strip()); return o.read_text()
def judge(k,t,j):
    o=H/'jdg'/f'{k}_{j}.json'
    if o.exists(): return
    for _ in range(2):
        r=extract_obj(run_coder(JP+t,M))
        if r and 'p_real' in r: o.write_text(json.dumps(r,ensure_ascii=False)); return
if __name__=='__main__':
    t0=time.time()
    with ThreadPoolExecutor(10) as ex, ThreadPoolExecutor(6) as jx:
        def psg(a):
            t=write(*a)
            return a,t
        jf=[]
        key=json.load(open(C/'judge/verify101_psg/key.json'))
        for iid,m in key.items():
            if m['batch']=='real27':
                t=(C/'judge/verify101_psg/items'/f'{iid}.txt').read_text().split('\n문항 1.')[0]
                jf+=[jx.submit(judge,'real'+iid,t,j) for j in range(2)]
        list(ex.map(select,SRC))
        from concurrent.futures import as_completed
        fs=[ex.submit(psg,(d,v)) for d in SRC for v in os.environ.get('VARS','AD')]
        for f in as_completed(fs):
            (d,v),t=f.result()
            if t: jf+=[jx.submit(judge,f'{d}_{v}',t,j) for j in range(4)]
        for f in jf: f.result()
    print('DONE',len(list((H/'psg').iterdir())),len(list((H/'jdg').iterdir())),round((time.time()-t0)/60,1),'min')
