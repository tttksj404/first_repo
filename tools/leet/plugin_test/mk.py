import json,glob,os,unicodedata as u,pathlib
b=os.path.expanduser('~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/'); R='03. Knowledge/LEET 200일 읽기'; V={}
L=sorted(glob.glob(b+R+'/일별/*.md'))[:20]+sorted(glob.glob(b+R+'/추리논증/**/*.md',recursive=True))[:12]+sorted(glob.glob(b+R+'/소재별/**/*.md',recursive=True))[:5]+glob.glob(b+R+'/0[56]*.md')+glob.glob(b+R+'/시간 재기/*.json')
for f in L: V[u.normalize('NFC',f[len(b):])]=open(f).read()
H=pathlib.Path(__file__).parent; (H/'vault.json').write_text(json.dumps(V,ensure_ascii=False)); print(len(V),[k for k in V if '추리논증' in k][:2])
p=os.path.expanduser('~/first_repo/tools/leet/obsidian_plugin/leet-sandbag/'); [ (H/n).write_text(open(p+n).read()) for n in ('main.js','styles.css')]
