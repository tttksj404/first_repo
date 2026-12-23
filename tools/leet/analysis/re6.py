from lab6 import *
for k in D7: (H/'q'/f'{k}_HARD1.json').write_text((H/'q'/f'{k}_H1.json').read_text())
T={(k,'HARD1'):ov(k,[dict(b,choices=a['choices']) for a,b in zip(json.load(open(H/'q'/f'{k}_HARD1.json'))['questions'],ALL[k]['questions'])]) for k in D7}
print('옛 비교 있음',len(list((g.H/'duel').glob('*_HARD1__*')))); judge(T,['HARD1'])
