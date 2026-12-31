# 폰의 무선 디버깅 번호를 직접 찾아 붙는다. 자동 찾기(mDNS)가 막힌 와이파이에서도 된다
import asyncio, subprocess, sys, time
H='100.75.247.103'; T=H+':5555'
def adb(*a,t=12):
    try: return subprocess.run(['/opt/homebrew/bin/adb',*a],capture_output=True,text=True,timeout=t).stdout.strip()
    except subprocess.TimeoutExpired: return ''
def ok(s): return adb('-s',s,'get-state')=='device'
async def f(p,s):
    async with s:
        try: r,w=await asyncio.wait_for(asyncio.open_connection(H,p),2); w.close(); return p
        except Exception: return None
async def scan():
    s=asyncio.Semaphore(200); return [x for x in await asyncio.gather(*[f(p,s) for p in [5555,*range(30000,50001)]]) if x and x!=42383]
end=time.time()+float(sys.argv[1])*60
while time.time()<end:
    for p in asyncio.run(scan()):
        d=f'{H}:{p}'; adb('connect',d); time.sleep(2)
        if ok(d):
            if p!=5555:
                adb('-s',d,'tcpip','5555'); time.sleep(5); adb('connect',T); time.sleep(2)
                if ok(T): d=T
            print('연결됨',d); sys.exit()
        print('번호는 열렸지만 접속 안 됨',p,adb('devices').replace('\n',' '),flush=True); adb('disconnect',d)
    time.sleep(8)
print('연결 안 됨')
