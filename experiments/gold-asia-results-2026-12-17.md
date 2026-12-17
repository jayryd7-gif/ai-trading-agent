# Gold (Asia session) ideas: backtest, Dec 17, 2026

Yahoo GC=F 5-minute candles, the last ~60 days. 6 micros (MGC, $10 a point), $0.50 a contract in fees.
"Halves" = first half / second half of the 60 days (a real idea should help in both).
Code: `experiments/gold_asia_test.py`. The current rules here match MAMBA's real log (+$2,360 vs +$2,358).

| Rules | 30 days | 60 days | Halves | Biggest drop | Worst night |
|---|---|---|---|---|---|
| **Current** (8-10 PM, 6/12/18 + runner 60) | +$1,784 (13/21) | +$2,360 (24/43, PF 1.35) | −$75 / +$2,435 | −$2,113 | −$627 |
| Breakeven after Target 1 | +$2,392 | +$3,254 (PF 1.50) | +$211 / +$3,043 | −$2,269 | −$627 |
| Stronger breakout candle (1.5x) | +$2,013 | +$3,117 (PF 1.50) | +$453 / +$2,664 | −$2,113 | −$639 |
| Bigger targets 10/20/30 + runner 100 | +$1,536 | +$4,010 (PF 1.46) | +$1,563 / +$2,447 | −$2,608 | −$927 |
| Second try after a loss | +$3,204 | +$3,082 (PF 1.35) | −$773 / +$3,855 | −$2,353 | −$906 |
| Breakeven + 1.5x candle | +$2,593 (15/20) | +$3,983 (28/42, PF 1.66) | +$739 / +$3,244 | −$2,269 | −$639 |
| Breakeven + 1.5x + second try | +$4,791 (19/24) | +$6,448 (35/51, PF 1.98) | +$1,006 / +$5,442 | −$1,890 | −$684 |
| **Breakeven + 1.5x + second try, 8-11 PM** | **+$5,477 (20/25)** | **+$7,662 (37/54, PF 2.14)** | **+$1,534 / +$6,128** | **−$1,686** | **−$780** |
| Waiting for a 2nd confirming candle (helped Nasdaq) | +$140 | −$2,547 | | | |
| Targets sized to the stop (1R/2R/3R) | −$1,873 | −$2,464 | | | |

Not helpful: a 7 PM or 9 PM start, a 1-hour structure, capping the stop at 8 points, requiring a break of the
2-hour pre-open range.

Caution: about 30 combinations were tried on about 50 trades, so the best one is partly luck. Each of its three
parts also helped on its own (breakeven and 1.5x in both halves). Yahoo prices can differ a little from TradingView's
MGC, so a TradingView backtest of the new script comes before any alert.

## TradingView check of the built script (v2, MGC1! 5-minute, real MGC prices)

The Python numbers above use Yahoo GC=F prices. The TradingView strategy runs on MGC1!, whose prices
and contract rolls differ, so its numbers are lower but point the same way:

| TradingView backtest | Trades | Won | Net | PF |
|---|---|---|---|---|
| NEW rules, Select 50K limits, Oct 25 - Dec 17 | 50 | 32 | +$2,270 | 1.29 |
| NEW rules, no account limits, same dates | 51 | 33 | +$5,133 | 1.64 |
| NEW rules, Select 50K limits, last 30 days (Nov 17 on) | 29 | 20 | **+$3,205** | 1.73 |
| OLD rules, no account limits, Oct 25 - Dec 17 | 39 | 18 | −$21 | 1.00 |
| OLD rules, Select 50K limits, Oct 25 - Dec 17 | 37 | 17 | −$285 | 0.96 |
| OLD rules, Select 50K limits, last 30 days | 21 | 8 | **−$1,147** | 0.74 |

v2 fixes found while comparing: (1) a new entry could start on the same candle a trade closed, so a
second try came right after a win; now "trade finished" counts only when every contract is closed.
(2) In the backtest, an account too close to the floor for even 1 micro is treated as blown and
restarted, instead of sitting idle.

## Live setup (paper)

- TradingView: script USER;4c82378375f24893ae350a5133c1a57d v2.0 on MGC1! 5-minute; alert
  "MAMBA GOLD Select PAPER -> TradersPost Paper 2" (id 6317762141), message
  `{{strategy.order.alert_message}}`, start Thu Dec 17 6 PM New York.
- TradersPost: strategy "MAMBA GOLD Select PAPER" (long & short, market orders, trade locking on)
  → paper account "TradersPost Paper 2" ($50,000, separate from Nasdaq). Ticker MGCG2027 tested
  (buy + exit filled), then the account was reset to $50,000.
- To free a paper slot, "Tradovate Paper 2" (the blown Tradeify …2363 connection) was disabled.
