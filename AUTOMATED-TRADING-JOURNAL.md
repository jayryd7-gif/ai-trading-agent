# 📓 Automated Trading Journal

Last updated 2027-01-01 19:54 New York time. [← Back to the main dashboard](DASHBOARD.md)

Every automated script, its account and every trade: why it was taken, every target, what could have gone better and advice. Both run on TradersPost paper with the Tradeify Select 50K rules until they prove themselves; then each gets its own real account (one MNQ only, one MGC only).

| Script | Balance | Profit | Days traded | Status |
|---|---|---|---|---|
| [📈 Nasdaq (MNQ)](#-nasdaq-mnq) | $51,376 | +$1,376 | 8 | in progress |
| [🥇 Gold (MGC)](#-gold-mgc) | $50,000 | $0 | 0 | in progress |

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

*From Yahoo NQ=F (can differ a little from MNQ) and ^VIX, saved daily by agents/select50k_context.py. News days come from [news-days.csv](paper-trading/news-days.csv). Next: Wed Jan 13: CPI 8:30 AM; Wed Jan 27: FOMC decision 2:00 PM; Thu Feb 11: CPI 8:30 AM; Wed Mar 10: CPI 8:30 AM.*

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

Script: **MAMBA GOLD - Select 50K (fresh Jan 3)** → TradersPost strategy **MAMBA GOLD Select PAPER** (trade locking on) → its own **TradersPost Paper 2** ($50,000, kept apart from Nasdaq). Micro gold, 3 micros: 1 at Target 1 (6 points), 1 at Target 2 (12 points) and 1 runner (60 points). A try after a loss uses 2 micros: 1 at Target 1 and 1 runner. No entry on the 8:00 PM candle: a breakout from 8:05 PM must be confirmed by the NEXT 5-minute candle closing past the line, and the trade enters on that candle. First stop past the breakout and the confirming candle; after Target 1 it moves to 2 points behind the entry. Entries until 11:00 PM New York, Sunday-Thursday nights, at most 2 tries a night (none after a win). A night is listed under the date it started.

> Fresh start at $50,000 on Sun Jan 3, 2027. The script's own 120-day TradingView test (Sep 1 - Dec 30, 2026): **+$4,021**, biggest dip $1,468, worst night −$659 (the old 6-micro rules: +$8,422 but a $3,738 dip). The Dec 17-29, 2026 paper nights used the old rules and are not counted here; gold was paused Dec 30 - Jan 2.

## Gold: account (TradersPost paper, Select 50K rules)

| | |
|---|---|
| Status | 🟡 **in progress** |
| Balance | **$50,000** ($0) |
| Drawdown floor | $48,000 · room $2,000 |
| To pass | $3,000 more profit |
| Best night / 40% rule | $0 (max 40%) |
| Trading nights | 0 of at least 3 |

*Paper numbers are the TradersPost paper account's fills, copied into [gold-paper.csv](paper-trading/gold-paper.csv) (✔ = real paper fill); a night not copied yet uses MAMBA's log estimate on Yahoo prices. Paper fills are at the script's own prices with no commissions or slippage, so a real account would do a little worse.*

## Gold: charts

![Gold running profit, best and worst trades](reports/charts/gold-overview.svg)

![Balance vs floor and pass line](reports/charts/gold-balance.svg)

![Daily results vs the 40% limit](reports/charts/gold-days.svg)

## Gold: Key ratios

| Ratio | This account | Backtest (Python backtest on Yahoo gold, new rules (ran higher than TradingView), Sun-Thu nights) |
|---|---|---|
| Trades / eval days | 0 / 0 (— of days) | 98% of days |
| Win rate | — | 76% |
| Profit factor | — | 3.03 |
| Expectancy per trade | — | +$182 |
| Average win ÷ average loss | — (— / —) | |
| Average R per trade | — | |
| Largest day / total profit (40% rule) | — (max 40%) | |
| Recovery factor (profit ÷ worst drop) | — (worst drop $0) | |
| Average time in trade | — | |

## Gold: Eval outlook

- **Consistency headroom:** a single day up to **$1,200** keeps the pass line at $3,000 profit. A bigger day raises the profit needed to day ÷ 0.40 (e.g. a $1,500 day → $3,750 needed; the backtest's biggest day was $962). The script does not cap a day, so this is to know, not to act on.
- **Profit still needed:** $3,000. No live pace yet. At the backtest pace (+$178 per eval day): about **17 eval days**. (At least 3 more trading day(s) are needed either way.)
- **Chance from here** (43 sample days, 5,000 runs of the eval rules): **pass 97%**, **blow 3%**. Typical pass in **15 eval days** (half of the runs between 11 and 21).
- ⚠️ The gold backtest sample is the Python test on Yahoo gold prices, which made about 1.5-3x more than TradingView's backtest on real MGC prices (+$2,270 to +$5,133 over the same weeks). Read these chances as too optimistic until gold has its own paper nights.

*The simulation re-draws real days (no-trade days included) from this account and the backtest, so it improves as the account ages. It is an estimate, not a promise.*

## Gold: Target hit rates

| | T1 (+6) | T2 (+12) | T3 (+18) | Runner | Runner total |
|---|---|---|---|---|---|
| Trades that got there | — | — | — | — | $0 |

## Gold: Execution (paper fills vs the script)

*No fills logged yet. After a trade, ask Claude to copy the signals and fills from TradersPost into [gold-fills.csv](paper-trading/gold-fills.csv) (one row per entry / exit: signal price and time, fill price and time, filled / rejected / missed). TradersPost's signal-to-fill time is shown there too.*

## Gold: Market conditions each day

| Night | Result | 5 PM-8 PM gap | 6-8 PM range | 8:00-8:15 range | VIX | News | Why no trade (likely) |
|---|---|---|---|---|---|---|---|
| – | first night Thu Dec 17 | | | | | | |

*From Yahoo GC=F (can differ a little from MGC) and ^VIX, saved daily by agents/select50k_context.py. News days come from [news-days.csv](paper-trading/news-days.csv). Next: Wed Jan 13: CPI 8:30 AM; Wed Jan 27: FOMC decision 2:00 PM; Thu Feb 11: CPI 8:30 AM; Wed Mar 10: CPI 8:30 AM.*

## Gold: More charts

![R-multiples](reports/charts/gold-r-multiples.svg)

![Profit by entry time](reports/charts/gold-entry-time.svg)

![Profit by weekday](reports/charts/gold-weekday.svg)

![MFE vs result](reports/charts/gold-mfe.svg)

![Room above the floor](reports/charts/gold-room.svg)

![Log vs real](reports/charts/gold-log-vs-real.svg)

![Rolling stats](reports/charts/gold-rolling.svg)

## Gold: what the trades are teaching us

- No trades yet. Patterns show up here after a few trades: which entry times, sides and stop sizes work best for this account.

## Gold: every trade

Newest first. Times are New York time.

*No gold nights yet with the new rules. The first can come Sun Jan 3, 2027 between 8:05 and 11 PM New York.*

