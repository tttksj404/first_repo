#!/usr/bin/env python3
"""Unit tests for LiveBroker.sync_account() — fake client, no network/real money.
정상 sync / 조회실패→RuntimeError / equity=0→RuntimeError / 숏포지션 경고."""
import os, sys, io, contextlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from live_broker import LiveBroker  # noqa: E402


class FakeClient:
    def __init__(self, account=None, positions=None, acc_exc=None, pos_exc=None):
        self._account = account; self._positions = positions
        self._acc_exc = acc_exc; self._pos_exc = pos_exc
        self.credentials = object()
    def get_account(self, *, market):
        if self._acc_exc: raise self._acc_exc
        return self._account
    def get_positions(self):
        if self._pos_exc: raise self._pos_exc
        return self._positions


def _broker(client):
    b = LiveBroker.__new__(LiveBroker); b.client = client; return b


def _acct(rows, exec_avail=0.0):
    return {"accounts": rows, "executionAvailableBalance": exec_avail,
            "availableBalance": 0.0, "crossedMaxAvailable": 0.0, "unionAvailable": 0.0, "raw": {}}


def _pos(symbol, hold, total):
    return {"symbol": symbol, "holdSide": hold, "total": total, "marginCoin": "USDT"}


results = []
def check(name, cond):
    results.append((name, cond)); print(("PASS " if cond else "FAIL ") + name)


# 1) 정상 sync: equity 합산 + long 포지션 부호
b = _broker(FakeClient(
    account=_acct([{"marginCoin": "USDT", "usdtEquity": "42.5"}]),
    positions={"positions": [_pos("BTCUSDT", "long", "0.0003"), _pos("ETHUSDT", "long", "0.01")], "raw": {}},
))
snap = b.sync_account()
check("normal_equity", abs(snap["equity"] - 42.5) < 1e-9)
check("normal_btc", abs(snap["positions"]["BTC"] - 0.0003) < 1e-12)
check("normal_eth", abs(snap["positions"]["ETH"] - 0.01) < 1e-12)

# 1b) equity 폴백: usdtEquity 없음 → executionAvailableBalance
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT"}], exec_avail=15.0),
                       positions={"positions": [], "raw": {}}))
snap = b.sync_account()
check("equity_fallback_exec_avail", abs(snap["equity"] - 15.0) < 1e-9)
check("no_positions_zero", snap["positions"] == {"BTC": 0.0, "ETH": 0.0})

# 1c) 무관 심볼 무시 + 멀티 row equity 합산
b = _broker(FakeClient(
    account=_acct([{"marginCoin": "USDT", "usdtEquity": "30"}, {"marginCoin": "ETH", "usdtEquity": "20"}]),
    positions={"positions": [_pos("SOLUSDT", "long", "5"), _pos("BTCUSDT", "long", "0.001")], "raw": {}},
))
snap = b.sync_account()
check("equity_multi_row_sum", abs(snap["equity"] - 50.0) < 1e-9)
check("irrelevant_symbol_ignored", abs(snap["positions"]["BTC"] - 0.001) < 1e-12 and snap["positions"]["ETH"] == 0.0)

# 2) get_account 조회실패 → RuntimeError(ACCOUNT_SYNC_FAILED)
b = _broker(FakeClient(acc_exc=ConnectionError("network down")))
try:
    b.sync_account(); check("account_fail_raises", False)
except RuntimeError as e:
    check("account_fail_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 2b) get_positions 조회실패 → RuntimeError
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "42"}]),
                       pos_exc=TimeoutError("timeout")))
try:
    b.sync_account(); check("positions_fail_raises", False)
except RuntimeError as e:
    check("positions_fail_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 3) equity=0 → RuntimeError (폴백도 0이면 차단)
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "0"}], exec_avail=0.0),
                       positions={"positions": [], "raw": {}}))
try:
    b.sync_account(); check("zero_equity_raises", False)
except RuntimeError as e:
    check("zero_equity_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 3b) 음수 equity → RuntimeError
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "-5"}], exec_avail=0.0),
                       positions={"positions": [], "raw": {}}))
try:
    b.sync_account(); check("negative_equity_raises", False)
except RuntimeError as e:
    check("negative_equity_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 3c) no client → RuntimeError
try:
    _broker(None).sync_account(); check("no_client_raises", False)
except RuntimeError as e:
    check("no_client_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 3d) positions 응답 파싱불가(list 아님) → RuntimeError
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "42"}]),
                       positions={"positions": "oops", "raw": {}}))
try:
    b.sync_account(); check("bad_positions_shape_raises", False)
except RuntimeError as e:
    check("bad_positions_shape_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 3e) total 누락 → RuntimeError(조용히 0 가정 금지)
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "42"}]),
                       positions={"positions": [{"symbol": "BTCUSDT", "holdSide": "long"}], "raw": {}}))
try:
    b.sync_account(); check("missing_total_raises", False)
except RuntimeError as e:
    check("missing_total_raises", "ACCOUNT_SYNC_FAILED" in str(e))

# 4) 숏포지션 → 음수 qty 반환(daemon이 경고 + reconcile 축소)
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "42"}]),
                       positions={"positions": [_pos("BTCUSDT", "short", "0.0005")], "raw": {}}))
snap = b.sync_account()
check("short_position_negative_qty", snap["positions"]["BTC"] < 0 and abs(snap["positions"]["BTC"] + 0.0005) < 1e-12)

# 4b) 알 수 없는 holdSide → RuntimeError
b = _broker(FakeClient(account=_acct([{"marginCoin": "USDT", "usdtEquity": "42"}]),
                       positions={"positions": [_pos("BTCUSDT", "", "0.001")], "raw": {}}))
try:
    b.sync_account(); check("unknown_holdside_raises", False)
except RuntimeError as e:
    check("unknown_holdside_raises", "ACCOUNT_SYNC_FAILED" in str(e))

passed = sum(1 for _, c in results if c)
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
