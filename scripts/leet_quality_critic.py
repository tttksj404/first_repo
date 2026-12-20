#!/usr/bin/env python3
"""LEET 생성 문항 난도·기출 근접도 비평가 (생성 루프 안에서 쓰는 1회 개선 신호).

정답을 가린 문항을 Claude Opus 5.5에게 보여 주고
'실제 LEET 대비 무엇이 AI 연습문항처럼 보이는가'를 구체적 수정 지시로 받는다.
최종 평가(leet_blind_eval.py)와 다른 프롬프트를 쓴다: 이 점수는 개선 신호일 뿐 품질 증거가 아니다.

exit 0 = leet_likeness >= 기준(기본 6), 1 = 미달(stderr에 수정 지시), 2 = 호출 실패
usage: leet_quality_critic.py <LEET_*.md> [--min 6] [--report out.json] [--solvers opus]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leet_blind_eval import parse_mc_markdown, run_judge
from leet_solve_gate import render_masked

CRITIC_PROMPT = """너는 LEET 출제 검토위원이다. 아래는 AI가 만든 LEET 연습 문항(정답 가림)이다.
2027학년도 실제 LEET와 비교해, 수험생이 '실제 기출 같다'고 느끼지 못하게 만드는 요소를 찾아라.
특히 다음을 점검하라: 전제와 선지(ㄱㄴㄷ)가 하나씩 짝지어지는 일대일 대응, 지문 문장을 그대로 옮긴 선지,
극단어·정반대 뒤집기로 바로 지워지는 오답, 교과서식 대칭 요약 지문, 한 단계로 끝나는 추론, 짧고 평이한 제시문.

JSON 한 개만 출력하라(코드블록 금지):
{{"leet_likeness": 1-10, "reasoning_demand": 1-10, "ai_tells": ["구체적 흔적 1", "..."],
  "fixes": [{{"target": "문항 n / 선지 또는 보기 / 지문 n문단", "instruction": "무엇을 어떻게 바꿀지 한 문장"}}]}}
fixes는 가장 효과 큰 순서로 최대 4개. 정답이 바뀌지 않는 수정만 제안하라.

=== 문항 ===
{text}
"""


def extract(raw: str) -> dict | None:
    for m in reversed(list(re.finditer(r"\{.*\}", raw, flags=re.DOTALL))):
        chunk = m.group(0)
        for end in range(len(chunk), 0, -1):
            if chunk[end - 1] != "}":
                continue
            try:
                d = json.loads(chunk[:end])
            except json.JSONDecodeError:
                continue
            if "leet_likeness" in d:
                return d
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--min", type=float, default=6)
    ap.add_argument("--report")
    ap.add_argument("--solvers", default="opus")
    a = ap.parse_args(argv)
    path = Path(a.file)
    parsed = parse_mc_markdown(path)
    if not parsed["questions"]:
        print("critic: 문항 파싱 실패", file=sys.stderr)
        return 2
    prompt = CRITIC_PROMPT.format(text=render_masked(parsed))
    result, used = None, None
    for solver in a.solvers.split(","):
        try:
            result = extract(run_judge(solver, prompt, path.parent))
        except Exception as exc:
            print(f"critic: {solver} 호출 실패: {exc}", file=sys.stderr)
            continue
        if result:
            used = solver
            break
    if not result:
        print("critic: 응답 없음", file=sys.stderr)
        return 2
    result["critic"] = used
    out = Path(a.report) if a.report else path.with_suffix(path.suffix + ".critic.json")
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = float(result.get("leet_likeness", 0)) >= a.min
    if not ok:
        for fx in result.get("fixes", [])[:4]:
            print(f"critic FIX [{fx.get('target', '')}] {fx.get('instruction', '')}", file=sys.stderr)
    print(f"critic {'PASS' if ok else 'BELOW'} likeness={result.get('leet_likeness')} ({used}) -> {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
