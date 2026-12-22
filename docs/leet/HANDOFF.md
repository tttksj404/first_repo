# LEET 언어이해 생성 파이프라인 인수인계

마지막 갱신: 2026-12-22. 다른 맥에서 이어서 작업할 때 이 파일부터 읽는다.

## 다른 맥(맥북)에서 이어받기
1. 같은 Apple 계정으로 iCloud Drive와 Obsidian 보관함이 동기화되어 있어야 한다. 기출 텍스트, 원문, 생성 세트, 작업 폴더는 저작권 때문에 git에 없고 iCloud에만 있다.
   - 기출 텍스트: `~/Library/Mobile Documents/iCloud~md~obsidian/Documents/note/02. Resources/LEET/01. 기출 텍스트화`
   - 생성 세트·원문: `.../note/01. Areas/LEET-CBT` (원문은 `_sources/`)
   - 작업 폴더: `~/Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet_2027_quality/`
2. 레포를 받고 설치 스크립트를 돌린다.
   ```bash
   cd ~/first_repo && git pull origin main && tools/leet/install_on_mac.sh
   ```
   `generate-leet.md`를 `~/.claude/commands/`에 복사하고, `leet_validate.py`가 iCloud에 있는지 확인하고, 테스트를 돌린다.
3. 스킬과 스크립트에 `/Users/tttksj/first_repo` 절대경로가 있다. 레포 위치가 다르면 설치 스크립트가 경고한다.

## 작업 후 올리기 (항상)
작업을 마치면 이 파일의 "다음 작업"을 갱신하고 아래를 실행한다.
```bash
tools/leet/sync_push.sh "LEET: <무엇을 했는지>"
```
- 로컬 main은 보안 정리로 다시 쓴 origin/main과 공통 이력이 없다. 로컬 main을 그대로 푸시하면 지운 비밀값이 다시 올라간다. 그래서 이 스크립트는 origin/main 기반 워크트리(`~/.leet_sync_worktree`)에 LEET 파일만 복사해 커밋·푸시한다.
- `~/.claude/commands/generate-leet.md`와 iCloud `leet_validate.py`의 최신본도 레포 사본(`tools/leet/`)으로 함께 올라간다.
- 맥북에서 고친 뒤 이 맥으로 돌아오면: `git fetch origin && git show origin/main:tools/leet/claude_commands/generate-leet.md > ~/.claude/commands/generate-leet.md`로 스킬을 받고, 바뀐 스크립트는 `git checkout origin/main -- <파일>`로 받는다.

## 구성
| 파일 | 역할 |
|---|---|
| `tools/leet/claude_commands/generate-leet.md` | `/generate-leet` 스킬 본문(현재 v9.4b) |
| `tools/leet/leet_validate.py` | 형식 검증기(iCloud 원본의 사본) |
| `scripts/leet_blind_eval.py` | 블라인드 판정 build/judge/score |
| `scripts/leet_style_profile.py` | 5a 문체 게이트, 5f 선지 문체 게이트 |
| `scripts/leet_option_profile.py` | 5e 선지 프로파일 게이트 |
| `scripts/leet_source_audit.py` | 5g 원문 대조 게이트(2회 독립 감사, explanation 범주 3개까지) |
| `scripts/leet_structure_gate.py` | 1.2단계 기출 골격 배정(plan)과 5h 구조 게이트(check) |
| `scripts/leet_stitch_gate.py` | 5i 발췌·연결 게이트(원문↔지문 문장 정렬, 6지표) |
| `scripts/data/leet_structure_profile.json` | 기출 60지문 분야별 구조 분포(통계만, 원문 없음) |
| `scripts/leet_solve_gate.py`, `scripts/leet_quality_critic.py` | 5c 정답 유일성, 5d 비평 |

