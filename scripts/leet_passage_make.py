#!/usr/bin/env python3
"""실제 원문 1편으로 언어이해 지문 1편을 만든다(v10, pair8에서 확증한 절차).

초고 3편 → 지문 단독 판정 3회씩으로 최고 초고 선택 → 60점 미만이면 원문 교체 요청(exit 3)
→ 원문 대조 감사 → 틀린 문장만 수정(최대 3회) → 통과본 저장. 중간 결과는 --work에 남아 다시 실행하면 이어서 한다.

exit 0 통과 / 1 감사 미통과(원문 교체) / 2 입력·호출 오류 / 3 초고가 모두 60점 미만(원문 교체)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leet_source_audit as audit  # noqa: E402
from leet_option_profile import LITE_CWD, extract_obj, run_coder  # noqa: E402

SKILL = Path.home() / ".claude/commands/generate-leet.md"
_REPO_SKILL = Path(__file__).resolve().parents[1] / "tools/leet/claude_commands/generate-leet.md"
if _REPO_SKILL.exists() and not (SKILL.exists() and "3. **발췌·변형 연산표**" in SKILL.read_text(encoding="utf-8")):
    SKILL = _REPO_SKILL  # 받은 컴퓨터의 스킬 파일이 옛 판이면 레포 사본을 쓴다
REF = Path.home() / ".claude/skills/leet-verbal-generate/references/official_2027"
EXEMPLAR = {"law": "V1-3_law.md", "society": "V4-6_society.md", "humanities": "V13-15_humanities.md",
            "science": "V10-12_science.md", "art": "V22-24_art.md"}
GATE, DRAFTS, VOTES, FIXES = 60, 3, 3, 3
JUDGE = '''아래 글은 LEET 언어이해 지문이다(문항은 뺐다). 실제 LEET 기출 지문일 수도 있고 AI가 만든 연습 지문일 수도 있다. 섞여 있다.
지문만 보고 판단해서 JSON 하나만 출력하라:
{"p_real": 0~100 정수, "cues": [{"quote": "판단에 가장 결정적이었던 지문 속 구절(20자 이내 그대로 인용)", "why": "그 구절이 왜 실제/생성 쪽 근거인지 한 줄"} 3개], "summary": "한 줄"}

'''
FIX = '''아래 지문에서 원문과 어긋난다고 지적된 문장만 고친다. 고친 문장은 원문의 뜻과 맞아야 하고, 문체와 길이는 원래 문장에 맞추며 앞뒤 문장과 자연스럽게 이어져야 한다. 다른 문장은 건드리지 않는다.

[지문]
%s

[지적]
%s

JSON 하나로만 답한다: {"edits":[{"old":"지문에 있는 문장 전체를 그대로","new":"고친 문장"}]}'''


class CallError(RuntimeError):
    pass


def rules(skill: str) -> str:
    def cut(a: str, b: str) -> str:
        i = skill.index(a)
        return skill[i:skill.index(b, i)]
    return cut("3. **발췌·변형 연산표**", "5. 파일 frontmatter") + "\n" + cut("#### 지문 규격", "#### 문항 규격")


def apply_edits(text: str, edits: list[dict]) -> str:
    """지적된 문장만 바꾼다. 지문에 정확히 한 번 나오지 않는 문장이면 거부한다."""
    for e in edits:
        old, new = e.get("old") or "", (e.get("new") or "").strip()
        if not new or text.count(old) != 1:
            raise ValueError(f"바꿀 문장을 특정할 수 없음: {old[:30]!r}")
        text = text.replace(old, new)
    return text


def ask(path: Path, prompt: str, model: str, ok) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    for _ in range(3):
        x = extract_obj(run_coder(prompt, model, lite=True))
        try:
            if x and ok(x):
                path.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
                return x
        except (ValueError, TypeError, KeyError):
            pass
    raise CallError(f"모델 호출 실패: {path.name}")


def draft(i: int, source: str, field: str, model: str, work: Path) -> str:
    out = work / f"draft{i}.txt"
    if out.exists():
        return out.read_text(encoding="utf-8")
    ex = re.split(r"\n(?:#+ *)?(?:\*\*)?(?:문항|문제|1\.|Q1)", (REF / EXEMPLAR[field]).read_text(encoding="utf-8"))[0][:4500]
    prompt = f'''너는 LEET 언어이해 출제위원이다. 아래 실제 원문을 발췌·재구성해 기출과 같은 지문 한 편을 쓴다. 문항은 쓰지 않는다. 파일을 만들거나 도구를 쓰지 말고 답변으로만 낸다.

[작성 규칙]
{rules(SKILL.read_text(encoding="utf-8"))}

[같은 분야 2027 기출 예시: 서술 밀도와 문체만 참고하고 내용·문장은 가져오지 않는다]
{ex}

[원문]
{source[:90000]}

먼저 '지문 문단 n ← 원문 위치' 대응표를 짧게 적고, 이어서 완성된 지문만 <passage>와 </passage> 사이에 적는다. 지문은 공백 제외 1,400~1,600자다.'''
    for _ in range(3):
        m = re.findall(r"<passage>(.*?)</passage>", run_coder(prompt, model), re.S)
        if m and len(re.sub(r"\s", "", m[-1])) > 900:
            out.write_text(m[-1].strip(), encoding="utf-8")
            return m[-1].strip()
    raise CallError(f"초고 {i} 생성 실패")


def score(name: str, text: str, model: str, work: Path) -> float:
    ok = lambda x: 0 <= float(x["p_real"]) <= 100  # noqa: E731
    return statistics.mean(float(ask(work / f"{name}_v{j}.json", JUDGE + text, model, ok)["p_real"]) for j in range(VOTES))


def repair(text: str, source: str, model: str, work: Path) -> tuple[str, bool]:
    for i in range(FIXES + 1):
        x = ask(work / f"audit{i}.json", audit.AUDIT_PROMPT + "\n[원문]\n" + source[:audit.MAX_SOURCE_CHARS] + "\n\n[지문]\n" + text,
                model, lambda y: "counts" in y)
        if not audit.evaluate(x):
            return text, True
        bad = [p for p in x.get("problems") or [] if p.get("type") in ("distorted", "unsupported")]
        if i == FIXES or not bad:
            return text, False
        notes = "\n".join(f"- {p.get('sentence')} → {p.get('why')}" for p in bad)
        y = ask(work / f"fix{i}.json", FIX % (text, notes), model, lambda z: z.get("edits") and apply_edits(text, z["edits"]))
        text = apply_edits(text, y["edits"])
    return text, False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--field", choices=sorted(EXEMPLAR), required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, help="중간 결과 폴더(기본: ~/.cache/leet_make/<출력 파일 이름>)")
    ap.add_argument("--model", default=os.environ.get("LEET_PROFILE_MODEL", "claude-opus-5-5"))
    a = ap.parse_args(argv)
    if not a.source.exists():
        print("passage-make ERROR: 원문 파일 없음", file=sys.stderr)
        return 2
    raw = a.source.read_text(encoding="utf-8")
    m = re.search(r"\n#+ [^\n]*(연산표|대응표)", raw)  # 원문 파일 끝의 작업 기록은 원문이 아니다
    source, out = (raw[:m.start()] if m else raw), a.out.resolve()
    if len(source) < 5000:
        print(f"passage-make ERROR: 원문이 너무 짧음({len(source)}자)", file=sys.stderr)
        return 2
    work = (a.work or Path.home() / ".cache/leet_make" / out.stem).resolve()
    work.mkdir(parents=True, exist_ok=True)
    mark = work / "source.txt"
    if mark.exists() and mark.read_text(encoding="utf-8") != source:
        print(f"passage-make ERROR: {work}에 다른 원문의 중간 결과가 있다. --work를 바꾼다", file=sys.stderr)
        return 2
    mark.write_text(source, encoding="utf-8")
    LITE_CWD.mkdir(parents=True, exist_ok=True)
    os.chdir(LITE_CWD)  # 확증 실험과 같이 프로젝트 설정이 섞이지 않는 곳에서 쓴다
    try:
        with ThreadPoolExecutor(DRAFTS) as ex:
            texts = list(ex.map(lambda i: draft(i, source, a.field, a.model, work), range(DRAFTS)))
            scores = list(ex.map(lambda i: score(f"draft{i}", texts[i], a.model, work), range(DRAFTS)))
        best = max(range(DRAFTS), key=scores.__getitem__)
        line = "초고 " + "/".join(f"{s:.0f}" for s in scores)
        if scores[best] < GATE:
            print(f"passage-make 원문 교체: {line} (모두 {GATE}점 미만)", file=sys.stderr)
            return 3
        text, ok = repair(texts[best], source, a.model, work)
    except CallError as e:
        print(f"passage-make ERROR: {e}", file=sys.stderr)
        return 2
    if not ok:
        print(f"passage-make 원문 교체: {line}, 원문 대조 감사 미통과", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    print(f"passage-make PASS {line} 선택={best + 1} 글자={len(re.sub(r'\s', '', text))} → {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
