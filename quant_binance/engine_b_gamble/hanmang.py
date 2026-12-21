#!/usr/bin/env python3
"""한탕 CLI — 검증된 gamble_campaign 위 얇은 래퍼(돈 로직 없음, 호출만).

목표지향 bold-play 캠페인: 시작자본(disposable)으로 목표(target)까지 자동 라이드.
목표 도달=전액출금+정지 / 파산=정지 / max_bets 초과=정지. ring-fence: 손실은 disposable 한정.

사용 (g185, 키 로딩 + 토큰 필수):
  set -a; . ~/degen_alt_live/degen-alt.env; set +a
  export BITGET_MARGIN_MODE=isolated ENGINE_B_LIVE=I_UNDERSTAND_GAMBLE_RISK
  python3 hanmang.py start --symbol BTC --direction short --leverage 10 --target 100 --disposable 6.71
  python3 hanmang.py step      # TP/SL 체결됐으면 다음 베팅 or 정산. 주기적으로(미체결=WAITING)
  python3 hanmang.py status

정직: -EV. 목표 $100은 ~5%, ~94%는 disposable 잃음. $50≈11%, $30≈20%. 목표 낮출수록 확률↑.
"""
import argparse, json, os, sys

for _p in ("/home/opc/quant_oracle", "/Users/tttksj/first_repo"):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from quant_binance.engine_b_gamble.gamble_campaign import (  # noqa: E402
    start_campaign, step_campaign, campaign_status,
)

_STATE_DIR = os.path.expanduser("~/engine_b_state")
os.makedirs(_STATE_DIR, exist_ok=True)
STATE = os.path.join(_STATE_DIR, "campaign_state.json")

def main():
    ap = argparse.ArgumentParser(description="한탕 목표지향 캠페인")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--symbol", required=True)
    s.add_argument("--direction", required=True, choices=["long", "short"])
    s.add_argument("--leverage", type=int, required=True)
    s.add_argument("--target", type=float, required=True, help="목표 USD")
    s.add_argument("--disposable", type=float, required=True, help="잃어도 되는 시작자본 USD")
    sub.add_parser("step")
    sub.add_parser("status")
    a = ap.parse_args()
    try:
        if a.cmd == "start":
            r = start_campaign(symbol=a.symbol, direction=a.direction, leverage=a.leverage,
                               target_usd=a.target, disposable_usd=a.disposable, state_path=STATE)
        elif a.cmd == "step":
            r = step_campaign(STATE)
        else:
            r = campaign_status(STATE)
        print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__, "msg": str(exc)}, ensure_ascii=False))
        sys.exit(1)

if __name__ == "__main__":
    main()
