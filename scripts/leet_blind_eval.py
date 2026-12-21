#!/usr/bin/env python3
"""LEET 생성 문항 vs 실제 기출 블라인드 판정 하네스.

build : 실제 기출(JSON)과 생성 문항(@mc 마크다운)을 같은 중립 서식으로 섞어 items/*.txt + key.json 생성
judge : 각 문항을 외부 판정자(codex GPT, claude CLI)에게 보내 JSON 판정 수집
score : 출처 판별 정확도·AUC, 품질 항목 점수, 정답 일치율을 summary.json/summary.md로 저장

usage:
  leet_blind_eval.py build --real-verbal V.json --real-reasoning R.json \
      --verbal-sets 1-3,7-9 --reasoning-items 1,5 --gen a.md b.md --out DIR [--seed 7]
  leet_blind_eval.py judge --out DIR --judges codex,claude [--parallel 4]
  leet_blind_eval.py score --out DIR
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import random
import re
import subprocess
from pathlib import Path

CIRCLED = "①②③④⑤"
LETTER_TO_NUM = {c: i + 1 for i, c in enumerate("abcde")}
SCORE_KEYS = [
    "passage_quality",      # 제시문의 학술 밀도·논증 구조
    "question_validity",    # 발문·선지가 제시문 근거로 판정 가능한가
    "distractor_quality",   # 오답의 정교함(근거 일부 비틀기 vs 티 나는 과장)
    "reasoning_demand",     # 요구되는 추론 단계의 깊이
    "leet_likeness",        # 실제 LEET 수준과의 근접도
]


# ---------------------------------------------------------------- parsing
def strip_choice_marker(text: str) -> str:
    return re.sub(r"^\s*(?:[①-⑤]|[a-e]\))\s*", "", text).strip()


def parse_mc_markdown(path: Path) -> dict:
    """/generate-leet 출력(@mc 포맷)을 {passage, questions[]} 로 파싱."""
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL)
    passage = ""
    m = re.search(r"#\s*본문[^\n]*\n(.*?)\n---\s*\n", text, flags=re.DOTALL)
    if m:
        passage = m.group(1).strip()
    questions = []
    blocks = re.split(r"\n(?=@mc\s)", text)
    for block in blocks:
        if not block.lstrip().startswith("@mc"):
            continue
        lines = block.strip().splitlines()
        stem = re.sub(r"^@mc\s*\d+\)\s*", "", lines[0]).strip()
        body_lines, choices, answer = [], [], None
        for ln in lines[1:]:
            if re.match(r"^[a-e]\)\s", ln):
                choices.append(strip_choice_marker(ln))
            elif re.match(r"^=\s*[a-e]\b", ln.strip()):
                answer = LETTER_TO_NUM[ln.strip()[1:].strip()[0]]
            elif ln.strip().startswith(("**해설", "해설:", "> 해설")):
                break
            elif not choices:
                body_lines.append(ln)
        questions.append({
            "stem": stem,
            "body": re.sub(r"<\s*보\s*기\s*>", "<보 기>", "\n".join(body_lines).strip()),
            "choices": choices,
            "answer": answer,
        })
    return {"passage": passage, "questions": questions}


# ---------------------------------------------------------------- rendering
def render_choices(choices: list[str]) -> str:
    return "\n".join(f"{CIRCLED[i]} {strip_choice_marker(c)}" for i, c in enumerate(choices))


def render_verbal_set(paragraphs: list[str], questions: list[dict]) -> str:
    out = ["[지문]", "", "\n\n".join(p.strip() for p in paragraphs), ""]
    for i, q in enumerate(questions, 1):
        out.append(f"문항 {i}. {q['stem']}")
        if q.get("bogi"):
            out.append(f"<보 기>\n{q['bogi'].strip()}")
        if q.get("body"):
            out.append(q["body"].strip())
        out.append(render_choices(q["choices"]))
        out.append("")
    return "\n".join(out).strip() + "\n"


def render_reasoning_item(stem: str, body: str, bogi, choices: list[str]) -> str:
    out = [f"문항. {stem}", "", body.strip(), ""]
    if bogi:
        out.append("<보 기>")
        out.extend(bogi if isinstance(bogi, list) else [bogi])
        out.append("")
    out.append(render_choices(choices))
    return "\n".join(out).strip() + "\n"


def split_reasoning_body(q: dict) -> tuple[str, list[str] | None]:
    body = q.get("body", "")
    bogi = None
    m = re.search(r"<\s*보\s*기\s*>\s*\n(.*)$", body, flags=re.DOTALL)
    if m:
        bogi = [ln.strip() for ln in m.group(1).strip().splitlines() if ln.strip()]
        body = body[: m.start()].strip()
    return body, bogi


# ---------------------------------------------------------------- build
def cmd_build(a: argparse.Namespace) -> None:
    out = Path(a.out)
    (out / "items").mkdir(parents=True, exist_ok=True)
    pool = []
    if a.real_verbal:
        rv = json.loads(Path(a.real_verbal).read_text(encoding="utf-8"))
        wanted = set(a.verbal_sets.split(",")) if a.verbal_sets else set()
        for s in rv["sets"]:
            if s["range"] in wanted:
                qs = [{"stem": q["stem"], "bogi": q.get("bogi"), "choices": q["choices"]} for q in s["questions"]]
                pool.append({"kind": "verbal", "source": "real", "batch": "real", "origin": f"2027 V{s['range']}",
                             "text": render_verbal_set(s["paragraphs"], qs), "answers": None})
    if a.real_reasoning:
        rr = json.loads(Path(a.real_reasoning).read_text(encoding="utf-8"))
        wanted = {int(x) for x in a.reasoning_items.split(",")} if a.reasoning_items else set()
        for it in rr["items"]:
            if it["num"] in wanted:
                pool.append({"kind": "reasoning", "source": "real", "batch": "real", "origin": f"2027 R{it['num']}",
                             "text": render_reasoning_item(it["stem"], it["body"], it.get("bogi"), it["choices"]),
                             "answers": None})
    for g in a.gen or []:
        p = Path(g)
        parsed = parse_mc_markdown(p)
        if parsed["passage"]:
            pool.append({"kind": "verbal", "source": "gen", "batch": p.parent.name, "origin": p.name,
                         "text": render_verbal_set(re.split(r"\n\s*\n", parsed["passage"]), parsed["questions"]),
                         "answers": [q["answer"] for q in parsed["questions"]]})
        else:
            for i, q in enumerate(parsed["questions"], 1):
                body, bogi = split_reasoning_body(q)
                pool.append({"kind": "reasoning", "source": "gen", "batch": p.parent.name, "origin": f"{p.name}#{i}",
                             "text": render_reasoning_item(q["stem"], body, bogi, q["choices"]),
                             "answers": [q["answer"]]})
    rnd = random.Random(a.seed)
    rnd.shuffle(pool)
    key = {}
    for n, item in enumerate(pool, 1):
        iid = f"{item['kind'][0].upper()}{n:02d}"
        (out / "items" / f"{iid}.txt").write_text(item["text"], encoding="utf-8")
        key[iid] = {k: item[k] for k in ("kind", "source", "origin", "answers", "batch")}
    (out / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(pool)} items -> {out}")


# ---------------------------------------------------------------- judge
JUDGE_PROMPT = """당신은 LEET(법학적성시험) 출제위원 경력의 검토자다. 아래 {kind_ko} 문항은 두 출처 중 하나다:
(가) 2027학년도 LEET 실제 기출, (나) AI가 생성한 연습 문항. 비율은 알려 주지 않는다.
OCR로 옮긴 실제 기출에는 띄어쓰기·기호 오류가 조금 있을 수 있으니 표기 흔적은 판단 근거로 쓰지 말고 내용·설계만 보라.

