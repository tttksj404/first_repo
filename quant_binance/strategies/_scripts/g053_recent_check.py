"""G053 최근 120일 드리프트 체크 — 데이터만 최신으로 갈아끼우고 로직은 원본 그대로."""
import json, sys, time, urllib.request
from pathlib import Path
import pandas as pd

RECENT = Path("/Users/tttksj/Library/Mobile Documents/com~apple~CloudDocs/_session_data/quant_research/bitget_rwa_wave1/g053_recent_data")
import g041_2022_oos as oos
oos.DATA_DIR = RECENT
from g041_2022_oos import gather_entries, UNIVERSE

def fetch(sym):
    out = RECENT / sym; out.mkdir(parents=True, exist_ok=True)
    rows = []; end = int(time.time()*1000)
    for _ in range(3):
        url = f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1h&limit=1500&endTime={end}"
        with urllib.request.urlopen(url, timeout=15) as r: page = json.load(r)
        if not page: break
        rows = page + rows; end = page[0][0]-1; time.sleep(0.15)
        if len(rows) >= 24*120+80: break
    df = pd.DataFrame(rows, columns=["open_time","open_price","high_price","low_price","close_price","base_volume","close_time","qv","n","tb","tq","ig"])
    for c in ("open_price","high_price","low_price","close_price","base_volume"): df[c]=pd.to_numeric(df[c])
    df = df.drop_duplicates("open_time").sort_values("open_time")
    (out/"1h.json").write_text(df[["open_time","open_price","high_price","low_price","close_price","base_volume"]].to_json(orient="records"))
    return len(df)

for sym in UNIVERSE:
    n = fetch(sym); print(sym, n, flush=True)
all_e = gather_entries(threshold=70, hold=72)
COST = 16  # 원본 왕복비용 bps
all_e["net"] = all_e["gross_bps"] - COST
# G053 gate: 직전14일 net합>0 AND 직전7일 net합>-3000
all_e = all_e.sort_values("open_time").reset_index(drop=True)
taken = []
for _, row in all_e.iterrows():
    ts = row["open_time"]
    g14 = all_e[(all_e.open_time < ts) & (all_e.open_time >= ts - 14*86400000)]
    g7 = all_e[(all_e.open_time < ts) & (all_e.open_time >= ts - 7*86400000)]
    if len(g14) and g14.net.sum() > 0 and not (len(g7) and g7.net.sum() < -3000):
        taken.append(row["net"])
s = pd.Series(taken)
first_ts = pd.to_datetime(all_e.open_time.min(), unit='ms'); last_ts = pd.to_datetime(all_e.open_time.max(), unit='ms')
print(f"\n=== G053 최근 재현 ({first_ts.date()} ~ {last_ts.date()}) ===")
print(f"전체 후보 {len(all_e)}건 | gate 통과 {len(s)}건 | mean {s.mean():+.0f}bps | WR {(s>0).mean():.0%} | 합계 {s.sum():+.0f}bps")
print(f"(등록부 기준선: IS +202bps/WR62%, OOS +213bps/WR60%)")
