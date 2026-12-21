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
| `tools/leet/claude_commands/generate-leet.md` | `/generate-leet` 스킬 본문(현재 v9.8) |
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
0. verify99(v9.7)
   - 완성 5세트(Day134~136, 139, 140)를 외부 재정렬해 보니 기출 쪽으로 옮겨 갔지만 기출 중앙값에는 못 미쳤다.
     - 출제자 문장 0.10 대 0.20
     - 그대로 옮기기 0.28 대 0.14
     - 다시 쓰기 0.12 대 0.35
     - 문장당 용어 3.1 대 1.5
   - 미완성 4세트는 `verify99/incomplete_bak/`로 옮겼다.
   - v9.8: '메모 카드 → 원문 닫고 쓰기'(4c)를 넣고, 5i 기준을 기출 하위 25% 선으로 올렸다(2지표까지 허용, 기출 11/13 통과, 기존 생성 0/14).
1. verify100: v9.8로 새 9세트(Day143~151)를 만든다.
   - 블라인드 기준(verify96과 같다)
   - 골격 일치
   - 발췌 지표: 외부 재정렬 중앙값이 기출 하위 25% 선 이상
   - 작업 폴더 `verify100/`
   - 진행: Day150(공학·기술, 슬라이딩 윈도우와 순서 번호) 완성. 전 게이트 통과(5i writer 0.10 경고, 지문 1,673자로 기술 상한 1,650 초과). 남은 Day 번호는 iCloud 폴더에서 확인한다.
   - 진행: Day151(예술·문학, 음악적 표현성과 시뮬레이션 이론, 원문 정혜윤 2017 인문논총) 완성. 전 게이트 통과(5i writer 0.17·terms 2.41 경고, 5g unsupported 0, 5h 골격 R2024_16-18 일치, critic 6, 1,527자).
   - 진행: Day149(생명과학, TCR 운동학적 교정 모형, 원문 Shi·Yin·Chen 2024 Front. Immunol.) 완성. 5a·5g·5i·5c·5d(critic 6)·5e·5f 통과, 1,520자. ⚠ 5h n_positions 배정 0 대 실제 3(재결합·되먹임 수정 모형을 별개 입장으로 코딩, 3회 개정 후에도 남음).
   - 진행: Day146(사회학, 종교경제 모델의 적용 범위, 원문 Ng Ka Shing 2013 北海道大 研究論集 13) 완성. 전 게이트 통과(5a·5g·5h·5i·5c·5e·5f, 5i rewrite 0.15·terms 4.23 경고). 5d critic 5→5. 지문 1,501자·6문단. 5h·5i는 지문을 두 번 다시 써서 통과.
   - 진행: Day144(정치학, 비지배 자유와 동등 판단 테제, 원문 Moen 2020 ANU 박사논문 1장) 완성. 5a·5g·5c·5d(critic 6)·5f 통과. ⚠ 5h 결말 함의·적용→평가확정 판정, 5i writer 0.07·rewrite 0.04·terms 2.79 등 5지표 미달(재시도 한도 소진), 5e strong_lures 1(기준 2). 지문 1,672자.
   - 진행: Day147(역사, 고임금 경제론과 수방적공의 임금, 원문 Humphries·Schneider 2016 Oxford WP 145 + 2020 EHR 응답) 완성. 전 게이트 통과(5h 골격 R2024_19-21 일치, 5i writer 0.07 경고, 5g connector 2, 5e strong_lures 2, critic 6). 지문 1,609자·6문단. 지문 3회, 선지 2회 개정.
   - 진행: Day148(철학·윤리, 강압과 기준선, 원문 Anderson「Coercion」SEP §2.2–2.4) 완성. 5a·5g·5i(writer 0.06·terms 2.29 경고)·5c·5d(critic 6)·5f 통과, 1,694자·5문단. ⚠ 5h macro 배정 사상가논지재구성 대 실제 견해대립·평가(5회 코딩 중 1회만 일치, 나머지 항목은 통과). ⚠ 5e strong_lures 0~1(선지 개정 2회·문항 전면 재생성 2회 후에도 미달, 코더 판정 편차 큼).
   - 진행: Day143(법학, 결과 발생의 불가능과 불능미수, 원문 대법원 2018도16002 전원합의체 판결) 완성. 전 게이트 통과(5a·5g connector 4·5h 골격 R2023_1-3 일치·5i writer 0.19·copy 0.31 경고·5c·5d critic 5→6·5e strong_lures 3·5f). 1,589자·5문단·26문장. 5h·5i는 같은 지문에서도 통과/실패가 갈려 4회 재작성 후 통과, 문항은 critic 지시로 1회 전면 재생성.
2. <보기> 설계 수정: 생성 <보기>의 사례 P~S가 지문 조건에 1:1로 대응한다는 판정자 지적이 있다. 2027 기출 <보기> 13개(`real/verbal_2027_clean.json`)를 코딩해 규칙과 게이트를 만든다.
3. `cbt_integration._list_cbt_files` 경로 버그: `LEET-CBT/{언어이해,추리논증}/CBT_*.md`를 찾는데, 실제 파일은 `LEET-CBT/LEET_*_Day*.md`다.
4. 문항 세트 전체(지문+문항) 블라인드 판정은 v9.5 이후 다시 해야 한다.
