# -*- coding: utf-8 -*-
"""일일출제 품질 검증 어댑터.

일일출제 파일(@mc 인라인, CBT 플러그인용)을 full_audit이 읽는 single-block(## 문항)으로
변환해 reasoning_compare / anchor_compare(매뉴얼 HARD GATE)로 점수를 낸다.
일일출제 파일 자체는 건드리지 않는다(플러그인 호환 유지). 검증 전용.

Usage:
  python3 leet_audit_daily.py 2026-06-02          # 하루 폴더 audit
  python3 leet_audit_daily.py 2026-06-01 2026-06-07  # 기간 audit
출력: 날짜별 추리/언어 점수 + FAIL 항목. JSON은 ~/leet_daily_audit.json.
"""
from __future__ import annotations
import sys, re, os, glob, json, tempfile, datetime, importlib.util

CD = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs")
DAILY = os.path.expanduser(
    "~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET/Daily/일일출제")
RC_DIR = f"{CD}/.agents/skills/leet-reasoning-validate/scripts"
VC_DIR = f"{CD}/.agents/skills/leet-verbal-validate/scripts"
VERBAL_METRICS = f"{CD}/.agents/skills/leet-verbal-generate/references/past_passages/metrics.json"

sys.path.insert(0, RC_DIR)
sys.path.insert(0, VC_DIR)
import reasoning_compare as RC
import anchor_compare as AC

_VMETA = json.load(open(VERBAL_METRICS, encoding="utf-8"))
_FIELD_ANCHOR = {}
for s in _VMETA["seeds"]:
    _FIELD_ANCHOR.setdefault(s["field"], s["slug"])

_FIELD_KW = {
    "law": ["법", "판례", "조항", "헌법", "권리", "의무", "위헌", "형벌", "계약"],
    "science": ["입자", "세포", "유전", "양자", "분자", "실험", "에너지", "단백질", "뉴런", "측정"],
    "society": ["시장", "정책", "경제", "사회", "제도", "복지", "고용", "투표", "선거", "행정"],
    "humanities": ["윤리", "도덕", "철학", "예술", "의미", "존재", "인식", "언어", "미학", "사상"],
}

FM_RE = re.compile(r"^---\n.*?\n---\n", re.DOTALL)
MC_RE = re.compile(r"^@mc\s*\d+\)\s*(.*?)(?=^@mc\s*\d+\)|\Z)", re.DOTALL | re.MULTILINE)
ANS_RE = re.compile(r"^=\s*([a-e])\s*$", re.MULTILINE)
OPT_RE = re.compile(r"^([a-e])\)\s*(.+)$", re.MULTILINE)


def parse_mc_file(text):
    """@mc 파일 → [(passage, stem, [opts], ans0), ...] 블록 리스트."""
    text = FM_RE.sub("", text, count=1)
    out = []
    for blk in MC_RE.findall(text):
        am = ANS_RE.search(blk)
        if not am:
            continue
        ans0 = "abcde".index(am.group(1))
        opts = [o[1].strip() for o in OPT_RE.findall(blk)]
        if len(opts) < 2:
            continue
        # stem+passage = @mc 발문줄 ~ 첫 옵션 전. 첫 줄=발문, 그 사이=지문.
        head = blk[:OPT_RE.search(blk).start()].strip()
        head = ANS_RE.sub("", head).strip()
        # <보기>가 있으면 발문/보기 분리, 지문은 발문 다음~<보기> 전
        out.append((head, opts, ans0))
    return out


def head_to_single(head, opts, ans0, kind):
    """발문+지문+보기 head → single-block.
    일일출제 추리 head 구조: '지문\\n\\n발문...ㄱ. ㄴ. ㄷ.' (지문 먼저, passage_first).
    ㄱㄴㄷ 마커는 <보기> 유무와 무관하게 줄분리한다(수리 등 <보기> 없는 문항 대응)."""
    # 1) 지문 / (발문+보기) 분리: passage_first 구조이므로 마지막 빈 줄 단락 경계 사용
    parts = head.split("\n\n")
    if len(parts) >= 2:
        # 마지막 단락이 발문+보기, 앞은 지문
        qsec = parts[-1].strip()
        passage = "\n\n".join(parts[:-1]).strip()
    else:
        qsec = head.strip()
        passage = ""
    # 2) 발문 / 보기(ㄱㄴㄷ) 분리
    qsec = re.sub(r"<\s*보\s*기\s*>", "", qsec).strip()
    gm = re.search(r"[ㄱㄴㄷ]\.", qsec)
    if gm:
        prompt = qsec[:gm.start()].strip()
        boki_raw = qsec[gm.start():].strip()
        items = [x.strip() for x in re.split(r"(?=[ㄱㄴㄷ]\.)", boki_raw) if x.strip()]
        boki = "<보기>\n" + "\n".join(items)
        lines = [passage, "", "## 문항1", prompt, "", boki, ""]
    else:
        lines = [passage, "", "## 문항1", qsec, ""]
    for i, o in enumerate(opts):
        lines.append(f"{chr(97+i)}) {o}")
    lines.append(f"\n**정답: {ans0+1}**")
    return "\n".join(lines)


