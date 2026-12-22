#!/usr/bin/env python3
"""LEET 언어이해 선지 프로파일 게이트.

2027 실제 기출 10세트와 생성 세트를 Opus 5.5가 출처를 모른 채 같은 기준으로 코딩한 결과
(_session_data/leet_2027_quality/diag/option_coding_summary.json), 생성 세트가 판별되는 원인은
선지에 있었다. 지문 문장 대조만으로 소거되는 오답이 많고, 정답과 끝까지 경쟁하는 오답이
적고, 선지가 지문 문구를 옮길 뿐 한 단계 추상화하지 않는다.

이 스크립트는 세트 하나를 같은 코딩 프롬프트로 다시 코딩해 아래 지표를 실제 기출의
세트별 분포와 비교한다. 통과선은 실제 기출 세트 대부분이 통과하는 값이다.

  step0_wrong   문장 대조(추론 0단계)로 소거되는 오답 수       ≤ 2   (기출 0~2, 생성 1~7)
  copy_wrong    지문 어구를 거의 그대로 옮긴 오답 수           ≤ 2   (기출 0~2, 생성 0~4)
  strong_lures  매력도 4 이상 오답 수                          ≥ 2   (기출 중앙 2, 생성 중앙 1)
  abstracted    지문 내용을 한 단계 추상화한 선지 수(15개 중)  ≥ 5   (기출 중앙 8, 생성 중앙 5)
  multi_loc_ok  지문 두 곳 이상을 결합해야 하는 정답 수        ≥ 1   (기출 중앙 2, 생성 중앙 1)

종료 코드: 0 통과, 1 미달(고칠 선지 목록을 <file>.optprofile.json 에 기록), 2 코더 실패.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leet_blind_eval import parse_mc_markdown, render_verbal_set

CODER_PROMPT = """너는 LEET 언어이해 문항 구조 분석가다. 아래 세트(지문+3문항)의 선지를 하나씩 코딩한다. 출처를 추측하지 말고 구조만 기록한다.
먼저 각 문항의 정답을 스스로 풀어 정한다. 그다음 모든 선지(15개)에 대해 아래 필드를 채운다.
- q, opt: 문항 번호, 선지 번호
- correct: 이 선지가 정답이면 true
- op: 오답이면 변형 연산 1개 (정답이면 "정답"). 다음 중 택1:
  "단순부정"(지문 한 문장의 술어나 방향만 뒤집음), "양화범위"(전부/일부/항상/만 등 범위 변경), "주체바꿈"(주체·대상·이론 귀속을 바꿈), "인과조건전도"(원인과 결과, 필요와 충분, 조건 방향을 바꿈), "시점단계혼동", "문단간오결합"(서로 다른 문단 정보를 잘못 결합), "근거부재"(지문에 없는 그럴듯한 내용), "추론과잉"(지문 함의를 넘어섬), "관점혼동"(참이지만 질문이 요구하는 관점·대상과 어긋남), "적용오류"(<보기> 사례에 원리를 잘못 대응), "기타"
