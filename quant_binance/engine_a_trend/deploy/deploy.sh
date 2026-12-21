#!/usr/bin/env bash
# Engine A 배포 — systemd user timer (일봉 oneshot, 재부팅 생존, mac 비의존).
# usage: ./deploy.sh <user@host>   예: ./deploy.sh oracle@g185
set -euo pipefail
HOST="${1:?usage: deploy.sh user@host}"
SRC="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE="engine_a_trend"

echo "[1/5] 원격 디렉토리 + 코드 전송 -> $HOST:~/$REMOTE"
ssh "$HOST" "mkdir -p ~/$REMOTE ~/.config/systemd/user"
scp "$SRC"/{trend_engine.py,executor.py,daemon.py,live_broker.py,validate_live.py,kill_switch.json,requirements.txt} "$HOST:~/$REMOTE/"

echo "[2/5] 의존성"
ssh "$HOST" "cd ~/$REMOTE && python3 -m pip install --user -q -r requirements.txt"

echo "[3/5] systemd unit 설치"
scp "$SRC"/deploy/engine_a.{service,timer} "$HOST:~/.config/systemd/user/"

echo "[4/5] enable + start timer (DRY_RUN — 실주문 차단 상태로 배포)"
ssh "$HOST" "systemctl --user daemon-reload && systemctl --user enable --now engine_a.timer && loginctl enable-linger \$(whoami) || true"

echo "[5/5] 상태"
ssh "$HOST" "systemctl --user list-timers engine_a.timer --no-pager; echo '--- 즉시 1회 테스트 실행 ---'; systemctl --user start engine_a.service; sleep 3; tail -5 ~/$REMOTE/engine_a.log"
echo "DONE — DRY_RUN 페이퍼 상태로 배포됨. 라이브 전환은 engine_a.service에 ENGINE_A_LIVE=I_UNDERSTAND_LIVE_RISK 추가 후 사용자 승인 시."
