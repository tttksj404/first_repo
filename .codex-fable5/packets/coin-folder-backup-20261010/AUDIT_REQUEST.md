# coin 폴더 원격 보존 및 로컬 삭제 감사 요청

상태: Git main/backup branch/tag 푸시, Release 업로드 및 전체 원격 바이트 재수신 검증 후 로컬 coin 폴더와 업로드 staging 파일을 삭제했다. 독립 Codex 검증은 PASS이다. 실제 외부 Fable5 제공자는 호출되지 않았고 해당 감사 판정은 PENDING이다.

사용자는 `/Users/tttksj/Documents/ChatGPT/coin` 전체 최신 자료의 GitHub 보존과 이 PC의 정확히 그 폴더 삭제를 명시적으로 승인했다. 최신 원격 main의 부모 9fb81d447c8dd0bd0c087001221c8362ff443edf 위에 4개 handoff metadata 파일만 추가했고 커밋은 1ebf4e83347109ef80f222600432f8b6bd75ce76, tree는 f3b98cac6c91093594b423bdd83b0ffd34d3ca80이다. 기존 로컬 5개 브랜치/3개 태그도 원격에서 보존 검증했다.

원본의 재생성 가능한 의존성을 제외한 모든 자료는 실제 파일/디렉터리/심볼릭 링크 전수 조사로 계정화했다. 원격용 파일 143483개는 2212581444바이트 압축본(sha256 1412d8df161c2c9a8a3036fac52d085a4794761963d6e30333c9595ed33e10e6)에 담겨 있고 3개 Release part로 분할했다. 인증정보 또는 안전하게 원격 검사할 수 없는 개인 파일 134개(210548568바이트), 외부 링크 1163개의 metadata와 Git 설정/ref 파일 7개는 별도 0700 vault에 보존했다. 원격 브랜치/태그로 복구되지 않는 Codex checkpoint TREE ref 2개와 고유 객체 8487개도 별도 pack/idx/rev 3개 파일로 같은 vault에 보존하고 객체 집합과 각 파일의 SHA를 독립 검증했다. checkpoint pack은 790207349바이트이며 vault 전체는 약 0.93GiB이다.

GitHub: https://github.com/tttksj404/coin
Release: https://github.com/tttksj404/coin/releases/tag/coin-folder-backup-20261010
원격 main, codex/coin-folder-backup-20261010, coin-folder-backup-20261010 tag는 모두 1ebf4e83347109ef80f222600432f8b6bd75ce76 이다. manifest SHA-256은 6764d15121c656ecfefc2424c414d4f917bd8162ec28f925b5f8fe7aea4c0387 이다.

증거 루트: /Users/tttksj/Library/Logs/CodexCleanup/coin-folder-backup-20261010
- contract.json: 사용자 승인, exact target, Git 원본 상태, 보호 대상.
- independent-snapshot-verification.json: 실제 아카이브·원본 전수 SHA 및 분할 파일 검증 PASS.
- independent-fixture-final.json, independent-fixture-extra.json: 복구 fixture 6개와 추가 거부 시나리오 3개 PASS; 실제 vault 불변 확인.
- independent-cleanup-helper-final.json: final helper read-only 독립 검토 PASS, blocking finding 0.
- local-refs-remote-verification.json: 기존 8개 refs 원격 SHA 보존.
- git-local-settings-vault-verification.json: Git 설정/ref 파일 7개 별도 보존.
- git-checkpoint-vault-verification.json, independent-checkpoint-direct-verification.json: checkpoint ref 2개와 고유 객체 8487개, pack/idx/rev 보존·객체 집합 검증 PASS.
- snapshot/manifest.json, snapshot/README_KO.md, snapshot/restore.py, snapshot/verification.json: 보존·복구 metadata.
- publish-state.json: 단계별 원격 게시 상태.
- remote-verification.json: 게시 후 전체 3parts의 원격 바이트 재수신 SHA, Git blob/tree/refs 검증 13개 모두 PASS.
- independent-predelete-verification.json: 삭제 전 gate PASS.
- deletion-journal.json: exact source 삭제 및 staging 정리, 보호 대상 전후 검증. phase=deleted_and_verified.
- independent-postdelete-verification.json: 삭제 후 실제 원격/로컬 독립 검증 16개 모두 PASS.
- additional-cache-cleanup.json: UV 캐시 정리는 사용 중 lock 때문에 returncode 2로 중단. 강제 삭제 없이 보호 경로 및 vault 불변 확인. 이 시도를 성공한 공간 확보로 계산하지 않는다.
- independent-final-storage-verification.json, final-evidence.json, RESULT_KO.md: 마지막 저장공간 측정과 결과 기록.

감사 범위는 보존 누락, 인증정보 원격 노출, Git 최신 main/refs 및 로컬 checkpoint 손실, exact delete scope, source/vault hash gate, remote full download SHA gate와 보호된 활성 runtime 보존이다. 구현자 자기 완료 보고나 독립 Codex 검증을 외부 Fable5 감사 PASS로 간주하지 않는다. PASS/NEEDS_FIX/FAIL 판정 전에는 실제 외부 감사 대기 상태를 유지한다. 실제 6GB 복원 디렉터리를 두 번째로 생성하지 않은 제한은 archive 전수 파일 SHA 검증과 의미 있는 독립 round-trip/refusal fixture 검증으로 구분하여 기록했다. APFS 공유 블록 및 실행 중인 다른 작업 때문에 폴더의 할당 크기와 실제 확보한 공간은 같지 않으며, 현재 여유 공간은 마지막 df 측정값을 따른다. 이 작업은 전체 디스크 사용률이나 다른 대용량 개인 폴더의 삭제를 완료했다는 주장을 하지 않는다.
