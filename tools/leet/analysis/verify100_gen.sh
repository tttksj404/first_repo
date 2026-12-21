#!/bin/zsh
# usage: gen.sh "80:법학" "83:사회학" ...
W="$HOME/Library/Mobile Documents/com~apple~CloudDocs/_session_data/leet_2027_quality/verify100"
cd /Users/tttksj/first_repo
for spec in "$@"; do
  d=${spec%%:*}; fld=${spec#*:}
  env -u CLAUDECODE ~/.local/bin/claude -p "/generate-leet 언어이해 1세트. Day 번호는 반드시 ${d}을 쓴다(파일명 LEET_언어_Day${d}_주제.md). 분야는 ${fld}이며 주제는 이 분야에서 직접 고른다." --model claude-opus-5-5 --output-format json --max-budget-usd 8 --dangerously-skip-permissions < /dev/null > "$W/run_${d}.json" 2> "$W/run_${d}.err"
  echo "DONE $d exit=$?"
done
