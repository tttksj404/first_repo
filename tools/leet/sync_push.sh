#!/usr/bin/env bash
# LEET 파이프라인을 origin/main에 올린다(이 맥 → GitHub → 다른 맥북).
# 로컬 main은 보안 정리로 다시 쓴 origin/main과 공통 이력이 없어서 그대로 푸시하면 안 된다.
# 그래서 origin/main에서 만든 별도 워크트리에 LEET 파일만 복사해 커밋·푸시한다.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
WT="${LEET_SYNC_WT:-$HOME/.leet_sync_worktree}"
MSG="${1:-LEET: 파이프라인 동기화}"
FILES=(
  scripts/leet_blind_eval.py scripts/leet_option_profile.py scripts/leet_style_profile.py
  scripts/leet_source_audit.py scripts/leet_passage_make.py scripts/leet_passage_v11.py scripts/leet_style_profiles.json scripts/leet_structure_gate.py scripts/leet_stitch_gate.py scripts/leet_solve_gate.py
  scripts/leet_quality_critic.py scripts/leet_official_textify.py scripts/leet_vision_ocr.swift
  scripts/leet_nightly_review/cbt_integration.py scripts/data/leet_structure_profile.json
  tests/test_leet_blind_eval.py tests/test_leet_official_textify.py
  tools/leet docs/leet
)
# 이 맥의 스킬·검증기 최신본을 레포 사본으로 가져온다
# 이 컴퓨터 것이 레포 사본보다 새것일 때만 가져온다(받은 컴퓨터의 옛 판이 최신본을 덮지 않게)
newer() { if [ "$1" -nt "$2" ]; then cp "$1" "$2"; fi; }
newer "$HOME/.claude/commands/generate-leet.md" "$REPO/tools/leet/claude_commands/generate-leet.md"
newer "$HOME/Library/Mobile Documents/com~apple~CloudDocs/leet_validate.py" "$REPO/tools/leet/leet_validate.py"

git -C "$REPO" fetch -q origin main
# 다른 컴퓨터가 올린 것을 먼저 받는다. 받지 않고 올리면 아래 rsync --delete가 그쪽 작업을 지운다.
NEW="$(git -C "$REPO" rev-parse origin/main)"; BASEF="$(git -C "$REPO" rev-parse --absolute-git-dir)/leet_sync_base"
if [ -f "$BASEF" ]; then "$REPO/tools/leet/sync_pull.sh" "$REPO" "$(cat "$BASEF")" "$NEW" "${FILES[@]}"; fi
if [ ! -d "$WT/.git" ] && [ ! -f "$WT/.git" ]; then
  git -C "$REPO" worktree add -q -B leet-sync "$WT" origin/main
else
  git -C "$WT" checkout -q -B leet-sync origin/main
fi
for f in "${FILES[@]}"; do
  mkdir -p "$WT/$(dirname "$f")"
  if [ -d "$REPO/$f" ]; then rsync -a --delete "$REPO/$f/" "$WT/$f/"; else cp "$REPO/$f" "$WT/$f"; fi
done
cd "$WT"
"${LEET_PY:-python3}" -m pytest -q tests/test_leet_blind_eval.py tests/test_leet_official_textify.py >"$WT/.leet_sync_pytest.log" 2>&1 \
  || { echo "sync: 워크트리 테스트 실패, 푸시 중단 ("$WT/.leet_sync_pytest.log")"; exit 1; }
git add -- "${FILES[@]}"
if git diff --cached --quiet; then echo "$NEW" > "$BASEF"; echo "sync: 변경 없음"; exit 0; fi
git commit -q -m "$MSG

Co-Authored-By: ${LEET_COAUTHOR:-Claude Opus 5.6} <noreply@anthropic.com>"
git push -q origin HEAD:main
git rev-parse HEAD > "$BASEF"
echo "sync: pushed $(git rev-parse --short HEAD) → origin/main"
