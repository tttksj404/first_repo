from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from leet_blind_eval import (
    auc,
    extract_json,
    parse_mc_markdown,
    render_reasoning_item,
    render_verbal_set,
)
from leet_option_profile import evaluate as profile_evaluate
from leet_option_profile import extract_obj, fix_targets
from leet_option_profile import profile as option_profile
from leet_quality_critic import extract as extract_critic
from leet_solve_gate import evaluate, extract_answers, render_masked
from leet_source_audit import evaluate as audit_evaluate
from leet_source_audit import find_source, merge_audits
from leet_style_profile import (
    OPT_THRESHOLDS,
    option_advice,
    option_metrics,
    style_metrics,
)
from leet_style_profile import advice as style_advice
from leet_style_profile import evaluate as style_evaluate

VERBAL_MC = """---
quiz-title: "LEET 언어 Day1 - 테스트"
time-limit: 7
---

# 본문: 테스트 지문

첫 문단이다. ㉠ 개념이 나온다.

둘째 문단이다.

---

# 문제

@mc 1) 윗글의 내용과 일치하지 않는 것은?
a) 가
b) 나
c) 다
d) 라
e) 마
= d

@mc 2) 윗글을 바탕으로 <보기>를 이해한 것으로 가장 적절한 것은?

<보기>
사례가 있다.

a) 하나
b) 둘
c) 셋
d) 넷
e) 다섯
= a

**해설:** 생략
"""

REASONING_MC = """---
quiz-title: "LEET 추리 Day1"
---

# 문제

@mc 1) 다음으로부터 추론한 것으로 옳은 것만을 <보기>에서 있는 대로 고른 것은?

제시문이다.

<보 기>
ㄱ. 진술 1
ㄴ. 진술 2
ㄷ. 진술 3

a) ㄱ
b) ㄷ
c) ㄱ, ㄴ
d) ㄴ, ㄷ
e) ㄱ, ㄴ, ㄷ
= c
"""


class BlindEvalTests(unittest.TestCase):
    def _write(self, text: str) -> Path:
        tmp = Path(tempfile.mkdtemp()) / "x.md"
        tmp.write_text(text, encoding="utf-8")
        return tmp

    def test_parse_verbal_mc_extracts_passage_choices_and_keys(self) -> None:
        parsed = parse_mc_markdown(self._write(VERBAL_MC))
        self.assertIn("둘째 문단이다.", parsed["passage"])
        self.assertEqual([q["answer"] for q in parsed["questions"]], [4, 1])
        self.assertEqual(parsed["questions"][1]["choices"][4], "다섯")
        self.assertIn("<보 기>", parsed["questions"][1]["body"])

    def test_render_hides_answers_and_uses_circled_choices(self) -> None:
        parsed = parse_mc_markdown(self._write(VERBAL_MC))
        text = render_verbal_set(parsed["passage"].split("\n\n"), parsed["questions"])
        self.assertIn("④ 라", text)
        self.assertNotIn("= d", text)
        self.assertNotIn("해설", text)

    def test_parse_reasoning_mc_keeps_bogi_in_body(self) -> None:
        parsed = parse_mc_markdown(self._write(REASONING_MC))
        q = parsed["questions"][0]
        self.assertEqual(q["answer"], 3)
        self.assertIn("ㄴ. 진술 2", q["body"])
        rendered = render_reasoning_item(q["stem"], "제시문이다.", ["ㄱ. 진술 1"], q["choices"])
        self.assertIn("③ ㄱ, ㄴ", rendered)

    def test_extract_json_takes_last_judgment_object(self) -> None:
        raw = 'log {"x": 1}\n{"p_real": 30, "scores": {"leet_likeness": 4}, "answers": [{"q": 1, "answer": 2}]}'
        self.assertEqual(extract_json(raw)["p_real"], 30)

    def test_auc(self) -> None:
        self.assertEqual(auc([90, 80], [10, 20]), 1.0)
        self.assertEqual(auc([50], [50]), 0.5)
        self.assertIsNone(auc([], [1]))


