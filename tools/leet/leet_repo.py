#!/usr/bin/env python3
"""LEET 자료 전부를 비공개 레포(tttksj404/leet-workspace)에 저장하고, 다른 컴퓨터에서 제자리에 되돌린다.
  leet_repo.py save "메시지"   바뀐 것만 올린다
  leet_repo.py restore         받은 레포(~/.cache/leet_work)의 _ext/를 원래 자리에 놓는다. 이미 있고 내용이 다른 파일은 덮지 않고 목록으로 알린다
레포의 몸통은 ~/.cache/leet_work 자체이고, 다른 곳에 흩어진 LEET 자료는 _ext/ 아래에 있다."""
import sys, os, re, json, time, subprocess, unicodedata, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H = Path.home(); W = H/'.cache/leet_work'; C = 'Library/Mobile Documents/com~apple~CloudDocs'; N = 'Library/Mobile Documents/iCloud~md~obsidian/Documents/note'
SLUG = 'tttksj404/leet-workspace'; STATE = W/'.git/leet_saved.json'
def roots():
    R = {'cloud/leet_기출': f'{C}/leet_기출', 'cloud/leet_validate.py': f'{C}/leet_validate.py', 'vault/resources_LEET': f'{N}/02. Resources/LEET', 'vault/LEET-CBT': f'{N}/01. Areas/LEET-CBT', 'vault/areas_LEET': f'{N}/01. Areas/LEET',
         'cache/leet_make11': '.cache/leet_make11', 'cache/leet_make': '.cache/leet_make', 'cache/leet_vision_ocr': '.cache/leet_vision_ocr', 'cache/leet_usage.jsonl': '.cache/leet_usage.jsonl',
         'claude/references': '.claude/references', 'claude/commands/generate-leet.md': '.claude/commands/generate-leet.md', 'claude/memory': '.claude/projects/-Users-tttksj-first-repo/memory'}
    for d in sorted((H/C/'_session_data').glob('leet*')): R[f'cloud/_session_data/{unicodedata.normalize("NFC", d.name)}'] = str(d.relative_to(H))
    for d in sorted((H/'.claude/skills').glob('leet*')): R[f'claude/skills/{d.name}'] = str(d.relative_to(H))
    for d in sorted((H/'Library/LaunchAgents').glob('*leet*.plist')): R[f'launchagents/{d.name}'] = str(d.relative_to(H))
    for d in list((H/'Downloads').glob('KCI_FI*.pdf'))+[p for p in (H/'Downloads').glob('*.pdf') if unicodedata.normalize('NFC', p.name).startswith('2027학년도 LEET')]: R[f'downloads/{unicodedata.normalize("NFC", d.name)}'] = str(d.relative_to(H))
    for i in ('3cad5d0c-1e7f-4182-9818-d39edabe9e8a', 'f50e500a'):  # LEET를 이어 온 대화 기록
        for d in (H/'.claude/projects/-Users-tttksj-first-repo').glob(i+'*.jsonl'): R[f'claude/sessions/{d.name}'] = str(d.relative_to(H))
    for d in (H/C/'_session_handoff').glob('*'):
        if 'leet' in d.name.lower(): R[f'cloud/_session_handoff/{unicodedata.normalize("NFC", d.name)}'] = str(d.relative_to(H))
    out = subprocess.run(['git', '-C', str(H/'first_repo'), '-c', 'core.quotepath=off', 'ls-files', '-co', '--exclude-standard', '-z'], capture_output=True, text=True).stdout.split('\0')
    for f in out+['leet_review']:
        if 'leet' in f.lower() and not f.startswith('logs/') and (H/'first_repo'/f).exists(): R['first_repo/'+unicodedata.normalize('NFC', f)] = 'first_repo/'+f
    return R
