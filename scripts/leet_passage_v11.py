#!/usr/bin/env python3
"""실제 논문 1편으로 언어이해 지문 1편을 만든다(v11 후보, pair15~17에서 시험한 절차).

외국어 논문이면 한국어 학술문으로 번역 → 논문 문장을 살린 초고 3편 → 단독 판정으로 순위 → 설명 없이 쓴 개념과 뒤바뀐 순서만 수정
→ 원문과 모순되는지 검사 → 출제위원 검토. 떨어지면 다음 순위 초고로, 그래도 안 되면 같은 논문에서 쟁점을 바꿔 초고 3편을 다시 쓴다(pair25).
마지막에 기출 한 편의 글 통계(문단 길이, 문장 길이, 연결어 횟수)를 무작위로 짝지어 겉모양을 맞추고 원문 대조와 검토를 다시 한다(pair28).
중간 결과는 --work에 남아 이어서 한다.

exit 0 통과 / 1 검사 미통과(원문 교체) / 2 입력·호출 오류 / 3 초고가 모두 84점 미만(원문 교체)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leet_passage_make as v10  # noqa: E402
from leet_option_profile import extract_obj, run_coder  # noqa: E402

GATE, DRAFTS, TRIES = 84, 3, 2  # 84점 미만은 처음 보는 15편에서 82.5% 들켰다(pair22). 새 논문 확인 전 후보값
MAX_DEFECTS, MIN_ITEMS = 9, 18  # 진짜 기출 36편 중 32편이 통과하는 선
DEFECTS = ("undefined", "order", "dangling", "gap", "attribution", "redundant")
ITEMS = ("infer", "contrast", "apply")
FIXABLE = ("undefined", "order")  # 진짜 기출보다 확실히 많았던 결함만 고친다
TRANSLATE = '''[번역 작업]
위 외국어 논문에서 LEET 언어이해 지문의 바탕이 될 대목을 골라 한국어로 옮긴다.
- 쟁점 하나를 두고 문제 제기, 핵심 개념의 정의, 논증, 반론이나 맞서는 견해가 모두 들어가도록 이어진 문단들을 고른다. 떨어져 있어도 된다.
- 고른 문단은 요약하지 않고 문장마다 충실히 옮긴다. 한정과 유보, 주장의 주체를 그대로 둔다.
- 한국어로 처음부터 쓰인 인문·사회·자연과학 학술지 논문의 문체로 옮긴다. 원문의 어순과 구문을 따라가지 말고, 이유·조건·양보·대조를 이음씨끝과 관형절로 엮은 자연스러운 긴 문장을 쓴다. 전문어는 국내 학계에서 쓰는 역어를 쓴다.
- 각주, 인용 표시, 절 번호는 뺀다.
공백 제외 5,000~8,000자로 옮긴다. 번역문만 <tr>과 </tr> 사이에 적는다.'''
EXCERPT = '''

[이번 작성에서 가장 우선하는 규칙: 발췌와 연결]
이 지문은 새로 쓰는 글이 아니라 원문을 발췌해 다듬은 글이다. 앞의 규칙과 부딪치면 이 규칙을 따른다.
1. 쟁점 하나를 따라 원문에서 쓸 문장을 고른다. 지문 문장의 대부분은 원문 문장에서 온다.
2. 고른 문장은 저자의 문장 뼈대와 어휘를 살린다. 허용하는 손질은 각주·인용 표시 삭제, 곁가지 절 잘라 내기, 이웃한 두세 문장을 한 문장으로 합치기, 지시어를 명사로 되돌리기, 전문어에 짧은 풀이 붙이기, 문체를 '-다'로 맞추기다. 뜻이 통하는데도 쉬운 말로 바꿔 쓰거나 짧게 끊지 않는다.
3. 새로 쓰는 문장은 떨어진 대목을 잇는 데 꼭 필요한 것과 도입의 문제 제기로 한정한다. 앞 내용을 정리하거나 다음을 예고하는 문장은 넣지 않는다.
4. 논문의 말버릇(본고는, 필자는, 앞 장에서, 살펴보았다)은 지우고 처음 읽는 사람에게도 뜻이 통하게 한다.'''
POLISH = '''위 원문으로 만든 LEET 지문에서, 배경지식 없는 수험생이 걸리는 곳만 고친다.

[고칠 곳]
%s

방법:
- undefined: 그 개념이 처음 나오는 문장에 원문에 있는 뜻을 짧은 절로 풀어 넣거나, 바로 뒤에 한 문장을 더한다. 논의에 꼭 필요하지 않은 용어라면 쉬운 명사로 바꾸거나 그 구절을 뺀다.
- order: 나중에야 설명되는 내용을 앞으로 옮기거나, 앞에서 언급한 말을 그 자리에서 뜻이 통하게 고친다.
- 걸린다고 한 곳이 실제로는 지문 안에서 이미 풀려 있으면 고치지 않는다.
- 고치는 문장도 저자의 학술 문체를 지킨다. 쉬운 말투로 늘어놓거나 '즉', '다시 말해'를 거듭하지 않는다. 다른 문장은 건드리지 않는다. 전체 길이는 150자 넘게 늘리지 않는다.
JSON만 낸다: {"edits":[{"old":"지문의 문장 그대로(한 문장 이상)","new":"바꾼 글. 지울 때는 빈 문자열"}]}

[지문]
%s'''
AUDIT = '''위 원문을 바탕으로 이론을 설명한 지문이다. 지문은 요약이 아니므로 원문에 없는 풀이와 가상의 경우는 문제가 아니다. 다음만 찾는다.
contradict: 원문의 이론과 어긋나는 설명이나 잘못된 추론. attribution: 주장의 주체가 틀림. fabricated: 실제인 것처럼 쓴 연구 결과·사건·수치·인물의 말이 원문에 없음. overclaim: 원문이 단 한정을 없애 뜻이 달라짐. broken: 글 안에서 앞뒤가 맞지 않거나 문법이 틀림.
각 문제에 그 문장을 그대로 옮기고, 그 문장만 바꾸는 고친 문장을 준다. 문제가 없으면 빈 배열이다.
JSON만 낸다: {"problems":[{"type":"","sentence":"지문의 문장 그대로","why":"","fixed":"고친 문장"}]}

[지문]
'''
REVIEW = '''너는 LEET 언어이해 출제 검토위원이다. 아래 지문을 배경지식 없는 수험생이 처음부터 차례로 읽는다고 보고 검토한다. 칭찬이나 총평은 하지 않는다. 읽는 데 실제로 걸리는 것만 센다. 취향이나 문체는 결함이 아니다.

결함 (해당 구절을 지문 그대로 짧게 옮긴다. 없으면 빈 배열):
- undefined: 뜻을 모르면 논의를 따라갈 수 없는 개념을 끝까지 풀어 주지 않음
- order: 뒤에 가서야 설명되는 내용을 이미 안다고 놓고 앞에서 논증에 씀
- dangling: 꺼내 놓고 이후 논의에 쓰지도, 답하지도 않은 논점
- gap: 전제에서 결론으로 가는 데 꼭 필요한 단계가 빠짐
- attribution: 누구의 주장인지 가릴 수 없음
- redundant: 새 내용 없이 앞의 말을 되풀이함

문항성 (0~10, 지문에 있는 정보만으로 정답이 하나로 정해지는 문항을 낼 수 있는 정도):
- infer: 둘 이상의 문장을 엮어야 풀리는 추론 문항
- contrast: 서로 다른 입장이나 개념이 같은 경우를 다르게 판단하는지 묻는 문항
- apply: 지문의 원리를 새 상황(<보기>)에 적용하는 문항

JSON만 낸다: {"undefined":[],"order":[],"dangling":[],"gap":[],"attribution":[],"redundant":[],"infer":0,"contrast":0,"apply":0,"weakest":"출제에 쓰려면 가장 먼저 고칠 곳 한 문장"}

[지문]
'''


def size(text: str) -> int:
    return len(re.sub(r"\s", "", text))


def is_korean(text: str) -> bool:
    return len(re.findall("[가-힣]", text)) > 0.5 * max(1, len(re.sub(r"[^가-힣A-Za-z0-9]", "", text)))


def text_call(path: Path, tag: str, low: int, prompt: str, model: str, **kw) -> str:
    if path.exists():
        return path.read_text(encoding="utf-8")
    for _ in range(3):
        m = re.findall(rf"<{tag}>(.*?)</{tag}>", run_coder(prompt, model, lite=True, **kw), re.S)
        if m and size(m[-1]) >= low:
            path.write_text(m[-1].strip(), encoding="utf-8")
            return m[-1].strip()
    raise v10.CallError(f"모델 호출 실패: {path.name}")


def json_call(path: Path, prompt: str, model: str, ok, **kw) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    for _ in range(3):
        x = extract_obj(run_coder(prompt, model, lite=True, **kw))
        try:
            if x and ok(x):
                path.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
                return x
        except (ValueError, TypeError, KeyError):
            pass
    raise v10.CallError(f"모델 호출 실패: {path.name}")


def draft_prompt(base: str, field: str) -> str:
    ex = re.split(r"\n(?:#+ *)?(?:\*\*)?(?:문항|문제|1\.|Q1)", (v10.REF / v10.EXEMPLAR[field]).read_text(encoding="utf-8"))[0][:4500]
    return f"""너는 LEET 언어이해 출제위원이다. 아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[작성 규칙]
{v10.rules(v10.SKILL.read_text(encoding="utf-8"))}

