# CLAUDE.md

## 3모델 토론
"3모델 토론"/MAD 요청 시 `mad-debate` skill(`.claude/skills/mad-debate/SKILL.md`)의 절차를 따른다.
- GPT-5.4는 `codex` CLI, Gemini는 `gemini` CLI로 **실제 호출**한다 (API key 방식 금지).
- 스코어링 함수로 대체하거나 Claude가 GPT/Gemini를 흉내내는 것 금지.
- 원격 세션에서는 CLI가 없으므로 프롬프트를 `quant_runtime/output/debate_prompt.txt`에 저장하고 사용자에게 로컬 실행을 요청한다.
