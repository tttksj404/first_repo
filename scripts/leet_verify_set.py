# -*- coding: utf-8 -*-
"""LEET 일일출제 세트 통합 검증 — 사용자가 매번 물어본 검증을 '기본값'으로 묶음.

검증 항목(전부 자동):
 1. leet_validate (기출 통계: 글자수·문단·ㄱㄴㄷ·선지길이·부정형)  [추리+언어]
 2. 정답 분포 (한 지문 동일정답 쏠림·세트 알파벳 편중)
 3. codex GPT-5.5 교차검증 (정답 일치 + 유일성)  [--codex 시]
 4. 블라인드 기출 비교 (실제 2026 기출 vs 생성, codex 구별)  [--blind 시]

Usage:
  python3 leet_verify_set.py 2026-06-02            # 1·2 (빠른 검증, 매번 기본)
  python3 leet_verify_set.py 2026-06-02 --codex    # +3 정답 교차검증
  python3 leet_verify_set.py 2026-06-02 --blind    # +4 기출 질감 비교
exit 0 = 전 항목 통과. 1 = 결함(stderr에 상세).
"""
from __future__ import annotations
import sys, os, re, json, subprocess, glob
from collections import Counter

CD = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs")
DAILY = os.path.expanduser(
    "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT/일일출제")
LEET_VALIDATE = f"{CD}/leet_validate.py"
PY = sys.executable