할 일:
1. 각 문항을 직접 풀어 정답 번호(1~5)를 정하라. 정답이 없거나 2개 이상 성립하면 ambiguous=true와 이유를 적어라.
2. 품질을 1~10점으로 매겨라: passage_quality(제시문 학술 밀도·논증 구조), question_validity(발문·선지가 제시문 근거로 판정 가능한가), distractor_quality(오답이 근거 일부를 정교하게 비트는가, 티 나는 과장인가), reasoning_demand(요구 추론 깊이), leet_likeness(실제 LEET 수준과의 근접도).
3. 출처를 판정하라: p_real = 실제 기출일 확률(0~100).

JSON 한 개만 출력하라(코드블록·설명 금지):
{{"p_real": 0-100, "reasons": "근거 2문장 이내", "scores": {{"passage_quality": n, "question_validity": n, "distractor_quality": n, "reasoning_demand": n, "leet_likeness": n}}, "answers": [{{"q": 1, "answer": n, "confidence": 0-100, "ambiguous": false, "defect": ""}}]}}

=== 문항 ===
{text}
"""


CLAUDE_JUDGE_MODELS = {
    "claude": lambda: os.environ.get("LEET_JUDGE_CLAUDE_MODEL", "sonnet"),
    "fable": lambda: "fable",  # CLI 2.1.295: claude-fable-5-1
    "opus": lambda: "claude-opus-5-5",
    # 같은 Opus 5.5로 독립 반복 판정(판정 분산 측정용)
    "opus2": lambda: "claude-opus-5-5",
    "opus3": lambda: "claude-opus-5-5",
}


def run_judge(judge: str, prompt: str, workdir: Path) -> str:
    if judge == "codex":
        cmd = ["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only",
               "-m", os.environ.get("LEET_JUDGE_CODEX_MODEL", "gpt-5.6-terra"),
               "-c", f'model_reasoning_effort="{os.environ.get("LEET_JUDGE_CODEX_EFFORT", "medium")}"',
               "-c", 'approval_policy="never"', "-"]
    elif judge in CLAUDE_JUDGE_MODELS:
        cmd = [str(Path.home() / ".local/bin/claude"), "-p", "--no-session-persistence", "--strict-mcp-config",
               "--model", CLAUDE_JUDGE_MODELS[judge](),
               "--max-budget-usd", os.environ.get("LEET_JUDGE_MAX_BUDGET_USD", "2.0")]
    else:
        raise ValueError(judge)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    timeout = int(os.environ.get("LEET_JUDGE_TIMEOUT", "1200"))
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=str(workdir),
                           env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return ""
    return r.stdout


def extract_json(raw: str) -> dict | None:
    for m in reversed(list(re.finditer(r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}", raw, flags=re.DOTALL))):
        try:
            d = json.loads(m.group(0))
        except json.JSONDecodeError:
            continue
        if "p_real" in d:
            return d
    return None


def cmd_judge(a: argparse.Namespace) -> None:
    out = Path(a.out)
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))
    jdir = out / "judgments"
    jdir.mkdir(exist_ok=True)
    jobs = []
    for judge in a.judges.split(","):
        for iid, meta in key.items():
            dst = jdir / f"{judge}__{iid}.json"
            if dst.exists() and not a.force:
                continue
            jobs.append((judge, iid, meta, dst))

    def work(job):
        judge, iid, meta, dst = job
        text = (out / "items" / f"{iid}.txt").read_text(encoding="utf-8")
        kind_ko = "언어이해 세트(지문+3문항)" if meta["kind"] == "verbal" else "추리논증"
        try:
            raw = run_judge(judge, JUDGE_PROMPT.format(kind_ko=kind_ko, text=text), out)
        except Exception as exc:  # one bad call must not stop the batch
            raw = f"ERROR {exc}"
        d = extract_json(raw)
        if d is None:
            (jdir / f"{judge}__{iid}.raw.txt").write_text(raw, encoding="utf-8")
            return f"FAIL {judge} {iid}"
        dst.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        return f"OK {judge} {iid}"

    with cf.ThreadPoolExecutor(max_workers=a.parallel) as ex:
        for n, res in enumerate(ex.map(work, jobs), 1):
            if res.startswith("FAIL") or n % 10 == 0 or n == len(jobs):
                print(f"[{n}/{len(jobs)}] {res}", flush=True)


# ---------------------------------------------------------------- score
def auc(pos: list[float], neg: list[float]) -> float | None:
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(sum(xs) / len(xs), 2) if xs else None


def cmd_score(a: argparse.Namespace) -> None:
    out = Path(a.out)
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))
    rows = []
    for f in sorted((out / "judgments").glob("*__*.json")):
        judge, iid = f.stem.split("__")
        d = json.loads(f.read_text(encoding="utf-8"))
        meta = key[iid]
        p = float(d.get("p_real", 50))
        ans = d.get("answers") or []
        row = {"judge": judge, "id": iid, "kind": meta["kind"], "source": meta["source"],
               "origin": meta["origin"], "p_real": p,
               "correct_call": (p >= 50) == (meta["source"] == "real"),
               "scores": d.get("scores", {}),
               "ambiguous": sum(bool(x.get("ambiguous")) for x in ans),
               "n_q": len(ans)}
        if meta["answers"]:
            got = [x.get("answer") for x in ans]
            row["key_match"] = sum(1 for k, g in zip(meta["answers"], got) if k == g)
            row["key_n"] = len(meta["answers"])
        rows.append(row)

    for r in rows:
        r["batch"] = key[r["id"]].get("batch", r["source"])
    summary = {"n_judgments": len(rows), "groups": {}, "by_batch": {}}
    def match(judge: str, r: dict) -> bool:
        if judge == "ALL":
            return True
        if judge == "OPUSx":  # 같은 Opus 5.5 반복 판정 묶음
            return r["judge"].startswith("opus")
        return r["judge"] == judge

    judges = sorted({r["judge"] for r in rows} | {"ALL"})
    if sum(j.startswith("opus") for j in judges) > 1:
        judges.append("OPUSx")
    for judge in judges:
        for batch in sorted({r["batch"] for r in rows}):
            sel = [r for r in rows if match(judge, r) and r["batch"] == batch]
            if not sel:
                continue
            real_p = [r["p_real"] for r in rows if match(judge, r) and r["source"] == "real"]
            summary["by_batch"][f"{judge}/{batch}"] = {
                "n": len(sel),
                "p_real_mean": mean([r["p_real"] for r in sel]),
                "pass_as_real_rate": mean([float(r["p_real"] >= 50) for r in sel]),
                "auc_vs_real": None if batch == "real" else auc(real_p, [r["p_real"] for r in sel]),
                "scores": {k: mean([r["scores"].get(k) for r in sel]) for k in SCORE_KEYS},
                "key_match_rate": mean([r["key_match"] / r["key_n"] for r in sel if "key_n" in r]),
                "ambiguous_rate": mean([r["ambiguous"] / max(1, r["n_q"]) for r in sel]),
            }
    for judge in sorted({r["judge"] for r in rows} | {"ALL"}):
        for kind in ("verbal", "reasoning", "ALL"):
            sel = [r for r in rows if (judge == "ALL" or r["judge"] == judge) and (kind == "ALL" or r["kind"] == kind)]
            if not sel:
                continue
            real = [r for r in sel if r["source"] == "real"]
            gen = [r for r in sel if r["source"] == "gen"]
            g = {
                "n_real": len(real), "n_gen": len(gen),
                "source_accuracy": mean([float(r["correct_call"]) for r in sel]),
                "auc_real_vs_gen": auc([r["p_real"] for r in real], [r["p_real"] for r in gen]),
                "p_real_mean": {"real": mean([r["p_real"] for r in real]), "gen": mean([r["p_real"] for r in gen])},
                "scores": {k: {"real": mean([r["scores"].get(k) for r in real]),
                               "gen": mean([r["scores"].get(k) for r in gen])} for k in SCORE_KEYS},
                "ambiguous_rate": {
                    "real": mean([r["ambiguous"] / max(1, r["n_q"]) for r in real]),
                    "gen": mean([r["ambiguous"] / max(1, r["n_q"]) for r in gen])},
                "gen_key_match_rate": mean([r["key_match"] / r["key_n"] for r in gen if "key_n" in r]),
            }
            summary["groups"][f"{judge}/{kind}"] = g
    summary["rows"] = rows
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["| 판정자/영역 | n실제 | n생성 | 출처판별 정확도 | AUC | p_real 실제/생성 | LEET근접 실제/생성 | 오답정교 실제/생성 | 추론깊이 실제/생성 | 생성 정답일치 | 모호율 실제/생성 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, g in summary["groups"].items():
        s = g["scores"]
        lines.append(
            f"| {name} | {g['n_real']} | {g['n_gen']} | {g['source_accuracy']} | "
            f"{None if g['auc_real_vs_gen'] is None else round(g['auc_real_vs_gen'], 2)} | "
            f"{g['p_real_mean']['real']}/{g['p_real_mean']['gen']} | "
            f"{s['leet_likeness']['real']}/{s['leet_likeness']['gen']} | "
            f"{s['distractor_quality']['real']}/{s['distractor_quality']['gen']} | "
            f"{s['reasoning_demand']['real']}/{s['reasoning_demand']['gen']} | "
            f"{g['gen_key_match_rate']} | {g['ambiguous_rate']['real']}/{g['ambiguous_rate']['gen']} |")
    lines += ["", "| 판정자/묶음 | n | p_real 평균 | 실제로 판정된 비율 | AUC(실제 vs 이 묶음) | LEET근접 | 오답정교 | 추론깊이 | 문항타당 | 정답일치 | 모호율 |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, g in summary["by_batch"].items():
        s = g["scores"]
        lines.append(
            f"| {name} | {g['n']} | {g['p_real_mean']} | {g['pass_as_real_rate']} | "
            f"{None if g['auc_vs_real'] is None else round(g['auc_vs_real'], 2)} | {s['leet_likeness']} | "
            f"{s['distractor_quality']} | {s['reasoning_demand']} | {s['question_validity']} | "
            f"{g['key_match_rate']} | {g['ambiguous_rate']} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out / "summary.md")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--real-verbal"); b.add_argument("--real-reasoning")
    b.add_argument("--verbal-sets", default=""); b.add_argument("--reasoning-items", default="")
    b.add_argument("--gen", nargs="*"); b.add_argument("--out", required=True)
    b.add_argument("--seed", type=int, default=7)
    j = sub.add_parser("judge")
    j.add_argument("--out", required=True); j.add_argument("--judges", default="codex,claude")
    j.add_argument("--parallel", type=int, default=4); j.add_argument("--force", action="store_true")
    s = sub.add_parser("score")
    s.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    {"build": cmd_build, "judge": cmd_judge, "score": cmd_score}[a.cmd](a)


if __name__ == "__main__":
    main()
