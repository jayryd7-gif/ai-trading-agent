# 📓 Automated Trading Journal

Last updated 2026-12-31 20:57 New York time. [← Back to the main dashboard](DASHBOARD.md)

Every automated script, its account and every trade: why it was taken, every target, what could have gone better and advice. Both run on TradersPost paper with the Tradeify Select 50K rules until they prove themselves; then each gets its own real account (one MNQ only, one MGC only).

| Script | Balance | Profit | Days traded | Status |
|---|---|---|---|---|
| [📈 Nasdaq (MNQ)](#-nasdaq-mnq) | $51,376 | +$1,376 | 8 | in progress |
| [🥇 Gold (MGC)](#-gold-mgc) | $49,787 | −$213 | 9 | in progress |

# 📈 Nasdaq (MNQ)

Script: **MAMBA NQ - Tradeify Select 50K** (v8, TradingView) → TradersPost strategy **MAMBA NQ Select v7 PAPER TEST** (trade locking on) → **TradersPost Paper** ($50,000). Nasdaq only (6 micros: 2 / 2 / 1 at 30 / 60 / 90 points + 1 runner), entries 9:30-11:00 AM New York, Monday to Thursday (no Fridays).

> The **first trade (Wed Dec 16, 2026) was on the LIVE Tradeify Select 50K evaluation (…2363)**, blown by a TradersPost order error (see the live evaluation below). **Every trade from Thu Dec 17, 2026 on is PAPER**, replayed here with the Select 50K evaluation rules. Once paper shows enough profit and steady consistency, we move back to a real Tradeify evaluation.

## Nasdaq: account (TradersPost paper, Select 50K rules)

| | |
|---|---|
| Status | 🟡 **in progress** |
| Balance | **$51,376** (+$1,376) |
| Drawdown floor | $49,982 · room $1,394 |
| To pass | $1,624 more profit |
| Best day / 40% rule | +$1,140 = 83% of profit (max 40%) |
| Trading days | 8 of at least 3 |

*Paper numbers are the TradersPost paper account's fills, copied into [select50k-paper.csv](paper-trading/select50k-paper.csv) (✔ = real paper fill); a day not copied yet uses MAMBA's log estimate on Yahoo prices. Paper fills are at the script's own prices with no commissions or slippage, so a real account would do a little worse.*

## Nasdaq: charts

![Nasdaq running profit, best and worst trades](reports/charts/select50k-overview.svg)

![Balance vs floor and pass line](reports/charts/select50k-balance.svg)

![Daily results vs the 40% limit](reports/charts/select50k-days.svg)

## Nasdaq: Key ratios

| Ratio | This account | Backtest (TradingView backtest 10-19 to 12-10, Mon-Thu) |
|---|---|---|
| Trades / eval days | 8 / 7 (114% of days) | 77% of days |
| Win rate | 38% | 71% |
| Profit factor | 3.07 | 4.40 |
| Expectancy per trade | +$172 | +$354 |
| Average win ÷ average loss | 5.12 (+$680 / −$133) | |
| Average R per trade | +0.16R | |
| Largest day / total profit (40% rule) | 83% (max 40%) | |
| Recovery factor (profit ÷ worst drop) | 2.27 (worst drop −$606) | |
| Average time in trade | 24 min | |

## Nasdaq: Eval outlook

- **Consistency headroom:** a single day up to **$1,200** keeps the pass line at $3,000 profit. A bigger day raises the profit needed to day ÷ 0.40 (e.g. a $1,500 day → $3,750 needed; the backtest's biggest day was $1,134). The script does not cap a day, so this is to know, not to act on.
- **Profit still needed:** $1,624. At this account's pace (+$229 per eval day) that is about **8 more eval days**. At the backtest pace (+$274 per eval day): about **6 eval days**. (At least 0 more trading day(s) are needed either way.)
- **Chance from here** (38 sample days, 5,000 runs of the eval rules): **pass 98%**, **blow 2%**. Typical pass in **6 eval days** (half of the runs between 4 and 9).

*The simulation re-draws real days (no-trade days included) from this account and the backtest, so it improves as the account ages. It is an estimate, not a promise.*

## Nasdaq: Target hit rates

| | T1 (+30) | T2 (+60) | T3 (+90) | Runner | Runner total |
|---|---|---|---|---|---|
| Trades that got there | 88% | 38% | 25% | 25% | +$695 |

## Nasdaq: Execution (paper fills vs the script)

| Day | Slippage | Avg / max delay | Problems |
|---|---|---|---|
| 2026-12-23 | $0 (entry +0.00, T1 +0.00, stop +0.00 pts) | 0.0s / 0.0s | none |
| 2026-12-22 | $0 (entry -0.00, T1 -0.00, stop -0.00 pts) | 0.0s / 0.0s | none |
| 2026-12-21 | $0 (entry -0.00, T1 -0.00, T2 -0.00, T3 -0.00, Runner -0.00 pts) | 0.0s / 0.0s | none |
| 2026-12-17 | $0 (entry +0.00, T1 +0.00, T2 +0.00, T3 +0.00, Runner +0.00 pts) | 0.0s / 0.0s | none |

Total slippage so far: **$0** over 4 trade(s) (per leg: + points = filled worse than the signal, − = better).

## Nasdaq: Market conditions each day

| Day | Result | Gap | 7:30-9:30 range | 9:30-9:45 range | VIX | News | Why no trade (likely) |
|---|---|---|---|---|---|---|---|
| Wed Dec 30 | −$336 | +68 pts | 114 pts | 106 pts | 15.8 | – |  |
| Tue Dec 29 | −$45 | -94 pts | 66 pts | 124 pts | 15.6 | – |  |
| Mon Dec 28 | +$265 | -192 pts | 164 pts | 179 pts | 17.1 | – |  |
| Wed Dec 23 | −$44 | -54 pts | 134 pts | 272 pts | 17.3 | – |  |
| Tue Dec 22 | −$14 | -325 pts | 164 pts | 154 pts | 17.5 | – |  |
| Mon Dec 21 | +$635 | +134 pts | 88 pts | 220 pts | 17.7 | – |  |
| Thu Dec 17 | +$1,140 | +494 pts | 155 pts | 200 pts | 22.8 | – |  |

*From Yahoo NQ=F (can differ a little from MNQ) and ^VIX, saved daily by agents/select50k_context.py. News days come from [news-days.csv](paper-trading/news-days.csv). Next: Thu Dec 31: New Year's Eve (thin trading); Wed Jan 13: CPI 8:30 AM; Wed Jan 27: FOMC decision 2:00 PM; Thu Feb 11: CPI 8:30 AM.*

## Nasdaq: More charts

![R-multiples](reports/charts/select50k-r-multiples.svg)

![Profit by entry time](reports/charts/select50k-entry-time.svg)

![Profit by weekday](reports/charts/select50k-weekday.svg)

![MFE vs result](reports/charts/select50k-mfe.svg)

![Room above the floor](reports/charts/select50k-room.svg)

![Log vs real](reports/charts/select50k-log-vs-real.svg)

![Rolling stats](reports/charts/select50k-rolling.svg)

## Nasdaq: what the trades are teaching us

- 3 of 8 trades won (38%); average win +$680, average loss −$133, profit factor 3.07.
- Longs: 1/3 won, +$1,051.
- Shorts: 2/5 won, +$325.
- Seen 8 times: the entry was stretched far past the breakout level.
- Seen 4 times: price ran well past the stopped-out last contracts.
- Average stop size: 77 points on winners vs 49 on losers.
- Consistency: the best day (+$1,140) is 83% of the profit. The account can't pass until the profit reaches $2,850.

## Nasdaq: the LIVE Tradeify Select 50K evaluation (…2363), Dec 15-16

| | |
|---|---|
| Status | ❌ **blown** on 2026-12-16 |
| Final balance | **$47,992** (−$2,008) |
| Drawdown floor | $48,000 |
| Trades | 1 (Dec 15 no setup, Dec 16 one trade) |

> ⚠️ **Why it was blown (2026-12-16):** BLOWN BY TRADERSPOST, NOT BY THE STRATEGY. The script trade was the planned -$717 stop (short 6, real fill -$728.52). TradersPost then ran 4 same-second exit alerts at once and OPENED an accidental long 4 the script never sent; Tradeify liquidated it (-$1,260.48). Without that error the account would still be open at about $49,260 ($1,260 above the $48,000 floor). Net liq $47,992.20, $7.80 under the floor; fees about $18.80. IN TALKS WITH TRADEIFY SUPPORT (since Dec 16) to reinstate the account at the -$717 result. Fixed in script v7/v8 (one exit per stop-out, trade locking on). Evidence: tradeify-dispute-2026-12-16/

## Nasdaq: every trade

Newest first. Times are New York time. Each heading says whether it was on the LIVE evaluation or TradersPost paper.

### Thu Dec 31, 2026 · TradersPost paper · short · ❌ **−$225** (estimate)

- **Entry:** 27617.5 at 09:35 · **stop** 27670.75 (53.25 points, about $639 for 6 micros) · out 09:55
- **Targets:** 27587.5 / 27557.5 / 27527.5
- **Fills:** T1: 2 @ 27587.5, 09:40 (+$120)<br>Stop: 4 @ 27660.25, 09:55 (−$342)
- **Quality:** **-0.35R** (risk $639) · best point +60 pts ($714), worst -93 pts · by 12:00 price had gone +278 pts from the entry · 20 min in the trade

**Why it took the trade**

- Short: price broke the last 30 minutes' low (27679.00) after the 09:30 open.
- The 09:30 breakout candle closed at 27660.50 with a body 5.0x the average of the 6 candles before it (strong push).
- The next candle (09:35) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +61.50 points past the 7:30-9:30 low (27679.00); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (27670.75, 53.25 points of risk).

**What could have gone better**

- The last contracts were stopped at 27660.25, then price reached +350.50 points by 12:40. A looser stop after the targets would have caught more.
- The entry was 61.50 points past the breakout level (27679.00), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 10 points past the target candle instead of 5).

![2026-12-31 trade](paper-trading/charts/mamba/2026-12-31-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-31-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Wed Dec 30, 2026 · TradersPost paper · short · ❌ **−$336** (estimate)

- **Entry:** 28044.5 at 09:35 · **stop** 28072.25 (27.75 points, about $333 for 6 micros) · out 09:40
- **Targets:** 28014.5 / 27984.5 / 27954.5
- **Fills:** Stop: 6 @ 28072.25, 09:40 (−$333)
- **Quality:** **-1.01R** (risk $333) · best point +22 pts ($258), worst -44 pts · by 12:00 price had gone +202 pts from the entry · 5 min in the trade

**Why it took the trade**

- Short: price broke the last 30 minutes' low (28081.75) after the 09:30 open.
- The 09:30 breakout candle closed at 28047.75 with a body 2.7x the average of the 6 candles before it (strong push).
- The next candle (09:35) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +37.25 points past the 7:30-9:30 low (28081.75); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (28072.25, 27.75 points of risk).

**What could have gone better**

- Price never reached Target 1: the best it did was +21.50 points, and Target 1 needed 30.
- After the stop, price turned and reached +413.50 points by 14:40. The stop (27.75 points from the entry, at the breakout candle) was too tight that day.
- The entry was 37.25 points past the breakout level (28081.75), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Stopped out before Target 1, then price went the right way. If this keeps happening, test a stop a few points past the breakout level instead of the candle's end.

![2026-12-30 trade](paper-trading/charts/mamba/2026-12-30-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-30-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Tue Dec 29, 2026 · TradersPost paper · long · ❌ **−$45** (estimate)

- **Entry:** 28181.25 at 09:35 · **stop** 28152.5 (28.75 points, about $345 for 6 micros) · out 09:45
- **Targets:** 28211.25 / 28241.25 / 28271.25
- **Fills:** T1: 2 @ 28211.25, 09:40 (+$120)<br>Stop: 4 @ 28161.0, 09:45 (−$162)
- **Quality:** **-0.13R** (risk $345) · best point +31 pts ($369), worst -45 pts · by 12:00 price had gone +26 pts from the entry · 10 min in the trade

**Why it took the trade**

- Long: price broke the last 30 minutes' high (28151.25) after the 09:30 open.
- The 09:30 breakout candle closed at 28166.50 with a body 5.9x the average of the 6 candles before it (strong push).
- The next candle (09:35) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +30.00 points past the 7:30-9:30 high (28151.25); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (28152.50, 28.75 points of risk).

**What could have gone better**

- Moving the stop after each target locked in the profit; price never reached the next target afterwards.
- The entry was 30.00 points past the breakout level (28151.25), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** The plan worked: targets paid and moving the stop protected the profit.

![2026-12-29 trade](paper-trading/charts/mamba/2026-12-29-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-29-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Mon Dec 28, 2026 · TradersPost paper · short · ✅ **+$265** (estimate)

- **Entry:** 27983.0 at 09:35 · **stop** 28069.0 (86.00 points, about $1,032 for 6 micros) · out 09:50
- **Targets:** 27953.0 / 27923.0 / 27893.0
- **Fills:** T1: 2 @ 27953.0, 09:40 (+$120)<br>T2: 2 @ 27923.0, 09:40 (+$240)<br>Stop: 2 @ 28006.0, 09:50 (−$92)
- **Quality:** **+0.37R** (risk $720) · best point +65 pts ($777), worst -62 pts · by 12:00 price had gone -9 pts from the entry · 15 min in the trade

**Why it took the trade**

- Short: price broke the last 30 minutes' low (28073.75) after the 09:30 open.
- The 09:30 breakout candle closed at 28068.00 with a body 1.4x the average of the 6 candles before it (strong push).
- The next candle (09:35) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +90.75 points past the 7:30-9:30 low (28073.75); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (28069.00, 86.00 points of risk).

**What could have gone better**

- Moving the stop after each target locked in the profit; price never reached the next target afterwards.
- The entry was 90.75 points past the breakout level (28073.75), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** The stop was 86 points away because the breakout candle was big. On days like this, half size (3 micros) keeps the risk in line.

![2026-12-28 trade](paper-trading/charts/mamba/2026-12-28-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-28-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Wed Dec 23, 2026 · TradersPost paper · long · ❌ **−$44** ✔ real

- **Entry:** 27961.25 at 09:45 · **stop** 27900.0 (61.25 points, about $735 for 6 micros) · out 10:05
- **Targets:** 27991.25 / 28021.25 / 28051.25
- **Fills:** T1: 2 @ 27991.25, 10:00 (+$120)<br>Stop: 4 @ 27941.0, 10:05 (−$162)
- **Quality:** **-0.06R** (risk $720) · best point +43 pts ($519), worst -46 pts · by 12:00 price had gone +34 pts from the entry · 20 min in the trade
- **Execution:** slippage cost $0 (entry +0.00 pts, T1 +0.00 pts, stop +0.00 pts) · avg delay 0.0s
- **Real vs log:** real −$44, the log estimated −$45 · TradersPost Paper fills: long 6 @ 27,961.50 (9:50); T1 2 @ 27,991.50 (10:01, +$120), stop 4 @ 27,941.00 (10:05, -$164). Every signal Completed in 88-115 ms, back to 0 contracts. Paper balance $51,717.00. No commissions on paper.

**Why it took the trade**

- Long: price broke the last 30 minutes' high (27819.00) after the 09:30 open.
- The 09:40 breakout candle closed at 27958.25 with a body 12.2x the average of the 6 candles before it (strong push).
- The next candle (09:45) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +170.00 points past the 7:30-9:30 high (27791.25); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (27900.00, 61.25 points of risk).

**What could have gone better**

- The last contracts were stopped at 27941.0, then price reached +243.75 points by 16:40. A looser stop after the targets would have caught more.
- The entry was 142.25 points past the breakout level (27819.00), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 10 points past the target candle instead of 5).

![2026-12-23 trade](paper-trading/charts/mamba/2026-12-23-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-23-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Tue Dec 22, 2026 · TradersPost paper · short · ❌ **−$14** ✔ real

- **Entry:** 27761.0 at 09:35 · **stop** 27834.25 (73.25 points, about $879 for 6 micros) · out 09:45
- **Targets:** 27731.0 / 27701.0 / 27671.0
- **Fills:** T1: 2 @ 27731.0, 09:40 (+$120)<br>Stop: 4 @ 27776.75, 09:45 (−$126)
- **Quality:** **-0.02R** (risk $720) · best point +54 pts ($642), worst -25 pts · by 12:00 price had gone +156 pts from the entry · 10 min in the trade
- **Execution:** slippage cost $0 (entry -0.00 pts, T1 -0.00 pts, stop -0.00 pts) · avg delay 0.0s
- **Real vs log:** real −$14, the log estimated −$9 · TradersPost Paper fills: short 6 @ 27,760.00 (9:40); T1 2 @ 27,730.00 (9:41, +$120), stop 4 @ 27,776.75 (9:45, -$134). Every signal Completed in 96-128 ms, back to 0 contracts. Paper balance $51,761.00. No commissions on paper.

**Why it took the trade**

- Short: price broke the last 30 minutes' low (27781.50) after the 09:30 open.
- The 09:30 breakout candle closed at 27777.75 with a body 6.7x the average of the 6 candles before it (strong push).
- The next candle (09:35) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +20.50 points past the 7:30-9:30 low (27781.50); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (27834.25, 73.25 points of risk).

**What could have gone better**

- The last contracts were stopped at 27776.75, then price reached +183.25 points by 12:30. A looser stop after the targets would have caught more.
- The entry was 20.50 points past the breakout level (27781.50), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 10 points past the target candle instead of 5).

![2026-12-22 trade](paper-trading/charts/mamba/2026-12-22-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-22-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Mon Dec 21, 2026 · TradersPost paper · short · ✅ **+$635** ✔ real

- **Entry:** 28130.75 at 09:45 · **stop** 28199.75 (69.00 points, about $828 for 6 micros; stop from MAMBA's log) · out 10:00
- **Targets:** 28100.75 / 28070.75 / 28040.75
- **Fills:** T1: 2 @ 28100.75, 09:47 (+$120)<br>T2: 2 @ 28070.75, 09:49 (+$240)<br>T3: 1 @ 28040.75, 09:56 (+$180)<br>Runner: 1 @ 28083.25, 10:00 (+$95)
- **Quality:** **+0.88R** (risk $720) · best point +144 pts ($1,728), worst -23 pts · by 12:00 price had gone +158 pts from the entry · 15 min in the trade
- **Execution:** slippage cost $0 (entry -0.00 pts, T1 -0.00 pts, T2 -0.00 pts, T3 -0.00 pts, Runner -0.00 pts) · avg delay 0.0s
- **Real vs log:** real +$635, the log estimated +$630 · TradersPost Paper fills: short 6 @ 28,130.75 (9:45); T1 2 @ 28,100.75 (9:47, +$120), T2 2 @ 28,070.75 (9:49, +$240), T3 1 @ 28,040.75 (9:56, +$180), runner 1 exit @ 28,083.25 (10:00, +47.5 points, +$95). Every signal Completed in 84-116 ms, back to 0 contracts. Paper balance $51,775.00. No commissions on paper.

**Why it took the trade**

- Short: price broke the last 30 minutes' low (28200.25) after the 09:30 open.
- The 09:35 breakout candle closed at 28140.75 with a body 9.9x the average of the 6 candles before it (strong push).
- The next candle (09:40) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +83.00 points past the 7:30-9:30 low (28213.00); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (28199.75, 69.75 points of risk).

**What could have gone better**

- The last contracts were stopped at 28083.25, then price reached +157.50 points by 10:05. A looser stop after the targets would have caught more.
- The entry was 70.25 points past the breakout level (28200.25), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 10 points past the target candle instead of 5).

![2026-12-21 trade](paper-trading/charts/mamba/2026-12-21-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-21-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Thu Dec 17, 2026 · TradersPost paper · long · ✅ **+$1,140** ✔ real

- **Entry:** 27152.25 at 09:40 · **stop** 27075.0 (77.25 points, about $927 for 6 micros; stop from MAMBA's log) · out 11:15
- **Targets:** 27182.25 / 27212.25 / 27242.25
- **Fills:** T1: 2 @ 27182.25, 09:43 (+$120)<br>T2: 2 @ 27212.25, 09:46 (+$240)<br>T3: 1 @ 27242.25, 09:47 (+$180)<br>Runner: 1 @ 27452.25, 11:15 (+$600)
- **Quality:** **+1.58R** (risk $720) · best point +302 pts ($3,630), worst -26 pts · by 12:00 price had gone +403 pts from the entry · 95 min in the trade
- **Execution:** slippage cost $0 (entry +0.00 pts, T1 +0.00 pts, T2 +0.00 pts, T3 +0.00 pts, Runner +0.00 pts) · avg delay 0.0s
- **Real vs log:** real +$1,140, the log estimated +$1,137 · TradersPost Paper fills: long 6 @ 27,152.25 (9:40); T1 2 @ 27,182.25 (9:43, +$120), T2 2 @ 27,212.25 (9:46, +$240), T3 1 @ 27,242.25 (9:47, +$180), runner 1 exit @ 27,452.25 (11:15, +300 points, +$600). Every signal Completed in 75-119 ms, back to 0 contracts. Paper balance $51,140.00. No commissions on paper.

**Why it took the trade**

- Long: price broke the last 30 minutes' high (27014.00) after the 09:30 open.
- The 09:30 breakout candle closed at 27100.25 with a body 6.4x the average of the 6 candles before it (strong push).
- The next candle (09:35) also closed past the line, confirming it was not a fakeout, so it entered there.
- It closed +137.00 points past the 7:30-9:30 high (27014.00); closes under 10 points past it are skipped.
- Stop at the breakout candle's far end (27075.00, 76.00 points of risk).

**What could have gone better**

- Every target and the runner target paid: the best possible result for this plan.
- The entry was 137.00 points past the breakout level (27014.00), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** The stop was 77 points away because the breakout candle was big. On days like this, half size (3 micros) keeps the risk in line.

![2026-12-17 trade](paper-trading/charts/mamba/2026-12-17-nasdaq.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-17-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5)

### Wed Dec 16, 2026 · LIVE evaluation · short · ❌ **−$2,008** ✔ real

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


---

# 🥇 Gold (MGC)

Script: **MAMBA GOLD - Select 50K (TradersPost paper)** v2 → TradersPost strategy **MAMBA GOLD Select PAPER** (trade locking on) → its own **TradersPost Paper 2** ($50,000, kept apart from Nasdaq). Micro gold, 6 micros 2 / 2 / 1 at 6 / 12 / 18 points + 1 runner (60 points), stop to breakeven after Target 1. Entries 8:00-11:00 PM New York, Sunday-Thursday nights, at most 2 tries a night (none after a win). A night is listed under the date it started.

> TradingView backtest, last 30 days with Select 50K rules: **+$3,205** (old gold rules: −$1,147). Every gold trade from Thu Dec 17, 2026 is PAPER, replayed with the Select 50K rules.

## Gold: account (TradersPost paper, Select 50K rules)

| | |
|---|---|
| Status | 🟡 **in progress** |
| Balance | **$49,787** (−$213) |
| Drawdown floor | $49,335 · room $452 |
| To pass | $3,213 more profit |
| Best night / 40% rule | +$670 (max 40%) |
| Trading nights | 9 of at least 3 |

*Paper numbers are the TradersPost paper account's fills, copied into [gold-paper.csv](paper-trading/gold-paper.csv) (✔ = real paper fill); a night not copied yet uses MAMBA's log estimate on Yahoo prices. Paper fills are at the script's own prices with no commissions or slippage, so a real account would do a little worse.*

## Gold: charts

![Gold running profit, best and worst trades](reports/charts/gold-overview.svg)

![Balance vs floor and pass line](reports/charts/gold-balance.svg)

![Daily results vs the 40% limit](reports/charts/gold-days.svg)

## Gold: Key ratios

| Ratio | This account | Backtest (Python backtest on Yahoo gold, new rules (ran higher than TradingView), Sun-Thu nights) |
|---|---|---|
| Trades / eval days | 9 / 9 (100% of days) | 98% of days |
| Win rate | 56% | 76% |
| Profit factor | 0.91 | 3.03 |
| Expectancy per trade | −$24 | +$182 |
| Average win ÷ average loss | 0.73 (+$428 / −$588) | |
| Average R per trade | -0.08R | |
| Largest day / total profit (40% rule) | — (max 40%) | |
| Recovery factor (profit ÷ worst drop) | -0.14 (worst drop −$1,548) | |
| Average time in trade | 150 min | |

## Gold: Eval outlook

- **Consistency headroom:** a single day up to **$1,200** keeps the pass line at $3,000 profit. A bigger day raises the profit needed to day ÷ 0.40 (e.g. a $1,500 day → $3,750 needed; the backtest's biggest day was $962). The script does not cap a day, so this is to know, not to act on.
- **Profit still needed:** $3,213. No live pace yet. At the backtest pace (+$178 per eval day): about **19 eval days**. (At least 0 more trading day(s) are needed either way.)
- **Chance from here** (52 sample days, 5,000 runs of the eval rules): **pass 63%**, **blow 37%**. Typical pass in **16 eval days** (half of the runs between 12 and 22).
- ⚠️ The gold backtest sample is the Python test on Yahoo gold prices, which made about 1.5-3x more than TradingView's backtest on real MGC prices (+$2,270 to +$5,133 over the same weeks). Read these chances as too optimistic until gold has its own paper nights.

*The simulation re-draws real days (no-trade days included) from this account and the backtest, so it improves as the account ages. It is an estimate, not a promise.*

## Gold: Target hit rates

| | T1 (+6) | T2 (+12) | T3 (+18) | Runner | Runner total |
|---|---|---|---|---|---|
| Trades that got there | 56% | 33% | 33% | 22% | +$255 |

## Gold: Execution (paper fills vs the script)

| Day | Slippage | Avg / max delay | Problems |
|---|---|---|---|
| 2026-12-22 | $0 (entry -0.00, stop -0.00, entry -0.00, T1 -0.00, stop -0.00 pts) | 0.0s / 0.0s | none |
| 2026-12-21 | $0 (entry -0.00, stop -0.00, entry -0.00, stop -0.00 pts) | 0.0s / 0.0s | none |
| 2026-12-20 | $0 (entry -0.00, T1 -0.00, T2 -0.00, T3 -0.00, Runner -0.00 pts) | 0.0s / 0.0s | none |
| 2026-12-17 | $0 (entry -0.00, T1 -0.00, T2 -0.00, T3 -0.00, Runner -0.00 pts) | 0.0s / 0.0s | none |

Total slippage so far: **$0** over 4 trade(s) (per leg: + points = filled worse than the signal, − = better).

## Gold: Market conditions each day

| Night | Result | 5 PM-8 PM gap | 6-8 PM range | 8:00-8:15 range | VIX | News | Why no trade (likely) |
|---|---|---|---|---|---|---|---|
| Wed Dec 30 | −$182 | -7 pts | 12 pts | 11 pts | 15.8 | – |  |
| Tue Dec 29 | +$37 | +4 pts | 12 pts | 18 pts | 15.6 | – |  |
| Mon Dec 28 | −$984 | +10 pts | 17 pts | 11 pts | 17.1 | – |  |
| Sun Dec 27 | +$652 | — | 30 pts | 14 pts | — | – |  |
| Wed Dec 23 | +$117 | -13 pts | 18 pts | 8 pts | 17.3 | – |  |
| Tue Dec 22 | −$234 | +4 pts | 9 pts | 13 pts | — | – |  |
| Mon Dec 21 | −$954 | -3 pts | 19 pts | 12 pts | 17.7 | – |  |
| Sun Dec 20 | +$665 | — | 23 pts | 18 pts | — | – |  |
| Thu Dec 17 | +$670 | +5 pts | 16 pts | 11 pts | 22.8 | – |  |

*From Yahoo GC=F (can differ a little from MGC) and ^VIX, saved daily by agents/select50k_context.py. News days come from [news-days.csv](paper-trading/news-days.csv). Next: Thu Dec 31: New Year's Eve (thin trading); Wed Jan 13: CPI 8:30 AM; Wed Jan 27: FOMC decision 2:00 PM; Thu Feb 11: CPI 8:30 AM.*

## Gold: More charts

![R-multiples](reports/charts/gold-r-multiples.svg)

![Profit by entry time](reports/charts/gold-entry-time.svg)

![Profit by weekday](reports/charts/gold-weekday.svg)

![MFE vs result](reports/charts/gold-mfe.svg)

![Room above the floor](reports/charts/gold-room.svg)

![Log vs real](reports/charts/gold-log-vs-real.svg)

![Rolling stats](reports/charts/gold-rolling.svg)

## Gold: what the trades are teaching us

- 5 of 9 trades won (56%); average win +$428, average loss −$588, profit factor 0.91.
- Longs: 1/2 won, −$867.
- Shorts: 4/7 won, +$654.
- Seen 6 times: the entry was stretched far past the breakout level.
- Seen 4 times: price never reached Target 1.
- Seen 3 times: price ran well past the stopped-out last contracts.
- Average stop size: 10 points on winners vs 9 on losers.
- Only $452 above the drawdown floor: one full-size loss could end the evaluation. Consider half size (3 micros) until there is more room.

## Gold: every trade

Newest first. Times are New York time.

### Wed Dec 30, 2026 · TradersPost paper · short · ❌ **−$182** (estimate)

- **Entry:** 3521.7 at 20:00 · **stop** 3532.7 (11.00 points, about $660 for 6 micros) · out 04:00
- **Targets:** 3515.7 / 3509.7 / 3503.7
- **Fills:** Stop: 6 @ 3532.7, 20:20 (−$660)
- **Tries:** 2 trades this night (result is both added; details are the first)
- **Quality:** **-0.28R** (risk $660) · best point +2 pts ($132), worst -17 pts · by 4:00 AM price had gone -12 pts from the entry · 480 min in the trade

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3529.40) after the 20:00 open.
- Stop at the breakout candle's far end (3532.70, 11.00 points of risk).

**What could have gone better**

- Price never reached Target 1: the best it did was +2.20 points, and Target 1 needed 6.
- The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
- The entry was 7.70 points past the breakout level (3529.40), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** A failed breakout: the stop kept the loss small. Nothing to change; this is part of the plan.

![2026-12-30 trade](paper-trading/charts/mamba/2026-12-30-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-30-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Tue Dec 29, 2026 · TradersPost paper · short · ✅ **+$37** (estimate)

- **Entry:** 3549.5 at 20:00 · **stop** 3561.5 (12.00 points, about $720 for 6 micros) · out 20:15
- **Targets:** 3543.5 / 3537.5 / 3531.5
- **Fills:** T1: 2 @ 3543.5, 20:05 (+$120)<br>Stop: 4 @ 3551.5, 20:15 (−$80)
- **Quality:** **+0.05R** (risk $720) · best point +8 pts ($492), worst -4 pts · by 4:00 AM price had gone +4 pts from the entry · 15 min in the trade

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3553.80) after the 20:00 open.
- Stop at the breakout candle's far end (3561.50, 12.00 points of risk).

**What could have gone better**

- Moving the stop after each target locked in the profit; price never reached the next target afterwards.
- The entry was 4.30 points past the breakout level (3553.80), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** The plan worked: targets paid and moving the stop protected the profit.

![2026-12-29 trade](paper-trading/charts/mamba/2026-12-29-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-29-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Mon Dec 28, 2026 · TradersPost paper · long · ❌ **−$984** (estimate)

- **Entry:** 3626.1 at 20:00 · **stop** 3615.4 (10.70 points, about $642 for 6 micros) · out 22:30
- **Targets:** 3632.1 / 3638.1 / 3644.1
- **Fills:** Stop: 6 @ 3615.4, 20:50 (−$642)
- **Tries:** 2 trades this night (result is both added; details are the first)
- **Quality:** **-1.53R** (risk $642) · best point +2 pts ($114), worst -12 pts · by 4:00 AM price had gone +12 pts from the entry · 150 min in the trade

**Why it took the trade**

- Long: price broke the last 30 minutes' high (3619.30) after the 20:00 open.
- Stop at the breakout candle's far end (3615.40, 10.70 points of risk).

**What could have gone better**

- Price never reached Target 1: the best it did was +1.90 points, and Target 1 needed 6.
- After the stop, price turned and reached +11.60 points by 03:40. The stop (10.70 points from the entry, at the breakout candle) was too tight that day.
- The entry was 6.80 points past the breakout level (3619.30), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Stopped out before Target 1, then price went the right way. If this keeps happening, test a stop a few points past the breakout level instead of the candle's end.

![2026-12-28 trade](paper-trading/charts/mamba/2026-12-28-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-28-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Sun Dec 27, 2026 · TradersPost paper · short · ✅ **+$652** (estimate)

- **Entry:** 3624.3 at 20:45 · **stop** 3635.3 (11.00 points, about $660 for 6 micros) · out 23:30
- **Targets:** 3618.3 / 3612.3 / 3606.3
- **Fills:** T1: 2 @ 3618.3, 21:30 (+$120)<br>T2: 2 @ 3612.3, 21:50 (+$240)<br>T3: 1 @ 3606.3, 21:55 (+$180)<br>Stop: 1 @ 3612.8, 23:30 (+$115)
- **Quality:** **+0.99R** (risk $660) · best point +27 pts ($1,608), worst -9 pts · by 4:00 AM price had gone +24 pts from the entry · 165 min in the trade

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3630.90) after the 20:00 open.
- The 20:45 breakout candle closed at 3624.30 with a body 1.7x the average of the 6 candles before it (strong push).
- It entered when that candle closed.
- Stop at the breakout candle's far end (3635.30, 11.00 points of risk).

**What could have gone better**

- The last contracts were stopped at 3612.8, then price reached +24.30 points by 02:50. A looser stop after the targets would have caught more.
- The entry was 6.60 points past the breakout level (3630.90), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 2 points past the target candle instead of 1).

![2026-12-27 trade](paper-trading/charts/mamba/2026-12-27-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-27-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Wed Dec 23, 2026 · TradersPost paper · long · ✅ **+$117** (estimate)

- **Entry:** 3635.2 at 20:40 · **stop** 3627.4 (7.80 points, about $468 for 6 micros) · out 21:35
- **Targets:** 3641.2 / 3647.2 / 3653.2
- **Fills:** T1: 2 @ 3641.2, 21:00 (+$120)<br>Stop: 4 @ 3635.2, 21:35 ($0)
- **Quality:** **+0.25R** (risk $468) · best point +8 pts ($468), worst -0 pts · by 4:00 AM price had gone +23 pts from the entry · 55 min in the trade

**Why it took the trade**

- Long: price broke the last 30 minutes' high (3632.00) after the 20:00 open.
- The 20:35 breakout candle closed at 3629.30 with a body 0.6x the average of the 6 candles before it (strong push).
- The next candle (20:40) also closed past the line, confirming it was not a fakeout, so it entered there.
- Stop at the breakout candle's far end (3627.40, 7.80 points of risk).

**What could have gone better**

- The last contracts were stopped at 3635.2, then price reached +22.90 points by 23:55. A looser stop after the targets would have caught more.
- The entry was 3.20 points past the breakout level (3632.00), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 2 points past the target candle instead of 1).

![2026-12-23 trade](paper-trading/charts/mamba/2026-12-23-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-23-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Tue Dec 22, 2026 · TradersPost paper · short · ❌ **−$234** ✔ real

- **Entry:** 3612.8 at 20:10 · **stop** 3617.5 (4.70 points, about $282 for 6 micros) · out 21:20
- **Targets:** 3606.8 / 3600.8 / 3594.8
- **Fills:** Stop: 6 @ 3617.5, 20:50 (−$282)
- **Tries:** 2 trades this night (result is both added; details are the first)
- **Quality:** **-0.83R** (risk $282) · best point +5 pts ($294), worst -5 pts · by 4:00 AM price had gone +16 pts from the entry · 70 min in the trade
- **Execution:** slippage cost $0 (entry -0.00 pts, stop -0.00 pts, entry -0.00 pts, T1 -0.00 pts, stop -0.00 pts) · avg delay 0.0s
- **Real vs log:** real −$234, the log estimated −$168 · TradersPost Paper 2 fills, 2 trades: (1) short 6 MGCG2027 @ 3,612.80 (8:15 PM); stop 6 @ 3,617.70 (8:51 PM, -$294). (2) long 4 @ 3,620.30 (9:10 PM); T1 1 @ 3,626.30 (9:16, +$60), stop 3 @ 3,620.30 (9:22, breakeven, $0). Every signal Completed in 87-95 ms, back to 0 contracts. Paper balance $50,147.00. No commissions on paper.

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3615.60) after the 20:00 open.
- The 20:05 breakout candle closed at 3617.50 with a body 0.0x the average of the 6 candles before it (strong push).
- The next candle (20:10) also closed past the line, confirming it was not a fakeout, so it entered there.
- Stop at the breakout candle's far end (3617.50, 4.70 points of risk).

**What could have gone better**

- Price never reached Target 1: the best it did was +4.90 points, and Target 1 needed 6.
- After the stop, price turned and reached +15.90 points by 23:55. The stop (4.70 points from the entry, at the breakout candle) was too tight that day.

**Advice:** Stopped out before Target 1, then price went the right way. If this keeps happening, test a stop a few points past the breakout level instead of the candle's end.

![2026-12-22 trade](paper-trading/charts/mamba/2026-12-22-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-22-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Mon Dec 21, 2026 · TradersPost paper · short · ❌ **−$954** ✔ real

- **Entry:** 3621.5 at 20:00 · **stop** 3632.2 (10.70 points, about $642 for 6 micros) · out 22:40
- **Targets:** 3615.5 / 3609.5 / 3603.5
- **Fills:** Stop: 6 @ 3632.2, 20:35 (−$642)
- **Tries:** 2 trades this night (result is both added; details are the first)
- **Quality:** **-1.49R** (risk $642) · best point +1 pts ($42), worst -15 pts · by 4:00 AM price had gone +16 pts from the entry · 160 min in the trade
- **Execution:** slippage cost $0 (entry -0.00 pts, stop -0.00 pts, entry -0.00 pts, stop -0.00 pts) · avg delay 0.0s
- **Real vs log:** real −$954, the log estimated −$960 · TradersPost Paper 2 fills, 2 trades: (1) short 6 MGCG2027 @ 3,621.90 (8:05 PM); stop 6 @ 3,632.10 (8:35 PM, -$612). (2) long 6 @ 3,639.00 (10:20 PM); stop 6 @ 3,633.30 (10:40 PM, -$342). Every signal Completed in 84-93 ms, back to 0 contracts. Paper balance $50,381.00. No commissions on paper.

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3627.80) after the 20:00 open.
- Stop at the breakout candle's far end (3632.20, 10.70 points of risk).

**What could have gone better**

- Price never reached Target 1: the best it did was +0.70 points, and Target 1 needed 6.
- After the stop, price turned and reached +16.40 points by 02:05. The stop (10.70 points from the entry, at the breakout candle) was too tight that day.
- The entry was 6.30 points past the breakout level (3627.80), chasing a stretched move. A smaller breakout candle would have meant a tighter stop.

**Advice:** Stopped out before Target 1, then price went the right way. If this keeps happening, test a stop a few points past the breakout level instead of the candle's end.

![2026-12-21 trade](paper-trading/charts/mamba/2026-12-21-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-21-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Sun Dec 20, 2026 · TradersPost paper · short · ✅ **+$665** ✔ real

- **Entry:** 3696.3 at 20:05 · **stop** 3708.0 (11.70 points, about $702 for 6 micros; stop from MAMBA's log) · out 23:44
- **Targets:** 3690.3 / 3684.3 / 3678.3
- **Fills:** T1: 2 @ 3690.3, 20:12 (+$120)<br>T2: 2 @ 3684.3, 21:01 (+$240)<br>T3: 1 @ 3678.3, 21:10 (+$180)<br>Runner: 1 @ 3683.8, 23:44 (+$125)
- **Quality:** **+0.95R** (risk $702) · best point +35 pts ($2,076), worst -1 pts · by 4:00 AM price had gone +39 pts from the entry · 219 min in the trade
- **Execution:** slippage cost $0 (entry -0.00 pts, T1 -0.00 pts, T2 -0.00 pts, T3 -0.00 pts, Runner -0.00 pts) · avg delay 0.0s
- **Real vs log:** real +$665, the log estimated +$662 · TradersPost Paper 2 fills: short 6 MGCG2027 @ 3,696.30 (8:05 PM); T1 2 @ 3,690.30 (8:12, +$120), T2 2 @ 3,684.30 (9:01, +$240), T3 1 @ 3,678.30 (9:10, +$180), runner 1 exit @ 3,683.80 (11:44, +12.5 points, +$125). Every signal Completed in 79-98 ms, back to 0 contracts. Paper balance $51,335.00. No commissions on paper.

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3697.70) after the 20:00 open.
- Stop at the breakout candle's far end (3708.00, 11.80 points of risk).

**What could have gone better**

- The last contracts were stopped at 3683.7, then price reached +38.70 points by 03:40. A looser stop after the targets would have caught more.

**Advice:** Price ran well past where the last contracts were stopped. Worth testing a runner that trails further (e.g. 2 points past the target candle instead of 1).

![2026-12-20 trade](paper-trading/charts/mamba/2026-12-20-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-20-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

### Thu Dec 17, 2026 · TradersPost paper · short · ✅ **+$670** ✔ real

- **Entry:** 3716.9 at 21:15 · **stop** 3726.2 (9.30 points, about $558 for 6 micros; stop from MAMBA's log) · out 21:50
- **Targets:** 3710.9 / 3704.9 / 3698.9
- **Fills:** T1: 2 @ 3710.9, 21:28 (+$120)<br>T2: 2 @ 3704.9, 21:30 (+$240)<br>T3: 1 @ 3698.9, 21:38 (+$180)<br>Runner: 1 @ 3703.9, 21:50 (+$130)
- **Quality:** **+1.20R** (risk $558) · best point +49 pts ($2,928), worst -1 pts · 35 min in the trade
- **Execution:** slippage cost $0 (entry -0.00 pts, T1 -0.00 pts, T2 -0.00 pts, T3 -0.00 pts, Runner -0.00 pts) · avg delay 0.0s
- **Real vs log:** real +$670, the log estimated +$1,014 · TradersPost Paper 2 fills: short 6 MGCG2027 @ 3,716.90 (9:15 PM); T1 2 @ 3,710.90 (9:28, +$120), T2 2 @ 3,704.90 (9:30, +$240), T3 1 @ 3,698.90 (9:38, +$180), runner 1 exit @ 3,703.90 (9:50, +13 points, +$130). Every signal Completed in 78-92 ms, back to 0 contracts. Paper balance $50,670.00. No commissions on paper.

**Why it took the trade**

- Short: price broke the last 30 minutes' low (3721.00) after the 20:00 open.
- The 21:00 breakout candle closed at 3725.30 with a body 0.5x the average of the 6 candles before it (strong push).
- The next candle (21:05) also closed past the line, confirming it was not a fakeout, so it entered there.
- Stop at the breakout candle's far end (3726.20, 5.40 points of risk).

**What could have gone better**

- Nothing to improve: the trade followed the plan.

**Advice:** Perfect trade for the plan: every target and the runner paid. Change nothing.

![2026-12-17 trade](paper-trading/charts/mamba/2026-12-17-gold.svg)

[📈 chart](paper-trading/charts/mamba/2026-12-17-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5)