SKIP = re.compile(r'(^|/)(\.git|__pycache__|\.DS_Store|node_modules|\.pytest_cache|\.venv)(/|$)|\.pyc$|\.icloud$')
SECRET = re.compile(rb'sk-ant-[A-Za-z0-9_-]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{40,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AIza[0-9A-Za-z_-]{35}|xox[bpas]-[0-9A-Za-z-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b\d{8,10}:AA[A-Za-z0-9_-]{32,}|(?i:api[_-]?(?:key|secret)|secret[_-]?key|passphrase|access[_-]?token)["\']?\s*[:=]\s*["\'][A-Za-z0-9+/=_-]{24,}["\']')
def files():
    for r, ds, fs in os.walk(W):
        ds[:] = [d for d in ds if not SKIP.search(d) and not (Path(r) == W and d == '_ext')]
        for f in fs:
            p = Path(r)/f; k = unicodedata.normalize('NFC', str(p.relative_to(W)))
            if not SKIP.search(k) and not p.is_symlink(): yield k, p
    for k, rel in roots().items():
        p = H/rel
        if p.is_file(): yield '_ext/'+k, p; continue
        for r, ds, fs in os.walk(p, followlinks=True):
            ds[:] = [d for d in ds if not SKIP.search(d)]
            for f in fs:
                q = Path(r)/f; kk = '_ext/'+k+'/'+unicodedata.normalize('NFC', str(q.relative_to(p)))
                if not SKIP.search(kk): yield kk, q
def read(p):
    for i in range(8):
        try: return p.read_bytes()
        except OSError as e:
            if isinstance(e, FileNotFoundError): return None
            time.sleep(1+i)
    return None
def git(*a, **k): return subprocess.run(['git', '-C', str(W), *a], check=k.pop('check', True), capture_output=True, text=True, **k)
def save(msg, group=None):
    if not (W/'.git').exists():
        git('init', '-q', '-b', 'main'); git('config', 'core.quotepath', 'off'); git('config', 'gc.auto', '0')
    old = json.loads(STATE.read_text()) if STATE.exists() else {}; new = {}; todo = []; bad = []; miss = []
    for k, p in files():
        try: s = p.stat()
        except OSError: miss.append(k); continue
        if s.st_size > 95_000_000: bad.append(k+' (95MB 초과)'); continue
        new[k] = [s.st_size, int(s.st_mtime)]
        if old.get(k) != new[k]: todo.append((k, p, s.st_blocks == 0 and s.st_size > 0))
    gone = [k for k in old if k not in new and not k.startswith('_ext/')]  # 다른 컴퓨터에 없는 _ext 파일은 지우지 않는다
    print('바뀐 파일', len(todo), '지워진 파일', len(gone), flush=True)
    groups = {}
    for t in todo: groups.setdefault((t[0].split('/')[0] if '/' in t[0] else '맨 위 파일') if not t[0].startswith('_ext/') else '/'.join(t[0].split('/')[:4 if '_session_data' in t[0] else 3]) if t[0].split('/')[1] in ('cloud', 'vault') else '_ext/기타', []).append(t)
    if gone: groups.setdefault('지운 파일', [])
    saved = dict(old); who = 'tttksj404 <tttksj404@users.noreply.github.com>'
    for g, T in groups.items():
        t0 = time.time(); has = git('rev-parse', '-q', '--verify', 'refs/heads/main', check=False).returncode == 0
        P = subprocess.Popen(['git', '-C', str(W), 'fast-import', '--quiet', '--force', '--done'], stdin=subprocess.PIPE); m = f'{msg}: {g}'.encode()
        lines = []; n = 0
        def one(t): return t, read(t[1])
        with ThreadPoolExecutor(12) as e:
            for i in range(0, len(T), 200):
                for (k, p, cold), b in e.map(one, T[i:i+200]):
                    if b is None: miss.append(k); new.pop(k, None); continue
                    if SECRET.search(b): bad.append(k); new.pop(k, None); continue
                    n += 1; P.stdin.write(b'blob\nmark :%d\ndata %d\n' % (n, len(b))+b+b'\n'); q = k.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
                    lines.append(b'M 100644 :%d "' % n+q.encode()+b'"\n'); saved[k] = new[k]
                    if cold: subprocess.run(['brctl', 'evict', str(p)], capture_output=True) if len(b) > 200_000 else None
        if g == '지운 파일': lines = [b'D "'+k.encode()+b'"\n' for k in gone]; [saved.pop(k) for k in gone]
        P.stdin.write(b'commit refs/heads/main\ncommitter '+who.encode()+b' %d +0900\ndata %d\n' % (int(time.time()), len(m))+m+b'\n'+(b'from refs/heads/main^0\n' if has else b'')+b''.join(lines)+b'\ndone\n'); P.stdin.close()
        if P.wait(): sys.exit(f'{g} 저장 실패')
        STATE.write_text(json.dumps(saved, ensure_ascii=False)); print(f'{g}: {n}개 {time.time()-t0:.0f}초', flush=True)
    (W/'.git/leet_skipped.txt').write_text('\n'.join(['# 키로 보이는 문자열이 있거나 너무 커서 안 올린 파일']+bad+['# 읽지 못한 파일']+miss)); print('올리지 않은 파일', len(bad), '읽지 못한 파일', len(miss))
    (W/'_context/SKIPPED.md').write_text('# 올리지 않은 파일\n\n키나 비밀번호로 보이는 글자가 있거나 95MB를 넘는 파일이다. 파일 이름만 적는다.\n\n'+''.join(f'- `{x}`\n' for x in bad)+'\n읽지 못한 파일\n\n'+''.join(f'- `{x}`\n' for x in miss))
    git('sparse-checkout', 'set', '--no-cone', '/*', '!/_ext/'); git('reset', '-q', '--mixed', check=False)
