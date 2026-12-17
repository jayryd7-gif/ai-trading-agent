# 🎯 Tradeify Select 50K dashboard (account …2363)

Last updated 2026-12-17 13:20 New York time. [← Back to the main dashboard](DASHBOARD.md)

Live account traded by **MAMBA NQ - Tradeify Select 50K (fresh Dec 15)** ([script](tradingview/mamba_nq_select50k_strategy.pine)) through TradersPost: Nasdaq only (6 micros: 2 / 2 / 1 at 30 / 60 / 90 points + 1 runner), entries 9:30-11:00 AM New York, Monday to Thursday. Mon Dec 14 was a paper day (TradersPost subscription off); the live account starts Tue Dec 15, 2026.

## Account

| | |
|---|---|
| Status | ❌ **blown** on 2026-12-16 |
| Balance | **$47,992** (−$2,008) |
| Drawdown floor | $48,000 · room −$8 |
| To pass | $5,008 more profit |
| Best day / 40% rule | $0 (max 40%) |
| Trading days | 1 of at least 3 |

> ⚠️ **Why it was blown (2026-12-16):** BLOWN BY TRADERSPOST, NOT BY THE STRATEGY. The script trade was the planned -$717 stop (short 6, real fill -$728.52). TradersPost then ran 4 same-second exit alerts at once and OPENED an accidental long 4 the script never sent; Tradeify liquidated it (-$1,260.48). Without that error the account would still be open at about $49,260 ($1,260 above the $48,000 floor). Net liq $47,992.20, $7.80 under the floor; fees about $18.80. IN TALKS WITH TRADEIFY SUPPORT (since Dec 16) to reinstate the account at the -$717 result. Fixed in script v7/v8 (one exit per stop-out, trade locking on). Evidence: tradeify-dispute-2026-12-16/

*Numbers come from MAMBA's trade log on Yahoo prices until a day's real result is added to [select50k-actual.csv](paper-trading/select50k-actual.csv) (✔ = real). Check the Tradeify dashboard for the official balance. The live script also caps the stop at 60 points (the log does not), so on big-candle days the real loss can be smaller.*

## Charts

![Select 50K running profit, best and worst trades](reports/charts/select50k-overview.svg)

![Balance vs floor and pass line](reports/charts/select50k-balance.svg)

![Daily results vs the 40% limit](reports/charts/select50k-days.svg)

## Key ratios

| Ratio | This account | Backtest (TradingView backtest 10-19 to 12-10, Mon-Thu) |
|---|---|---|
| Trades / eval days | 1 / 3 (33% of days) | 77% of days |
| Win rate | 0% | 71% |
| Profit factor | 0.00 | 4.40 |
| Expectancy per trade | −$2,008 | +$354 |
| Average win ÷ average loss | — (— / −$2,008) | |
| Average R per trade | -2.85R | |
| Largest day / total profit (40% rule) | — (max 40%) | |
| Recovery factor (profit ÷ worst drop) | -1.00 (worst drop −$2,008) | |
| Average time in trade | 10 min | |

## Eval outlook