- loc: 판정하려면 확인해야 하는 지문 위치(문단 번호 목록)
- surface: 선지 문구와 지문 문구의 거리. "복사"(지문 어구를 거의 그대로), "재진술"(같은 뜻을 다른 말로), "추상화"(지문 내용을 한 단계 일반화·개념화해 지문에 그 문구가 없음)
- steps: 판정에 필요한 추론 단계 수 (0=문장 대조, 1=한 번 추론, 2=이상)
- lure: 오답의 매력도 1~5 (잘 준비된 수험생 기준, 5=정답처럼 보임). 정답은 null
- flip: 오답이면, 지문의 한 진술에서 단어 하나나 관계 하나(방향·비례·긍부정·주체·기제)만 맞바꿔 만들 수 있는 형태인가 (true/false). 정답은 null
마지막에 paragraphs에 각 문단의 역할과 앞 문단과의 연결 장치를 적는다.
세트 전체에 대해 아래 두 값도 매긴다.
- symmetry: 지문·문항 구성이 얼마나 대칭적이고 균질한가 1~5. 예: 견해마다 같은 속성 칸(장점 하나, 한계 하나)을 똑같이 채움, 문단마다 같은 전개 패턴 반복, 선지가 쌍으로 대칭. 5=템플릿처럼 정형적
- familiarity: 소재와 전개가 교과서·개론서의 표준 서사를 그대로 따르는 정도 1~5. 5=개론서 한 절을 표준 순서대로 요약한 것, 1=특정 연구 문헌의 세부 쟁점을 발췌한 것
출력은 JSON 하나: {"answers":[..3개],"options":[{...}x15],"paragraphs":[{"n":1,"role":"..","link":".."},...],"symmetry":n,"familiarity":n}
"""

THRESHOLDS = {
    "step0_wrong": ("max", 2),
    "copy_wrong": ("max", 2),
    "strong_lures": ("min", 2),
    "abstracted": ("min", 5),
    "multi_loc_ok": ("min", 1),
}


def extract_obj(text: str) -> dict | None:
    text = re.sub(r"```(?:json)?", "", text or "")
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        return None
    try:
        return json.loads(text[a:b + 1])
    except json.JSONDecodeError:
        return None


def render_set(path: Path) -> str:
    p = parse_mc_markdown(path)
    paras = [x for x in re.split(r"\n\s*\n", p["passage"]) if x.strip()]
    qs = [{"stem": q["stem"], "body": q.get("body", ""), "choices": q["choices"]} for q in p["questions"]]
    return render_verbal_set(paras, qs)


LITE_CWD = Path.home() / ".cache/leet_lite"
USAGE_LOG = Path.home() / ".cache" / "leet_usage.jsonl"


def run_coder(prompt: str, model: str, lite: bool = False, tools: bool = False, shared: str = "", once: bool = False, effort: str = "") -> str:
    """lite=True는 판정·코딩용이다. 도구, 설정(CLAUDE.md·훅), 스킬을 빼서 호출당 고정 입력을 약 4.6만 토큰 줄인다.
    shared는 여러 호출이 함께 쓰는 긴 글(원문)이다. 시스템 자리에 넣어야 지시문이 달라도 캐시를 함께 읽는다(lite 전용).
    once는 같은 입력을 다시 쓰지 않는 호출(나란히 비교)이다. 캐시를 꺼서 저장료를 내지 않는다(실측 $0.058 → $0.036).
    effort는 쓰기 전 생각의 양이다(low~max). 호출마다 실제 사용량을 USAGE_LOG에 남긴다."""
    if shared and not lite:
        raise ValueError("shared는 lite=True에서만 쓴다")
    cmd = [str(Path.home() / ".local/bin/claude"), "-p", "--no-session-persistence", "--strict-mcp-config", "--model", model,
           "--max-budget-usd", os.environ.get("LEET_PROFILE_MAX_BUDGET_USD", "2.0")]
    cmd += ["--output-format", "json"] + (["--effort", effort] if effort else [])
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    if once:
        env["DISABLE_PROMPT_CACHING"] = "1"
    cwd = None
    if lite:
        cmd += ["--tools", "", "--setting-sources", "", "--disable-slash-commands",
                "--system-prompt", "너는 LEET 언어이해 전문가다. 요청한 형식으로만 답한다." + (f"\n\n{shared}" if shared else "")]
        LITE_CWD.mkdir(parents=True, exist_ok=True)
        cwd = LITE_CWD
    elif not tools:
        cmd += ["--tools", ""]
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, env=env, check=False, cwd=cwd,
                           timeout=int(os.environ.get("LEET_PROFILE_TIMEOUT", "1200")))
    except subprocess.TimeoutExpired:
        return ""
    if r.returncode:  # 로그인 만료·사용량 한도로 실패한 호출이 빈 결과로 묻히지 않게 알린다
        print(f"run_coder 실패(exit {r.returncode}): {(r.stdout or r.stderr).strip()[:160]}", file=sys.stderr)
        return ""
    try:
        d = json.loads(r.stdout)
        out = d["result"]
    except (ValueError, TypeError, KeyError):
        return r.stdout
    try:  # 기록 실패가 결과를 버리게 두지 않는다
        u = d.get("usage") or {}
        with USAGE_LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%m-%dT%H:%M"), "job": Path(sys.argv[0]).stem, "head": prompt[:24], "effort": effort,
                                "write": u.get("cache_creation_input_tokens"), "read": u.get("cache_read_input_tokens"), "in": u.get("input_tokens"),
                                "out": u.get("output_tokens"), "think": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
                                "usd": d.get("total_cost_usd")}, ensure_ascii=False) + "\n")
    except OSError:
        pass
    return out or ""


def profile(coded: dict) -> dict:
    opts = coded.get("options") or []
    wrong = [o for o in opts if not o.get("correct")]
    right = [o for o in opts if o.get("correct")]
    return {
        "step0_wrong": sum(1 for o in wrong if (o.get("steps") or 0) == 0),
        "copy_wrong": sum(1 for o in wrong if o.get("surface") == "복사"),
        "strong_lures": sum(1 for o in wrong if isinstance(o.get("lure"), (int, float)) and o["lure"] >= 4),
        "abstracted": sum(1 for o in opts if o.get("surface") == "추상화"),
        "multi_loc_ok": sum(1 for o in right if len(o.get("loc") or []) >= 2),
        "flip_wrong": sum(1 for o in wrong if o.get("flip") is True),
        "symmetry": coded.get("symmetry") or 0,
        "familiarity": coded.get("familiarity") or 0,
        "n_options": len(opts),
    }


def evaluate(prof: dict) -> list[str]:
    fails = []
    for k, (kind, v) in THRESHOLDS.items():
        if (kind == "max" and prof[k] > v) or (kind == "min" and prof[k] < v):
            fails.append(f"{k}={prof[k]} ({'≤' if kind == 'max' else '≥'}{v})")
    return fails


def fix_targets(coded: dict) -> list[dict]:
    """고칠 선지: 문장 대조로 소거되는 오답, 복사형 선지, 매력도 2 이하 오답."""
    out = []
    for o in coded.get("options") or []:
        why = []
        if not o.get("correct"):
            if (o.get("steps") or 0) == 0:
                why.append("문장 대조로 바로 소거됨")
            if isinstance(o.get("lure"), (int, float)) and o["lure"] <= 2:
                why.append(f"매력도 {o['lure']}")
        if o.get("surface") == "복사":
            why.append("지문 어구 복사")
        if why:
            out.append({"q": o.get("q"), "opt": o.get("opt"), "op": o.get("op"), "why": why})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--model", default=os.environ.get("LEET_PROFILE_MODEL", "claude-opus-5-5"))
    ap.add_argument("--coded", type=Path, help="이미 코딩한 JSON을 재사용(테스트·재판정용)")
    a = ap.parse_args(argv)

    if a.coded:
        coded = json.loads(a.coded.read_text(encoding="utf-8"))
    else:
        coded = extract_obj(run_coder(CODER_PROMPT + "\n\n" + render_set(a.file), a.model))
    if not coded or not coded.get("options"):
        print("option-profile ERROR: 코더 응답 없음", file=sys.stderr)
        return 2
    prof = profile(coded)
    fails = evaluate(prof)
    result = {"profile": prof, "fails": fails, "fix": fix_targets(coded) if fails else [], "coded": coded}
    a.file.with_suffix(a.file.suffix + ".optprofile.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    line = " ".join(f"{k}={prof[k]}" for k in THRESHOLDS)
    if fails:
        print(f"option-profile FAIL {line}", file=sys.stderr)
        for t in result["fix"]:
            print(f"  Q{t['q']}-{t['opt']} [{t['op']}] {', '.join(t['why'])}", file=sys.stderr)
        return 1
    print(f"option-profile PASS {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
