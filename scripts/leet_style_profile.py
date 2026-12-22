#!/usr/bin/env python3
"""LEET 언어이해 지문 문체 게이트 (LLM 호출 없음).

실제 기출 언어이해 지문 211개(2009~2027, 최근 2022~2027은 60개)와 생성 지문 23개를 문자 n-그램으로
분류하면 교차검증 AUC가 0.999였다. 차이를 만드는 지표는 해석이 가능한 몇 개로 줄일 수 있다.

  sent_len    문장 평균 길이(공백 제외 글자)      기출 최근 p10/p50 = 47/58, 생성 v8 = 39~43
  claudeisms  '~는다.', '본다', '다만', '가/이 아니라' 1000자당 합   기출 p50/p90 = 0.7/2.4, 생성 v8 = 5.9~8.4
  register    '또한', '~적인', '할 수 있', '~고 있', '에 대한', 복수 '들' 1000자당 합
              기출 p10/p50 = 4.2/8.6, 생성 v8 = 4.5~6.2

통과선: sent_len ≥ 46, claudeisms ≤ 2.5, register ≥ 4.0, cliches ≤ 1
종료 코드: 0 통과, 1 미달(stderr에 고칠 방향).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leet_blind_eval import parse_mc_markdown

CLAUDEISMS = {"는다.": r"는다\.", "본다": r"본다", "다만": r"다만", "가/이 아니라": r"[가이]아니라"}
REGISTER = {"또한": r"또한", "~적인": r"적인", "할 수 있": r"할수있", "~고 있": r"고있",
            "에 대한": r"에대한", "복수 들": r"들[을이에은의과]"}
# 기출 최근 지문의 3% 이하에만 나오는데 v8/v8.1 생성 지문에는 17~33% 나온 상투구·당위형 결말.
# 지문 단독 블라인드 판정에서 판정자가 생성물의 결정적 근거로 인용한 표현들이다(2026-12-20).
CLICHES = {"~할 필요가 있다": r"필요가있다", "고려되어야": r"고려되어야", "~로 꼽힌다": r"꼽히|꼽힌",
           "활발하게": r"활발하게", "알려져 있다": r"알려져있", "곧장": r"곧장", "핵심은": r"핵심은",
           "주목할 만하다": r"주목할만", "흥미로운 점": r"흥미로운점", "바람직하다": r"바람직하"}
# 열린 결말: 기출 211지문 중 0~1지문에만 나오고 생성 55지문 중 7~15%에 나오는 '과제 제시형' 표현.
OPEN_END = {"시험대": r"시험대", "남은 문제/쟁점/과제": r"남[은는](문제|쟁점|과제)", "물음으로 남는다": r"물음[으이]로|물음을남",
            "열어 둔다/열려 있다": r"열어두|열려있", "시금석": r"시금석"}

# 지문 분포 습관: 기출 201지문(2027 제외)의 1000자당 빈도 분포에서 벗어나는 표지. 상한은 95백분위, 하한은 5백분위다.
# v9 생성 지문은 '~며,'가 1000자당 3.05회로 기출(0.81, 2027은 1.38)의 2~4배였다. v8.1에서 짧은 문장을 연결어미로
# 묶으라고 한 지시가 '~며,'로 몰렸다. 벗어난 표지 1개 이하면 통과한다. 기출 201지문 중 188지문(94%)과 2027 기출 10지문
# 전부가 통과한다.
HABIT_BOUNDS = {"~며,": (r"며,", "max", 2.44), "~않는다.": (r"않는다\.", "max", 0.73),
                "작은따옴표": (r"['‘’]", "max", 19.37), "은/는": (r"[은는]", "max", 52.22),
                "그러나": (r"그러나", "max", 1.76), "~해(연결)": (r"[가-힣]해[서,]|[가-힣]해[가-힣]", "min", 2.05),
                "~의": (r"의", "min", 12.71)}

# 선지 문체(세트 15개 기준). 기출 선지 2,099개(17개년)와 생성 선지 780개를 비교해 고른 표지.
# 생성 표지: 생성 선지 비율이 기출의 3~14배인 말투. '~에 따르면' 6.8% 대 0.5%, '~본다.' 6.7% 대 2.1% 등.
OPT_GEN_MARKERS = {"~에 따르면": r"에따르면", "~본다.": r"본다\.$", "곧": r"(^|[^가-힣])곧", "무관하게": r"무관하게",
                   "직접": r"직접", "~만으로": r"만으로", "그대로": r"그대로", "쪽": r"쪽", "셈": r"셈", "숙제": r"숙제",
                   "남는다": r"남는다", "걸리다": r"걸[리린릴려]"}
# 기출 표지: 기출 선지 비율이 생성의 2~20배인 문어체. '~적인' 12.1% 대 4.4%, '~을 위해' 3.4% 대 0.5% 등.
OPT_REAL_MARKERS = {"~적인/~적으로": r"적[인으]", "~을 위해": r"위해", "때문": r"때문", "~할 수 있": r"할수있", "및": r"및",
                    "~로 인해": r"인해", "따옴표 인용": r"['‘’“”]", "~는 것은 아니다": r"것은아니다"}
# 통과 기준은 생성 표지 수만 본다. 기출 132세트 중 121세트(92%), 2027 기출 10세트 전부가 통과하고, 생성 40세트 중 22세트가
# 걸린다. 기출 표지는 최근 기출(2027 세트 평균 2.3개, 절반이 0개)에서 드물어 개정 방향으로만 쓴다.
OPT_THRESHOLDS = {"opt_gen_markers": ("max", 2)}
THRESHOLDS = {"sent_len": ("min", 46.0), "claudeisms": ("max", 2.5), "register": ("min", 4.0), "cliches": ("max", 1),
              "habits": ("max", 1), "open_end": ("max", 0), "marker_disorder": ("max", 0)}


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


def marker_disorder(passage: str) -> int:
    """㉠㉡… 표지가 나오는 순서와 다르거나 본문에서 다시 쓰였는지. 기출 60지문(표지 사용 22)에는 둘 다 없다."""
    marks = re.findall("[㉠-㉭]", passage)
    return int(marks != [chr(ord("㉠") + i) for i in range(len(marks))])


def style_metrics(passage: str) -> dict:
    t = norm(passage)
    n = max(1, len(t))
    sents = [s for s in re.split(r"(?<=다)\.", t) if len(s) > 3]
    counts_c = {k: len(re.findall(p, t)) for k, p in CLAUDEISMS.items()}
    counts_r = {k: len(re.findall(p, t)) for k, p in REGISTER.items()}
    counts_x = {k: len(re.findall(p, t)) for k, p in CLICHES.items()}
    habit_rates = {k: round(len(re.findall(p, t)) / n * 1000, 2) for k, (p, _, _) in HABIT_BOUNDS.items()}
    habit_out = {k: habit_rates[k] for k, (_, kind, b) in HABIT_BOUNDS.items()
                 if (kind == "max" and habit_rates[k] > b) or (kind == "min" and habit_rates[k] < b)}
    return {
        "chars": len(t),
        "sentences": len(sents),
        "sent_len": round(len(t) / max(1, len(sents)), 1),
        "claudeisms": round(sum(counts_c.values()) / n * 1000, 2),
        "register": round(sum(counts_r.values()) / n * 1000, 2),
        "claudeism_counts": counts_c,
        "register_counts": counts_r,
        "cliches": sum(counts_x.values()),
        "cliche_counts": {k: v for k, v in counts_x.items() if v},
        "marker_disorder": marker_disorder(passage),
        "open_end": sum(len(re.findall(p, t)) for p in OPEN_END.values()),
        "open_end_hits": [k for k, p in OPEN_END.items() if re.search(p, t)],
        "habits": len(habit_out),
        "habit_out": habit_out,
    }


def option_metrics(choices: list[str]) -> dict:
    opts = [norm(c) for c in choices]
    gen_hits = {k: [i + 1 for i, o in enumerate(opts) if re.search(p, o)] for k, p in OPT_GEN_MARKERS.items()}
    real_counts = {k: sum(bool(re.search(p, o)) for o in opts) for k, p in OPT_REAL_MARKERS.items()}
    flagged = sorted({i for v in gen_hits.values() for i in v})
    return {
        "n_options": len(opts),
        "opt_gen_markers": len(flagged),
        "opt_real_markers": sum(real_counts.values()),
        "opt_gen_hits": {k: v for k, v in gen_hits.items() if v},
        "opt_real_counts": {k: v for k, v in real_counts.items() if v},
    }


def evaluate(m: dict, thresholds: dict = THRESHOLDS) -> list[str]:
    fails = []
    for k, (kind, v) in thresholds.items():
        if (kind == "min" and m[k] < v) or (kind == "max" and m[k] > v):
            fails.append(f"{k}={m[k]} ({'≥' if kind == 'min' else '≤'}{v})")
    return fails


def advice(m: dict) -> list[str]:
    out = []
    if m["sent_len"] < THRESHOLDS["sent_len"][1]:
        out.append(f"문장 {m['sentences']}개 평균 {m['sent_len']}자: 짧은 문장 두셋을 묶어 평균 55~60자로 늘린다. 연결어미는 "
                   "-고, -는데, -어/-여, -하여, -지만, -므로, -나를 고루 쓰고 '-며,'는 지문 전체에 3회 이하로 둔다. "
                   "문장 수는 지문 1,550자 기준 26~30개.")
    if m["claudeisms"] > THRESHOLDS["claudeisms"][1]:
        top = {k: v for k, v in m["claudeism_counts"].items() if v}
        out.append(f"생성 문체 표지 {top}: '~는다.'는 '~한다/~이다'나 '~하고 있다'로, '~라고 본다'는 '~라고 주장한다/~로 이해한다/"
                   "~라는 입장이다'로, '다만'은 '그러나/물론 ~지만'으로, 'A가 아니라 B'는 대부분 평서로 바꾼다. 각각 지문당 1회 이하.")
    if m["register"] < THRESHOLDS["register"][1]:
        out.append("기출 문어체 표지가 부족하다: '또한', '~적인', '~할 수 있다', '~하고 있다', '~에 대한', 복수 '~들'을 자연스럽게 "
                   "섞는다(1,550자에 합계 9~13회).")
    if m["cliches"] > THRESHOLDS["cliches"][1]:
        out.append(f"상투구·당위형 결말 {m['cliche_counts']}: 지우거나 구체적 진술로 바꾼다. 마지막 문단은 '~할 필요가 있다/"
                   "고려되어야 한다'로 정리하지 말고, 앞에서 세운 구분이나 결론을 확정하는 진술로 닫는다.")
    if m["marker_disorder"]:
        out.append("㉠㉡ 표지가 나오는 순서와 다르거나 본문에서 다시 쓰였다: 앞에서부터 한 번씩만 붙이고, 다시 가리킬 때는 말로 쓴다. "
                   "문항의 표지도 맞춘다.")
    if m["open_end"] > THRESHOLDS["open_end"][1]:
        out.append(f"과제 제시형 열린 결말 {m['open_end_hits']}: 기출 211지문에는 거의 없다. '~의 시험대가 된다', "
                   "'남은 문제다', '물음으로 남는다'를 지우고, 지문의 논지(대비·조건·평가)를 확정하는 문장으로 끝낸다.")
    if m["habits"] > THRESHOLDS["habits"][1]:
        tips = {"~며,": "'-며,'를 '-고', '-는데', '-어/-여', '-하여', '-지만'으로 나누어 바꾼다(지문 전체 3회 이하)",
                "~않는다.": "'~않는다.'로 끝나는 문장을 '~없다/~아니다/~하지 못한다'나 긍정 서술로 바꾼다(지문당 1회 이하)",
                "작은따옴표": "개념어 작은따옴표 인용을 처음 나올 때 한 번으로 줄인다",
                "은/는": "주제 조사 '은/는'을 줄이고 '이/가', '을/를', '의' 구문으로 바꾼다",
                "그러나": "'그러나'를 '하지만', '반면', '이와 달리', '-지만'으로 나누어 쓴다",
                "~해(연결)": "'-하여/-해서/-해' 연결을 늘린다(예: '~을 이용해', '~을 분석해')",
                "~의": "관형격 '의'로 명사구를 묶는 기출식 표현을 늘린다(예: '~이 ~하는 방식' → '~의 ~ 방식')"}
        out.append("기출 분포에서 벗어난 습관 " + str(m["habit_out"]) + " (1000자당): "
                   + "; ".join(tips[k] for k in m["habit_out"]) + ". 뜻과 문장 대응은 그대로 둔다.")
    return out


def option_advice(m: dict) -> list[str]:
    out = []
    if m["opt_gen_markers"] > OPT_THRESHOLDS["opt_gen_markers"][1]:
        out.append(f"선지 생성 말투 {m['opt_gen_hits']} (선지 번호는 세트 전체 1~15 순번): '~에 따르면'으로 시작하지 말고 "
                   "'윗글의 ~은 ~한다'처럼 주어를 바로 세운다. '~본다'는 '~한다/~로 이해한다/~라는 입장이다'로 바꾸고, "
                   "'곧/직접/그대로/쪽/걸리다/빠지다/남는다/숙제' 같은 구어는 '즉/전적으로/측면/충족하지 못하다/"
                   "해결되지 않는다' 같은 문어로 바꾼다. 세트 전체에서 2개 이하.")
    if out and m["opt_real_markers"] < 2:
        out.append("기출 선지 문어체 표지가 부족하다: '~적인', '~을 위해', '~때문에', '~할 수 있다', '~로 인해', '및', "
                   "지문 용어의 작은따옴표 인용, '~는 것은 아니다'를 고쳐 쓰는 선지에 자연스럽게 섞는다. "
                   "선지 뜻은 바꾸지 않는다.")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("--json", action="store_true", help="지표를 JSON으로 출력")
    ap.add_argument("--passage-only", action="store_true", help="선지 문체 검사를 건너뛴다(지문만 쓴 단계)")
    a = ap.parse_args(argv)
    passage = parse_mc_markdown(a.file)["passage"]
    if not passage:
        print("style-profile ERROR: 본문을 찾지 못함", file=sys.stderr)
        return 2
    m = style_metrics(passage)
    fails = evaluate(m)
    line = " ".join(f"{k}={m[k]}" for k in THRESHOLDS)
    tips = advice(m)
    choices = [c for q in parse_mc_markdown(a.file)["questions"] for c in q["choices"]]
    if choices and not a.passage_only:
        om = option_metrics(choices)
        fails += evaluate(om, OPT_THRESHOLDS)
        m.update(om)
        line += " " + " ".join(f"{k}={om[k]}" for k in OPT_THRESHOLDS)
        tips += option_advice(om)
    if a.json:
        print(json.dumps({**m, "fails": fails}, ensure_ascii=False))
    if fails:
        print(f"style-profile FAIL {line}", file=sys.stderr)
        for s in tips:
            print(f"  - {s}", file=sys.stderr)
        return 1
    if not a.json:
        print(f"style-profile PASS {line}")
        if m["habit_out"]:
            print(f"  ! 통과선 안이지만 기출 분포를 벗어난 습관 {m['habit_out']}: 고칠 수 있으면 고친다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
