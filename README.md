# weekend-desk

What a Sunday-expiry S&P option would be worth: one that covers Friday's close to the Sunday 18:00 ET futures reopen, when no market lets you hedge or trade the S&P.

```
python3 -I fetch.py     # ES hourly (Yahoo, ~2y), S&P and VIX daily (2000+), Derive US500 index
python3 -I analyze.py
```

Yahoo's hourly ES reaches back about two years, so a rerun covers a later window than the results below.

## Results, 2 Dec 2026

ES futures, 121 weekends from July 2024 to November 2026. Four weekends were dropped where Yahoo's continuous contract rolled.

**Settlement has to be a short average after the reopen, not the first print.** On 6 April 2025 (the tariff weekend), ES opened −1.76% and was −4.0% an hour later. The figures below settle on the first-hour close, standing in for a 30–60 minute TWAP.

| | Weekend move (Fri close → Sun first hour) |
| --- | --- |
| Mean size | 0.33% |
| Median size | 0.20% |
| Over 1% | 5 weekends (about 1 in 24) |
| Over 2% | 2 (6 Apr 2025 −3.99%, 22 Nov 2026 +2.06%) |
| Share of a weekday's variance (on the first reopen print) | 0.17 |

**Fair price, as bps of notional:**
- **ATM straddle:** 0.0177 × VIX/100. That's 27 bps at VIX 15 and 44 bps at VIX 25.
- **1% out of the money:** put 3.5, call 0.9.
- **2% out of the money:** put 1.6, call 0.1.

**The comparison price.** A 24/7 venue that charged weekend hours like any other hours at VIX would price it at **3.4× fair**. That's roughly what an options venue does by default if it doesn't treat weekends differently.

**A desk selling one ATM straddle every weekend.** Fair value is fitted on this same sample, so the edge is optimistic.

| Price | Return on notional | Weekends won | Worst weekend | Max drawdown |
| --- | ---: | ---: | ---: | ---: |
| 1.0× fair | 0 | 66% | −3.2% | −5.1% |
| 1.5× fair | +8.5%/yr | 86% | −2.8% | −2.8% |
| 2.0× fair | +17.1%/yr | 90% | −2.4% | −2.4% |

**The tail is bigger than this sample.** S&P Friday close → Monday open since 2000 moved more than 3% five times, including −7.5% (March 2020) and −3.7% (August 2024). That's a longer window than the Sunday option covers, but size the book for it. Capital should cover at least a 7.5% weekend move on the notional sold.

**Derive's weekend index.** Over the only two weekends with data, Derive's US500 index moved before ES reopened:

| Weekend of | Derive index, Fri → Sun 18:00 ET | ES reopen |
| --- | ---: | ---: |
| 20 Nov | +1.13% | +0.90% |
| 27 Nov | +0.08% | +0.05% |

## Caveats

- **Short sample.** About 2.4 years and one large event, and fair value is fitted in-sample.
- **Yahoo's continuous ES** with roll weekends filtered out; the first-hour close stands in for a TWAP.
- **No real prices yet.** Nobody quotes this today, so there's no market price to compare against.
