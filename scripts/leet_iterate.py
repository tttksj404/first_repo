# -*- coding: utf-8 -*-
"""LEET 추리 문항 '기출 동급(100점)' 자동 개선 루프.

평가 방식: 블라인드 '구별 게임'이 아니라 **절대 채점** — 실제 2026 기출 5문항을 기준 앵커로 주고,
대상 문항이 그 기출들과 '동일 난이도·정교함·함정밀도·매력오답·지문밀도'면 100, 부족분만큼 감점.
점수 < TARGET 이면 codex의 부족점 피드백을 받아 같은 모델로 재작성 → TARGET 도달까지 반복.

이 스크립트는 '채점기' 역할(codex 호출 + 점수/피드백 파싱)만 한다.
재작성은 메인(Claude)이 피드백을 읽고 수행 → 다시 이 채점기 호출. (LLM 재작성은 결정론 불가라 사람-루프)

Usage:
  python3 leet_iterate.py score <문항파일.md>     # 기출 기준 절대채점 → 점수+부족점 JSON
"""
from __future__ import annotations
import sys, os, re, json, subprocess

CD = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs")
REAL = f"{CD}/leet_churi_2026_full.txt"
XDIR = os.path.expanduser("~/leet_xcheck")

# 기출 앵커: 2026 추리 1·3·5·7·10번 (다양한 유형)
ANCHOR_LINES = [(8,39),(81,117),(155,190),(228,262),(345,387)]
REAL_VERBAL = f"{CD}/leet_eonuh_2026_full.txt"
# 2026 언어 1~3번 지문세트(8~110) + 4~6번(111~234) 앵커
VANCHOR_LINES = [(8,110),(111,234)]

def get_anchors():
    lines = open(REAL, encoding="utf-8").read().splitlines()
    return ["\n".join(lines[a-1:b]) for a,b in ANCHOR_LINES]

def get_vanchors():
    lines = open(REAL_VERBAL, encoding="utf-8").read().splitlines()
    return ["\n".join(lines[a-1:b]) for a,b in VANCHOR_LINES]

def score_item(path):
    os.makedirs(XDIR, exist_ok=True)
    item = open(path, encoding="utf-8").read()
    item = re.sub(r"^(##|=|---).*$", "", item, flags=re.M).strip()
    anchors = "\n\n--- 기출 예시 ---\n".join(get_anchors())
    prompt = f"""너는 LEET 추리논증 출제 총괄위원이다. 아래 [실제 기출 5문항]은 2026 LEET 추리논증 본시험 문항이다.
이것을 100점 기준점으로 삼아, [평가 대상] 문항이 기출과 **동일한 수준**인지 절대 채점하라.

채점 항목(각 20점, 합 100):
1. 논증 다축성: 기출처럼 2개 이상의 판단축(정의·분류·사례적용·이유구분 등)이 한 문항에 압축되었는가
2. 함정 정교함: 오답이 '대충 읽으면 맞아 보이지만 정밀히 읽으면 틀리는' 자연스러운 함정인가 (정답신호 노출 X)
3. 매력 오답: 각 보기가 수험생의 전형적 오개념을 유도하는가 (무난히 참/거짓이면 감점)
4. 지문 밀도: 변수·개념 수, 정보 압축도가 기출과 동급인가
5. 발문·정답 구조: 기출 발문 양식과 정답 유일성·변별도

각 항목 점수와 한 줄 근거, 그리고 부족 항목별 **구체적 개선 지시**(무엇을 어떻게 바꿔야 기출 수준이 되는지)를 출력하라.
반드시 마지막 줄: "총점: NN/100"
웹검색 금지, 텍스트만으로 판단.

[실제 기출 5문항]
{anchors}

[평가 대상]
{item}
"""
    tag = re.sub(r"[^a-zA-Z0-9_]", "", os.path.basename(path))[:20]
    pf = os.path.join(XDIR, f"score_prompt_{tag}.txt"); open(pf,"w",encoding="utf-8").write(prompt)
    of = os.path.join(XDIR, f"score_out_{tag}.txt")
    subprocess.run(f"cd {XDIR} && codex exec --model gpt-5.5 --sandbox read-only "
                   f"--skip-git-repo-check - < '{pf}' > '{of}' 2>&1", shell=True, timeout=600)
    out = open(of, encoding="utf-8", errors="ignore").read()
    m = re.search(r"총점[:\s]*(\d{1,3})\s*/\s*100", out)
    score = int(m.group(1)) if m else None
    # codex 응답 본문(피드백) 추출
    last = out.rfind("\ncodex\n")
    fb = out[last+7:] if last>=0 else out[-2000:]
    return score, fb

def score_verbal(path):
    os.makedirs(XDIR, exist_ok=True)
    item = open(path, encoding="utf-8").read()
    item = re.sub(r"^(quiz-title|time-limit|pass-score|shuffle|show-answer|date|tags|약점|---).*$", "", item, flags=re.M).strip()
    anchors = "\n\n--- 기출 지문세트 ---\n".join(get_vanchors())
    prompt = f"""너는 LEET 언어이해 출제 총괄위원이다. 아래 [실제 기출 지문세트]는 2026 LEET 언어이해 본시험이다.
이를 100점 기준점으로, [평가 대상] 지문+문항이 기출과 **동일 수준**인지 절대 채점하라.
채점 항목(각 20점): 1.지문 정보밀도·추상도 2.문항 추론 깊이(단순일치 X) 3.오답 매력도(정밀독해 함정) 4.<보기>적용 문항의 사례 정교함 5.발문·정답 구조·유일성.
각 항목 점수+근거+부족시 구체 개선지시. 마지막 줄 반드시 "총점: NN/100". 웹검색 금지.

[실제 기출 지문세트]
{anchors}

[평가 대상]
{item}
"""
    tag = re.sub(r"[^a-zA-Z0-9_]", "", os.path.basename(path))[:24]
    pf = os.path.join(XDIR, f"vscore_prompt_{tag}.txt"); open(pf,"w",encoding="utf-8").write(prompt)
    of = os.path.join(XDIR, f"vscore_out_{tag}.txt")
    subprocess.run(f"cd {XDIR} && codex exec --model gpt-5.5 --sandbox read-only "
                   f"--skip-git-repo-check - < '{pf}' > '{of}' 2>&1", shell=True, timeout=600)
    out = open(of, encoding="utf-8", errors="ignore").read()
    m = re.search(r"총점[:\s]*(\d{1,3})\s*/\s*100", out)
    last = out.rfind("\ncodex\n")
    return (int(m.group(1)) if m else None), (out[last+7:] if last>=0 else out[-2500:])

def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("score","vscore"):
        print(__doc__); sys.exit(2)
    if sys.argv[1] == "vscore":
        score, fb = score_verbal(sys.argv[2])
    else:
        score, fb = score_item(sys.argv[2])
    print(json.dumps({"score": score}, ensure_ascii=False))
    print("=== 피드백 ===")
    print(fb[:3000])

if __name__ == "__main__":
    main()
