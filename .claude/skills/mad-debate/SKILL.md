---
name: mad-debate
description: 3모델 독립 토론(MAD, Multi-Agent Debate) 실행 절차. 사용자가 "3모델 토론", "MAD", "GPT/Gemini/Claude 토론·교차검증", 앙상블 설정 토론을 요청할 때 사용.
---

# 3모델 토론 (MAD: Multi-Agent Debate)

실제 AI 모델 3개를 **CLI 도구**로 호출한다 (API key 방식 아님). ref: Liang et al. "Multi-Agents Debate".

| 모델 | CLI | 실행 방법 |
|---|---|---|
| **GPT-5.4** | `codex` (Codex CLI) | `scripts/delegate_to_codex.sh` 또는 `scripts/run_codex_exec.sh` |
| **Gemini 3.1 Pro** | `gemini` (Gemini CLI) | `scripts/delegate_to_gemini.sh` 또는 `scripts/run_gemini_prompt.sh` |
| **Claude Opus** | 현재 세션 (본인) | 직접 분석 |

## 역할
- **Advocate (찬성측)**: GPT-5.4 — 최적 설정을 강하게 주장, 정량적 근거 제시
- **Devil's Advocate (반대측)**: Gemini 3.1 Pro — 찬성측 공격, 오버피팅/리스크/비용 약점 지적
- **Judge (심판)**: Claude Opus — 양측 논거 평가, 합의 도출, 최종 판정

## 라운드 구조
1. **독립 주장** (3모델 동시): 각자 최적안 + 근거
2. **교차 비평**: 각 모델이 다른 2모델 주장의 약점 지적
3. **방어 + 수정**: 받은 비평에 대응, 필요시 주장 수정
4. **합의 도출** (3모델 동시): 최종 수정안 + 합의점/분쟁점 정리 → 3모델 투표로 최종 추천 1개 → 각 모델 신뢰도(0-100) 독립 부여 후 평균

## 핵심 원칙
- 각 모델은 이전 모델의 출력을 보고 응답 (adversarial chain)
- Devil's Advocate는 반드시 약점을 찾아야 함 (동의 금지)
- Judge는 중립적이며 정량적 근거로만 판정
- 최종 결과에 신뢰도 점수(0-100) 필수

## 실행

### 로컬 (codex/gemini CLI 있음)
```bash
./scripts/run_ensemble_3model_debate.sh
```
DOT Studio Bridge(`run_sequence.py`)로 자동 실행. 결과: `quant_runtime/output/ensemble_3model_debate.json`

CLI 경로: `codex` = `/Users/tttksj/.npm-global/bin/codex`, `gemini` = `/usr/local/bin/gemini`

### 원격 세션 (Claude Code Web — egress proxy가 OpenAI/Gemini 차단)
1. Claude Opus 분석은 현재 세션에서 직접 수행
2. GPT/Gemini용 프롬프트를 `quant_runtime/output/debate_prompt.txt`에 저장
3. 사용자에게 로컬에서 아래 실행 요청:
   ```bash
   codex exec --full-auto "$(cat quant_runtime/output/debate_prompt.txt)" > quant_runtime/output/gpt54_eval.txt
   gemini -p "$(cat quant_runtime/output/debate_prompt.txt)" > quant_runtime/output/gemini_eval.txt
   ```
4. 사용자가 결과를 붙여넣으면 Claude(Judge)가 합의 도출