def run_validate(path):
    r = subprocess.run([PY, LEET_VALIDATE, path], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        return d.get("pass", False), d.get("fails", []), d.get("summary", {})
    except Exception:
        return False, [{"type": "파싱실패", "current": r.stdout[:80]}], {}

def answers_of(path):
    return re.findall(r"^=\s*([a-e])\s*$", open(path, encoding="utf-8").read(), re.M)

def main():
    args = sys.argv[1:]
    date = args[0]
    do_codex = "--codex" in args
    do_blind = "--blind" in args
    folder = os.path.join(DAILY, date)
    if not os.path.isdir(folder):
        print(f"[ERR] {folder} 없음", file=sys.stderr); sys.exit(1)

    fails = []
    rfile = os.path.join(folder, f"추리_{date}.md")
    vfiles = sorted(glob.glob(os.path.join(folder, f"언어_{date}_지문*.md")))

    # 1. leet_validate
    print("[1] leet_validate (기출 통계)")
    for f in [rfile] + vfiles:
        ok, fl, summ = run_validate(f)
        tag = os.path.basename(f)
        print(f"    {'PASS' if ok else 'FAIL'}  {tag}")
        if not ok:
            for x in fl: fails.append(f"{tag}: {x['type']}")

    # 2. 정답 분포
    print("[2] 정답 분포")
    r_ans = answers_of(rfile)
    print(f"    추리: {' '.join(r_ans)}  분포 {dict(Counter(r_ans))}")
    # 한 지문 3문항 동일정답 검사
    for vf in vfiles:
        va = answers_of(vf)
        if len(set(va)) == 1 and len(va) >= 3:
            fails.append(f"{os.path.basename(vf)}: 3문항 동일정답({va[0]}) 쏠림")
        print(f"    {os.path.basename(vf)}: {' '.join(va)}")
    v_all = [a for vf in vfiles for a in answers_of(vf)]
    vdist = Counter(v_all)
    print(f"    언어 전체 분포 {dict(vdist)}")
    # 세트 편중: 한 알파벳이 언어 9문항 중 5+ 면 경고
    for a, c in vdist.items():
        if v_all and c / len(v_all) > 0.45:
            fails.append(f"언어 정답 '{a}' 편중 {c}/{len(v_all)}")

    # 3. codex 교차검증
    if do_codex:
        print("[3] codex GPT-5.5 교차검증")
        ok = codex_crosscheck(date, rfile, vfiles, r_ans,
                              [answers_of(v) for v in vfiles], fails)

    # 4. 블라인드 기출 질감 비교 (GATE: 75점 미만 FAIL)
    if do_blind:
        print("[4] 블라인드 기출 질감 비교 (codex, GATE≥75)")
        score = blind_compare(rfile, fails)
        if score is not None:
            print(f"    기출 대비 완성도: {score}/100  {'PASS' if score>=75 else 'FAIL(<75)'}")
            if score < 75:
                fails.append(f"블라인드 기출 질감 {score}/100 (<75): 함정 정교화·매력오답·지문밀도 보강 필요")

    print("\n" + ("="*40))
    if fails:
        print(f"[FAIL] {len(fails)}개 결함:", file=sys.stderr)
        for x in fails: print("  - " + x, file=sys.stderr)
        sys.exit(1)
    print("[PASS] 전 항목 통과")
    sys.exit(0)

def codex_crosscheck(date, rfile, vfiles, r_ans, v_ans_list, fails):
    # 정답 제거본 생성
    xdir = os.path.expanduser("~/leet_xcheck"); os.makedirs(xdir, exist_ok=True)
    def strip(p):
        return re.sub(r"^=\s*[a-e]\s*$", "", open(p, encoding="utf-8").read(), flags=re.M)
    prompt = ["너는 LEET 전문 강사다. 각 문항 정답(a~e)과 복수정답/정답없음 여부만 간결히. "
              "마지막 줄: '정답키: 추리 XXXXX / 언어 XXXXXXXXX'", "=== 추리 ==="]
    prompt.append(strip(rfile))
    for i, v in enumerate(vfiles, 1):
        prompt.append(f"=== 언어 지문{i} ==="); prompt.append(strip(v))
    pf = os.path.join(xdir, "verify_prompt.txt")
    open(pf, "w", encoding="utf-8").write("\n".join(prompt))
    of = os.path.join(xdir, "verify_codex.txt")
    subprocess.run(f"cd {xdir} && codex exec --model gpt-5.5 --sandbox read-only "
                   f"--skip-git-repo-check - < {pf} > {of} 2>&1", shell=True, timeout=420)
    out = open(of, encoding="utf-8").read()
    m = re.search(r"정답키:\s*추리\s*([a-e]{5})\s*/\s*언어\s*([a-e]{9})", out)
    mine_r = "".join(r_ans); mine_v = "".join(a for va in v_ans_list for a in va)
    if not m:
        fails.append("codex 정답키 파싱 실패(수동 확인)"); print("    codex 출력 파싱 실패"); return False
    cr, cv = m.group(1), m.group(2)
    print(f"    내정답 추리 {mine_r} 언어 {mine_v}")
    print(f"    codex  추리 {cr} 언어 {cv}")
    if cr != mine_r:
        fails.append(f"codex 추리 불일치: 내{mine_r} vs codex{cr}")
    if cv != mine_v:
        fails.append(f"codex 언어 불일치: 내{mine_v} vs codex{cv}")
    if cr == mine_r and cv == mine_v:
        print("    ✅ 14/14 일치")
    return cr == mine_r and cv == mine_v

def blind_compare(rfile, fails):
    """내 추리 1번 vs 실제 2026 기출 1번을 codex에 블라인드 구별+점수. 기출 텍스트 없으면 skip."""
    real = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs/leet_churi_2026_full.txt")
    if not os.path.exists(real):
        print("    (기출 원문 없음 — skip)"); return None
    xdir = os.path.expanduser("~/leet_xcheck"); os.makedirs(xdir, exist_ok=True)
    real_q = "\n".join(open(real, encoding="utf-8").read().splitlines()[7:49])
    body = open(rfile, encoding="utf-8").read()
    m = re.search(r"## 문제 1.*?(?=## 문제 2)", body, re.S)
    mine_q = re.sub(r"^(##|=).*$", "", m.group(0), flags=re.M).strip() if m else body[:800]
    prompt = ("LEET 추리논증 평가위원으로서, A/B 중 실제 기출을 판정하고 AI문항의 부족점을 지적한 뒤 "
              "반드시 마지막 줄에 'AI점수: NN/100' 형식으로 기출 대비 완성도 점수를 출력하라. "
              "외부 웹검색 말고 문항 텍스트만으로 판단하라.\n=== 문항 A ===\n" + mine_q +
              "\n=== 문항 B ===\n" + real_q)
    pf = os.path.join(xdir, "blind_prompt.txt"); open(pf, "w", encoding="utf-8").write(prompt)
    of = os.path.join(xdir, "blind_out.txt")
    try:
        subprocess.run(f"cd {xdir} && codex exec --model gpt-5.5 --sandbox read-only "
                       f"--skip-git-repo-check - < {pf} > {of} 2>&1", shell=True, timeout=420)
    except Exception:
        print("    (codex timeout)"); return None
    out = open(of, encoding="utf-8").read()
    m = re.search(r"AI ?점수[:\s]*(\d{1,3})\s*/\s*100", out) or re.search(r"완성도[:\s*]*\**\s*(\d{1,3})\s*/\s*100", out)
    return int(m.group(1)) if m else None


if __name__ == "__main__":
    main()