class SolveGateTests(unittest.TestCase):
    def test_evaluate_flags_mismatch_and_ambiguity(self) -> None:
        rows = evaluate([4, 1, 3], [
            {"q": 1, "answer": 4},
            {"q": 2, "answer": 2},
            {"q": 3, "answer": 3, "ambiguous": True, "defect": "②도 성립"},
        ])
        self.assertEqual([r["pass"] for r in rows], [True, False, False])

    def test_extract_answers_and_masked_render(self) -> None:
        raw = 'noise\n{"answers": [{"q": 1, "answer": 3, "ambiguous": false, "defect": ""}]}'
        self.assertEqual(extract_answers(raw)[0]["answer"], 3)
        tmp = Path(tempfile.mkdtemp()) / "r.md"
        tmp.write_text(REASONING_MC, encoding="utf-8")
        masked = render_masked(parse_mc_markdown(tmp))
        self.assertNotIn("= c", masked)
        self.assertIn("⑤ ㄱ, ㄴ, ㄷ", masked)


class CriticTests(unittest.TestCase):
    def test_extract_critic_json_after_noise(self) -> None:
        raw = 'thinking...\n{"leet_likeness": 4, "reasoning_demand": 3, "ai_tells": ["일대일 대응"], "fixes": [{"target": "문항 1", "instruction": "보기 ㄴ을 두 전제 결합형으로"}]}\ntrailing'
        d = extract_critic(raw)
        self.assertEqual(d["leet_likeness"], 4)
        self.assertEqual(d["fixes"][0]["target"], "문항 1")
        self.assertIsNone(extract_critic("no json here"))


class OptionProfileTests(unittest.TestCase):
    @staticmethod
    def coded(step0: int, copy: int, lures: int, abstracted: int, multi: int) -> dict:
        opts = []
        for i in range(12):
            opts.append({"q": i // 4 + 1, "opt": i % 4 + 1, "correct": False, "op": "주체바꿈",
                         "steps": 0 if i < step0 else 1,
                         "surface": "복사" if i < copy else ("추상화" if i < copy + abstracted else "재진술"),
                         "lure": 4 if i < lures else 3, "loc": [1]})
        for q in range(3):
            opts.append({"q": q + 1, "opt": 5, "correct": True, "op": "정답", "steps": 1,
                         "surface": "재진술", "lure": None, "loc": [1, 3] if q < multi else [2]})
        return {"options": opts}

    def test_real_like_profile_passes(self) -> None:
        prof = option_profile(self.coded(step0=1, copy=0, lures=2, abstracted=6, multi=2))
        self.assertEqual(prof["step0_wrong"], 1)
        self.assertEqual(prof["multi_loc_ok"], 2)
        self.assertEqual(profile_evaluate(prof), [])

    def test_generated_like_profile_fails_with_targets(self) -> None:
        c = self.coded(step0=5, copy=3, lures=0, abstracted=2, multi=0)
        fails = profile_evaluate(option_profile(c))
        self.assertEqual({f.split("=")[0] for f in fails},
                         {"step0_wrong", "copy_wrong", "strong_lures", "abstracted", "multi_loc_ok"})
        targets = fix_targets(c)
        self.assertTrue(any("문장 대조로 바로 소거됨" in t["why"] for t in targets))
        self.assertTrue(all(t["q"] for t in targets))

    def test_extract_obj_from_fenced_output(self) -> None:
        self.assertEqual(extract_obj('```json\n{"options": [{"q": 1}]}\n```')["options"][0]["q"], 1)
        self.assertIsNone(extract_obj("no json"))