def push():
    v = subprocess.run(['gh', 'repo', 'view', SLUG, '--json', 'visibility', '-q', '.visibility'], capture_output=True, text=True).stdout.strip()
    if v != 'PRIVATE': sys.exit(f'레포가 비공개가 아니라 올리지 않는다: {v or "없음"}')
    if git('remote', check=False).stdout.strip() == '': git('remote', 'add', 'origin', f'https://github.com/{SLUG}.git')
    # 한 번에 너무 크면 거절되므로 커밋마다 올린다
    base = git('rev-parse', '-q', '--verify', 'refs/remotes/origin/main', check=False).stdout.strip()
    for c in git('rev-list', '--reverse', f'{base}..main' if base else 'main').stdout.split():
        r = subprocess.run(['git', '-C', str(W), '-c', 'http.postBuffer=524288000', 'push', '-q', 'origin', f'{c}:refs/heads/main'], capture_output=True, text=True)
        if r.returncode: sys.exit('푸시 실패: '+r.stderr[-400:])
        print('올림', git('log', '-1', '--format=%s', c).stdout.strip(), flush=True)
def restore():
    git('sparse-checkout', 'disable', check=False); R = {}
    for k in sorted(p.relative_to(W/'_ext').as_posix() for p in (W/'_ext').rglob('*') if p.is_file()):
        for a, b in (('cloud/', C+'/'), ('vault/resources_LEET/', N+'/02. Resources/LEET/'), ('vault/LEET-CBT/', N+'/01. Areas/LEET-CBT/'), ('vault/areas_LEET/', N+'/01. Areas/LEET/'), ('cache/', '.cache/'), ('claude/memory/', '.claude/projects/-Users-'+H.name+'-first-repo/memory/'), ('claude/sessions/', '.claude/projects/-Users-'+H.name+'-first-repo/'), ('claude/', '.claude/'), ('launchagents/', None), ('downloads/', 'Downloads/'), ('first_repo/', 'first_repo/')):
            if k.startswith(a):
                if b: R[k] = H/(b+k[len(a):])
                break
    put = same = 0; diff = []
    for k, d in R.items():
        s = W/'_ext'/k
        if d.exists():
            if d.stat().st_size == s.stat().st_size and read(d) == s.read_bytes(): same += 1
            else: diff.append(str(d))
            continue
        d.parent.mkdir(parents=True, exist_ok=True); d.write_bytes(s.read_bytes()); put += 1
    (W/'.git/restore_diff.txt').write_text('\n'.join(diff)); print('놓은 파일', put, '이미 같은 파일', same, '내용이 달라 덮지 않은 파일', len(diff), '(목록 .git/restore_diff.txt)')
if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else ''
    if c == 'save': save(sys.argv[2] if len(sys.argv) > 2 else 'LEET 저장'); '--no-push' in sys.argv or push()
    elif c == 'push': push()
    elif c == 'restore': restore()
    else: print(__doc__)
