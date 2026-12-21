#!/usr/bin/env python3
"""Engine A — Bitget 무자금 검증 스모크. BTC $5 롱 시장가를 test_order로 미리보기.

용도(g185):
  set -a; . ~/degen_alt_live/degen-alt.env; set +a; python3 validate_live.py

실주문 없음 — build_order_params + test_order(로컬 payload echo, status=PREVIEW)만.
CLIENT_OK / TEST_ORDER_STATUS 출력.
"""
from __future__ import annotations

import sys

try:
    from engine_a_trend.live_broker import LiveBroker
except ImportError:
    # 디렉토리 직접 실행 fallback
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from engine_a_trend.live_broker import LiveBroker


def main() -> int:
    broker = LiveBroker()
    client_ok = broker.client is not None
    has_creds = broker.has_credentials
    print(f"CLIENT_OK={client_ok}")
    print(f"HAS_CREDENTIALS={has_creds}")
    if not client_ok:
        print("TEST_ORDER_STATUS=NO_CLIENT")
        return 1
    # BTC $5 롱 시장가, 가정 가격으로 base 수량 환산(무자금 검증이라 가격은 임의 양수면 됨)
    status = broker.validate_order(
        symbol="BTCUSDT", side="BUY", notional_usd=5.0, price=100000.0
    )
    print(f"TEST_ORDER_STATUS={status}")
    return 0 if status in ("PREVIEW", "SUCCESS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
