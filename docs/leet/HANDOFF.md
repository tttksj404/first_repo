# LEET 언어이해 생성 파이프라인 인수인계

마지막 갱신: 2026-12-21. 다른 맥에서 이어서 작업할 때 이 파일부터 읽는다.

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
| `tools/leet/claude_commands/generate-leet.md` | `/generate-leet` 스킬 본문(현재 v9.9a) |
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
0. **현재 결론 (2026-12-22)**: v9.5~v9.8은 블라인드 판정에서 크게 떨어졌다(같은 판정자 기준).
   | 버전 | 평균 |
   |---|---|
   | v9.4b | 71.4 |
   | v9.6 | 48.6 |
   | v9.7 | 53.2 |
   | v9.8 | 40.4 |
   - 원인: 반복 요약 결말, 메타 전환문, 잦은 개념 풀이.
   - 그래서 스킬을 v9.4b + 기출 골격 이식(v9.9a)으로 되돌렸다. 종합정리 결말 골격은 제외했다. 상세는 `docs/leet/experiments/verify100_RESULT.md`에 있다.
   - 교훈: 문장 기능 비율(정렬 지표)을 목표로 삼으면 판정이 나빠진다. 새 규칙은 반드시 블라인드 판정으로 확인한 뒤 유지한다.
1. verify101 상태 (2026-12-22): 9세트를 동시에 돌렸지만 사용량 한도로 모두 지문까지만 쓰고 멈췄다(문항·게이트 미완성).
   - Day152~160 미완성 파일을 `verify101/incomplete_bak/`로 옮긴다(`LEET-CBT/LEET_언어_Day15[2-9]_*`, `Day160_*`, `_sources/Day15*`·`Day160_*`).
   - Day157(철학·윤리, `LEET_언어_Day157_의무와공덕.md`)은 2026-12-22 수동 /generate-leet로 완성했다. 전 게이트 PASS(구조·원문 대조·풀이·선지 프로파일은 문항 전면 재생성 1회 후 통과, critic 5→6). Day154(경제학, `LEET_언어_Day154_소득불평등도의개념.md`)도 2026-12-22 수동으로 완성했다. 원문 유경준(2007) 노동경제논집. 문체·원문 대조·풀이·validate는 PASS다. 구조 게이트는 문단 거리 0.57로 2회 개정 후에도 미달이었고, 선지 프로파일은 매력 오답 1개로 미달이었다(전면 재생성 2회). critic은 5였다. 나머지 7개만 다시 만든다.
   - 그다음 `verify101/gen.sh "152:법학"`처럼 다시 생성한다. 사전 등록과 판정 스크립트(`build_and_score.py`, `audit_secondary.py`)는 준비돼 있다.
1. verify101: v9.9a로 새 9세트(Day152~160)를 만든다.
   - 블라인드 기준(verify96과 같다)으로 판정한다.
   - 골격 이식이 블라인드 점수를 해치지 않는지 본다(v9.4b 71.4가 대조군).
   - 작업 폴더 `verify101/`
   - 실패하면 골격 이식도 빼고 v9.4b 그대로 둔다.
2. <보기> 설계 수정: 생성 <보기>의 사례 P~S가 지문 조건에 1:1로 대응한다는 판정자 지적이 있다. 2027 기출 <보기> 13개(`real/verbal_2027_clean.json`)를 코딩해 규칙과 게이트를 만든다.
3. `cbt_integration._list_cbt_files` 경로 버그: `LEET-CBT/{언어이해,추리논증}/CBT_*.md`를 찾는데, 실제 파일은 `LEET-CBT/LEET_*_Day*.md`다.
4. 문항 세트 전체(지문+문항) 블라인드 판정은 v9.5 이후 다시 해야 한다.

## 실험 기록 위치 (iCloud가 없는 컴퓨터용)
- `docs/leet/experiments/`: 각 검증의 사전 등록(PREREG)과 결과(RESULT), 구조 분석 요약(struct_FINDINGS)
- `tools/leet/analysis/`: 판정·구조·정렬 분석 스크립트 사본. 경로는 iCloud 작업 폴더 기준이라 iCloud가 없는 곳에서는 경로를 바꿔야 한다.
- 기출 텍스트, 원문, 생성 세트, 판정 원자료는 저작권과 용량 때문에 iCloud에만 있다.
