# 코인 매매 프로그램 정기 전수조사 — 2026-05-29 (자동)

## 종합 판정: 🔴 CRITICAL (봇 정지 의심 + 감사 도구 장애)

| 항목 | 판정 | 근거 |
|---|---|---|
| 1. 프로세스 상태 | 🔴 CRITICAL | supervisor/health 파일 부재, MCP overview 8일 정지 |
| 2. 데이터 품질 | ⚠️ 확인불가 | summary.json / decisions.jsonl "not found" |
| 3. 리소스 | ⚠️ 확인불가 | shell 외부명령 무응답 |
| 4. self_healing | ⚠️ 확인불가 | 파일 접근 불가 |
| 5. Bitget API | ⚠️ 확인불가 | orders 로그 접근 불가 |
| kill-switch | ✅ OK | engaged=false |

## 핵심 발견 (신뢰 가능 증거)

1. **MCP `bot_overview` 데이터가 2026-05-21T15:18 UTC 에 고정** — 오늘(05-29)과 8일 차이.
   - `mode: "unknown"`, `equity: null`, `positions: []`, `last_decision: null`
   - 별도 호출(`kill_switch_status`)도 동일하게 2026-05-21 타임스탬프 반환 → 런타임이 그 시점 이후 갱신 안 됨.
2. **`runtime_summary` → "runtime summary not found"** (`quant_runtime/summary.json` 부재)
3. **`recent_decisions` → "decisions log not found"** (`quant_runtime/decisions.jsonl` 부재)
4. **`live_supervisor_health.json` / `live_supervisor.log` 부재** (디렉토리에 없음)
5. **직전 정기 health audit 파일 = `_health_audit_20260523_0818.md`** — 약 6일 전이 마지막. 그 이후 4시간 주기 산출물 없음 → 스케줄 파이프라인도 함께 멈춤.

→ 결론: **paper-live 트레이딩 supervisor가 약 05-21~05-23 사이에 정지된 것으로 강하게 추정.** 실거래 손실 위험은 없으나(주문 안 나감), 페이퍼 검증/학습 루프가 6~8일간 중단.

## 도구 장애 (이번 실행 한정, 반드시 인지)

- Bash: `echo`는 동작하나 `ls/cat/wc/stat/pgrep/find` 등 외부 바이너리는 출력 0 (간헐적으로 이전 명령 출력 재반환 = 세션 desync).
- Read: git이 Modified로 보고한 JSON(`jackpot_paper_bot_v1_state.json`, `bb_squeeze_oos_summary.json`)도 빈 결과.
- 정상 동작: `echo`, quant-binance MCP 서버(단, 데이터 자체가 stale).
- 따라서 체크리스트 2~5번(0bps 비율, strategy vs adopted, score>0 누적, 로그 크기, 디스크, 메모리, self_healing, orders 429/5xx)은 **이번 실행에서 측정 불가**.

## 권장 조치 (우선순위)

1. **즉시(수동 확인 필요)**: 사용자 로컬 터미널에서
   - `pgrep -af quant_binance` — 프로세스 생존 확인
   - `ls -lt quant_runtime/ | head` — 런타임 산출물 최신 mtime 확인
   - supervisor 재기동 필요 시 기존 기동 스크립트로 재시작.
2. **데이터 경로 점검**: `quant_runtime/summary.json`, `decisions.jsonl`, `live_supervisor_health.json` 부재 원인 확인(경로 변경/삭제/미생성).
3. **감사 도구 신뢰성**: 이번 자동 실행의 shell I/O 장애가 환경 문제인지 재발 여부 다음 주기에 재확인.

## 텔레그램 알림 권장: 예 (CRITICAL)
"퀀트 봇 런타임 데이터 8일(05-21 이후) 정지 추정 + supervisor/summary 파일 부재. 로컬에서 프로세스 생존 및 재기동 확인 요망."
