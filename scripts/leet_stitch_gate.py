#!/usr/bin/env python3
"""LEET 언어이해 발췌·연결 게이트: 출제자가 원문을 지문으로 옮기고 이어 붙인 방식을 기출과 비교한다.

기출 13쌍(원출처 본문 확보분)과 생성 9쌍을 같은 프롬프트로 문장 정렬한 결과(2026-12-21), 생성 지문은 다음과 같았다.
- 원문 문장을 그대로 옮기거나 줄이기만 한 문장이 많았다(직접차용+압축: 기출 중앙값 0.14, 생성 0.37).
- 다시 쓴 문장이 적었다(재진술+일반화: 기출 0.35, 생성 0.08).
- 출제자 연결·설명·평가 문장이 거의 없었다(기출 0.20, 생성 0.04).
- 원문 용어를 문장당 너무 많이 썼다(기출 1.47개, 생성 4.07개).
- 문장 첫머리 연결어가 적었다(기출 0.45, 생성 0.32).
- 원문 문장에 정의·한정·이유 절을 덧붙인 문장이 적었다(기출 0.36, 생성 0.08).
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
from leet_source_audit import MAX_SOURCE_CHARS, find_source

WRITER_OPS = ("출제자연결", "출제자설명", "출제자평가")
COPY_OPS = ("직접차용", "압축")
REWRITE_OPS = ("재진술", "일반화")
# (지표, 방향, 문턱): 기출 13지문의 하위 25% 선(v9.8). 문턱을 기출 최솟값에 두었던 v9.7에서는
# 생성 지문이 겨우 넘기는 수준에 머물렀다(외부 재정렬 중앙값: 출제자 문장 0.10, 문장당 용어 3.1).
THRESHOLDS = {
    "writer": ("min", 0.14),
    "copy": ("max", 0.20),
    "rewrite": ("min", 0.21),
    "terms_per_sent": ("max", 2.25),
    "marker": ("min", 0.40),
    "clause": ("min", 0.27),
}
MAX_MISSES = 2  # 이 기준에서 기출은 11/13이 통과하고, 생성 14지문(v9.4b~v9.7)은 모두 미달이다
ADVICE = {
    "writer": "출제자 문장이 적다. 원문에서 떨어진 두 대목 사이에 연결 문장('이때', '그런데', '이는 ~ 때문이다')을, "
              "전문 용어 뒤에 개념 풀이 문장을 넣는다(기출은 연결 10%, 설명 11%, 평가 3%).",
    "copy": "원문 문장을 그대로 옮기거나 줄이기만 했다. 원문 두 문장을 하나로 합치거나(기출 26%) "
            "같은 내용을 다른 말로 다시 쓴다(기출 25%).",
    "rewrite": "다시 쓴 문장이 적다. 원문 표현을 그대로 두지 말고 같은 뜻을 지문 맥락에 맞는 말로 바꾸거나, "
               "세부를 상위 진술로 일반화한다.",
    "terms_per_sent": "원문 용어를 한 문장에 너무 많이 넣었다. 핵심 개념어는 처음 나올 때 정의하고 이후 같은 말로 반복하며, "
                      "나머지 전문어는 풀어 쓴다(기출 문장당 1.5개 안팎).",
    "marker": "문장 첫머리 연결어가 적다. 기출은 절반가량이 '하지만, 그러나, 그런데, 따라서, 이는, 결국, 이때, 한편, 가령'으로 "
              "시작한다. '또한'을 되풀이하지 않는다.",
    "clause": "원문 문장에 덧붙인 절이 적다. 정의('~라는 점에서'), 한정('~하는 한'), 이유('~이므로'), "
              "대비('~와 달리') 절을 3문장에 1번꼴로 덧붙인다.",
}

ALIGN_PROMPT = """[원문]은 연구 문헌 발췌이고 [지문]은 그것을 바탕으로 만든 시험 지문이다. 지문의 문장을 하나씩 원문과 정렬해, 출제자가 원문을 지문으로 바꾼 연산을 코딩하라. 원문에 저장자의 메모·연산표가 있으면 무시한다.
문장마다:
- op: "직접차용"(원문 문장을 거의 그대로, 어순·어미만 조정) | "압축"(원문 1문장을 줄임) | "병합"(원문 2문장 이상을 1문장으로) | "일반화"(원문 세부를 상위 진술로) | "재진술"(같은 내용을 다른 표현으로) | "출제자연결"(원문에 없는 연결·전환·예고·정리 문장) | "출제자설명"(원문에 없는 개념 풀이) | "출제자평가" | "원문외"(원문에 없는 내용)
- n_src: 대응하는 원문 문장 수(출제자 문장은 0)
- src_loc: 대응 원문 위치를 앞 문장 대비 "인접"|"같은절_떨어짐"|"다른절"|"다른문헌"|"없음"
- terms_kept: 원문 용어를 그대로 쓴 개수, terms_changed: 원문 용어를 다른 말로 바꾼 개수
- junction: 이 문장이 앞 문장과 원문상 떨어진 내용을 잇는다면 잇는 수단 목록(["용어반복","지시어","대비어","인과어","상위개념","질문","병렬","없음"] 중), 아니면 []
- marker: 문장 첫머리 연결 표현(없으면 "")
- clause_insert: 원문 문장에 출제자가 덧붙인 절(예: 이유·정의·한정)이 있으면 그 기능("이유","정의","한정","대비","없음")
JSON 하나만 출력: {"sentences":[{"i":1,"op":"","n_src":1,"src_loc":"","terms_kept":0,"terms_changed":0,"junction":[],"marker":"","clause_insert":"없음"}],
 "src_span": "지문이 사용한 원문 범위 요약(예: 2절 일부+4절)", "order_note": "원문 순서 대비 재배열 방식 한 줄", "stitch_note": "떨어진 원문 대목을 자연스럽게 이은 방식의 특징 2줄"}

