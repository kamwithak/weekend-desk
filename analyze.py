"""
How big is the S&P's weekend move, and what would a Sunday-expiry option be worth?

The window is the one a Sunday option would cover: ES futures from Friday's last
trade before the weekend halt to Sunday's reopen at 18:00 ET. A gap of more than
40 hours between hourly bars marks the weekend, so holiday weekends (Good
Friday, Christmas) are handled automatically.

Run: python3 -I analyze.py   (after fetch.py)
"""
import csv
import datetime as dt
import math
import statistics as st
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def load(path):
    with open(path) as f:
        return [(int(r["ts_utc"]), float(r["open"]), float(r["close"])) for r in csv.DictReader(f)]


def et(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).astimezone(ET)


def pct(x, d=2):
    return f"{x * 100:+.{d}f}%"


def bps(x):
    return f"{x * 1e4:6.1f}"


# ── Daily S&P and VIX ────────────────────────────────────────────────────────
spx = [(et(t).date(), o, c) for t, o, c in load("data/spx_1d.csv")]
spx_close = {d: c for d, _, c in spx}
vix = {et(t).date(): c for t, _, c in load("data/vix_1d.csv")}


def vix_on(day):
    for back in range(5):
        v = vix.get(day - dt.timedelta(days=back))
        if v:
            return v
    return None


# ── ES weekends: Friday last trade → Sunday reopen ───────────────────────────
es = sorted(load("data/es_1h.csv"))
es_close_at = {}  # ET date → close of the 15:00-16:00 ET bar (≈ cash close)
for t, o, c in es:
    e = et(t)
    if e.hour == 15:
        es_close_at[e.date()] = c

weekends = []
for (t0, o0, c0), (t1, o1, c1) in zip(es, es[1:]):
    if t1 - t0 < 40 * 3600:
        continue
    fri, sun = et(t0), et(t1)
    x_open = o1 / c0 - 1      # settle on the first reopen print
    x_hour = c1 / c0 - 1      # settle after the first hour, a TWAP stand-in
    # Yahoo's ES=F rolls to the next contract around quarterly expiry; if that
    # happens over a weekend, the ES/SPX basis jumps and the "move" is fake.
    d0 = fri.date()
    nxt = min((d for d in es_close_at if d > d0), default=None)
    roll = False
    if d0 in es_close_at and d0 in spx_close and nxt in es_close_at and nxt in spx_close:
        b0 = es_close_at[d0] / spx_close[d0]
        b1 = es_close_at[nxt] / spx_close[nxt]
        roll = abs(b1 / b0 - 1) > 0.004
    weekends.append({"fri": d0, "sun": sun, "x": x_open, "x1h": x_hour, "vix": vix_on(d0), "roll": roll, "hours": (t1 - t0) / 3600})

rolls = [w for w in weekends if w["roll"]]
W = [w for w in weekends if not w["roll"] and w["vix"]]
X = [w["x"] for w in W]
A = [abs(x) for x in X]

print(f"ES weekends {W[0]['fri']} → {W[-1]['fri']}: {len(W)} used, {len(rolls)} dropped as contract rolls "
      f"({', '.join(str(w['fri']) for w in rolls)})")
print(f"window: Friday last trade → Sunday 18:00 ET reopen, median {st.median(w['hours'] for w in W):.0f} hours\n")


def describe(label, xs):
    a = sorted(abs(x) for x in xs)
    q = lambda p: a[min(len(a) - 1, int(p * len(a)))]
    print(f"{label}")
    print(f"  n {len(xs)} · mean move {pct(st.mean(xs))} · mean |move| {pct(st.mean(a))} · median |move| {pct(st.median(a))}")
    print(f"  |move| 90th {pct(q(.90))} · 95th {pct(q(.95))} · 99th {pct(q(.99))} · max {pct(a[-1])}")
    for k in (0.005, 0.01, 0.02, 0.03):
        n = sum(1 for v in a if v > k)
        print(f"  |move| > {k * 100:.1f}%: {n:4d} ({n / len(a) * 100:4.1f}%, about every {len(a) / n:5.1f} weekends)" if n else f"  |move| > {k * 100:.1f}%: none")


describe("ES, Friday close → Sunday reopen (the Sunday option's window)", X)
print("  worst weekends: " + " · ".join(f"{w['fri']} {pct(w['x'])} (VIX {w['vix']:.0f})" for w in sorted(W, key=lambda w: abs(w["x"]))[-6:][::-1]))
print(f"  settling after the first hour instead: mean |move| {pct(st.mean(abs(w['x1h']) for w in W))}\n")

