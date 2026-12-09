# Paper trading summary

*Updated 2026-12-08 19:01 New York time. Paper results from real 5-minute candles with perfect fills at target and stop prices, after $1.00 per contract in fees. Real fills can be worse.*

## At a glance

- Total after fees: **-$4,672** over 44 trades (70 sessions watched)
- Trading days with a trade: **32**, profitable: **11**, losing: 21
- Win rate: 43%
- Profit factor: 0.65
- Biggest drop from a high (max drawdown): $6,916
- Room left before the $4,000 max drawdown: **$0**
- Progress toward a prop demo: **32 of 20** trading days

## By market

| Market | Trades | Wins | Total after fees |
|---|---|---|---|
| nasdaq | 18 | 7 | -$5,610 |
| gold | 26 | 12 | $939 |

## Tradeify Growth 50K (practice account the bot trades on)

Rules from Tradeify's help center (Oct 2026): evaluation passes at $53,000; trailing drawdown $2,000 below the highest end-of-day balance, and touching it even with an open trade fails the account; daily loss limit $1,250 ends the day. Funded: a payout needs $53,000, 5 days over $150, and the biggest day at most 35% of the profit. The bot sizes every trade so its stop cannot break a rule (no daily profit cap). Check Tradeify's current rules before relying on this.

**Now: Evaluation**, balance **$48,975**, $618 above the drawdown floor.
- To pass: $4,025 more profit.

| # | Account | Started | Ended | Trading days | Balance | Result | Payouts | Note |
|---|---|---|---|---|---|---|---|---|
| 1 | Evaluation | 2026-10-19 | 2026-10-27 | 7 | $50,340 | Failed | – | reset on 2026-10-28: only $96 above the floor, too close for any trade |
| 2 | Evaluation | 2026-10-28 | 2026-10-30 | 3 | $48,299 | Failed | – | reset on 2026-11-02: only $299 above the floor, too close for any trade |
| 3 | Evaluation | 2026-11-02 | 2026-11-25 | 16 | $49,450 | Failed | – | reset on 2026-11-26: only $324 above the floor, too close for any trade |
| 4 | Evaluation | 2026-11-26 | 2026-12-02 | 3 | $48,264 | Failed | – | reset on 2026-12-03: only $264 above the floor, too close for any trade |
| 5 | Evaluation | 2026-12-03 | 2026-12-08 | 3 | $48,975 | In progress | – |  |

## Opening range (tracked, not traded)

Opening range (9:30-10:00, tracked, not traded): $670 over 19 trades in 26 sessions since 2026-11-02, vs -$4,909 for the real Nasdaq rule (ahead).

| Day | Range | Trade | Entry | Stop | Out | Result |
|---|---|---|---|---|---|---|
| 2026-12-08 | 26543.25-26821.5 | short | 26495.0 11:00 | 26596.75 | 11:50 | -$1,022 |
| 2026-12-07 | 26410.25-26640.5 | no trade |   |  |  | $0 |
| 2026-12-04 | 26988.0-27306.75 | short | 26957.0 10:10 | 27027.75 | 10:15 | -$712 |
| 2026-12-03 | 27295.25-27527.0 | long | 27559.5 10:30 | 27453.25 | 11:00 | $655 |
| 2026-12-02 | 27290.5-27553.0 | short | 27273.0 10:25 | 27370.0 | 10:55 | -$975 |
| 2026-12-01 | 27140.5-27439.25 | long | 27443.25 11:00 | 27390.75 | 11:35 | -$365 |
| 2026-11-30 | 26929.75-27100.0 | no trade |   |  |  | $0 |
| 2026-11-27 | 26226.0-26589.25 | no trade |   |  |  | $0 |
| 2026-11-25 | 25027.5-25477.25 | no trade |   |  |  | $0 |
| 2026-11-24 | 26192.0-26501.75 | short | 26108.0 10:45 | 26237.75 | 11:05 | $415 |
| 2026-11-23 | 26450.25-27137.0 | no trade |   |  |  | $0 |
| 2026-11-20 | 26116.75-26451.25 | short | 25995.75 10:20 | 26237.25 | 10:40 | $415 |
| 2026-11-19 | 27620.0-27838.0 | short | 27459.25 10:15 | 27698.25 | 10:25 | $655 |
| 2026-11-18 | 26951.75-27317.75 | no trade |   |  |  | $0 |
| 2026-11-17 | 27197.0-27351.0 | short | 27179.25 10:20 | 27215.75 | 10:25 | -$370 |

## Daily results

| Trading day | Sessions | Result after fees |
|---|---|---|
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
| 2026-11-11 | gold long, nasdaq short | -$212 |
| 2026-11-10 | gold no trade, nasdaq long | -$667 |
| 2026-11-09 | gold long, nasdaq skipped, risk too big for today's limits | -$77 |
| 2026-11-06 | gold short, nasdaq skipped, daily profit cap reached | $655 |
| 2026-11-05 | gold long, nasdaq skipped, daily profit cap reached | $655 |
| 2026-11-04 | gold long, nasdaq skipped, risk too big for today's limits | $357 |
| 2026-11-03 | gold no trade, nasdaq no trade | $0 |
| 2026-11-02 | nasdaq long | -$1,015 |
| 2026-10-30 | gold short, nasdaq skipped, risk too big for today's limits | -$265 |
| 2026-10-29 | gold short, nasdaq skipped, risk too big for today's limits | -$365 |
| 2026-10-28 | gold long, nasdaq short | -$1,071 |
| 2026-10-27 | gold no trade, nasdaq long | -$688 |

[Every paper trade](paper-journal.md) · [Raw data](trades.csv)