def guess_field(body):
    sc = {f: sum(body.count(k) for k in kws) for f, kws in _FIELD_KW.items()}
    return max(sc, key=sc.get)


def audit_reasoning_file(path):
    blocks = parse_mc_file(open(path, encoding="utf-8").read())
    res = []
    for (head, opts, ans0) in blocks:
        draft = head_to_single(head, opts, ans0, "r")
        t = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
        t.write(draft); t.close()
        try:
            r = RC.evaluate(t.name)
            its = r.get("items", [])
            res.append((sum(1 for i in its if i.get("pass")), len(its),
                        [i["id"] for i in its if not i.get("pass")]))
        finally:
            os.unlink(t.name)
    return res


def audit_verbal_file(path):
    # 언어 파일: @mc 여러 문항이 한 지문 공유. 첫 블록의 지문 사용.
    text = FM_RE.sub("", open(path, encoding="utf-8").read(), count=1)
    blocks = parse_mc_file(open(path, encoding="utf-8").read())
    if not blocks:
        return None
    # 지문 = 첫 @mc head에서 발문 뒤 본문 추출 시도; 안되면 전체 앞부분
    first_head = blocks[0][0]
    nl = first_head.find("\n")
    passage = first_head[nl+1:].strip() if nl > 0 else first_head
    lines = [passage, ""]
    for i, (head, opts, ans0) in enumerate(blocks, 1):
        prompt = head.split("\n")[0].strip()
        lines.append(f"## 문항{i}")
        lines.append(prompt); lines.append("")
        for j, o in enumerate(opts):
            lines.append(f"{chr(97+j)}) {o}")
        lines.append(f"\n**정답: {ans0+1}**\n")
    draft = "\n".join(lines)
    field = guess_field(passage)
    anchor = AC.load_anchor(VERBAL_METRICS, _FIELD_ANCHOR.get(field, _FIELD_ANCHOR["humanities"]))
    t = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    t.write(draft); t.close()
    try:
        r = AC.evaluate(t.name, anchor)
        its = r.get("items", [])
        return (sum(1 for i in its if i.get("pass")), len(its),
                [i["id"] for i in its if not i.get("pass")], field)
    finally:
        os.unlink(t.name)


def main():
    args = sys.argv[1:]
    if not args:
        d0 = datetime.date.today().isoformat(); d1 = d0
    elif len(args) == 1:
        d0 = d1 = args[0]
    else:
        d0, d1 = args[0], args[1]
    start = datetime.date.fromisoformat(d0); end = datetime.date.fromisoformat(d1)
    report = {}
    d = start
    while d <= end:
        folder = os.path.join(DAILY, str(d))
        if not os.path.isdir(folder):
            d += datetime.timedelta(days=1); continue
        day = {"reasoning": [], "verbal": []}
        rf = os.path.join(folder, f"추리_{d}.md")
        if os.path.exists(rf):
            day["reasoning"] = audit_reasoning_file(rf)
        for vf in sorted(glob.glob(os.path.join(folder, f"언어_{d}_지문*.md"))):
            r = audit_verbal_file(vf)
            if r:
                day["verbal"].append(r)
        report[str(d)] = day
        # 콘솔 요약
        r_scores = [f"{p}/{t}" for p, t, _ in day["reasoning"]]
        v_scores = [f"{p}/{t}" for p, t, _, _ in day["verbal"]]
        print(f"{d}  추리 {r_scores}  언어 {v_scores}")
        d += datetime.timedelta(days=1)
    json.dump(report, open(os.path.expanduser("~/leet_daily_audit.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"\n→ ~/leet_daily_audit.json ({len(report)}일)")


if __name__ == "__main__":
    main()
