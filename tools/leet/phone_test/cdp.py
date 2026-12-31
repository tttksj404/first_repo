# 폰 옵시디언 안에서 JS 파일을 돌린다: python3 -I cdp.py 파일.js [초]
import sys,json,socket,os,base64,struct,urllib.request
L=json.load(urllib.request.urlopen('http://localhost:9333/json',timeout=8)); pg=[x for x in L if x['type']=='page' and not x['url'].startswith('about:')][0]
u=pg['webSocketDebuggerUrl']; s=socket.create_connection(('localhost',9333),8); s.settimeout(float(sys.argv[2]) if len(sys.argv)>2 else 60)
s.sendall(f"GET {u.split('9333',1)[1]} HTTP/1.1\r\nHost: localhost:9333\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
b=b''
def rd(n):
    global b
    while len(b)<n:
        r=s.recv(65536)
        if not r: raise EOFError
        b+=r
    o,b2=b[:n],b[n:]; globals()['b']=b2; return o
while b'\r\n\r\n' not in b: b+=s.recv(4096)
b=b.split(b'\r\n\r\n',1)[1]
d=json.dumps({'id':1,'method':'Runtime.evaluate','params':{'expression':'(async()=>{'+open(sys.argv[1]).read()+'})()','awaitPromise':True,'returnByValue':True}}).encode()
m=os.urandom(4); n=len(d); h=b'\x81'+(bytes([0x80|n]) if n<126 else b'\xfe'+struct.pack('>H',n) if n<65536 else b'\xff'+struct.pack('>Q',n)); s.sendall(h+m+bytes(x^m[i%4] for i,x in enumerate(d)))
t=b''
while True:
    a,c=rd(2); n=c&127
    if n==126: n=struct.unpack('>H',rd(2))[0]
    elif n==127: n=struct.unpack('>Q',rd(8))[0]
    p=rd(n)
    if a&15==9: continue
    t+=p
    if a&128:
        r=json.loads(t); t=b''
        if r.get('id')==1: break
v=r.get('result',{}); print(v['exceptionDetails'].get('exception',{}).get('description','')[:900] if 'exceptionDetails' in v else v.get('result',{}).get('value',r))
