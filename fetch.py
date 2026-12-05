"""
Pull the data for the weekend-move study into data/:

  es_1h.csv      ES front-month futures, hourly (Yahoo ES=F, ~2 years)
  spx_1d.csv     S&P 500 cash index, daily open/close (Yahoo ^GSPC, since 2000)
  vix_1d.csv     VIX daily close (Yahoo ^VIX, since 2000)
  derive_us500_1h.csv   Derive's US500 index, hourly, since its v3 launch

Run: python3 -I fetch.py
"""
import csv
import datetime as dt
import json
import os
import urllib.request

UA = {"User-Agent": "Mozilla/5.0"}
os.makedirs("data", exist_ok=True)


def get(url, body=None):
    headers = dict(UA)
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    req = urllib.request.Request(url, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def yahoo(symbol, interval, rng, out, start=None):
    sym = urllib.request.quote(symbol)
    span = f"period1={start}&period2={int(dt.datetime.now().timestamp())}" if start else f"range={rng}"
    d = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval={interval}&{span}")
    r = d["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    rows = [
        (t, o, h, l, c)
        for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"])
        if o is not None and c is not None
    ]
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts_utc", "open", "high", "low", "close"])
        w.writerows(rows)
    first = dt.datetime.fromtimestamp(rows[0][0], dt.timezone.utc).date()
    last = dt.datetime.fromtimestamp(rows[-1][0], dt.timezone.utc).date()
    print(f"{out:24} {len(rows):6} rows  {first} → {last}")


def derive_index(out):
    now = int(dt.datetime.now(dt.timezone.utc).timestamp())
    start = int(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc).timestamp())
    rows = []
    while start < now:
        end = min(start + 20 * 86400, now)
        r = get("https://api.derive.xyz/v3/public/get_index_chart_data",
                {"currency": "US500", "start_timestamp": start, "end_timestamp": end, "period": 3600})["result"]
        rows += [(int(k["timestamp"]) // (1000 if int(k["timestamp"]) > 1e11 else 1),
                  k["open_price"], k["high_price"], k["low_price"], k["close_price"]) for k in r]
        start = end
    rows = sorted(set(rows))
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts_utc", "open", "high", "low", "close"])
        w.writerows(rows)
    first = dt.datetime.fromtimestamp(rows[0][0], dt.timezone.utc).date()
    last = dt.datetime.fromtimestamp(rows[-1][0], dt.timezone.utc).date()
    print(f"{out:24} {len(rows):6} rows  {first} → {last}")


if __name__ == "__main__":
    yahoo("ES=F", "1h", "730d", "data/es_1h.csv")
    since_2000 = int(dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    yahoo("^GSPC", "1d", None, "data/spx_1d.csv", start=since_2000)
    yahoo("^VIX", "1d", None, "data/vix_1d.csv", start=since_2000)
    derive_index("data/derive_us500_1h.csv")