# ── Long history: S&P Friday close → Monday open, 2000 onwards ───────────────
long = []
for (d0, _, c0), (d1, o1, _) in zip(spx, spx[1:]):
    if (d1 - d0).days >= 3 and o1 != c0 and vix_on(d0):   # open == prior close marks a bad print
        long.append((d0, o1 / c0 - 1, vix_on(d0)))
describe("S&P 500 cash, Friday close → Monday open, 2000 onwards (a longer window: includes Sunday night and Monday pre-market)",
         [x for _, x, _ in long])
print("  worst: " + " · ".join(f"{d} {pct(x)}" for d, x, _ in sorted(long, key=lambda r: abs(r[1]))[-6:][::-1]) + "\n")

# How much of a trading day's variance the weekend carries
daily = [c1 / c0 - 1 for (d0, _, c0), (d1, _, c1) in zip(spx, spx[1:]) if d0 >= W[0]["fri"] and (d1 - d0).days == 1]
ratio = (st.pstdev(X) / st.pstdev(daily)) ** 2
print(f"Weekend variance = {ratio:.2f} of an average weekday's close-to-close variance (same {len(W)}-weekend period)\n")

# ── What the option is worth, under each settlement rule ─────────────────────
# Settling on the first reopen print understates the move: on 6 Apr 2025 ES
# printed −1.76% at the open and was −4.0% an hour later. The first-hour close
# stands in for a short TWAP, which is how a real contract should settle.
hours = st.median(w["hours"] for w in W)
naive = 0.7979 * math.sqrt(hours / 8760)
L = [x for _, x, _ in long]
for key, label in (("x", "first reopen print"), ("x1h", "first-hour close (TWAP stand-in)")):
    xs = [w[key] for w in W]
    a = [abs(x) for x in xs]
    k = st.mean(a) / st.mean(w["vix"] / 100 for w in W)
    print(f"=== Settle on the {label} ===")
    if key == "x1h":
        describe("ES, Friday close → Sunday first-hour close", xs)
        print("  worst weekends: " + " · ".join(f"{w['fri']} {pct(w[key])} (VIX {w['vix']:.0f})" for w in sorted(W, key=lambda w: abs(w[key]))[-6:][::-1]))
    print(f"Fair ATM straddle: {bps(st.mean(a))} bps of notional = {k:.4f} × VIX/100 "
          f"(VIX 15: {bps(k * .15)} bps · VIX 25: {bps(k * .25)} bps) · calendar-time pricing at VIX would be {naive / k:.1f}× fair")
    print(f"  {'strike':>9}  {'put':>6} {'call':>6}  (bps of notional)")
    for m in (0.0, 0.005, 0.01, 0.02, 0.03):
        put = st.mean(max(-x - m, 0) for x in xs)
        call = st.mean(max(x - m, 0) for x in xs)
        print(f"  {('ATM' if m == 0 else f'{m * 100:.1f}% OTM'):>9}  {bps(put):>6} {bps(call):>6}")
    print("Desk selling one ATM straddle every weekend at markup × fair (fair fitted in-sample):")
    for mk in (1.0, 1.25, 1.5, 2.0):
        pnl = [mk * k * w["vix"] / 100 - abs(w[key]) for w in W]
        cum = peak = dd = 0.0
        for p in pnl:
            cum += p; peak = max(peak, cum); dd = min(dd, cum - peak)
        wins = sum(1 for p in pnl if p > 0) / len(pnl)
        print(f"  markup {mk:4.2f}: {bps(st.mean(pnl) * 52)} bps/yr of notional · wins {wins * 100:.0f}% · "
              f"worst weekend {bps(min(pnl))} bps · max drawdown {bps(dd)} bps")
    print()

print("Long-history tails (S&P Friday close → Monday open, an upper bound on the Sunday window), bps of notional:")
for m in (0.0, 0.01, 0.02, 0.03):
    print(f"  {('ATM' if m == 0 else f'{m * 100:.0f}% OTM'):>7}  put {bps(st.mean(max(-x - m, 0) for x in L))}  call {bps(st.mean(max(x - m, 0) for x in L))}")

# ── Derive's own weekend index ───────────────────────────────────────────────
dv = sorted(load("data/derive_us500_1h.csv"))
print("\nDerive US500 index over the weekends it covers (does it see the reopen coming?):")
for w in W:
    if w["fri"] < et(dv[0][0]).date():
        continue
    fri_close = next((c for t, o, c in dv if et(t).date() == w["fri"] and et(t).hour == 16), None)
    pre = [c for t, o, c in dv if et(t) < w["sun"] and et(t) > w["sun"] - dt.timedelta(hours=2)]
    if fri_close and pre:
        print(f"  {w['fri']}: Derive index Fri 17:00 → Sun 18:00 ET {pct(pre[-1] / fri_close - 1)} · ES reopen move {pct(w['x'])}")
