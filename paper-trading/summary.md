# Paper trading summary

*Updated 2026-12-24 08:41 New York time. Paper results from real 5-minute candles with perfect fills at target and stop prices, after $1.00 per contract in fees. Real fills can be worse.*

## At a glance

- Total after fees: **-$4,352** over 60 trades (93 sessions watched)
- Trading days with a trade: **44**, profitable: **17**, losing: 27
- Win rate: 45%
- Profit factor: 0.74
- Biggest drop from a high (max drawdown): $7,345
- Room left before the $4,000 max drawdown: **$0**
- Progress toward a prop demo: **44 of 20** trading days

## By market

| Market | Trades | Wins | Total after fees |
|---|---|---|---|
| nasdaq | 26 | 12 | -$5,466 |
| gold | 34 | 15 | $1,114 |

## Tradeify Growth 50K (practice account the bot trades on)

Rules from Tradeify's help center (Oct 2026): evaluation passes at $53,000; trailing drawdown $2,000 below the highest end-of-day balance, and touching it even with an open trade fails the account; daily loss limit $1,250 ends the day. Funded: a payout needs $53,000, 5 days over $150, and the biggest day at most 35% of the profit. The bot sizes every trade so its stop cannot break a rule (no daily profit cap). Check Tradeify's current rules before relying on this.

**Now: Evaluation**, balance **$49,815**, $1,815 above the drawdown floor.
- To pass: $3,185 more profit.

| # | Account | Started | Ended | Trading days | Balance | Result | Payouts | Note |
|---|---|---|---|---|---|---|---|---|
| 1 | Evaluation | 2026-10-19 | 2026-10-27 | 7 | $50,340 | Failed | – | reset on 2026-10-28: only $96 above the floor, too close for any trade |
| 2 | Evaluation | 2026-10-28 | 2026-10-30 | 3 | $48,299 | Failed | – | reset on 2026-11-02: only $299 above the floor, too close for any trade |
| 3 | Evaluation | 2026-11-02 | 2026-11-25 | 16 | $49,450 | Failed | – | reset on 2026-11-26: only $324 above the floor, too close for any trade |
| 4 | Evaluation | 2026-11-26 | 2026-12-02 | 3 | $48,264 | Failed | – | reset on 2026-12-03: only $264 above the floor, too close for any trade |
| 5 | Evaluation | 2026-12-03 | 2026-12-09 | 4 | $48,546 | Failed | – | reset on 2026-12-10: only $189 above the floor, too close for any trade |
| 6 | Evaluation | 2026-12-10 | 2026-12-23 | 10 | $50,933 | Failed | – | reset on 2026-12-24: only $173 above the floor, too close for any trade |
| 7 | Evaluation | 2026-12-24 | 2026-12-24 | 1 | $49,815 | In progress | – |  |

## Opening range (tracked, not traded)

Opening range (9:30-10:00, tracked, not traded): $1,648 over 25 trades in 37 sessions since 2026-11-02, vs -$4,765 for the real Nasdaq rule (ahead).

| Day | Range | Trade | Entry | Stop | Out | Result |
|---|---|---|---|---|---|---|
| 2026-12-23 | 27701.0-27975.75 | no trade |   |  |  | $0 |
| 2026-12-22 | 27691.25-27861.5 | no trade |   |  |  | $0 |
| 2026-12-21 | 28008.25-28332.5 | no trade |   |  |  | $0 |
| 2026-12-18 | 27519.25-27760.25 | long | 27776.5 10:25 | 27654.75 | 10:45 | $655 |
| 2026-12-17 | 26985.0-27309.5 | long | 27347.0 10:05 | 27242.75 | 11:10 | $655 |
| 2026-12-16 | 26177.75-26418.0 | no trade |   |  |  | $0 |
| 2026-12-15 | 26303.25-26544.0 | short | 26245.5 10:15 | 26345.0 | 10:20 | -$1,000 |
| 2026-12-14 | 26339.5-26717.0 | no trade |   |  |  | $0 |
| 2026-12-11 | 25965.0-26164.25 | long | 26181.5 10:25 | 26032.75 | 10:30 | $655 |
| 2026-12-10 | 26582.5-27030.75 | short | 26471.75 10:20 | 26683.25 | 10:35 | $415 |
| 2026-12-09 | 26580.5-26891.75 | long | 26920.0 10:10 | 26880.25 | 10:15 | -$402 |
| 2026-12-08 | 26543.25-26821.5 | short | 26495.0 11:00 | 26596.75 | 11:50 | -$1,022 |
| 2026-12-07 | 26410.25-26640.5 | no trade |   |  |  | $0 |
| 2026-12-04 | 26988.0-27306.75 | short | 26957.0 10:10 | 27027.75 | 10:15 | -$712 |
| 2026-12-03 | 27295.25-27527.0 | long | 27559.5 10:30 | 27453.25 | 11:00 | $655 |

## Daily results

| Trading day | Sessions | Result after fees |
|---|---|---|
| 2026-12-24 | gold short | -$185 |
| 2026-12-23 | gold short, nasdaq skipped, risk too big for today's limits | -$300 |
| 2026-12-22 | gold short, nasdaq short | -$1,085 |
| 2026-12-21 | gold no trade, nasdaq short | $237 |
| 2026-12-18 | gold long, nasdaq long | -$679 |
| 2026-12-17 | gold no trade, nasdaq long | $357 |
| 2026-12-16 | gold short, nasdaq short | -$156 |
| 2026-12-15 | gold no trade, nasdaq short | $655 |
| 2026-12-14 | gold short, nasdaq skipped, risk too big for today's limits | $655 |
| 2026-12-11 | gold no trade, nasdaq long | $357 |
| 2026-12-10 | gold short, nasdaq long | $892 |
| 2026-12-09 | gold short, nasdaq skipped, risk too big for today's limits | -$429 |
| 2026-12-08 | gold no trade, nasdaq skipped, risk too big for today's limits | $0 |
| 2026-12-07 | gold short, nasdaq short | -$664 |
| 2026-12-04 | gold long, nasdaq short | -$718 |
| 2026-12-03 | gold no trade, nasdaq long | $357 |
| 2026-12-02 | gold short, nasdaq skipped, risk too big for today's limits | -$294 |
| 2026-12-01 | gold short, nasdaq short | -$872 |
| 2026-11-30 | gold no trade, nasdaq no trade | $0 |
| 2026-11-26 | gold short | -$570 |
| 2026-11-25 | gold short, nasdaq skipped, risk too big for today's limits | -$310 |
| 2026-11-24 | gold long, nasdaq skipped, risk too big for today's limits | -$680 |
| 2026-11-23 | gold long, nasdaq skipped, risk too big for today's limits | -$605 |
| 2026-11-20 | gold short, nasdaq long | $652 |
| 2026-11-19 | gold no trade, nasdaq skipped, risk too big for today's limits | $0 |
| 2026-11-18 | gold short, nasdaq skipped, risk too big for today's limits | $415 |
| 2026-11-17 | gold short, nasdaq short | -$1,148 |
| 2026-11-16 | gold short, nasdaq short | $892 |
| 2026-11-13 | gold long, nasdaq short | $892 |
| 2026-11-12 | gold long, nasdaq skipped, risk too big for today's limits | -$355 |

[Every paper trade](paper-journal.md) · [Raw data](trades.csv)
