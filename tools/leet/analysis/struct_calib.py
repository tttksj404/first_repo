import sys,json,random
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/Users/tttksj/first_repo/scripts')
from leet_option_profile import run_coder, extract_obj
H=Path(__file__).parent
P=open(H/'code.py').read().split("P='''")[1].split("'''")[0]
items=[i for i in json.load(open(H/'passages.json')) if i['src']=='real']
random.seed(7); pick=random.sample(items,14)
def work(it):
    o=H/'recode'/f"{it['id']}.json"
    if o.exists(): return
    d=extract_obj(run_coder(P+it['text'],'claude-opus-5-5'))
    if d: o.write_text(json.dumps(d,ensure_ascii=False))
with ThreadPoolExecutor(7) as ex: list(ex.map(work,pick))
print(len(list((H/'recode').glob('*.json'))))