"""


def metrics(align: dict) -> dict:
    s = [x for x in align.get("sentences") or [] if x.get("op") != "원문외"]
    n = len(s) or 1
    return {
        "n": len(s),
        "writer": sum(x.get("op") in WRITER_OPS for x in s) / n,
        "copy": sum(x.get("op") in COPY_OPS for x in s) / n,
        "rewrite": sum(x.get("op") in REWRITE_OPS for x in s) / n,
        "terms_per_sent": sum(x.get("terms_kept") or 0 for x in s) / n,
        "marker": sum(bool(x.get("marker")) for x in s) / n,
        "clause": sum((x.get("clause_insert") or "없음") != "없음" for x in s) / n,
    }


def evaluate(m: dict) -> list[str]:
    misses = []
    for k, (d, t) in THRESHOLDS.items():
        v = m[k]
        if (d == "min" and v < t) or (d == "max" and v > t):
            misses.append(k)
    return misses


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--source", type=Path)
    ap.add_argument("--model", default=os.environ.get("LEET_PROFILE_MODEL", "claude-opus-5-5"))
    a = ap.parse_args(argv)
    src = a.source or find_source(a.file)
    if not src or not src.exists():
        print("stitch-gate ERROR: 원문 파일 없음", file=sys.stderr)
        return 2
    text = re.split(r"\n#+\s*(발췌·변형 연산표|연산표)", src.read_text(encoding="utf-8"))[0][:MAX_SOURCE_CHARS]
    passage = parse_mc_markdown(a.file)["passage"]
    align = None
    for _ in range(2):
        align = extract_obj(run_coder(ALIGN_PROMPT + "[원문]\n" + text + "\n\n[지문]\n" + passage, a.model))
        if align and align.get("sentences"):
            break
    if not align or not align.get("sentences"):
        print("stitch-gate ERROR: 정렬 호출 실패", file=sys.stderr)
        return 2
    m = metrics(align)
    misses = evaluate(m)
    Path(str(a.file) + ".stitch.json").write_text(
        json.dumps({"metrics": m, "misses": misses, "align": align}, ensure_ascii=False, indent=1), encoding="utf-8")
    line = " ".join(f"{k}={m[k]:.2f}" for k in THRESHOLDS)
    if len(misses) > MAX_MISSES:
        print(f"stitch-gate FAIL {line} (벗어난 지표 {len(misses)}개 > {MAX_MISSES})", file=sys.stderr)
        for k in misses:
            print(f"  - {k}: {ADVICE[k]}", file=sys.stderr)
        return 1
    print(f"stitch-gate PASS {line}" + (f" (경고: {', '.join(misses)})" if misses else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
