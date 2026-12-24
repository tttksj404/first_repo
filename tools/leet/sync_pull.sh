#!/usr/bin/env bash
# 다른 컴퓨터가 올린 LEET 파일을 이 폴더로 받는다. sync_push.sh가 올리기 전에 부른다.
#   sync_pull.sh <레포> <지난번 맞춘 커밋> <지금 origin 커밋> <경로...>
# 이 컴퓨터에서 고치지 않은 파일만 바꾼다. 양쪽이 고친 파일은 이 컴퓨터 것을 두고 알린다.
set -euo pipefail
REPO="$1"; BASE="$2"; NEW="$3"; shift 3
[ "$BASE" = "$NEW" ] && exit 0
git -C "$REPO" diff --name-status -z --no-renames "$BASE" "$NEW" -- "$@" | while IFS= read -r -d '' st && IFS= read -r -d '' f; do
  old=$(git -C "$REPO" rev-parse -q --verify "$BASE:$f" 2>/dev/null || true)
  new=$(git -C "$REPO" rev-parse -q --verify "$NEW:$f" 2>/dev/null || true)
  cur=""; if [ -f "$REPO/$f" ]; then cur=$(git -C "$REPO" hash-object "$REPO/$f"); fi
  if [ "$cur" = "$new" ]; then continue; fi
  if [ -n "$cur" ] && [ "$cur" != "$old" ]; then echo "sync: 양쪽이 고쳤다. 이 컴퓨터 것을 둔다: $f"; continue; fi
  if [ "$st" = D ]; then rm -f "$REPO/$f"; echo "sync: 지움 $f"; continue; fi
  mkdir -p "$(dirname "$REPO/$f")"; git -C "$REPO" show "$NEW:$f" > "$REPO/$f"
  if git -C "$REPO" ls-tree "$NEW" -- "$f" | grep -q '^100755'; then chmod +x "$REPO/$f"; fi
  echo "sync: 받음 $f"
done
