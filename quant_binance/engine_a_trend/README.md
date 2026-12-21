# Engine A — Vol-Targeted Trend (BTC/ETH SMA200)

멀티세션 전수탐색 + OpenRouter 3사 교차검증으로 확정된 유일 +EV 전략의 프로덕션 구현.
**검증값**: OOS(2024-26) CAGR 29.2% / MDD 30.7% / Sharpe 1.01 / Calmar 0.95. 알파 아닌 베타(크립토 상승 의존).

## 전략
- BTC+ETH 50/50, 일봉 SMA200: 종가>SMA=보유, 아래=현금. **숏 없음.**
- 변동성 타겟팅: `size = clip(0.60 / 실현변동성(30일), 0, 1.5)`. 고변동기 디레버.
- 일 1회(00:10 UTC) 결정. 룩어헤드 불가(과거 마감봉만).

## 파일
| 파일 | 역할 |
|---|---|
| `trend_engine.py` | 결정모듈(순수함수). 불변식 I1-I5. |
| `executor.py` | reconciliation 주문 + 안전게이트. DRY_RUN 디폴트. |
| `daemon.py` | `live-once`(일 1회) / `verify N`(과거 리플레이) |
| `kill_switch.json` | `{"armed":true}` 시 즉시 전량 현금화 |

## 검증 증거 (HIGH-risk 5게이트 충족)
- 불변식 런타임강제: 엔진 I1-I5 + executor I1-I4
- 스모크: `daemon.py live-once` 클린
- Adversarial QA: 결정모듈 22/22 (`qa_results.json`) + 안전 5/5 (`safety_results.json`)
- 라이브가드: `ENGINE_A_LIVE=I_UNDERSTAND_LIVE_RISK` 없으면 실주문 불가(NotImplementedError로 안전실패)
- 회로차단: kill_switch + 일일손실 −15% (둘 다 발동 테스트됨)
- 파이프라인: 500일 리플레이 에러 0, 불변식 유지

## 배포 (DRY_RUN 페이퍼)
```bash
./deploy/deploy.sh <user@host>     # systemd user timer, 매일 00:10 UTC oneshot
systemctl --user list-timers engine_a.timer
tail -f ~/engine_a_trend/engine_a.log
```

## 긴급 정지
```bash
echo '{"armed":true,"reasons":["manual"]}' > ~/engine_a_trend/kill_switch.json
# 다음 실행에서 전량 현금화 + halt
```

## 라이브 전환 (⚠️ 사용자 명시 승인 필수)
1. `executor.py`의 LIVE 주문경로(현재 NotImplementedError)에 ccxt `create_order` 배선 — 별도 작업.
2. `engine_a.service`에 `Environment=ENGINE_A_LIVE=I_UNDERSTAND_LIVE_RISK` 추가.
3. 소액($7)부터, kill_switch·일일손실 한도 확인 후.
**승인 전까지 DRY_RUN 페이퍼만.**