[같은 분야 2027 기출 예시: 서술 밀도와 문체만 참고하고 내용·문장은 가져오지 않는다]
{ex}

[원문]
{base[:90000]}

먼저 '지문 문단 n ← 원문 위치' 대응표를 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,350~1,500자다.{EXCERPT}"""


def apply_edits(text: str, edits: list[dict]) -> tuple[str, int]:
    """지문에 정확히 한 번 나오는 곳만 바꾼다. 특정할 수 없는 수정은 건너뛴다."""
    done = 0
    for e in edits:
        old, new = str(e.get("old") or "").strip(), str(e.get("new") or "").strip()
        if len(old) > 8 and old != new and text.count(old) == 1:
            text, done = text.replace(old, new), done + 1
    text = re.sub(r"[ \t]+\n", "\n", re.sub(r" {2,}", " ", re.sub(r"\n{3,}", "\n\n", text)))
    return text.strip(), done


def review(path: Path, text: str, model: str) -> dict:
    ok = lambda x: all(isinstance(x[k], list) for k in DEFECTS) and all(0 <= float(x[k]) <= 10 for k in ITEMS)  # noqa: E731
    return json_call(path, REVIEW + text, model, ok, once=True)


ISSUES = '''위 원문에서 LEET 언어이해 지문 한 편씩의 중심이 될 쟁점을 서로 다르게 셋 고른다. 아래 [앞 지문]이 다룬 쟁점은 피한다.
좋은 쟁점의 조건: 둘 이상의 견해나 설명이 맞서거나 한 견해가 반론을 받아 고쳐지고, 그 차이가 어떤 전제나 조건에서 생기는지 원문에 드러난다. 배경지식 없이 개념 두세 개만 정의하면 따라갈 수 있다. 필자가 자기 주장을 내세우는 대목보다 여러 견해를 견주어 살피는 대목이 낫다. 원문에 근거가 1,500자 분량의 지문을 채울 만큼 있어야 한다.
JSON만 낸다: {"issues":[{"issue":"한 문장","concepts":["개념"],"where":"원문의 어느 부분인지 한 문장"}]}

[앞 지문]
'''
RESTYLE = '''아래 LEET 언어이해 지문의 내용, 논증 순서, 용어, 사례는 그대로 두고 글의 겉모양만 목표에 맞게 고친다. 새 정보를 넣거나 빼지 않는다. 도구를 쓰지 않는다.

[목표]
- 문단 수 %d개, 문단 길이(공백 제외 글자 수)는 차례로 대략 %s. 논의가 갈리는 자리에서 나누되 길이가 고르지 않아도 된다.
- 문장 수 %d개 안팎, 문장 평균 %d자. 긴 문장은 나누고 짧은 문장은 잇는다. 길이는 들쭉날쭉하게 두어 가장 긴 문장은 %d자, 가장 짧은 문장은 %d자쯤 되게 한다.
- '이다.'로 끝나는 문장은 %d개, 괄호는 %d개 안팎이다. 넘치면 서술어를 바꾸거나 괄호 안의 말을 본문에 풀거나 뺀다.
- 표지어 횟수: %s. 많으면 다른 연결로 바꾸거나 없애고, 적으면 자연스러운 자리에만 쓴다.

[지문]
%s

고친 지문만 <passage>와 </passage> 사이에 적는다.'''
PROFILES = Path(__file__).resolve().with_name("leet_style_profiles.json")  # 2022~26 기출 27편의 숫자만 담았다(글은 없다)


def passes(x: dict) -> bool:
    return sum(len(x[k]) for k in DEFECTS) <= MAX_DEFECTS and sum(float(x[k]) for k in ITEMS) >= MIN_ITEMS


def polish(tag: str, text: str, shared: str, model: str, work: Path) -> str:
    start = size(text)
    for r in range(2):
        x = review(work / f"{tag}_rev{r}.json", text, model)
        bad = [f"- {k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k in FIXABLE for v in x[k]]
        if not bad:
            break
        y = json_call(work / f"{tag}_fix{r}.json", POLISH % ("\n".join(bad), text), model, lambda z: isinstance(z["edits"], list), shared=shared, effort="medium")
        new, done = apply_edits(text, y["edits"])
        if not done or size(new) > start + 200:
            break
        text = new
    return text


def check(tag: str, text: str, shared: str, model: str, work: Path) -> tuple[str, bool]:
    for r in range(3):
        bad = json_call(work / f"{tag}_audit{r}.json", AUDIT + text, model, lambda z: isinstance(z["problems"], list), shared=shared, effort="medium")["problems"]
        if not bad:
            return text, True
        if r < 2:
            text, _ = apply_edits(text, [{"old": p.get("sentence"), "new": p.get("fixed") or p.get("sentence")} for p in bad])
    return text, False


def settle(texts: list[str], prefix: str, shared: str, model: str, work: Path) -> tuple[int, str, str]:
    """초고들을 채점해 관문을 넘은 것부터 다듬고 검사한다. (exit 코드, 지문, 한 줄 기록)"""
    with ThreadPoolExecutor(DRAFTS) as ex:
        scores = list(ex.map(lambda i: v10.score(f"{prefix}draft{i}", texts[i], model, work), range(len(texts))))
    line = "초고 " + "/".join(f"{s:.0f}" for s in scores)
    order = [i for i in sorted(range(len(texts)), key=lambda i: -scores[i]) if scores[i] >= GATE][:TRIES]
    if not order:
        return 3, "", f"{line} (모두 {GATE}점 미만)"
    for i in order:
        tag = f"{prefix}d{i}"
        text, sound = check(tag, polish(tag, texts[i], shared, model, work), shared, model, work)
        if not sound:
            line += f" | {i + 1}번 원문 모순"
            continue
        x = review(work / f"{tag}_final.json", text, model)
        line += f" | {i + 1}번 결함 {sum(len(x[k]) for k in DEFECTS)} 문항성 {sum(float(x[k]) for k in ITEMS):.0f}"
        if passes(x):
            return 0, text, line
    return 1, "", line


def write_drafts(prompts: list[str], prefix: str, model: str, work: Path) -> list[str]:
    one = lambda i: text_call(work / f"{prefix}draft{i}.txt", "passage", 1100, prompts[i], model, effort="medium")  # noqa: E731
    first = one(0)  # 첫 초고가 저장한 캐시를 나머지가 읽는다
    with ThreadPoolExecutor(DRAFTS) as ex:
        return [first, *ex.map(one, range(1, len(prompts)))]


def restyle(text: str, shared: str, model: str, work: Path, seed: str) -> str:
    """기출 한 편의 글 통계를 짝지어 맞춘다. 두 짝 모두 검사에서 떨어지면 빈 문자열."""
    pairs = random.Random(seed).sample(json.loads(PROFILES.read_text(encoding="utf-8")), 2)
    for j, p in enumerate(pairs):
        r = size(text) / sum(p["paragraphs"])
        ask = RESTYLE % (len(p["paragraphs"]), ", ".join(str(round(n * r)) for n in p["paragraphs"]), round(p["sentences"] * r), p["mean"],
                         p["longest"], p["shortest"], round(p["ida"] * r), round(p["paren"] * r),
                         ", ".join(f"'{w}' {n}번" for w, n in p["words"].items()), text)
        new, sound = check(f"style{j}", text_call(work / f"style{j}.txt", "passage", 1100, ask, model, effort="medium"), shared, model, work)
        if sound and passes(review(work / f"style{j}_final.json", new, model)):
            return new
    return ""


def make(source: str, field: str, model: str, work: Path) -> tuple[int, str, str]:
    """(exit 코드, 지문, 한 줄 기록)"""
    work.mkdir(parents=True, exist_ok=True)  # 호출을 쓴 뒤 저장에 실패하지 않게 먼저 만든다
    shared = "[원문]\n" + source[:90000]
    short = len(source) < 15000  # 발췌본은 옮길 글이 짧아 고정 하한에 걸린다
    low = min(3500, int(len(source) * 0.25)) if short else 3500
    ask = TRANSLATE + ("\n원문이 짧으므로 위 분량에 맞추어 늘리지 말고, 논증에 쓰이는 대목을 빠짐없이 옮긴다." if short else "")
    base = source if is_korean(source) else text_call(work / "translation.txt", "tr", low, ask, model, shared=shared, effort="low")
    p = draft_prompt(base, field)
    texts = write_drafts([p] * DRAFTS, "", model, work)
    code, text, line = settle(texts, "", shared, model, work)
    if code:  # 같은 논문에서 쟁점을 바꿔 한 번 더 한다
        x = json_call(work / "issues.json", ISSUES + texts[0], model, lambda z: len(z["issues"]) >= DRAFTS and all(i.get("issue") for i in z["issues"]),
                      shared=shared, effort="medium")["issues"][:DRAFTS]
        notes = [f"\n\n[이번 지문의 쟁점]\n{i['issue']} (개념: {', '.join(i.get('concepts') or [])}. 원문 위치: {i.get('where', '')})\n"
                 "이 쟁점을 중심으로 필요한 대목만 고른다. 다른 쟁점은 끌어들이지 않는다." for i in x]
        code, text, more = settle(write_drafts([p + n for n in notes], "b_", model, work), "b_", shared, model, work)
        line += f" || 쟁점 바꿈 {more}"
    if code:
        return code, "", line
    styled = restyle(text, shared, model, work, seed=source[:2000])
    return (0, styled, line + " | 글 통계 맞춤") if styled else (1, "", line + " | 글 통계 맞춘 뒤 탈락")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--field", choices=sorted(v10.EXEMPLAR), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, help="중간 결과 폴더(기본: ~/.cache/leet_make11/<출력 파일 이름>)")
    ap.add_argument("--model", default=os.environ.get("LEET_PROFILE_MODEL", "claude-opus-5-5"))
    a = ap.parse_args(argv)
    if not a.source.exists():
        print("passage-v11 ERROR: 원문 파일 없음", file=sys.stderr)
        return 2
    raw = a.source.read_text(encoding="utf-8")
    m = re.search(r"\n#+ [^\n]*(연산표|대응표)", raw)  # 원문 파일 끝의 작업 기록은 원문이 아니다
    source = raw[:m.start()] if m else raw
    if len(source) < 5000:
        print(f"passage-v11 ERROR: 원문이 너무 짧음({len(source)}자)", file=sys.stderr)
        return 2
    work = (a.work or Path.home() / ".cache/leet_make11" / a.out.stem).resolve()
    work.mkdir(parents=True, exist_ok=True)
    mark = work / "source.txt"
    if mark.exists() and mark.read_text(encoding="utf-8") != source:
        print(f"passage-v11 ERROR: {work}에 다른 원문의 중간 결과가 있다. --work를 바꾼다", file=sys.stderr)
        return 2
    mark.write_text(source, encoding="utf-8")
    try:
        code, text, line = make(source, a.field, a.model, work)
    except v10.CallError as e:
        print(f"passage-v11 ERROR: {e}", file=sys.stderr)
        return 2
    if code:
        print(f"passage-v11 원문 교체: {line}", file=sys.stderr)
        return code
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(text + "\n", encoding="utf-8")
    print(f"passage-v11 PASS {line} 글자={size(text)} → {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