## 지금까지 확인한 것
- 판정 모델(Opus 5.5)은 2024~2026 기출을 기억하고 있어서, 오염되지 않은 비교군은 2027 기출뿐이다.
- 본문 블라인드 판정(지문만, 5회): v9.4b(verify96)가 사전 등록 기준 7개를 모두 통과했다. 생성 71.2 대 2027 기출 67.2, AUC 0.431.
- 그런데 구조 분석(2022~2027 기출 60지문 vs 생성 27지문)에서 생성 지문은 분야와 상관없이 '통설 비판→평가 확정' 틀 하나로 쓰고 있었다.
  - 통설비판·대안: 기출 8%, 생성 37%
  - 서술자 입장주장: 기출 15%, 생성 59%
  - 평가확정 결말: 기출 22%, 생성 63%
- 발췌 방식도 기출과 달랐다(기출 원출처 20지문 역추적).

  | 항목 | 기출 | 생성 |
  |---|---|---|
  | 출처 | 개론서·원전도 쓰고, 25%는 출처 2~3개를 합침 | 논문 1편만 |
  | 압축 | 1/4~1/20 | 1/2~1/5 |
  | 수치 | 70%가 0개 | 70%에 남음 |
  | 출제자 개념 보충 | 1.8문장 | 0문장 |
  | 원저자 입장 | 45%가 중립화하거나 다른 입장과 병치 | 그대로 따름 |

- v9.5에서 반영한 것:
  - 분야별 구조 배정과 5h 구조 게이트
  - 출처·압축·수치·보충·입장 규칙
  - 원문 대조 감사의 explanation 범주
- 상세 근거는 iCloud 작업 폴더의 `struct/FINDINGS.md`, `verify96/RESULT.md`, `diag/DIAGNOSIS.md`에 있다.

- v9.6에서는 같은 분야 기출(2022~2026) 한 편의 논리 골격을 통째로 배정한다. 골격은 문단 역할 순서, 입장 수, 사례 수, 장치, 추론 부담이다. 5h가 문단 거리 ≤0.45와 수치 항목 ±1을 확인한다. 2027 기출은 판정 비교군이라 골격으로 쓰지 않는다.
- verify97(v9.5)은 Day116~118 세 세트만 만들고 중단했다. v9.6으로 넘어갔기 때문이다.
- v9.7: 기출 13지문의 원출처 본문을 문장 단위로 정렬해 보니, 생성 지문은 원문을 그대로 옮기거나 줄이기만 한 문장이 많고(0.37 대 기출 0.14), 다시 쓴 문장과 출제자 연결·설명 문장이 적고(0.08/0.04 대 0.35/0.20), 문장당 원문 용어가 많았다(4.1 대 1.5). 스킬 2.6단계에 문장 단위 이식 절차를 넣고 5i 게이트를 추가했다. 이 게이트는 기출 13/13을 통과시키고 이전 생성 0/9를 통과시켰다.
- verify98(v9.6)은 Day125~127, 130 네 세트까지 만들고 v9.7로 넘어갔다. 네 세트 모두 5h 골격 게이트를 통과했다.
- 2026-12-21: `/generate-leet`(v9.5)로 CBT 폴더에 `LEET_언어_Day116_대헌장제39조의해석.md`를 만들었다(원문: Vinogradoff 1917). 5h 구조(배정 작품·텍스트해석/함의·적용과 불일치)와 5e strong_lures=1(기준 2)이 미달로 남았다.

## 다음 작업
0. **현재 결론 (2026-12-22 정오)**: v9.4b가 가장 낫다. 스킬도 v9.4b로 되돌려 설치했다.
   - verify101: v9.9a(골격 강제 배정) 57.3, 같은 회차 v9.4b 69.4, 2027 기출 67.0 → 골격 배정 기각.
   - 같은 원문 짝비교(pair1~3, 원문 29편): 골격 길잡이, 기출 전문 제시, 최소 퇴고, 논리 한 문장, 표지 제거 모두 이득이 없었다. 표는 `docs/leet/experiments/pair_RESULTS.md`에 있다.
   - 점수는 작성 규칙보다 원문에 더 좌우된다(같은 원문을 다른 방식으로 써도 상관 0.5~0.86).
   - 교훈: 구조·정렬 비율을 목표로 삼으면 나빠진다. 새 규칙은 블라인드 판정으로 확인한 뒤에만 스킬에 넣는다.