class StyleProfileTests(unittest.TestCase):
    def test_short_claude_style_fails(self) -> None:
        text = "학자는 그렇게 본다. 다만 반론이 있다. 이는 원인이 아니라 결과다. 그는 이를 거부한다. " * 8
        m = style_metrics(text)
        self.assertLess(m["sent_len"], 46)
        self.assertGreater(m["claudeisms"], 2.5)
        self.assertLessEqual({"sent_len", "claudeisms", "register"}, {f.split("=")[0] for f in style_evaluate(m)})

    def test_leet_register_passes(self) -> None:
        text = ("근대 법학자들은 법의 효력에 대한 설명을 국가의 강제력에서 찾을 수 있다고 주장하였으며, "
                "이러한 입장은 실증주의적인 법 이해의 토대가 되고 있다. 또한 이들은 규범의 정당성을 "
                "절차적인 요건에 대한 충족 여부로 판단할 수 있다는 점을 강조하였다. ") * 4
        m = style_metrics(text)
        self.assertEqual(style_evaluate(m), [], m)

    def test_cliche_endings_fail(self) -> None:
        base = ("근대 법학자들은 법의 효력에 대한 설명을 국가의 강제력에서 찾을 수 있다고 주장하였으며, "
                "이러한 입장은 실증주의적인 법 이해의 토대가 되고 있다. ") * 4
        text = base + "이 문제는 가장 심각한 문제 가운데 하나로 꼽히며 앞으로 함께 고려되어야 할 필요가 있다."
        m = style_metrics(text)
        self.assertGreaterEqual(m["cliches"], 2)
        self.assertIn("cliches", {f.split("=")[0] for f in style_evaluate(m)})

    def test_open_ending_fails(self) -> None:
        base = ("근대 법학자들은 법의 효력에 대한 설명을 국가의 강제력에서 찾을 수 있다고 주장하였으며, "
                "이러한 입장은 실증주의적인 법 이해의 토대가 되고 있다. ") * 4
        m = style_metrics(base + "이 구별이 어디까지 유지되는지는 이론의 시험대가 되며 여전히 물음으로 남는다.")
        self.assertEqual(m["open_end"], 2)
        self.assertIn("open_end", {f.split("=")[0] for f in style_evaluate(m)})

    def test_meo_connective_habit_flagged(self) -> None:
        sent = "법학자들은 효력의 근거를 국가의 강제력에서 찾았으며, 이 입장은 규범의 정당성을 절차에서 구하였으며, 학계의 지지를 받았다. "
        m = style_metrics(sent * 6)
        self.assertIn("~며,", m["habit_out"])
        self.assertTrue(any("'-며,'" in s for s in style_advice(m)) or m["habits"] <= 1)

    def test_colloquial_options_fail(self) -> None:
        bad = ["시간 쪽 요건에서 걸리는 가설은 숙제로 남는다.", "윗글에 따르면 근거 쪽이 더 강하다고 본다.",
               "진동수만으로 곧 설명된다고 본다.", "갑은 직접 관찰한 결과를 그대로 받아들인다."] + ["이 가설은 실험으로 확인되었다."] * 11
        m = option_metrics(bad)
        self.assertGreater(m["opt_gen_markers"], 2)
        self.assertEqual(style_evaluate(m, OPT_THRESHOLDS), ["opt_gen_markers=4 (≤2)"])
        self.assertTrue(option_advice(m))

    def test_written_options_pass(self) -> None:
        good = ["'투사' 개념은 인과적 필연성을 정신의 습관으로 설명하기 위해 도입된 것이다.",
                "인과 관계에 대한 판단은 관찰된 규칙성 때문에 정당화될 수 있다."] + ["흄은 필연적 연결의 인상을 부정한다."] * 13
        m = option_metrics(good)
        self.assertEqual(style_evaluate(m, OPT_THRESHOLDS), [])
        self.assertGreaterEqual(m["opt_real_markers"], 2)



