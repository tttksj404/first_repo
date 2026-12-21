#!/usr/bin/env python3
"""LEET 언어이해 구조 게이트.

기출 60지문(2022~2027)의 분야별 구조 분포로 세트마다 구조를 배정하고(plan),
다 쓴 지문을 같은 어휘로 코딩해 배정과 맞는지 본다(check).

생성 지문은 분야와 상관없이 '통설 비판→평가 확정'으로 쏠렸다(통설비판·대안 37%, 입장주장 59%,
평가확정 결말 63%). 기출은 분야마다 전형이 다르다. 배정을 기출 분포에서 뽑으면 여러 세트에 걸쳐
분포가 기출을 따라간다.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from leet_blind_eval import parse_mc_markdown
from leet_option_profile import extract_obj, run_coder

PROFILE = Path(__file__).resolve().parent / "data" / "leet_structure_profile.json"
KEYS = ("macro", "opening", "ending", "author_voice")
VOICE_RANK = {"중립서술": 0, "평가개입": 1, "입장주장": 2}
SMOOTH = 2.0
MAX_ROLE_DIST = 0.45
HOLDOUT = "R2027"
# 종합정리 결말을 배정받은 생성 지문은 앞 내용을 반복 요약해 블라인드 판정에서 생성 근거로 꼽혔다(v9.6~9.8)
EXCLUDE_ENDINGS = ("종합정리",)  # 분야 표본이 5~15개라 전체 분포를 이만큼 섞는다

FIELD_ALIASES = {
    "법학": "법·정치", "정치학": "법·정치", "법": "법·정치", "정치": "법·정치",
    "경제학": "경제·사회", "사회학": "경제·사회", "경제": "경제·사회", "사회": "경제·사회",
    "역사": "역사", "한국사": "역사", "동양사": "역사", "서양사": "역사",
    "철학": "철학·윤리", "윤리학": "철학·윤리", "철학·윤리": "철학·윤리",
    "생명과학": "과학", "물리": "과학", "화학": "과학", "지구과학": "과학", "과학": "과학",
    "공학": "기술", "공학·기술": "기술", "기술": "기술",
    "예술": "예술·문학", "문학": "예술·문학", "예술·문학": "예술·문학", "국어학": "예술·문학",
}

DESC = {
    "macro": {
        "견해대립·평가": "둘 이상 견해를 나란히 세우고 비교한다",
        "통설비판·대안": "통념·선행설을 제시하고 비판한 뒤 대안을 낸다",
        "개념원리→적용": "개념·원리를 설명하고 사례·영역에 적용한다",
        "메커니즘설명": "현상의 작동 과정·인과를 단계별로 설명한다(입장 대립 없이)",
        "역사전개·변천": "제도·사상의 시간적 전개를 따라간다",
        "법리·제도분석": "법리·제도의 요건과 효과, 해석 쟁점을 분석한다",
        "문제→해결모색": "문제를 세우고 해결 방안들을 검토한다",
        "사상가논지재구성": "한 사상가의 논지를 개념부터 결론까지 재구성한다",
        "작품·텍스트해석": "작품·텍스트를 해석 틀로 읽는다",
    },
    "ending": {
        "평가확정": "앞의 논의를 평가해 결론을 확정한다",
        "종합정리": "앞의 내용을 정리한다(요약 경구는 금지)",
        "함의·적용": "논의의 함의나 다른 사례에 대한 적용으로 끝낸다",
        "새견해제시": "마지막 문단에서 다른 견해나 확장된 관점을 소개하며 끝낸다",
        "사례·세부로끝": "구체 사례나 세부 설명으로 끝낸다(별도 정리 문장 없음)",
        "한계·남은문제": "한계를 지적하며 끝낸다(상투적 열린 결말 표현은 금지)",
    },
    "author_voice": {
        "중립서술": "서술자는 입장을 내지 않고 각 견해를 그 주장자에게 돌려 서술한다",
        "평가개입": "대체로 중립이지만 한두 곳에서 평가를 드러낸다",
        "입장주장": "서술자가 한 입장을 지지하며 논증한다",
    },
}

CODE_PROMPT = """너는 LEET 언어이해 지문의 논리 구조 분석가다. 아래 지문 하나의 구조를 정해진 어휘로 코딩한다. 출처를 추측하지 말고 구조만 기록한다.
JSON 하나만 출력:
{"field": "법학|정치학|경제학|사회학|역사|철학|윤리학|생명과학|물리·화학·지구과학|공학·기술|예술|문학·국어학|기타",
 "macro": "견해대립·평가|통설비판·대안|개념원리→적용|메커니즘설명|역사전개·변천|법리·제도분석|문제→해결모색|사상가논지재구성|작품·텍스트해석",
 "macro_secondary": "위 목록 중 하나 또는 null",
 "paragraph_roles": ["문단마다 하나: 화제도입|문제제기|통념·선행설|개념정의|견해A제시|견해B제시|견해C제시|견해비판|근거·논증|사례·예시|메커니즘·과정|비교·대조|역사적전개|반론|재반론|한계지적|종합·평가|함의·적용|심화·확장"],
 "n_positions": 지문에 등장하는 서로 다른 입장·이론 수(정수),
 "position_relation": "대립|보완|계승·발전|비판·대안|없음",
 "author_voice": "중립서술|평가개입|입장주장",
 "examples": 구체 사례·예시 개수(정수),
 "quant": 수치·수식 개수(정수),
 "opening": "화제제시|통념제시|문제제기|개념정의|사례제시|역사적배경|인물소개",
 "ending": "평가확정|종합정리|한계·남은문제|함의·적용|새견해제시|사례·세부로끝",
 "key_devices": ["개념쌍구분|조건·요건분석|반례|사고실험|비유|인과사슬|수식·계산|표·그래프참조|인용|사례비교|시간순 중 해당하는 것 모두"],
 "abstraction": 1~5 (5=매우 추상적),
 "inference_load": 1~5 (독자가 문단 사이를 스스로 이어야 하는 정도),
 "logic_chain": "핵심 논증 흐름을 화살표로 한 줄(40자 이내)"}

