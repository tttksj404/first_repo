#!/usr/bin/env bash
# 다른 맥(맥북)에서 LEET 파이프라인을 이어서 쓰기 위한 설치. 레포를 pull한 뒤 한 번 실행한다.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
CMD="$HOME/.claude/commands"; mkdir -p "$CMD"
if [ -f "$CMD/generate-leet.md" ] && ! cmp -s "$CMD/generate-leet.md" "$REPO/tools/leet/claude_commands/generate-leet.md"; then
  cp "$CMD/generate-leet.md" "$CMD/generate-leet.md.bak.$(date +%Y%m%d%H%M%S)"
fi
cp "$REPO/tools/leet/claude_commands/generate-leet.md" "$CMD/generate-leet.md"
ICL="$HOME/Library/Mobile Documents/com~apple~CloudDocs"
if [ -d "$ICL" ]; then
  [ -f "$ICL/leet_validate.py" ] && ! cmp -s "$ICL/leet_validate.py" "$REPO/tools/leet/leet_validate.py" \
    && echo "주의: iCloud leet_validate.py가 레포 사본과 다름(iCloud 동기화 대기 중일 수 있음). 레포 사본으로 덮지 않음."
  [ -f "$ICL/leet_validate.py" ] || cp "$REPO/tools/leet/leet_validate.py" "$ICL/leet_validate.py"
else
  echo "주의: iCloud Drive 없음. 기출·원문·작업 폴더는 iCloud에 있으므로 같은 Apple 계정 로그인이 필요."
fi
# 스킬과 스크립트의 절대경로는 /Users/tttksj/first_repo 기준이다
[ "$REPO" = "/Users/tttksj/first_repo" ] || echo "주의: 레포 위치가 $REPO 이다. generate-leet.md의 /Users/tttksj/first_repo 경로를 맞춰야 한다."
command -v claude >/dev/null || echo "주의: claude CLI 없음"
python3 -m pytest -q "$REPO/tests/test_leet_blind_eval.py" 2>&1 | tail -1
echo "설치 완료. 다음 작업은 $REPO/docs/leet/HANDOFF.md"