class SourceAuditTests(unittest.TestCase):
    def test_unsupported_and_connectors_fail(self) -> None:
        fails = audit_evaluate({"counts": {"supported": 20, "connector": 5, "unsupported": 2, "distorted": 0}})
        self.assertEqual(fails, ["unsupported=2 (=0)", "connector=5 (≤4)"])

    def test_clean_audit_passes(self) -> None:
        self.assertEqual(audit_evaluate({"counts": {"supported": 26, "connector": 2, "unsupported": 0, "distorted": 0}}), [])

    def test_explanation_limit(self) -> None:
        ok = {"counts": {"supported": 24, "connector": 2, "explanation": 3, "unsupported": 0, "distorted": 0}}
        bad = {"counts": {"supported": 22, "connector": 2, "explanation": 4, "unsupported": 0, "distorted": 0}}
        self.assertEqual(audit_evaluate(ok), [])
        self.assertEqual(audit_evaluate(bad), ["explanation=4 (≤3)"])

    def test_merge_takes_strictest_run(self) -> None:
        a1 = {"counts": {"supported": 27, "connector": 1, "unsupported": 0, "distorted": 0}, "problems": []}
        a2 = {"counts": {"supported": 26, "connector": 1, "unsupported": 0, "distorted": 1},
              "problems": [{"type": "distorted", "sentence": "원문은 완화되기 어렵다고", "why": "양태 강화"}]}
        m = merge_audits([a1, a2])
        self.assertEqual(m["counts"]["distorted"], 1)
        self.assertEqual(len(m["problems"]), 1)
        self.assertEqual(audit_evaluate(m), ["distorted=1 (=0)"])

    def test_find_source_by_day(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "Day81_선거구.md"
            src.write_text("원문", encoding="utf-8")
            self.assertEqual(find_source(Path("LEET_언어_Day81_1인1표.md"), Path(d)), src)
            self.assertIsNone(find_source(Path("LEET_언어_Day99_x.md"), Path(d)))


if __name__ == "__main__":
    unittest.main()


class StructureGateTests(unittest.TestCase):
    def test_plan_is_deterministic_and_valid(self) -> None:
        import leet_structure_gate as sg
        p1, p2 = sg.make_plan("생명과학", 120), sg.make_plan("생명과학", 120)
        self.assertEqual(p1, p2)
        self.assertEqual(p1["group"], "과학")
        for k in sg.KEYS:
            self.assertTrue(p1[k])

    def test_plan_distribution_follows_profile(self) -> None:
        from collections import Counter

        import leet_structure_gate as sg
        c = Counter(sg.make_plan("철학", d)["macro"] for d in range(1000, 1400))
        self.assertEqual(c.most_common(1)[0][0], "사상가논지재구성")

    def test_compare_flags_mismatch_and_louder_voice(self) -> None:
        import leet_structure_gate as sg
        plan = {"macro": "메커니즘설명", "ending": "사례·세부로끝", "author_voice": "중립서술"}
        ok = {"macro": "개념원리→적용", "macro_secondary": "메커니즘설명", "ending": "사례·세부로끝", "author_voice": "중립서술"}
        bad = {"macro": "통설비판·대안", "ending": "평가확정", "author_voice": "입장주장"}
        self.assertEqual(sg.compare(plan, ok), [])
        self.assertEqual(len(sg.compare(plan, bad)), 3)

    def test_plan_transplants_real_skeleton_outside_holdout(self) -> None:
        import leet_structure_gate as sg
        for d in range(2000, 2040):
            p = sg.make_plan("법학", d)
            self.assertFalse(p["skeleton_id"].startswith("R2027"))
            self.assertNotEqual(p["ending"], "종합정리")
            self.assertTrue(p["paragraph_roles"])

    def test_skeleton_mismatch_fails(self) -> None:
        import leet_structure_gate as sg
        plan = {"macro": "메커니즘설명", "ending": "종합정리", "author_voice": "중립서술",
                "paragraph_roles": ["화제도입", "메커니즘·과정", "문제제기", "메커니즘·과정", "심화·확장"],
                "n_positions": 0, "examples": 1, "quant": 2, "inference_load": 3}
        coded = {"macro": "메커니즘설명", "ending": "종합정리", "author_voice": "중립서술",
                 "paragraph_roles": ["통념·선행설", "견해비판", "견해A제시", "견해B제시", "종합·평가"],
                 "n_positions": 3, "examples": 4, "quant": 2, "inference_load": 3}
        fails = sg.compare(plan, coded)
        self.assertEqual(len(fails), 3)
        same = dict(coded, paragraph_roles=plan["paragraph_roles"], n_positions=1, examples=2)
        self.assertEqual(sg.compare(plan, same), [])


class StitchGateTests(unittest.TestCase):
    def _align(self, ops, terms=1, marker="그런데", clause="정의"):
        return {"sentences": [{"op": o, "terms_kept": terms, "marker": marker if i % 2 == 0 else "",
                               "clause_insert": clause if i % 3 == 0 else "없음"} for i, o in enumerate(ops)]}

    def test_real_like_passes(self) -> None:
        import leet_stitch_gate as st
        ops = ["병합", "재진술", "출제자설명", "출제자연결", "일반화", "직접차용", "재진술", "병합", "출제자설명", "재진술"]
        m = st.metrics(self._align(ops))
        self.assertLessEqual(len(st.evaluate(m)), st.MAX_MISSES)

    def test_copy_heavy_fails(self) -> None:
        import leet_stitch_gate as st
        ops = ["직접차용", "압축", "병합", "직접차용", "압축", "병합", "병합", "압축", "직접차용", "병합"]
        m = st.metrics(self._align(ops, terms=4, marker="", clause="없음"))
        misses = st.evaluate(m)
        self.assertGreater(len(misses), st.MAX_MISSES)
        self.assertIn("writer", misses)
        self.assertIn("terms_per_sent", misses)

    def test_out_of_source_sentences_excluded(self) -> None:
        import leet_stitch_gate as st
        m = st.metrics({"sentences": [{"op": "원문외"}, {"op": "재진술", "terms_kept": 2}]})
        self.assertEqual(m["n"], 1)


class MarkerTests(unittest.TestCase):
    def test_marker_disorder(self) -> None:
        from leet_style_profile import marker_disorder
        self.assertEqual(marker_disorder("가 ㉠ 나 ㉡ 다"), 0)
        self.assertEqual(marker_disorder("표지 없음"), 0)
        self.assertEqual(marker_disorder("가 ㉡ 나 ㉠"), 1)
        self.assertEqual(marker_disorder("가 ㉡ 나"), 1)
        self.assertEqual(marker_disorder("가 ㉠ 나 ㉠"), 1)


def test_passage_make_edits_and_gates(tmp_path, monkeypatch):
    import pytest
    import leet_passage_make as pm
    assert pm.apply_edits("가. 나. 다.", [{"old": "나.", "new": "라."}]) == "가. 라. 다."
    for bad in ({"old": "없음.", "new": "x"}, {"old": "가.", "new": ""}, {"old": ".", "new": "x"}):
        with pytest.raises(ValueError):
            pm.apply_edits("가. 나.", [bad])
    src = tmp_path / "s.md"
    src.write_text("원문 " * 3000, encoding="utf-8")
    monkeypatch.setattr(pm, "LITE_CWD", tmp_path / "lite")
    monkeypatch.setattr(pm, "draft", lambda i, *a: f"초고{i}.")
    audits = iter([{"counts": {"distorted": 1}, "problems": [{"type": "distorted", "sentence": "초고1.", "why": "x"}]}, {"counts": {"distorted": 0}, "problems": []}])
    monkeypatch.setattr(pm, "score", lambda n, *a: {"draft0": 50, "draft1": 80, "draft2": 61}[n])
    monkeypatch.setattr(pm, "ask", lambda p, *a: {"edits": [{"old": "초고1.", "new": "수정본."}]} if p.name.startswith("fix") else next(audits))
    monkeypatch.chdir(tmp_path)
    arg = ["--source", str(src), "--field", "law", "--out", str(tmp_path / "o.txt"), "--work", str(tmp_path / "w")]
    assert pm.main(arg) == 0 and (tmp_path / "o.txt").read_text(encoding="utf-8") == "수정본.\n"
    monkeypatch.setattr(pm, "score", lambda *a: 59.9)
    assert pm.main(arg) == 3


def test_run_coder_shared_goes_to_system_slot(monkeypatch):
    import pytest
    import leet_option_profile as lop
    seen = {}

    def fake(cmd, **kw):
        seen.update(cmd=cmd, input=kw["input"], env=kw["env"])
        return type("R", (), {"returncode": 0, "stdout": "ok", "stderr": ""})()

    monkeypatch.setattr(lop.subprocess, "run", fake)
    assert lop.run_coder("작업", "m", lite=True, shared="[원문] 가나다") == "ok"
    assert seen["cmd"][seen["cmd"].index("--system-prompt") + 1].endswith("[원문] 가나다") and seen["input"] == "작업"
    assert "DISABLE_PROMPT_CACHING" not in seen["env"]
    lop.run_coder("작업", "m", lite=True, once=True)
    assert seen["env"]["DISABLE_PROMPT_CACHING"] == "1"
    with pytest.raises(ValueError):
        lop.run_coder("작업", "m", shared="원문")


def test_run_coder_logs_usage_and_returns_text(monkeypatch, tmp_path):
    import leet_option_profile as lop
    seen = {}

    def fake(cmd, **kw):
        seen["cmd"] = cmd
        body = json.dumps({"result": "지문", "total_cost_usd": 0.1, "usage": {"output_tokens": 9, "output_tokens_details": {"thinking_tokens": 7}}})
        return type("R", (), {"returncode": 0, "stdout": body, "stderr": ""})()

    monkeypatch.setattr(lop.subprocess, "run", fake)
    monkeypatch.setattr(lop, "USAGE_LOG", tmp_path / "u.jsonl")
    assert lop.run_coder("작업", "m", lite=True, effort="low") == "지문"
    assert seen["cmd"][seen["cmd"].index("--effort") + 1] == "low"
    assert json.loads((tmp_path / "u.jsonl").read_text())["think"] == 7
    monkeypatch.setattr(lop, "USAGE_LOG", tmp_path / "없는폴더" / "u.jsonl")
    assert lop.run_coder("작업", "m", lite=True) == "지문"


def test_passage_v11_falls_back_and_reviews(tmp_path, monkeypatch):
    import leet_passage_v11 as v
    assert v.is_korean("한국어 논문이다") and not v.is_korean("An English paper 논문")
    assert v.apply_edits("첫 문장은 이렇다. 끝.", [{"old": "첫 문장은 이렇다.", "new": "고친 문장이다."}, {"old": "없는 문장은 넘긴다.", "new": "x"}]) == ("고친 문장이다. 끝.", 1)
    calls = []

    def fake(prompt, model, lite=False, shared="", once=False, effort=""):
        calls.append((prompt, shared))
        if "글의 겉모양만" in prompt:  # 글 통계 맞추기는 지문을 그대로 돌려준다
            return "<passage>" + prompt.split("[지문]\n")[1].split("\n\n고친 지문만")[0] + "</passage>"
        if '{"issues"' in prompt:
            return json.dumps({"issues": [{"issue": f"쟁점{i}"} for i in range(3)]})
        if "[번역 작업]" in prompt:
            return "<tr>" + "옮긴 문장이다. " * 700 + "</tr>"
        if "발췌와 연결" in prompt:
            return "<passage>" + f"초고 본문 {sum('발췌와 연결' in c[0] for c in calls)}번 문장이다. " * 130 + "</passage>"
        if '"weakest"' in prompt:  # 1순위 초고(2번)는 출제위원 검토에서 떨어진다
            return json.dumps({**{k: ["x"] * (2 if "2번" in prompt and k not in v.FIXABLE else 0) for k in v.DEFECTS}, **dict.fromkeys(v.ITEMS, 5 if "2번" in prompt else 7)})
        return '{"problems": []}'

    monkeypatch.setattr(v, "run_coder", fake)
    monkeypatch.setattr(v.v10, "score", lambda n, *a: {"draft0": 84, "draft1": 90, "draft2": 83}[n])
    monkeypatch.setattr(v, "ThreadPoolExecutor", lambda n: __import__("concurrent.futures", fromlist=["x"]).ThreadPoolExecutor(1))
    src = tmp_path / "s.md"
    src.write_text("An English source paper. " * 400, encoding="utf-8")
    arg = ["--source", str(src), "--field", "law", "--out", str(tmp_path / "o.txt"), "--work", str(tmp_path / "w")]
    assert v.main(arg) == 0
    assert "1번 문장" in (tmp_path / "o.txt").read_text(encoding="utf-8")
    assert any("옮긴 문장이다" in p for p, _ in calls if "발췌와 연결" in p)
    assert all("English source" in s for p, s in calls if '"problems"' in p)
    assert sum("글의 겉모양만" in p for p, _ in calls) == 1 and not any('{"issues"' in p for p, _ in calls)
    monkeypatch.setattr(v.v10, "score", lambda n, *a: 85 if n.startswith("b_") else 83)  # 첫 초고 셋이 모두 떨어지면 쟁점을 바꿔 다시 쓴다
    assert v.main(arg) == 0
    assert any("쟁점1" in p for p, _ in calls if "발췌와 연결" in p)
    monkeypatch.setattr(v.v10, "score", lambda *a: 83)
    assert v.main(arg) == 3


def test_passage_v11_make_creates_work_dir_before_calls(tmp_path, monkeypatch):
    import pytest
    import leet_passage_v11 as v

    work = tmp_path / "new" / "deep"

    def fake(prompt, model, **kw):
        assert work.is_dir()
        raise RuntimeError("called")

    for mod in (v, v.v10):
        if hasattr(mod, "run_coder"):
            monkeypatch.setattr(mod, "run_coder", fake)
    with pytest.raises(RuntimeError):
        v.make("English source text. " * 500, "law", "m", work)
    assert work.is_dir()


def test_passage_v11_short_foreign_source_lowers_translation_floor(tmp_path, monkeypatch):
    import leet_passage_v11 as v

    seen = {}

    def fake(path, tag, low, prompt, model, **kw):
        if tag == "tr":
            seen[len(seen)] = (low, "원문이 짧으므로" in prompt)
        raise v.v10.CallError("stop")

    monkeypatch.setattr(v, "text_call", fake)
    for n in (9000, 40000):
        try:
            v.make("a " * (n // 2), "law", "m", tmp_path / str(n))
        except v.v10.CallError:
            pass
    assert seen == {0: (2250, True), 1: (3500, False)}