[지문]
"""


def field_group(field: str, profile: dict) -> str:
    f = (field or "").strip()
    if f in profile["dist"]:
        return f
    for k, g in FIELD_ALIASES.items():
        if k in f:
            return g
    return "_all"


def weights(profile: dict, group: str, key: str) -> dict[str, float]:
    allc = profile["dist"]["_all"][key]
    tot = sum(allc.values())
    gc = profile["dist"].get(group, {}).get(key, {})
    gn = sum(gc.values())
    return {v: (gc.get(v, 0) + SMOOTH * c / tot) / (gn + SMOOTH) for v, c in allc.items() if v}


def make_plan(field: str, seed: int, profile: dict | None = None) -> dict:
    """같은 분야 기출 한 편의 논리 골격을 통째로 고른다(v9.6).

    골격은 실제 기출이므로 여러 세트에 걸쳐 거시구조·결말·서술자 분포가 기출을 따라간다.
    골격에는 원문 텍스트가 없고 구조 코딩만 있다.
    """
    profile = profile or json.loads(PROFILE.read_text(encoding="utf-8"))
    g = field_group(field, profile)
    rng = random.Random(f"{seed}:{g}")
    # 2027 기출은 블라인드 판정의 비교군이라 골격으로 쓰지 않는다(판정 독립성)
    skel = [k for k in profile.get("skeletons", [])
            if not k["id"].startswith(HOLDOUT) and k.get("ending") not in EXCLUDE_ENDINGS]
    pool = [k for k in skel if k["group"] == g] or skel
    plan = {"field": field, "group": g, "seed": seed}
    if not pool:  # 골격이 없는 옛 프로파일
        for k in KEYS:
            w = weights(profile, g, k)
            plan[k] = rng.choices(list(w), weights=list(w.values()))[0]
        return plan
    sk = rng.choice(pool)
    plan.update({k: v for k, v in sk.items() if k != "group"})
    plan["skeleton_id"] = plan.pop("id")
    return plan


def plan_text(plan: dict) -> str:
    lines = [f"구조 배정 ({plan['group']}, 기출 골격 {plan.get('skeleton_id', '분포 추첨')}):"]
    for k, label in (("macro", "거시구조"), ("opening", "도입"), ("ending", "결말"), ("author_voice", "서술자")):
        v = plan[k]
        lines.append(f"- {label}: {v}" + (f" — {DESC[k][v]}" if k in DESC and v in DESC[k] else ""))
    if plan.get("paragraph_roles"):
        roles = plan["paragraph_roles"]
        lines.append(f"- 문단 골격({len(roles)}문단): " + " → ".join(f"{i + 1}.{r}" for i, r in enumerate(roles)))
        lines.append(f"- 입장·이론 수: {plan.get('n_positions')}개")
        lines.append(f"- 구체 사례·예시: {plan.get('examples')}개, 수치·수식: {plan.get('quant')}개 이하")
        lines.append(f"- 핵심 장치: {', '.join(plan.get('key_devices') or []) or '없음'}")
        lines.append(f"- 추상도 {plan.get('abstraction')}/5, 문단 사이 추론 부담 {plan.get('inference_load')}/5")
    return "\n".join(lines)


def compare(plan: dict, coded: dict) -> list[str]:
    fails = []
    if plan["macro"] not in (coded.get("macro"), coded.get("macro_secondary")):
        fails.append(f"macro: 배정 {plan['macro']} / 실제 {coded.get('macro')}")
    if coded.get("ending") != plan["ending"]:
        fails.append(f"ending: 배정 {plan['ending']} / 실제 {coded.get('ending')}")
    pv, cv = VOICE_RANK.get(plan["author_voice"], 0), VOICE_RANK.get(coded.get("author_voice"), 0)
    if cv > pv:
        fails.append(f"author_voice: 배정 {plan['author_voice']} / 실제 {coded.get('author_voice')}")
    if plan.get("paragraph_roles") and coded.get("paragraph_roles"):
        d = role_distance(plan["paragraph_roles"], coded["paragraph_roles"])
        if d > MAX_ROLE_DIST:
            fails.append(f"문단 골격 거리 {d:.2f} (≤{MAX_ROLE_DIST}): 배정 {'>'.join(plan['paragraph_roles'])}"
                         f" / 실제 {'>'.join(coded['paragraph_roles'])}")
    for k, tol in (("n_positions", 1), ("examples", 1), ("inference_load", 1)):
        if plan.get(k) is not None and coded.get(k) is not None and abs(coded[k] - plan[k]) > tol:
            fails.append(f"{k}: 배정 {plan[k]} / 실제 {coded[k]} (±{tol})")
    if plan.get("quant") is not None and (coded.get("quant") or 0) > plan["quant"] + 2:
        fails.append(f"quant: 배정 {plan['quant']} / 실제 {coded.get('quant')} (≤배정+2)")
    return fails


def role_distance(a: list[str], b: list[str]) -> float:
    """문단 역할 순서의 정규화 편집 거리. 같은 지문을 다시 코딩하면 92%가 0.43 이하,
    서로 다른 기출 골격끼리는 95%가 0.57 이상이었다(기출 13지문 재코딩)."""
    m, n = len(a), len(b)
    if not m or not n:
        return 1.0
    d = list(range(n + 1))
    for i in range(1, m + 1):
        prev, d[0] = d[0], i
        for j in range(1, n + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (a[i - 1] != b[j - 1]))
            prev, d[j] = d[j], cur
    return d[n] / max(m, n)


def code_passage(passage: str, model: str) -> dict | None:
    for _ in range(2):
        d = extract_obj(run_coder(CODE_PROMPT + passage, model))
        if d and "macro" in d:
            return d
    return None


def plan_path(set_path: Path) -> Path:
    return Path(str(set_path) + ".structplan.json")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="분야와 Day 번호로 구조를 배정한다")
    p.add_argument("--field", required=True)
    p.add_argument("--day", type=int, required=True)
    p.add_argument("--save", type=Path, help="배정을 저장할 세트 파일 경로(<파일>.structplan.json)")
    c = sub.add_parser("check", help="지문을 코딩해 배정과 비교한다")
    c.add_argument("file", type=Path)
    c.add_argument("--model", default=os.environ.get("LEET_PROFILE_MODEL", "claude-opus-5-5"))
    a = ap.parse_args(argv)

    if a.cmd == "plan":
        plan = make_plan(a.field, a.day)
        if a.save:
            plan_path(a.save).write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        print(plan_text(plan))
        return 0

    pp = plan_path(a.file)
    if pp.exists():
        plan = json.loads(pp.read_text(encoding="utf-8"))
    else:
        m = re.search(r"Day(\d+)", a.file.name)
        fm = re.search(r"^field:\s*\"?([^\"\n]+)", a.file.read_text(encoding="utf-8"), re.MULTILINE)
        if not m:
            print("struct-gate ERROR: 배정 파일과 Day 번호가 없음", file=sys.stderr)
            return 2
        plan = make_plan(fm.group(1) if fm else "", int(m.group(1)))
    coded = code_passage(parse_mc_markdown(a.file)["passage"], a.model)
    if not coded:
        print("struct-gate ERROR: 코딩 호출 실패", file=sys.stderr)
        return 2
    fails = compare(plan, coded)
    Path(str(a.file) + ".struct.json").write_text(
        json.dumps({"plan": plan, "coded": coded, "fails": fails}, ensure_ascii=False, indent=1), encoding="utf-8")
    if fails:
        print("struct-gate FAIL " + " | ".join(fails), file=sys.stderr)
        print("  코딩 근거: " + str(coded.get("why", "")), file=sys.stderr)
        print(plan_text(plan), file=sys.stderr)
        return 1
    print(f"struct-gate PASS macro={coded.get('macro')} ending={coded.get('ending')} voice={coded.get('author_voice')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
