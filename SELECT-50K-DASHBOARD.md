# 🎯 Tradeify Select 50K dashboard (account …2363)

Last updated 2026-12-16 15:00 New York time. [← Back to the main dashboard](DASHBOARD.md)

Live account traded by **MAMBA NQ - Tradeify Select 50K (fresh Dec 15)** ([script](tradingview/mamba_nq_select50k_strategy.pine)) through TradersPost: Nasdaq only (6 micros: 2 / 2 / 1 at 30 / 60 / 90 points + 1 runner), entries 9:30-11:00 AM New York, Monday to Thursday. Mon Dec 14 was a paper day (TradersPost subscription off); the live account starts Tue Dec 15, 2026.

## Account

| | |
|---|---|
| Status | 🟡 **in progress** |
| Balance | **$50,000** ($0) |
| Drawdown floor | $48,000 · room $2,000 |
| To pass | $3,000 more profit |
| Best day / 40% rule | $0 (max 40%) |
| Trading days | 0 of at least 3 |

*Numbers come from MAMBA's trade log on Yahoo prices until a day's real result is added to [select50k-actual.csv](paper-trading/select50k-actual.csv) (✔ = real). Check the Tradeify dashboard for the official balance. The live script also caps the stop at 60 points (the log does not), so on big-candle days the real loss can be smaller.*

## Charts

![Select 50K running profit, best and worst trades](reports/charts/select50k-overview.svg)

![Balance vs floor and pass line](reports/charts/select50k-balance.svg)

![Daily results vs the 40% limit](reports/charts/select50k-days.svg)

## Key ratios

| Ratio | This account | Backtest (TradingView backtest 10-19 to 12-10, Mon-Thu) |
|---|---|---|
| Trades / eval days | 0 / 2 (0% of days) | 77% of days |
| Win rate | — | 71% |
| Profit factor | — | 4.40 |
| Expectancy per trade | — | +$354 |
| Average win ÷ average loss | — (— / —) | |
| Average R per trade | — | |
| Largest day / total profit (40% rule) | — (max 40%) | |
| Recovery factor (profit ÷ worst drop) | — (worst drop $0) | |
| Average time in trade | — | |

## Eval outlook

- **Consistency headroom:** a single day up to **$1,200** keeps the pass line at $3,000 profit. A bigger day raises the profit needed to day ÷ 0.40 (e.g. a $1,500 day → $3,750 needed; the backtest's biggest day was $1,134). The script does not cap a day, so this is to know, not to act on.
- **Profit still needed:** $3,000. No live pace yet. At the backtest pace (+$274 per eval day): about **11 eval days**. (At least 3 more trading day(s) are needed either way.)
- **Chance from here** (33 sample days, 5,000 runs of the eval rules): **pass 99%**, **blow 1%**. Typical pass in **12 eval days** (half of the runs between 8 and 16).

*The simulation re-draws real days (no-trade days included) from this account and the backtest, so it improves as the account ages. It is an estimate, not a promise.*

## Target hit rates

| | T1 (+30) | T2 (+60) | T3 (+90) | Runner | Runner total |
|---|---|---|---|---|---|
| Trades that got there | — | — | — | — | $0 |

## Execution (live fills vs the script)

*No live fills logged yet. After a trade, ask Claude to copy the signals from TradersPost and the fills from Tradovate into [select50k-fills.csv](paper-trading/select50k-fills.csv) (one row per entry / exit: signal price and time, fill price and time, filled / rejected / missed). TradersPost's signal-to-fill time is shown there too.*

## Market conditions each day

| Day | Result | Gap | 7:30-9:30 range | 9:30-9:45 range | VIX | News | Why no trade (likely) |
|---|---|---|---|---|---|---|---|
| Wed Dec 16 | no trade | — | — | — | — | – | waiting for market data |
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

- No trades yet. Patterns show up here after a few trades: which entry times, sides and stop sizes work best for this account.

## Every trade

Newest first. Times are New York time.

*No trades yet. The first live trade can come Tuesday Dec 15 between 9:30 and 11:00 AM. Each trade shows up here after the session: why it was taken, every target, what could have gone better and advice.*