- **Consistency headroom:** a single day up to **$1,200** keeps the pass line at $3,000 profit. A bigger day raises the profit needed to day ÷ 0.40 (e.g. a $1,500 day → $3,750 needed; the backtest's biggest day was $1,134). The script does not cap a day, so this is to know, not to act on.
- **Profit still needed:** $5,008. No live pace yet. At the backtest pace (+$274 per eval day): about **19 eval days**. (At least 2 more trading day(s) are needed either way.)
- **Chance to pass / blow:** shows once there is enough data.

*The simulation re-draws real days (no-trade days included) from this account and the backtest, so it improves as the account ages. It is an estimate, not a promise.*

## Target hit rates

| | T1 (+30) | T2 (+60) | T3 (+90) | Runner | Runner total |
|---|---|---|---|---|---|
| Trades that got there | 0% | 0% | 0% | 0% | $0 |

## Execution (live fills vs the script)

| Day | Slippage | Avg / max delay | Problems |
|---|---|---|---|
| 2026-12-16 | $0 (– pts) | — / — | stop (2 partial-exit signals) wrong: opened a long 4 (two "buy 2" partial exits filled AFTER the account was already flat, so they bought 4 new contracts with no stop), Tradeify liquidation liquidated by tradeify (the accidental long 4 hit the drawdown floor (-$1,260.48); account failed) |

Total slippage so far: **$0** over 1 trade(s) (per leg: + points = filled worse than the signal, − = better).

## Market conditions each day

| Day | Result | Gap | 7:30-9:30 range | 9:30-9:45 range | VIX | News | Why no trade (likely) |
|---|---|---|---|---|---|---|---|
| Thu Dec 17 | no trade | +494 pts | 155 pts | 200 pts | 22.8 | – | Broke up at 09:30 but the candle was not strong enough / other MAMBA filter (check the chart) |
| Wed Dec 16 | −$2,008 | +372 pts | 113 pts | 125 pts | 24.4 | – |  |
| Tue Dec 15 | no trade | +225 pts | 160 pts | 146 pts | — | – | Broke down at 09:45 but the candle was not strong enough / other MAMBA filter (check the chart) |

*From Yahoo NQ=F (can differ a little from MNQ) and ^VIX, saved daily by agents/select50k_context.py. News days come from [news-days.csv](paper-trading/news-days.csv). Next: Thu Dec 24: Christmas Eve (early close 1:15 PM); Thu Dec 31: New Year's Eve (thin trading); Wed Jan 13: CPI 8:30 AM; Wed Jan 27: FOMC decision 2:00 PM.*

## More charts

![R-multiples](reports/charts/select50k-r-multiples.svg)

![Profit by entry time](reports/charts/select50k-entry-time.svg)

![Profit by weekday](reports/charts/select50k-weekday.svg)

![MFE vs result](reports/charts/select50k-mfe.svg)

![Room above the floor](reports/charts/select50k-room.svg)

![Log vs real](reports/charts/select50k-log-vs-real.svg)

![Rolling stats](reports/charts/select50k-rolling.svg)

## What the trades are teaching us

- 0 of 1 trades won (0%); average win —, average loss −$2,008, profit factor 0.00.

## Every trade

Newest first. Times are New York time.

### Wed Dec 16, 2026 · short · ❌ **−$2,008** ✔ real

- **Entry:** 26198.75 at 09:50 · **stop** 26257.5 (58.75 points, about $705 for 6 micros) · out 10:00
- **Targets:** 26168.75 / 26138.75 / 26108.75
- **Fills:** Stop: 6 @ 26257.5, 10:00 (−$705)
- **Quality:** **-2.85R** (risk $705) · best point +21 pts ($252), worst -68 pts · by 12:00 price had gone +137 pts from the entry · 10 min in the trade
- **Execution:** slippage cost $0 (no fills) · ⚠️ stop (2 partial-exit signals) wrong: opened a long 4 (two "buy 2" partial exits filled AFTER the account was already flat, so they bought 4 new contracts with no stop), Tradeify liquidation liquidated by tradeify (the accidental long 4 hit the drawdown floor (-$1,260.48); account failed)
- **Real vs log:** real −$2,008, the log estimated −$708 · BLOWN BY TRADERSPOST, NOT BY THE STRATEGY. The script trade was the planned -$717 stop (short 6, real fill -$728.52). TradersPost then ran 4 same-second exit alerts at once and OPENED an accidental long 4 the script never sent; Tradeify liquidated it (-$1,260.48). Without that error the account would still be open at about $49,260 ($1,260 above the $48,000 floor). Net liq $47,992.20, $7.80 under the floor; fees about $18.80. IN TALKS WITH TRADEIFY SUPPORT (since Dec 16) to reinstate the account at the -$717 result. Fixed in script v7/v8 (one exit per stop-out, trade locking on). Evidence: tradeify-dispute-2026-12-16/

**Why it took the trade**

- Short: price broke the last 30 minutes' low (26293.25) after the 09:30 open.
- The 09:45 breakout candle closed at 26237.25 with a body 2.6x the average of the 6 candles before it (strong push).
- The next candle (09:50) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +152.75 points past the 7:30-9:30 low (26351.50); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (26257.50, 58.75 points of risk).

**What could have gone better**

- Price never reached Target 1: the best it did was +21.00 points, and Target 1 needed 30.
- After the stop, price turned and reached +136.75 points by 11:10. The stop (58.75 points from the entry, at the breakout candle) was too tight that day.
- The entry was 94.50 points past the breakout level (26293.25), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Stopped out before Target 1, then price went the right way. If this keeps happening, test a stop a few points past the breakout level instead of the candle's end.

![2026-12-16 trade](paper-trading/charts/mamba/2026-12-16-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-16-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

