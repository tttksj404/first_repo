"""ctl45: 진짜 기출(2025·2026)을 우리 세트 자리에 넣고 2027년 세트 8개와 붙인다. 세트 비교의 기준값."""
import sys; A45=sys.argv[1:]; sys.argv=['x','../pair32/psg','p32']
from sit44 import *
setup(); RT_=lab.REALT; C_=sorted(k for k in RT_ if re.search('202[56]',k) and '[그림' not in RT_[k] and '<그림' not in RT_[k])
print('후보',len(C_),C_[:3],'예',len(RT_[C_[0]]) if C_ else '',flush=True)
if 'dry' in A45: print(RT_[C_[0]][-260:].replace('\n',' / ')); print((H/'sets40/p32_h38.txt').read_text()[-260:].replace('\n',' / ')); sys.exit()
S=random.Random(45).sample(C_,min(10,len(C_))); t0=time.time(); Z=duel8({k:RT_[k] for k in S},'RR','duel45')
o=collections.defaultdict(list)
for f in (H/'duel45/duel').glob('*.json'): o[f.stem.split('__')[1].rsplit('_',1)[0]].append(json.load(open(f))['hit'])
print('상대별',{k[6:]:round(st.mean(v),2) for k,v in sorted(o.items())}); print('DONE',round((time.time()-t0)/60,1),'분')
