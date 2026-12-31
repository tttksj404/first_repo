import subprocess,pathlib,hashlib,unicodedata as u,sys
D=['adb','-s','100.75.247.103:5555']; V=pathlib.Path.home()/'Library/Mobile Documents/iCloud~md~obsidian/Documents/note'; R='/sdcard/Documents/note/'
nf=lambda s:u.normalize('NFC',s)
def mac(sub): 
    b=V/sub; fs=[b] if b.is_file() else [f for f in b.rglob('*') if f.is_file()]
    return {nf(str(f.relative_to(V))):f for f in fs if f.name!='.DS_Store'}
def ph(sub):
    o=subprocess.run(D+['exec-out',f'cd {R} && find "{sub}" -type f -exec md5sum {{}} +'],capture_output=True).stdout.decode()
    return {nf(l[34:]):(l[:32],l[34:]) for l in o.splitlines() if len(l)>34}
new,dif=[],[]
for s in ['03. Knowledge/LEET 200일 읽기','03. Knowledge/_log.md','03. Knowledge/_index.md','.obsidian/plugins/leet-sandbag']:
    m,p=mac(s),ph(s); 
    for k,f in m.items():
        if k not in p: new.append((k,f))
        elif hashlib.md5(f.read_bytes()).hexdigest()!=p[k][0]: dif.append((k,f,p[k][1]))
    print(s,'맥',len(m),'폰',len(p),'폰에만',[k for k in p if k not in m][:8])
print('새것',len(new),[k[-40:] for k,_ in new if '/그림/' not in k]); print('다름',[k[-45:] for k,*_ in dif])
if len(sys.argv)>1:
    bk=pathlib.Path.home()/'.cache/leet_phone/before150'; bk.mkdir(exist_ok=True)
    for k,f,r in dif: subprocess.run(D+['pull',R+r,str(bk/k.replace('/','__'))],capture_output=True,check=True)
    for d in {k.rsplit('/',1)[0] for k,_ in new}: subprocess.run(D+['shell',f'mkdir -p "{R}{d}"'],check=True)
    for k,f in new+[(r,f) for k,f,r in dif]:
        x=subprocess.run(D+['push',str(f),R+k],capture_output=True,text=True)
        if x.returncode: print('실패',k,x.stderr[-150:])
