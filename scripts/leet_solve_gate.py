#!/usr/bin/env python3
"""LEET 생성 문항 정답 검증 게이트 (blind solve).

생성된 @mc 파일의 정답을 가린 채 독립 풀이자에게 풀게 하고, 출제 정답과 다르거나
풀이자가 '정답 없음/복수 정답'을 지적한 문항을 실패로 판정한다.

풀이자: Claude Opus 5.5 (claude CLI). GPT·타 모델은 쓰지 않는다(2026-12-20 사용자 지시).
exit 0 = 전 문항 통과, 1 = 불일치·모호 문항 있음(stderr에 문항별 사유), 2 = 풀이자 호출·파싱 실패

usage: leet_solve_gate.py <LEET_*.md> [--report out.json] [--solvers opus]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leet_blind_eval import parse_mc_markdown, render_choices, run_judge

SOLVE_PROMPT = """다음은 LEET 연습 문항이다. 출제자의 정답은 가려져 있다. 각 문항을 제시문 근거로만 엄밀하게 풀어라.
선지마다 참/거짓(또는 적절/부적절) 근거를 따진 뒤, 정답이 정확히 하나인지 확인하라.
정답이 없거나 둘 이상 성립하면 ambiguous=true로 두고 defect에 어느 선지가 왜 문제인지 적어라.
발문·제시문·선지 사이의 사실 오류나 자기모순도 defect에 적어라.

JSON 한 개만 출력하라(코드블록·설명 금지):
{{"answers": [{{"q": 1, "answer": 1-5, "ambiguous": false, "defect": ""}}]}}

=== 문항 ===
{text}
"""


def render_masked(parsed: dict) -> str:
    out = []
    if parsed["passage"]:
        out += ["[지문]", parsed["passage"].strip(), ""]
    for i, q in enumerate(parsed["questions"], 1):
        out.append(f"문항 {i}. {q['stem']}")
        if q["body"]:
            out.append(q["body"])
        out.append(render_choices(q["choices"]))
        out.append("")
    return "\n".join(out)


def extract_answers(raw: str) -> list[dict] | None:
    for m in reversed(list(re.finditer(r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\}|\[[^\]]*\])*\}", raw, flags=re.DOTALL))):
        try:
            d = json.loads(m.group(0))
        except json.JSONDecodeError:
            continue
        if isinstance(d.get("answers"), list):
            return d["answers"]
    return None


def evaluate(keys: list[int | None], answers: list[dict]) -> list[dict]:
    """Compare solver answers with the key; one verdict row per question."""
    rows = []
    by_q = {int(a.get("q", i + 1)): a for i, a in enumerate(answers)}
    for i, key in enumerate(keys, 1):
        a = by_q.get(i, {})
        got = a.get("answer")
        try:
            got = int(got)
        except (TypeError, ValueError):
            got = None
        ambiguous = bool(a.get("ambiguous"))
        ok = key is not None and got == key and not ambiguous
        rows.append({"q": i, "key": key, "solver": got, "ambiguous": ambiguous,
                     "defect": a.get("defect", ""), "pass": ok})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--report")
    ap.add_argument("--solvers", default="opus")
    a = ap.parse_args(argv)
    path = Path(a.file)
    parsed = parse_mc_markdown(path)
    if not parsed["questions"]:
        print("solve-gate: 문항 파싱 실패", file=sys.stderr)
        return 2
    keys = [q["answer"] for q in parsed["questions"]]
    prompt = SOLVE_PROMPT.format(text=render_masked(parsed))
    answers, solver_used = None, None
    for solver in a.solvers.split(","):
        try:
            raw = run_judge(solver, prompt, path.parent)
        except Exception as exc:  # solver missing / timeout → next solver
            print(f"solve-gate: {solver} 호출 실패: {exc}", file=sys.stderr)
            continue
        answers = extract_answers(raw)
        if answers:
            solver_used = solver
            break
    if not answers:
        print("solve-gate: 풀이자 응답 없음", file=sys.stderr)
        return 2
    rows = evaluate(keys, answers)
    report = {"file": str(path), "solver": solver_used, "rows": rows,
              "pass": all(r["pass"] for r in rows)}
    out = Path(a.report) if a.report else path.with_suffix(path.suffix + ".solvegate.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        if not r["pass"]:
            print(f"solve-gate FAIL Q{r['q']}: key={r['key']} solver={r['solver']} "
                  f"ambiguous={r['ambiguous']} defect={r['defect'][:160]}", file=sys.stderr)
    print(f"solve-gate {'PASS' if report['pass'] else 'FAIL'} ({solver_used}) -> {out}")
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
