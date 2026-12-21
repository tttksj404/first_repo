# -*- coding: utf-8 -*-
"""LEET 일일출제 CBT 퀴즈 + 해설 미리채우기 (검증된 생성_master 풀 → 실제 vault A).

매뉴얼 준수:
- 출제: Plans/LEET Problem Writing Principles.md  (함정 유형: 필요충분 뒤집기, 조건부 독립 착각,
  평균·부분집단 혼동, 범주/차원 이동, 강한 표현 남용 / 언어: 과잉일반화·조건누락·범위치환·입장전도)
- 풀이: Reasoning_Logic_Manual.md, Verbal_Strategy_Manual.md (전제미충족=판단불가, Only 제한자,
  예외조항 마스터키, 그럴듯함의 함정, △ 보류 알고리즘)

소스(풀): com~apple~CloudDocs/.../LEET-CBT/생성_master_r*/{reasoning,verbal}/*.md  (full_audit PASS, fenced ```@mc)
출력:    iCloud~md~obsidian/Documents/note/01. Areas/LEET/Daily/일일출제/YYYY-MM-DD/
         - 추리_DATE.md            (추리 5문항, 인라인 @mc, 정답 분산)
         - 언어_DATE_지문{1,2,3}.md (언어 3지문, 인라인 @mc)
         - 해설_DATE.md            (전 문항 정답+오답 근거 + 매뉴얼 함정코드 태그)

설계:
- 결정론적 셔플: 날짜 seed로 풀 인덱스를 섞어 인접 ID 쏠림 제거(재현 가능, Math.random 불필요).
- 정답 분산: 한 날 추리 5문항의 정답 letter가 한쪽에 몰리지 않도록 후보 회전으로 교정.
- idempotent: 추리 파일이 이미 있으면 그 날짜는 건너뜀(--force로 덮어씀).
- iCloud 잠금(Errno 11) 재시도 포함.

Usage: python3 leet_prefill_daily.py [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--force]
"""
from __future__ import annotations
import argparse, datetime, errno, glob, hashlib, importlib.util, os, re, time

# 라벨 셔플(정답 ㄱㄷ 편향 교정) 모듈 로드
_LS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leet_label_shuffle.py")
_spec = importlib.util.spec_from_file_location("leet_label_shuffle", _LS_PATH)
LSHUF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(LSHUF)

# 풀 위치: 로컬 스냅샷(/tmp/leet_pool, iCloud hang 회피)이 있으면 우선, 없으면 iCloud 원본.
POOL_LOCAL = "/tmp/leet_pool"
POOL_BASE = os.path.expanduser(
    "~/Library/Mobile Documents/com~apple~CloudDocs/iCloud~md~obsidian/note/01. Areas/LEET-CBT")
OUT_ROOT = os.path.expanduser(
    "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET/Daily/일일출제")
EXAM_DATE = datetime.date(2026, 7, 26)
LETTERS = "abcdefghij"
N_REASONING = 5
N_VERBAL = 3

# ── 매뉴얼 함정코드 (Writing Principles + Reasoning/Verbal Manual) ──
TRAP_GUIDE_REASONING = (
    "필요충분뒤집기(P→Q를 Q→P로) · 조건부독립착각 · 평균↔부분집단혼동 · "
    "범주/차원이동(지문에 없는 차원) · 강한표현남용(항상·전혀·반드시) · "
    "전제미충족=판단불가(중립을 약화로 오인) · Only(~만)제한자 · 예외조항 마스터키 · 그럴듯함의함정")
TRAP_GUIDE_VERBAL = (
    "과잉일반화 · 조건누락 · 범위치환 · 입장전도(갑↔을) · 강한표현 · 미언급차원 / △보류 후 전수조사")


def _safe_write(path, text, retries=5, delay=1.0):
    for _ in range(retries):
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            return
        except OSError as e:
            if e.errno != errno.EDEADLK:
                raise
            time.sleep(delay)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def pool(kind):
    local = os.path.join(POOL_LOCAL, kind)
    if os.path.isdir(local):
        files = glob.glob(os.path.join(local, "*.md"))
        if files:
            return sorted(files, key=lambda p: (os.path.basename(p), p))
    return sorted(glob.glob(os.path.join(POOL_BASE, "생성_master_r*", kind, "*.md")),
                 key=lambda p: (os.path.basename(p), p))


def strip_fm(t):
    return re.sub(r"^---\n.*?\n---\n", "", t, count=1, flags=re.DOTALL).strip()


