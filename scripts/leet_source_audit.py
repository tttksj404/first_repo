#!/usr/bin/env python3
"""LEET 언어이해 원문 대조 게이트: 지문 문장을 저장된 원문과 하나씩 대조한다.

/generate-leet 2.6단계에서 저장한 원문(_sources/Day{번호}_*.md)과 지문을 독립 Opus 호출로 대조한다.
원문으로 뒷받침되지 않는 사실 주장(unsupported)과 원문을 바꾼 문장(distorted)이 0개, 출제자 연결 문장이
3개 이하이면 통과한다. v9.3 사전 등록 검증에서 생성 9지문이 모두 이 기준에 걸렸다(뒷받침 없는 주장 1~10개).

exit 0 통과, 1 미달(stderr에 고칠 문장), 2 원문 없음·호출 실패.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leet_blind_eval import parse_mc_markdown
from leet_option_profile import extract_obj, run_coder

AUDIT_PROMPT = """너는 원문 대조 감사관이다. [원문]은 연구 문헌에서 발췌·저장한 텍스트이고 [지문]은 이를 바탕으로 쓴 시험 지문이다.
지문의 문장을 하나씩 원문과 대조해 분류하라.
- supported: 원문에 같은 내용이 있다(번역·압축·재배열 허용).
- connector: 앞뒤 문장을 잇거나 개념을 정리하는 문장으로, 새로운 사실 주장이 없다.
- explanation: 출제자가 원문 용어·개념을 독자에게 풀어 설명한 문장. 해당 분야 개론 수준의 일반 지식이며 원문 주장과 어긋나지 않고 새 연구 결과·수치·인물을 더하지 않는다.
- unsupported: 원문에 없는 사실·수치·인물·연구 결과·인과 주장이 들어 있다.
- distorted: 원문 내용과 어긋나거나 범위·방향·주체를 바꿨다.
원문 저자의 주장을 '~는 ~라고 본다'처럼 그 저자나 학설의 견해로 돌려 중립적으로 서술한 문장은 supported다. 원문이 여러 문헌이면 어느 문헌이든 근거가 되면 supported다. 엄격하게 판정한다. 원문 저장본에 연산표나 메모가 섞여 있으면 그것은 근거로 쓰지 않는다.
JSON 하나만 출력: {"n_sentences": 정수, "counts": {"supported":0,"connector":0,"explanation":0,"unsupported":0,"distorted":0}, "problems": [{"sentence":"지문 문장 앞 30자","type":"unsupported|distorted","why":"한 줄"}]}
"""
SOURCE_DIR = Path.home() / "Library/Mobile Documents/iCloud~md~obsidian/Documents/note/01. Areas/LEET-CBT/_sources"
MAX_CONNECTORS = 4  # 기출 출제자 연결+평가 문장은 지문당 평균 3.4개(문장 정렬 13쌍)
MAX_EXPLANATIONS = 3  # 기출 출제자는 원문에 없는 개념 설명을 평균 1.8문장 보탠다(원출처 역추적 20지문)
MAX_SOURCE_CHARS = 150000


def find_source(set_path: Path, source_dir: Path = SOURCE_DIR) -> Path | None:
    m = re.search(r"Day(\d+)", set_path.name)
    if not m:
        return None
    hits = sorted(source_dir.glob(f"Day{m.group(1)}_*.md"))
    return hits[0] if hits else None


def evaluate(audit: dict) -> list[str]:
    c = audit.get("counts") or {}
    fails = []
    if c.get("unsupported", 0) > 0:
        fails.append(f"unsupported={c['unsupported']} (=0)")
    if c.get("distorted", 0) > 0:
        fails.append(f"distorted={c['distorted']} (=0)")
    if c.get("connector", 0) > MAX_CONNECTORS:
        fails.append(f"connector={c['connector']} (≤{MAX_CONNECTORS})")
    if c.get("explanation", 0) > MAX_EXPLANATIONS:
        fails.append(f"explanation={c['explanation']} (≤{MAX_EXPLANATIONS})")
    return fails


def merge_audits(audits: list[dict]) -> dict:
    """회차별 감사를 합친다. 수치는 회차 중 최댓값(가장 엄격한 판정), 문제 문장은 합집합이다."""
    keys = ("supported", "connector", "explanation", "unsupported", "distorted")
    counts = {k: max((x.get("counts") or {}).get(k, 0) for x in audits) for k in keys}
    seen, problems = set(), []
    for x in audits:
        for p in x.get("problems") or []:
            key = (p.get("type"), (p.get("sentence") or "")[:15])
            if key not in seen:
                seen.add(key)
                problems.append(p)
    return {"counts": counts, "problems": problems}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--source", type=Path, help="원문 파일(기본: _sources/Day{번호}_*.md)")
    ap.add_argument("--model", default=os.environ.get("LEET_PROFILE_MODEL", "claude-opus-5-5"))
    ap.add_argument("--runs", type=int, default=int(os.environ.get("LEET_AUDIT_RUNS", "2")),
                    help="독립 감사 횟수. 모든 회차를 통과해야 PASS다(감사 결과가 회차마다 흔들려서 기본 2회)")
    a = ap.parse_args(argv)
    src = a.source or find_source(a.file)
    if not src or not src.exists():
        print("source-audit ERROR: 원문 파일 없음", file=sys.stderr)
        return 2
    passage = parse_mc_markdown(a.file)["passage"]
    text = src.read_text(encoding="utf-8")
    if len(text) > MAX_SOURCE_CHARS:
        print(f"source-audit WARN: 원문 {len(text)}자 중 앞 {MAX_SOURCE_CHARS}자만 대조", file=sys.stderr)
    audits = []
    for _ in range(max(1, a.runs)):
        one = None
        for _ in range(2):
            one = extract_obj(run_coder(AUDIT_PROMPT + "\n[원문]\n" + text[:MAX_SOURCE_CHARS] + "\n\n[지문]\n" + passage, a.model))
            if one and "counts" in one:
                break
        if not one or "counts" not in one:
            print("source-audit ERROR: 감사 호출 실패", file=sys.stderr)
            return 2
        audits.append(one)
    audit = merge_audits(audits)
    Path(str(a.file) + ".sourceaudit.json").write_text(json.dumps({**audit, "runs": audits}, ensure_ascii=False, indent=1),
                                                       encoding="utf-8")
    fails = evaluate(audit)
    line = " ".join(f"{k}={v}" for k, v in audit["counts"].items())
    if fails:
        print(f"source-audit FAIL {line}", file=sys.stderr)
        for p in audit.get("problems", []):
            print(f"  - [{p.get('type')}] {p.get('sentence')}: {p.get('why')}", file=sys.stderr)
        return 1
    print(f"source-audit PASS {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