1. **pair4 (완료)**: v9.4b가 새 원문 18편에서 P1~P3를 모두 통과했다(65.6 대 기출 64.8, AUC 0.507). N은 기각. 독자논증 원문 우선 규칙을 스킬 2.6에 넣었다.
   - **pair6 (완료, 불통과)**: 기출 7편과 나란히 놓고 고르게 하니 정답률 65.1%(기준 60%). 독자논증 원문만 보면 54.0%(사후 분석).
   - `claude -p` 로그인이 만료되면 빈 결과로 끝나고도 DONE이 찍힌다. 끝난 뒤 지문·판정 파일 수를 반드시 센다.
2. **pair5 (완료, 기각)**: 변환 과정을 지시로 준 T·P·M 모두 v9.4b를 넘지 못했다. 규칙을 뺀 P·M은 37~42점으로 크게 나빴다.
   - **pair7 (완료)**: v9.4b 그대로는 64.3%로 불통과, 초고 3편 중 고르기(S)는 54.0%로 통과, 고쳐 쓰기(R)는 기각.
   - **주의: 지문은 아직 기출 재현이 아니다.** pair8의 통과는 작업자가 정한 중간 기준(정답률 60% 이하)을 넘었다는 뜻이고, 스킬을 v9.4b에서 v10으로 바꿀 근거일 뿐이다. 2027 기출 7편 가운데 1-3, 4-6, 19-21은 82~100%로 기출임을 알아맞힌다. 지문 개선을 계속한다.
   - **pair9 (완료, 불통과)**: 비교 기출을 34편으로 늘리자 v10도 정답률 77.8%로 들킨다. 새 목표는 새 기출 27편 기준 정답률 55% 이하, 구간 상한 60% 이하.
   - **pair10~12 (완료, 탐색)**: 섞은 초고 풀에서 고른 M이 62.5%로 가장 낫다(진짜 2027 참고선 57.4%).
   - **pair13 (진행 중)**: W 3편 + X 3편 → 고르기 → 75점 관문 → 감사를 새 원문 16편으로 확인한다. 실행 `cd ~/.cache/leet_work/pair13 && /usr/local/bin/python3 go13.py`(있는 결과는 건너뛴다).
   - **pair8 (중간 기준 통과, v10으로 교체)**: 생산 절차가 기준을 모두 통과했다(단독 77.5 대 기출 72.6, 나란히 비교 54.5%, 감사 22/22). 스킬 v10으로 넣었고 `scripts/leet_passage_make.py`가 실행한다. 한계는 `pair_RESULTS.md`에 있다.
   - **다음: 문항 단계**. 통과한 지문 22편(`pair8/psg/*_F.txt`)에 문항을 붙여 세트 전체를 2027 기출과 비교한다.
   - 판정·코딩 호출은 반드시 `run_coder(..., lite=True)`를 쓴다(호출당 약 4.6만 토큰 절약).
3. <보기> 설계 수정: 생성 <보기>의 사례가 지문 조건에 1:1로 대응한다는 지적이 있다. 지문이 끝난 뒤에 한다.
4. `cbt_integration._list_cbt_files` 경로 버그: `LEET-CBT/{언어이해,추리논증}/CBT_*.md`를 찾는데 실제 파일은 `LEET-CBT/LEET_*_Day*.md`다.
5. 지문+문항 세트 전체 블라인드 판정은 다시 해야 한다.
- 짝비교 원자료는 `~/.cache/leet_work`(원래 맥)와 iCloud 작업 폴더 `pairs/`에 있다.

## 실험 기록 위치 (iCloud가 없는 컴퓨터용)
- `docs/leet/experiments/`: 각 검증의 사전 등록(PREREG)과 결과(RESULT), 구조 분석 요약(struct_FINDINGS)
- `tools/leet/analysis/`: 판정·구조·정렬 분석 스크립트 사본. 경로는 iCloud 작업 폴더 기준이라 iCloud가 없는 곳에서는 경로를 바꿔야 한다.
- 기출 텍스트, 원문, 생성 세트, 판정 원자료는 저작권과 용량 때문에 iCloud에만 있다.