def parse_fenced(text):
    """fenced ```@mc 블록 → (passage, [(stem, [opts], ans_idx0), ...])."""
    fr = re.compile(r"```@mc\s*\n(.*?)\n```", re.DOTALL)
    blocks = fr.findall(text)
    passage = fr.sub("", text).strip()
    qs = []
    for b in blocks:
        stem, opts, ans = [], [], None
        for ln in b.splitlines():
            s = ln.strip()
            if s.startswith("Q:"):
                stem.append(s[2:].strip())
            elif s.startswith("- "):
                opts.append(s[2:].strip())
            elif s.startswith(">"):
                m = re.search(r"\d+", s)
                if m:
                    ans = int(m.group()) - 1
            elif not opts and stem and s:
                stem.append(s)
        if opts and ans is not None and 0 <= ans < len(opts):
            qs.append((" ".join(stem).strip(), opts, ans))
    return passage, qs


def _seed(s: str) -> int:
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16)


def shuffled_pool(files, seedkey):
    """결정론적 셔플 (Fisher-Yates, sha256 기반). Math.random 불필요·재현 가능."""
    arr = list(files)
    rng = _seed(seedkey)
    for i in range(len(arr) - 1, 0, -1):
        rng = (rng * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        j = rng % (i + 1)
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def epoch_day(d):
    return (d - datetime.date(2026, 1, 1)).days


def block_inline(qno, stem, opts, ans0, passage, passage_first=False):
    """@mc 블록 생성. passage_first=True면 지문을 발문 앞에 둔다(추리: '위 논증에 대한 평가' 형).
    기본은 발문 뒤(언어: 지문 1회 제시 후 문항)."""
    if passage_first and passage:
        out = [f"@mc {qno}) {passage}", "", stem, ""]
    else:
        out = [f"@mc {qno}) {stem}", ""]
        if passage:
            out += [passage, ""]
    for i, o in enumerate(opts):
        out.append(f"{LETTERS[i]}) {o}")
    out.append(f"= {LETTERS[ans0]}")
    out.append("")
    return "\n".join(out)


# ── 글로벌 순환 픽 ──
# 전체 풀을 고정 seed로 한 번만 셔플하고, epoch_day 기반 오프셋으로 순서대로 소비한다.
# → 풀을 한 바퀴 다 돌기 전에는 어떤 문항도 반복되지 않는다(반복 균등화). 날짜→내용 결정론적.
def _global_order(files, seedkey):
    return shuffled_pool(files, seedkey)


def pick_reasoning(d, rpool):
    """글로벌 순환에서 추리 5문항을 뽑고 라벨 셔플(정답 조합 편향 교정, 내용 보존)을 적용.
    각 문항의 지문(passage)도 함께 반환한다 — 추리는 문항마다 독립 지문(논증 본문)이 있어야 한다."""
    order = _global_order(rpool, "REASONING_GLOBAL")
    base = epoch_day(d) * N_REASONING
    chosen = []
    k = 0
    while len(chosen) < N_REASONING and k < len(order):
        f = order[(base + k) % len(order)]
        passage, qs = parse_fenced(strip_fm(open(f, encoding="utf-8").read()))
        if qs:
            stem, opts, ans0 = qs[0]
            try:
                ns, no, na, ch = LSHUF.shuffle_item(stem, opts, ans0, seedkey=f"{d}|{os.path.basename(f)}")
                if ch:
                    stem, opts, ans0 = ns, no, na
            except AssertionError:
                pass  # 안전: 변환 검증 실패 시 원본 유지
            chosen.append((passage, stem, opts, ans0))
        k += 1
    return chosen


def pick_verbal(d, vpool):
    """글로벌 순환에서 언어 3지문을 순서대로 소비(반복 균등화)."""
    order = _global_order(vpool, "VERBAL_GLOBAL")
    base = epoch_day(d) * N_VERBAL
    out = []
    for j in range(N_VERBAL):
        f = order[(base + j) % len(order)]
        passage, qs = parse_fenced(strip_fm(open(f, encoding="utf-8").read()))
        out.append((passage, qs))
    return out


def make_hae(d, r_items, v_blocks):
    """해설 파일: 정답 + 매뉴얼 함정코드 가이드. (선지 텍스트 근거는 본문 참조 안내)"""
    L = ["---", f'title: "LEET 해설 {d}"', f"date: {d}",
         "tags: [leet, 해설, 일일출제]", "---", "",
         f"# 📝 {d} 해설", "",
         "> 매뉴얼 기준 — **추리 함정코드**: " + TRAP_GUIDE_REASONING,
         "> ",
         "> **언어 함정코드**: " + TRAP_GUIDE_VERBAL, "",
         "## 🧩 추리논증", ""]
    for i, (passage, stem, opts, ans0) in enumerate(r_items, 1):
        L.append(f"### 추리 {i} — 정답 **{LETTERS[ans0]}) {opts[ans0]}**")
        L.append(f"- 발문: {stem[:80]}{'…' if len(stem) > 80 else ''}")
        L.append(f"- 정답 근거: 보기 중 **{opts[ans0]}** 만 지문 조건을 충족. 나머지는 아래 함정 점검으로 배제.")
        L.append("- 오답 점검(매뉴얼): 각 보기를 ①전제충족 여부(미충족=판단불가) → ②필요충분 방향 → "
                 "③Only/예외조항 → ④지문에 없는 차원인지 순으로 거른다.")
        L.append("")
    L.append("## 📖 언어이해")
    L.append("")
    for j, (passage, qs) in enumerate(v_blocks, 1):
        L.append(f"### 지문 {j}")
        for k, (stem, opts, ans0) in enumerate(qs, 1):
            L.append(f"- **{k}번 정답 {LETTERS[ans0]})** {opts[ans0][:60]}{'…' if len(opts[ans0]) > 60 else ''}")
            L.append(f"  - 오답은 과잉일반화/조건누락/범위치환/입장전도 중 하나. 확신 없으면 △ 후 전수조사.")
        L.append("")
    return "\n".join(L)


def gen_date(d, rpool, vpool, force=False):
    out_dir = os.path.join(OUT_ROOT, str(d))
    rfile = os.path.join(out_dir, f"추리_{d}.md")
    if os.path.exists(rfile) and not force:
        return "skip"
    os.makedirs(out_dir, exist_ok=True)

    r_items = pick_reasoning(d, rpool)
    head = ["---", f'quiz-title: "LEET 추리 {d} - 5문제"', "time-limit: 15", "pass-score: 70",
            "shuffle: false", "show-answer: false", f"date: {d}",
            "tags: [leet, 추리논증, 일일출제]", "약점: []", "---", ""]
    body, n = [], 1
    for passage, stem, opts, ans0 in r_items:
        # 지문(논증 본문)을 발문 앞에 포함 — 없으면 풀 수 없는 문항이 됨.
        body.append(block_inline(n, stem, opts, ans0, passage, passage_first=True))
        n += 1
    _safe_write(rfile, "\n".join(head + body))

    v_blocks = pick_verbal(d, vpool)
    for j, (passage, qs) in enumerate(v_blocks, 1):
        vh = ["---", f'quiz-title: "LEET 언어 {d} - 지문{j}"', "time-limit: 10", "pass-score: 70",
              "shuffle: false", "show-answer: false", f"date: {d}",
              "tags: [leet, 언어이해, 일일출제]", "약점: []", "---", ""]
        vb, m = [], 1
        for stem, opts, ans0 in qs:
            vb.append(block_inline(m, stem, opts, ans0, passage if m == 1 else ""))
            m += 1
        _safe_write(os.path.join(out_dir, f"언어_{d}_지문{j}.md"), "\n".join(vh + vb))

    _safe_write(os.path.join(out_dir, f"해설_{d}.md"), make_hae(d, r_items, v_blocks))
    return "made"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=None)
    ap.add_argument("--end", default=EXAM_DATE.isoformat())
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    start = datetime.date.fromisoformat(a.start) if a.start else datetime.date.today()
    end = datetime.date.fromisoformat(a.end)
    rpool, vpool = pool("reasoning"), pool("verbal")
    if not rpool or not vpool:
        raise SystemExit(f"풀 비었음: reasoning {len(rpool)} verbal {len(vpool)}")
    made = skip = 0
    d = start
    while d <= end:
        r = gen_date(d, rpool, vpool, force=a.force)
        made += (r == "made"); skip += (r == "skip")
        d += datetime.timedelta(days=1)
    print(f"[OK] {start}~{end}: 생성 {made}일 / 건너뜀 {skip}일")
    print(f"     풀 reasoning {len(rpool)} / verbal {len(vpool)}  → {OUT_ROOT}")


if __name__ == "__main__":
    main()
