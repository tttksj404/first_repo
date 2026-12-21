#!/bin/sh
set -eu

EVENTS="${1:-/Users/tttksj/first_repo/quant_runtime_paper50/forensics/events.jsonl}"
MAX_BYTES="${MAX_BYTES:-1073741824}"
KEEP_BYTES="${KEEP_BYTES:-209715200}"
LOG="${LOG:-/Users/tttksj/first_repo/quant_runtime_paper50/_forensics_rotate.log}"

mkdir -p "$(dirname "$LOG")"

if [ ! -f "$EVENTS" ]; then
  exit 0
fi

size="$(stat -f%z "$EVENTS")"
if [ "$size" -le "$MAX_BYTES" ]; then
  exit 0
fi

tmp="${EVENTS}.tail.tmp"
tail -c "$KEEP_BYTES" "$EVENTS" > "$tmp"
mv "$tmp" "$EVENTS"

new_size="$(stat -f%z "$EVENTS")"
printf '%s rotated %s from %s to %s bytes\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$EVENTS" "$size" "$new_size" >> "$LOG"
