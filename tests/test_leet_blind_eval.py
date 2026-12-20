from __future__ import annotations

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
from leet_quality_critic import extract as extract_critic
from leet_solve_gate import evaluate, extract_answers, render_masked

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


if __name__ == "__main__":
    unittest.main()
