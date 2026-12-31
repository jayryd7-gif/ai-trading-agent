# Paper trading journal

Written automatically by paper_trader.py as each paper trade closes. Nothing here is a real trade.

---

### ✅ 2026-12-31 | Nasdaq (MNQ) | Short | $655
- **Session start (New York):** 2026-12-31 09:30
- **Why:** two 5-minute candles closed beyond the key low (27584.25)
- **Entry:** Sold short **5 contracts** at **27559.5** at **10:25** (sell plan 1/2/2)
- **Stop:** 27615.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:30 | Target 1 | 1 | 27529.5 | $60 |
| 10:35 | Target 2 | 2 | 27499.5 | $240 |
| 10:35 | Target 3 | 2 | 27469.5 | $360 |

- **Exit:** last contract out at **10:35**, average 27493.5
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 202.50 points past Target 3 (by 12:45). Letting the last 2 contract(s) run with a trailing stop could have made up to $810 more.
  - Biggest move against you while in the trade: 11.75 points ($118 on paper). Best move for you: 92.50 points.

![Chart of this trade](charts/2026-12-31-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-31 | Gold (MGC) | Short | -$165
- **Session start (New York):** 2026-12-30 20:00
- **Why:** two 5-minute candles closed beyond the key low (3526.7)
- **Entry:** Sold short **5 contracts** at **3530.7** at **18:45** (sell plan 1/2/2)
- **Stop:** 3533.9

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 19:40 | Stop | 5 | 3533.9 | -$160 |

- **Exit:** last contract out at **19:40**, average 3533.9
- **Result:** -$160 before fees, **-$165 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +4.00 points, and Target 1 needed 6.
  - After the stop, price turned and reached +11.30 points by 20:00. The stop (3.20 points from entry) was too tight: a stop just past the key level (3532.10009765625) would have kept you in.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 19:55; re-entering 3 contracts at 3530.2 (stop 3532.7) would have made $7.
  - Biggest move against you while in the trade: 4.50 points ($225 on paper). Best move for you: 4.00 points.

![Chart of this trade](charts/2026-12-30-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-30 | Gold (MGC) | Short | -$620
- **Session start (New York):** 2026-12-29 20:00
- **Why:** two 5-minute candles closed beyond the key low (3550.4)
- **Entry:** Sold short **5 contracts** at **3548.0** at **20:05** (sell plan 1/2/2)
- **Stop:** 3560.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:30 | Stop | 5 | 3560.3 | -$615 |

- **Exit:** last contract out at **20:30**, average 3560.3
- **Result:** -$615 before fees, **-$620 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +3.20 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - Biggest move against you while in the trade: 14.20 points ($710 on paper). Best move for you: 3.20 points.

![Chart of this trade](charts/2026-12-29-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-29 | Nasdaq (MNQ) | Long | -$317
- **Session start (New York):** 2026-12-29 09:30
- **Why:** two 5-minute candles closed beyond the key high (28151.75)
- **Entry:** Bought **3 contracts** at **28181.25** at **09:35** (sell plan 1/1/1)
- **Stop:** 28087.75
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:40 | Target 1 | 1 | 28211.25 | $60 |
| 12:05 | Stop | 2 | 28087.75 | -$374 |

- **Exit:** last contract out at **12:05**, average 28128.92
- **Result:** -$314 before fees, **-$317 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$314.
  - The entry was 29.50 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 116.00 points ($696 on paper). Best move for you: 30.75 points.

![Chart of this trade](charts/2026-12-29-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-29 | Gold (MGC) | Long | -$310
- **Session start (New York):** 2026-12-28 20:00
- **Why:** two 5-minute candles closed beyond the key high (3621.4)
- **Entry:** Bought **5 contracts** at **3622.4** at **20:15** (sell plan 1/2/2)
- **Stop:** 3616.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:50 | Stop | 5 | 3616.3 | -$305 |

- **Exit:** last contract out at **20:50**, average 3616.3
- **Result:** -$305 before fees, **-$310 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +5.60 points, and Target 1 needed 6.
  - After the stop, price turned and reached +6.90 points by 22:50. The stop (6.10 points from entry) was too tight: a stop just past the key level (3621.39990234375) would have kept you in.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 21:45; re-entering 3 contracts at 3623.0 (stop 3621.7) would have made -$42.
  - Biggest move against you while in the trade: 8.70 points ($435 on paper). Best move for you: 5.60 points.

![Chart of this trade](charts/2026-12-28-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-28 | Gold (MGC) | Short | -$400
- **Session start (New York):** 2026-12-27 20:00
- **Why:** two 5-minute candles closed beyond the key low (3629.5)
- **Entry:** Sold short **5 contracts** at **3624.4** at **20:50** (sell plan 1/2/2)
- **Stop:** 3632.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:00 | Stop | 5 | 3632.3 | -$395 |

- **Exit:** last contract out at **21:00**, average 3632.3
- **Result:** -$395 before fees, **-$400 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +1.20 points, and Target 1 needed 6.
  - After the stop, price turned and reached +26.90 points by 23:00. The stop (7.90 points from entry) was too tight: a stop just past the key level (3629.5) would have kept you in.
  - The entry was 5.10 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 21:15; re-entering 3 contracts at 3621.1 (stop 3624.5) would have made -$105.
  - Biggest move against you while in the trade: 9.10 points ($455 on paper). Best move for you: 1.20 points.

![Chart of this trade](charts/2026-12-27-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-24 | Gold (MGC) | Short | -$185
- **Session start (New York):** 2026-12-23 20:00
- **Why:** two 5-minute candles closed beyond the key low (3626.8)
- **Entry:** Sold short **5 contracts** at **3633.3** at **18:50** (sell plan 1/2/2)
- **Stop:** 3639.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 19:55 | Target 1 | 1 | 3627.3 | $60 |
| 20:45 | Stop | 4 | 3639.3 | -$240 |

- **Exit:** last contract out at **20:45**, average 3636.9
- **Result:** -$180 before fees, **-$185 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$180.
  - Biggest move against you while in the trade: 7.70 points ($385 on paper). Best move for you: 11.90 points.

![Chart of this trade](charts/2026-12-23-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-23 | Gold (MGC) | Short | -$300
- **Session start (New York):** 2026-12-22 20:00
- **Why:** two 5-minute candles closed beyond the key low (3613.9)
- **Entry:** Sold short **5 contracts** at **3609.2** at **20:35** (sell plan 1/2/2)
- **Stop:** 3615.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:50 | Stop | 5 | 3615.1 | -$295 |

- **Exit:** last contract out at **20:50**, average 3615.1
- **Result:** -$295 before fees, **-$300 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +1.30 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 4.70 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 8.50 points ($425 on paper). Best move for you: 1.30 points.

![Chart of this trade](charts/2026-12-22-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-22 | Nasdaq (MNQ) | Short | -$730
- **Session start (New York):** 2026-12-22 09:30
- **Why:** two 5-minute candles closed beyond the key low (27713.25)
- **Entry:** Sold short **5 contracts** at **27686.0** at **10:05** (sell plan 1/2/2)
- **Stop:** 27758.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:15 | Stop | 5 | 27758.5 | -$725 |

- **Exit:** last contract out at **10:15**, average 27758.5
- **Result:** -$725 before fees, **-$730 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +20.00 points, and Target 1 needed 30.
  - After the stop, price turned and reached +108.25 points by 12:30. The stop (72.50 points from entry) was too tight: a stop just past the key level (27713.25) would have kept you in.
  - The entry was 27.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 11:10; re-entering 3 contracts at 27677.0 (stop 27698.75) would have made -$30.
  - Biggest move against you while in the trade: 117.50 points ($1,175 on paper). Best move for you: 20.00 points.

![Chart of this trade](charts/2026-12-22-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-22 | Gold (MGC) | Short | -$355
- **Session start (New York):** 2026-12-21 20:00
- **Why:** two 5-minute candles closed beyond the key low (3627.8)
- **Entry:** Sold short **5 contracts** at **3625.7** at **20:05** (sell plan 1/2/2)
- **Stop:** 3632.7

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:35 | Stop | 5 | 3632.7 | -$350 |

- **Exit:** last contract out at **20:35**, average 3632.7
- **Result:** -$350 before fees, **-$355 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +4.00 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - Biggest move against you while in the trade: 11.20 points ($560 on paper). Best move for you: 4.00 points.

![Chart of this trade](charts/2026-12-21-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-21 | Nasdaq (MNQ) | Short | $237
- **Session start (New York):** 2026-12-21 09:30
- **Why:** two 5-minute candles closed beyond the key low (28186.75)
- **Entry:** Sold short **3 contracts** at **28130.0** at **09:40** (sell plan 1/1/1)
- **Stop:** 28282.0
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:45 | Target 1 | 1 | 28100.0 | $60 |
| 09:45 | Target 2 | 1 | 28070.0 | $120 |
| 09:50 | Stop | 1 | 28100.0 | $60 |

- **Exit:** last contract out at **09:50**, average 28090.0
- **Result:** $240 before fees, **$237 after fees**
- **What could have gone better:**
  - The last contracts were stopped at Target 1, then price reached Target 3 by 10:05. A looser stop after Target 2 would have caught it.
  - Biggest move against you while in the trade: 23.25 points ($140 on paper). Best move for you: 75.75 points.

![Chart of this trade](charts/2026-12-21-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-18 | Nasdaq (MNQ) | Long | -$398
- **Session start (New York):** 2026-12-18 09:30
- **Why:** two 5-minute candles closed beyond the key high (27644.0)
- **Entry:** Bought **3 contracts** at **27716.25** at **09:45** (sell plan 1/1/1)
- **Stop:** 27602.5
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:50 | Target 1 | 1 | 27746.25 | $60 |
| 10:00 | Stop | 2 | 27602.5 | -$455 |

- **Exit:** last contract out at **10:00**, average 27650.42
- **Result:** -$395 before fees, **-$398 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$395.
  - The entry was 72.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 10:20; re-entering 3 contracts at 27776.75 (stop 27654.75) would have made $357.
  - Biggest move against you while in the trade: 126.50 points ($759 on paper). Best move for you: 44.00 points.

![Chart of this trade](charts/2026-12-18-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-18 | Gold (MGC) | Long | -$281
- **Session start (New York):** 2026-12-17 20:00
- **Why:** two 5-minute candles closed beyond the key high (3720.4)
- **Entry:** Bought **5 contracts** at **3724.1** at **20:20** (sell plan 1/2/2)
- **Stop:** 3715.7

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:45 | Target 1 | 1 | 3730.1 | $60 |
| 21:15 | Stop | 4 | 3715.7 | -$336 |

- **Exit:** last contract out at **21:15**, average 3718.58
- **Result:** -$276 before fees, **-$281 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$276.
  - The entry was 3.70 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 11.40 points ($570 on paper). Best move for you: 7.70 points.

![Chart of this trade](charts/2026-12-17-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-17 | Nasdaq (MNQ) | Long | $357
- **Session start (New York):** 2026-12-17 09:30
- **Why:** two 5-minute candles closed beyond the key high (27057.25)
- **Entry:** Bought **3 contracts** at **27151.0** at **09:35** (sell plan 1/1/1)
- **Stop:** 26985.0
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:40 | Target 1 | 1 | 27181.0 | $60 |
| 09:45 | Target 2 | 1 | 27211.0 | $120 |
| 09:45 | Target 3 | 1 | 27241.0 | $180 |

- **Exit:** last contract out at **09:45**, average 27211.0
- **Result:** $360 before fees, **$357 after fees**
- **What could have gone better:**
  - Price kept going 364.50 points past Target 3 (by 13:05). Letting the last 1 contract(s) run with a trailing stop could have made up to $729 more.
  - Biggest move against you while in the trade: 25.75 points ($154 on paper). Best move for you: 124.25 points.

![Chart of this trade](charts/2026-12-17-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-16 | Nasdaq (MNQ) | Short | -$571
- **Session start (New York):** 2026-12-16 09:30
- **Why:** two 5-minute candles closed beyond the key low (26311.25)
- **Entry:** Sold short **3 contracts** at **26237.25** at **09:45** (sell plan 1/1/1)
- **Stop:** 26394.25
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:50 | Target 1 | 1 | 26207.25 | $60 |
| 10:10 | Stop | 2 | 26394.25 | -$628 |

- **Exit:** last contract out at **10:10**, average 26331.92
- **Result:** -$568 before fees, **-$571 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$568.
  - The entry was 74.00 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 10:40; re-entering 3 contracts at 26202.5 (stop 26267.25) would have made -$392.
  - Biggest move against you while in the trade: 185.00 points ($1,110 on paper). Best move for you: 59.50 points.

![Chart of this trade](charts/2026-12-16-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-16 | Gold (MGC) | Short | $415
- **Session start (New York):** 2026-12-15 20:00
- **Why:** two 5-minute candles closed beyond the key low (3707.4)
- **Entry:** Sold short **5 contracts** at **3707.2** at **20:30** (sell plan 1/2/2)
- **Stop:** 3711.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:45 | Target 1 | 1 | 3701.2 | $60 |
| 21:10 | Target 2 | 2 | 3695.2 | $240 |
| 21:35 | Stop | 2 | 3701.2 | $120 |

- **Exit:** last contract out at **21:35**, average 3698.8
- **Result:** $420 before fees, **$415 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: 3.80 points ($190 on paper). Best move for you: 16.70 points.

![Chart of this trade](charts/2026-12-15-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-15 | Nasdaq (MNQ) | Short | $655
- **Session start (New York):** 2026-12-15 09:30
- **Why:** two 5-minute candles closed beyond the key low (26419.5)
- **Entry:** Sold short **5 contracts** at **26404.25** at **09:50** (sell plan 1/2/2)
- **Stop:** 26494.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:55 | Target 1 | 1 | 26374.25 | $60 |
| 09:55 | Target 2 | 2 | 26344.25 | $240 |
| 09:55 | Target 3 | 2 | 26314.25 | $360 |

- **Exit:** last contract out at **09:55**, average 26338.25
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 129.00 points past Target 3 (by 10:15). Letting the last 2 contract(s) run with a trailing stop could have made up to $516 more.
  - Biggest move against you while in the trade: 13.75 points ($138 on paper). Best move for you: 101.00 points.

![Chart of this trade](charts/2026-12-15-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-14 | Gold (MGC) | Short | $655
- **Session start (New York):** 2026-12-13 20:00
- **Why:** two 5-minute candles closed beyond the key low (3750.0)
- **Entry:** Sold short **5 contracts** at **3749.1** at **20:20** (sell plan 1/2/2)
- **Stop:** 3755.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:30 | Target 1 | 1 | 3743.1 | $60 |
| 20:45 | Target 2 | 2 | 3737.1 | $240 |
| 21:00 | Target 3 | 2 | 3731.1 | $360 |

- **Exit:** last contract out at **21:00**, average 3735.9
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 22.50 points past Target 3 (by 03:45). Letting the last 2 contract(s) run with a trailing stop could have made up to $450 more.
  - Biggest move against you while in the trade: 2.00 points ($100 on paper). Best move for you: 22.40 points.

![Chart of this trade](charts/2026-12-13-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-11 | Nasdaq (MNQ) | Long | $357
- **Session start (New York):** 2026-12-11 09:30
- **Why:** two 5-minute candles closed beyond the key high (26129.25)
- **Entry:** Bought **3 contracts** at **26181.5** at **10:25** (sell plan 1/1/1)
- **Stop:** 26032.75
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:30 | Target 1 | 1 | 26211.5 | $60 |
| 10:30 | Target 2 | 1 | 26241.5 | $120 |
| 10:30 | Target 3 | 1 | 26271.5 | $180 |

- **Exit:** last contract out at **10:30**, average 26241.5
- **Result:** $360 before fees, **$357 after fees**
- **What could have gone better:**
  - Price kept going 249.25 points past Target 3 (by 11:30). Letting the last 1 contract(s) run with a trailing stop could have made up to $498 more.
  - Biggest move against you while in the trade: 5.25 points ($32 on paper). Best move for you: 106.25 points.

![Chart of this trade](charts/2026-12-11-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-10 | Nasdaq (MNQ) | Long | $237
- **Session start (New York):** 2026-12-10 09:30
- **Why:** two 5-minute candles closed beyond the key high (26840.0)
- **Entry:** Bought **3 contracts** at **26948.5** at **09:40** (sell plan 1/1/1)
- **Stop:** 26750.5
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:45 | Target 1 | 1 | 26978.5 | $60 |
| 09:55 | Target 2 | 1 | 27008.5 | $120 |
| 10:00 | Stop | 1 | 26978.5 | $60 |

- **Exit:** last contract out at **10:00**, average 26988.5
- **Result:** $240 before fees, **$237 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: 206.75 points ($1,240 on paper). Best move for you: 82.25 points.

![Chart of this trade](charts/2026-12-10-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-10 | Gold (MGC) | Short | $655
- **Session start (New York):** 2026-12-09 20:00
- **Why:** two 5-minute candles closed beyond the key low (3836.2)
- **Entry:** Sold short **5 contracts** at **3826.6** at **20:05** (sell plan 1/2/2)
- **Stop:** 3841.7

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:10 | Target 1 | 1 | 3820.6 | $60 |
| 20:10 | Target 2 | 2 | 3814.6 | $240 |
| 20:15 | Target 3 | 2 | 3808.6 | $360 |

- **Exit:** last contract out at **20:15**, average 3813.4
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 31.90 points past Target 3 (by 20:45). Letting the last 2 contract(s) run with a trailing stop could have made up to $638 more.
  - Biggest move against you while in the trade: 1.80 points ($90 on paper). Best move for you: 23.10 points.

![Chart of this trade](charts/2026-12-09-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-09 | Gold (MGC) | Short | -$429
- **Session start (New York):** 2026-12-08 20:00
- **Why:** two 5-minute candles closed beyond the key low (3774.2)
- **Entry:** Sold short **3 contracts** at **3764.4** at **20:50** (sell plan 1/1/1)
- **Stop:** 3778.6
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:00 | Stop | 3 | 3778.6 | -$426 |

- **Exit:** last contract out at **21:00**, average 3778.6
- **Result:** -$426 before fees, **-$429 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +0.40 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 9.80 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 21:40; re-entering 3 contracts at 3762.4 (stop 3766.6) would have made -$129.
  - Biggest move against you while in the trade: 16.20 points ($486 on paper). Best move for you: 0.40 points.

![Chart of this trade](charts/2026-12-08-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-07 | Nasdaq (MNQ) | Short | -$902
- **Session start (New York):** 2026-12-07 09:30
- **Why:** two 5-minute candles closed beyond the key low (26580.75)
- **Entry:** Sold short **3 contracts** at **26484.0** at **09:35** (sell plan 1/1/1)
- **Stop:** 26633.75
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:45 | Stop | 3 | 26633.75 | -$898 |

- **Exit:** last contract out at **09:45**, average 26633.75
- **Result:** -$898 before fees, **-$902 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +9.00 points, and Target 1 needed 30.
  - After the stop, price turned and reached +110.50 points by 13:00. The stop (149.75 points from entry) was too tight: a stop just past the key level (26580.75) would have kept you in.
  - The entry was 96.75 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 11:20; re-entering 3 contracts at 26469.75 (stop 26511.75) would have made -$111.
  - Biggest move against you while in the trade: 156.50 points ($939 on paper). Best move for you: 9.00 points.

![Chart of this trade](charts/2026-12-07-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-07 | Gold (MGC) | Short | $237
- **Session start (New York):** 2026-12-06 20:00
- **Why:** two 5-minute candles closed beyond the key low (3815.5)
- **Entry:** Sold short **3 contracts** at **3790.7** at **20:10** (sell plan 1/1/1)
- **Stop:** 3823.7
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:35 | Target 1 | 1 | 3784.7 | $60 |
| 00:40 | Target 2 | 1 | 3778.7 | $120 |
| 00:45 | Stop | 1 | 3784.7 | $60 |

- **Exit:** last contract out at **00:45**, average 3782.7
- **Result:** $240 before fees, **$237 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: 15.80 points ($474 on paper). Best move for you: 12.10 points.

![Chart of this trade](charts/2026-12-06-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-04 | Nasdaq (MNQ) | Short | -$1,132
- **Session start (New York):** 2026-12-04 09:30
- **Why:** two 5-minute candles closed beyond the key low (27046.0)
- **Entry:** Sold short **3 contracts** at **26912.25** at **10:05** (sell plan 1/1/1)
- **Stop:** 27100.5
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 11:35 | Stop | 3 | 27100.5 | -$1,130 |

- **Exit:** last contract out at **11:35**, average 27100.5
- **Result:** -$1,130 before fees, **-$1,132 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +15.00 points, and Target 1 needed 30.
  - After the stop, price turned and reached +93.50 points by 15:25. The stop (188.25 points from entry) was too tight: a stop just past the key level (27046.0) would have kept you in.
  - The entry was 133.75 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 13:05; re-entering 3 contracts at 26908.5 (stop 26945.5) would have made -$225.
  - Biggest move against you while in the trade: 211.75 points ($1,270 on paper). Best move for you: 15.00 points.

![Chart of this trade](charts/2026-12-04-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-04 | Gold (MGC) | Long | $415
- **Session start (New York):** 2026-12-03 20:00
- **Why:** two 5-minute candles closed beyond the key high (3767.9)
- **Entry:** Bought **5 contracts** at **3765.9** at **19:55** (sell plan 1/2/2)
- **Stop:** 3760.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:00 | Target 1 | 1 | 3771.9 | $60 |
| 20:05 | Target 2 | 2 | 3777.9 | $240 |
| 20:10 | Stop | 2 | 3771.9 | $120 |

- **Exit:** last contract out at **20:10**, average 3774.3
- **Result:** $420 before fees, **$415 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: 1.70 points ($85 on paper). Best move for you: 12.80 points.

![Chart of this trade](charts/2026-12-03-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-12-03 | Nasdaq (MNQ) | Long | $357
- **Session start (New York):** 2026-12-03 09:30
- **Why:** two 5-minute candles closed beyond the key high (27328.25)
- **Entry:** Bought **3 contracts** at **27432.25** at **09:35** (sell plan 1/1/1)
- **Stop:** 27295.25
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:40 | Target 1 | 1 | 27462.25 | $60 |
| 09:55 | Target 2 | 1 | 27492.25 | $120 |
| 09:55 | Target 3 | 1 | 27522.25 | $180 |

- **Exit:** last contract out at **09:55**, average 27492.25
- **Result:** $360 before fees, **$357 after fees**
- **What could have gone better:**
  - Price kept going 69.50 points past Target 3 (by 10:30). Letting the last 1 contract(s) run with a trailing stop could have made up to $139 more.
  - Biggest move against you while in the trade: 57.75 points ($346 on paper). Best move for you: 94.75 points.

![Chart of this trade](charts/2026-12-03-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-02 | Gold (MGC) | Short | -$294
- **Session start (New York):** 2026-12-01 20:00
- **Why:** two 5-minute candles closed beyond the key low (3606.9)
- **Entry:** Sold short **3 contracts** at **3604.8** at **20:10** (sell plan 1/1/1)
- **Stop:** 3614.5
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:30 | Stop | 3 | 3614.5 | -$291 |

- **Exit:** last contract out at **20:30**, average 3614.5
- **Result:** -$291 before fees, **-$294 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +4.60 points, and Target 1 needed 6.
  - After the stop, price turned and reached +10.00 points by 22:15. The stop (9.70 points from entry) was too tight: a stop just past the key level (3606.89990234375) would have kept you in.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 20:50; re-entering 3 contracts at 3603.2 (stop 3610.3) would have made -$216.
  - Biggest move against you while in the trade: 11.60 points ($348 on paper). Best move for you: 4.60 points.

![Chart of this trade](charts/2026-12-01-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-01 | Nasdaq (MNQ) | Short | -$632
- **Session start (New York):** 2026-12-01 09:30
- **Why:** two 5-minute candles closed beyond the key low (27181.0)
- **Entry:** Sold short **3 contracts** at **27161.0** at **09:35** (sell plan 1/1/1)
- **Stop:** 27265.75
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:45 | Stop | 3 | 27265.75 | -$628 |

- **Exit:** last contract out at **09:45**, average 27265.75
- **Result:** -$628 before fees, **-$632 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +20.50 points, and Target 1 needed 30.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 20.00 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 202.00 points ($1,212 on paper). Best move for you: 20.50 points.

![Chart of this trade](charts/2026-12-01-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-12-01 | Gold (MGC) | Short | -$240
- **Session start (New York):** 2026-11-30 20:00
- **Why:** two 5-minute candles closed beyond the key low (3629.8)
- **Entry:** Sold short **5 contracts** at **3629.4** at **20:30** (sell plan 1/2/2)
- **Stop:** 3634.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:35 | Stop | 5 | 3634.1 | -$235 |

- **Exit:** last contract out at **20:35**, average 3634.1
- **Result:** -$235 before fees, **-$240 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +2.00 points, and Target 1 needed 6.
  - After the stop, price turned and reached +16.30 points by 21:00. The stop (4.70 points from entry) was too tight: a stop just past the key level (3629.800048828125) would have kept you in.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 20:45; re-entering 3 contracts at 3623.7 (stop 3633.2) would have made -$133.
  - Biggest move against you while in the trade: 5.40 points ($270 on paper). Best move for you: 2.00 points.

![Chart of this trade](charts/2026-11-30-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-26 | Gold (MGC) | Short | -$570
- **Session start (New York):** 2026-11-25 20:00
- **Why:** two 5-minute candles closed beyond the key low (3586.4)
- **Entry:** Sold short **5 contracts** at **3586.1** at **20:35** (sell plan 1/2/2)
- **Stop:** 3597.4

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:55 | Stop | 5 | 3597.4 | -$565 |

- **Exit:** last contract out at **20:55**, average 3597.4
- **Result:** -$565 before fees, **-$570 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +4.50 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - Biggest move against you while in the trade: 11.70 points ($585 on paper). Best move for you: 4.50 points.

![Chart of this trade](charts/2026-11-25-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-25 | Gold (MGC) | Short | -$310
- **Session start (New York):** 2026-11-24 20:00
- **Why:** two 5-minute candles closed beyond the key low (3537.9)
- **Entry:** Sold short **5 contracts** at **3534.1** at **20:20** (sell plan 1/2/2)
- **Stop:** 3540.2

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:25 | Stop | 5 | 3540.2 | -$305 |

- **Exit:** last contract out at **20:25**, average 3540.2
- **Result:** -$305 before fees, **-$310 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +1.60 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 3.80 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 9.10 points ($455 on paper). Best move for you: 1.60 points.

![Chart of this trade](charts/2026-11-24-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-24 | Gold (MGC) | Long | -$680
- **Session start (New York):** 2026-11-23 20:00
- **Why:** two 5-minute candles closed beyond the key high (3669.0)
- **Entry:** Bought **5 contracts** at **3674.1** at **20:35** (sell plan 1/2/2)
- **Stop:** 3660.6

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:50 | Stop | 5 | 3660.6 | -$675 |

- **Exit:** last contract out at **20:50**, average 3660.6
- **Result:** -$675 before fees, **-$680 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +2.60 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 5.10 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 14.00 points ($700 on paper). Best move for you: 2.60 points.

![Chart of this trade](charts/2026-11-23-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-23 | Gold (MGC) | Long | -$605
- **Session start (New York):** 2026-11-22 20:00
- **Why:** two 5-minute candles closed beyond the key high (3588.0)
- **Entry:** Bought **3 contracts** at **3618.1** at **20:10** (sell plan 1/1/1)
- **Stop:** 3585.0
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:15 | Target 1 | 1 | 3624.1 | $60 |
| 21:10 | Stop | 2 | 3585.0 | -$662 |

- **Exit:** last contract out at **21:10**, average 3598.03
- **Result:** -$602 before fees, **-$605 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$602.
  - The entry was 30.10 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 35.40 points ($1,062 on paper). Best move for you: 11.50 points.

![Chart of this trade](charts/2026-11-22-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-20 | Nasdaq (MNQ) | Long | $237
- **Session start (New York):** 2026-11-20 09:30
- **Why:** two 5-minute candles closed beyond the key high (26339.25)
- **Entry:** Bought **3 contracts** at **26432.0** at **09:55** (sell plan 1/1/1)
- **Stop:** 26189.0
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:00 | Target 1 | 1 | 26462.0 | $60 |
| 10:00 | Target 2 | 1 | 26492.0 | $120 |
| 10:05 | Stop | 1 | 26462.0 | $60 |

- **Exit:** last contract out at **10:05**, average 26472.0
- **Result:** $240 before fees, **$237 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: 137.50 points ($825 on paper). Best move for you: 72.25 points.

![Chart of this trade](charts/2026-11-20-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-20 | Gold (MGC) | Short | $415
- **Session start (New York):** 2026-11-19 20:00
- **Why:** two 5-minute candles closed beyond the key low (3586.3)
- **Entry:** Sold short **5 contracts** at **3576.0** at **20:25** (sell plan 1/2/2)
- **Stop:** 3592.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:40 | Target 1 | 1 | 3570.0 | $60 |
| 20:40 | Target 2 | 2 | 3564.0 | $240 |
| 20:45 | Stop | 2 | 3570.0 | $120 |

- **Exit:** last contract out at **20:45**, average 3567.6
- **Result:** $420 before fees, **$415 after fees**
- **What could have gone better:**
  - The last contracts were stopped at Target 1, then price reached Target 3 by 21:20. A looser stop after Target 2 would have caught it.
  - Biggest move against you while in the trade: 15.10 points ($755 on paper). Best move for you: 13.40 points.

![Chart of this trade](charts/2026-11-19-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-18 | Gold (MGC) | Short | $415
- **Session start (New York):** 2026-11-17 20:00
- **Why:** two 5-minute candles closed beyond the key low (3816.4)
- **Entry:** Sold short **5 contracts** at **3810.4** at **20:45** (sell plan 1/2/2)
- **Stop:** 3820.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:00 | Target 1 | 1 | 3804.4 | $60 |
| 21:05 | Target 2 | 2 | 3798.4 | $240 |
| 21:10 | Stop | 2 | 3804.4 | $120 |

- **Exit:** last contract out at **21:10**, average 3802.0
- **Result:** $420 before fees, **$415 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: 2.10 points ($105 on paper). Best move for you: 17.40 points.

![Chart of this trade](charts/2026-11-17-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-17 | Nasdaq (MNQ) | Short | -$762
- **Session start (New York):** 2026-11-17 09:30
- **Why:** two 5-minute candles closed beyond the key low (27319.0)
- **Entry:** Sold short **5 contracts** at **27266.75** at **09:35** (sell plan 1/2/2)
- **Stop:** 27342.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:40 | Stop | 5 | 27342.5 | -$758 |

- **Exit:** last contract out at **09:40**, average 27342.5
- **Result:** -$758 before fees, **-$762 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +46.00 points, and Target 1 needed 30.
  - After the stop, price turned and reached +608.25 points by 10:50. The stop (75.75 points from entry) was too tight: a stop just past the key level (27319.0) would have kept you in.
  - The entry was 52.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 09:50; re-entering 3 contracts at 27247.25 (stop 27278.25) would have made -$189.
  - Biggest move against you while in the trade: 84.25 points ($842 on paper). Best move for you: 46.00 points.

![Chart of this trade](charts/2026-11-17-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-17 | Gold (MGC) | Short | -$385
- **Session start (New York):** 2026-11-16 20:00
- **Why:** two 5-minute candles closed beyond the key low (3854.2)
- **Entry:** Sold short **5 contracts** at **3849.2** at **20:20** (sell plan 1/2/2)
- **Stop:** 3856.8

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:35 | Stop | 5 | 3856.8 | -$380 |

- **Exit:** last contract out at **20:35**, average 3856.8
- **Result:** -$380 before fees, **-$385 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +3.30 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 5.00 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 11.70 points ($585 on paper). Best move for you: 3.30 points.

![Chart of this trade](charts/2026-11-16-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-16 | Nasdaq (MNQ) | Short | $237
- **Session start (New York):** 2026-11-16 09:30
- **Why:** two 5-minute candles closed beyond the key low (27554.0)
- **Entry:** Sold short **3 contracts** at **27437.0** at **10:00** (sell plan 1/1/1)
- **Stop:** 27644.75
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:05 | Target 1 | 1 | 27407.0 | $60 |
| 10:05 | Target 2 | 1 | 27377.0 | $120 |
| 10:10 | Stop | 1 | 27407.0 | $60 |

- **Exit:** last contract out at **10:10**, average 27397.0
- **Result:** $240 before fees, **$237 after fees**
- **What could have gone better:**
  - The last contracts were stopped at Target 1, then price reached Target 3 by 13:35. A looser stop after Target 2 would have caught it.
  - Biggest move against you while in the trade: 32.25 points ($194 on paper). Best move for you: 62.00 points.

![Chart of this trade](charts/2026-11-16-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-16 | Gold (MGC) | Short | $655
- **Session start (New York):** 2026-11-15 20:00
- **Why:** two 5-minute candles closed beyond the key low (3880.5)
- **Entry:** Sold short **5 contracts** at **3875.3** at **20:05** (sell plan 1/2/2)
- **Stop:** 3893.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:00 | Target 1 | 1 | 3869.3 | $60 |
| 00:45 | Target 2 | 2 | 3863.3 | $240 |
| 00:45 | Target 3 | 2 | 3857.3 | $360 |

- **Exit:** last contract out at **00:45**, average 3862.1
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 22.10 points past Target 3 (by 00:55). Letting the last 2 contract(s) run with a trailing stop could have made up to $442 more.
  - Biggest move against you while in the trade: 15.00 points ($750 on paper). Best move for you: 28.90 points.

![Chart of this trade](charts/2026-11-15-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-13 | Nasdaq (MNQ) | Short | $237
- **Session start (New York):** 2026-11-13 09:30
- **Why:** two 5-minute candles closed beyond the key low (28356.75)
- **Entry:** Sold short **3 contracts** at **28266.0** at **09:35** (sell plan 1/1/1)
- **Stop:** 28399.0
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:40 | Target 1 | 1 | 28236.0 | $60 |
| 09:40 | Target 2 | 1 | 28206.0 | $120 |
| 09:45 | Stop | 1 | 28236.0 | $60 |

- **Exit:** last contract out at **09:45**, average 28226.0
- **Result:** $240 before fees, **$237 after fees**
- **What could have gone better:**
  - The last contracts were stopped at Target 1, then price reached Target 3 by 10:00. A looser stop after Target 2 would have caught it.
  - Biggest move against you while in the trade: 39.00 points ($234 on paper). Best move for you: 111.00 points.

![Chart of this trade](charts/2026-11-13-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-13 | Gold (MGC) | Long | $655
- **Session start (New York):** 2026-11-12 20:00
- **Why:** two 5-minute candles closed beyond the key high (3895.2)
- **Entry:** Bought **5 contracts** at **3886.5** at **18:50** (sell plan 1/2/2)
- **Stop:** 3882.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 19:05 | Target 1 | 1 | 3892.5 | $60 |
| 20:15 | Target 2 | 2 | 3898.5 | $240 |
| 20:15 | Target 3 | 2 | 3904.5 | $360 |

- **Exit:** last contract out at **20:15**, average 3899.7
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 15.90 points past Target 3 (by 20:20). Letting the last 2 contract(s) run with a trailing stop could have made up to $318 more.
  - Biggest move against you while in the trade: 3.50 points ($175 on paper). Best move for you: 18.50 points.

![Chart of this trade](charts/2026-11-12-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-12 | Gold (MGC) | Long | -$355
- **Session start (New York):** 2026-11-11 20:00
- **Why:** two 5-minute candles closed beyond the key high (4000.7)
- **Entry:** Bought **5 contracts** at **4004.4** at **20:15** (sell plan 1/2/2)
- **Stop:** 3997.4

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:30 | Stop | 5 | 3997.4 | -$350 |

- **Exit:** last contract out at **20:30**, average 3997.4
- **Result:** -$350 before fees, **-$355 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +0.70 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 3.70 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 7.40 points ($370 on paper). Best move for you: 0.70 points.

![Chart of this trade](charts/2026-11-11-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-11 | Nasdaq (MNQ) | Short | -$867
- **Session start (New York):** 2026-11-11 09:30
- **Why:** two 5-minute candles closed beyond the key low (28311.75)
- **Entry:** Sold short **5 contracts** at **28246.75** at **09:45** (sell plan 1/2/2)
- **Stop:** 28362.0

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:50 | Target 1 | 1 | 28216.75 | $60 |
| 10:25 | Stop | 4 | 28362.0 | -$922 |

- **Exit:** last contract out at **10:25**, average 28332.95
- **Result:** -$862 before fees, **-$867 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$862.
  - The entry was 65.00 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 141.75 points ($1,418 on paper). Best move for you: 47.75 points.

![Chart of this trade](charts/2026-11-11-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-11 | Gold (MGC) | Long | $655
- **Session start (New York):** 2026-11-10 20:00
- **Why:** two 5-minute candles closed beyond the key high (4049.5)
- **Entry:** Bought **5 contracts** at **4055.3** at **20:35** (sell plan 1/2/2)
- **Stop:** 4043.7

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 00:10 | Target 1 | 1 | 4061.3 | $60 |
| 00:30 | Target 2 | 2 | 4067.3 | $240 |
| 00:30 | Target 3 | 2 | 4073.3 | $360 |

- **Exit:** last contract out at **00:30**, average 4068.5
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Clean trade: price stalled near Target 3, so taking the full profit there was right.
  - Biggest move against you while in the trade: 8.00 points ($400 on paper). Best move for you: 18.40 points.

![Chart of this trade](charts/2026-11-10-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-10 | Nasdaq (MNQ) | Long | -$667
- **Session start (New York):** 2026-11-10 09:30
- **Why:** two 5-minute candles closed beyond the key high (27997.5)
- **Entry:** Bought **3 contracts** at **28049.75** at **10:00** (sell plan 1/1/1)
- **Stop:** 27868.75
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:05 | Target 1 | 1 | 28079.75 | $60 |
| 10:35 | Stop | 2 | 27868.75 | -$724 |

- **Exit:** last contract out at **10:35**, average 27939.08
- **Result:** -$664 before fees, **-$667 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$664.
  - The entry was 52.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 192.75 points ($1,156 on paper). Best move for you: 30.25 points.

![Chart of this trade](charts/2026-11-10-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-09 | Gold (MGC) | Long | -$77
- **Session start (New York):** 2026-11-08 20:00
- **Why:** two 5-minute candles closed beyond the key high (4114.8)
- **Entry:** Bought **5 contracts** at **4115.0** at **20:15** (sell plan 1/2/2)
- **Stop:** 4111.7

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:25 | Target 1 | 1 | 4121.0 | $60 |
| 20:30 | Stop | 4 | 4111.7 | -$132 |

- **Exit:** last contract out at **20:30**, average 4113.56
- **Result:** -$72 before fees, **-$77 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$72.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 20:35; re-entering 3 contracts at 4119.3 (stop 4112.9) would have made $357.
  - Biggest move against you while in the trade: 3.70 points ($185 on paper). Best move for you: 6.20 points.

![Chart of this trade](charts/2026-11-08-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-06 | Gold (MGC) | Short | $655
- **Session start (New York):** 2026-11-05 20:00
- **Why:** two 5-minute candles closed beyond the key low (4080.4)
- **Entry:** Sold short **5 contracts** at **4072.7** at **20:45** (sell plan 1/2/2)
- **Stop:** 4085.0

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:55 | Target 1 | 1 | 4066.7 | $60 |
| 22:05 | Target 2 | 2 | 4060.7 | $240 |
| 22:30 | Target 3 | 2 | 4054.7 | $360 |

- **Exit:** last contract out at **22:30**, average 4059.5
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 6.30 points past Target 3 (by 23:05). Letting the last 2 contract(s) run with a trailing stop could have made up to $126 more.
  - Biggest move against you while in the trade: 10.40 points ($520 on paper). Best move for you: 19.00 points.

![Chart of this trade](charts/2026-11-05-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-05 | Gold (MGC) | Long | $655
- **Session start (New York):** 2026-11-04 20:00
- **Why:** two 5-minute candles closed beyond the key high (4106.4)
- **Entry:** Bought **5 contracts** at **4118.4** at **20:15** (sell plan 1/2/2)
- **Stop:** 4104.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:20 | Target 1 | 1 | 4124.4 | $60 |
| 20:35 | Target 2 | 2 | 4130.4 | $240 |
| 20:45 | Target 3 | 2 | 4136.4 | $360 |

- **Exit:** last contract out at **20:45**, average 4131.6
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 8.00 points past Target 3 (by 20:50). Letting the last 2 contract(s) run with a trailing stop could have made up to $160 more.
  - Biggest move against you while in the trade: 9.40 points ($470 on paper). Best move for you: 20.00 points.

![Chart of this trade](charts/2026-11-04-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-11-04 | Gold (MGC) | Long | $357
- **Session start (New York):** 2026-11-03 20:00
- **Why:** two 5-minute candles closed beyond the key high (3949.3)
- **Entry:** Bought **3 contracts** at **3963.4** at **20:15** (sell plan 1/1/1)
- **Stop:** 3936.5
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:25 | Target 1 | 1 | 3969.4 | $60 |
| 00:30 | Target 2 | 1 | 3975.4 | $120 |
| 00:30 | Target 3 | 1 | 3981.4 | $180 |

- **Exit:** last contract out at **00:30**, average 3975.4
- **Result:** $360 before fees, **$357 after fees**
- **What could have gone better:**
  - Price kept going 51.00 points past Target 3 (by 01:20). Letting the last 1 contract(s) run with a trailing stop could have made up to $510 more.
  - Biggest move against you while in the trade: 26.40 points ($792 on paper). Best move for you: 20.10 points.

![Chart of this trade](charts/2026-11-03-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-11-02 | Nasdaq (MNQ) | Long | -$1,015
- **Session start (New York):** 2026-11-02 09:30
- **Why:** two 5-minute candles closed beyond the key high (28844.0)
- **Entry:** Bought **5 contracts** at **28886.75** at **10:25** (sell plan 1/2/2)
- **Stop:** 28785.75

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:45 | Stop | 5 | 28785.75 | -$1,010 |

- **Exit:** last contract out at **10:45**, average 28785.75
- **Result:** -$1,010 before fees, **-$1,015 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +2.50 points, and Target 1 needed 30.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 42.75 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 111.75 points ($1,118 on paper). Best move for you: 2.50 points.

![Chart of this trade](charts/2026-11-02-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-30 | Gold (MGC) | Short | -$265
- **Session start (New York):** 2026-10-29 20:00
- **Why:** two 5-minute candles closed beyond the key low (4018.2)
- **Entry:** Sold short **5 contracts** at **4015.3** at **21:00** (sell plan 1/2/2)
- **Stop:** 4023.3

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:05 | Target 1 | 1 | 4009.3 | $60 |
| 21:25 | Stop | 4 | 4023.3 | -$320 |

- **Exit:** last contract out at **21:25**, average 4020.5
- **Result:** -$260 before fees, **-$265 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$260.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 21:35; re-entering 3 contracts at 4012.9 (stop 4018.0) would have made $111.
  - Biggest move against you while in the trade: 8.40 points ($420 on paper). Best move for you: 8.40 points.

![Chart of this trade](charts/2026-10-29-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-29 | Gold (MGC) | Short | -$365
- **Session start (New York):** 2026-10-28 20:00
- **Why:** two 5-minute candles closed beyond the key low (4063.0)
- **Entry:** Sold short **5 contracts** at **4057.4** at **20:05** (sell plan 1/2/2)
- **Stop:** 4067.9

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:30 | Target 1 | 1 | 4051.4 | $60 |
| 21:15 | Stop | 4 | 4067.9 | -$420 |

- **Exit:** last contract out at **21:15**, average 4064.6
- **Result:** -$360 before fees, **-$365 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$360.
  - The entry was 5.60 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 12.50 points ($625 on paper). Best move for you: 9.60 points.

![Chart of this trade](charts/2026-10-28-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-28 | Nasdaq (MNQ) | Short | -$681
- **Session start (New York):** 2026-10-28 09:30
- **Why:** two 5-minute candles closed beyond the key low (29888.25)
- **Entry:** Sold short **3 contracts** at **29787.5** at **09:45** (sell plan 1/1/1)
- **Stop:** 29900.5
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 12:50 | Stop | 3 | 29900.5 | -$678 |

- **Exit:** last contract out at **12:50**, average 29900.5
- **Result:** -$678 before fees, **-$681 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +3.50 points, and Target 1 needed 30.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 100.75 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 133.00 points ($798 on paper). Best move for you: 3.50 points.

![Chart of this trade](charts/2026-10-28-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-28 | Gold (MGC) | Long | -$390
- **Session start (New York):** 2026-10-27 20:00
- **Why:** two 5-minute candles closed beyond the key high (4077.9)
- **Entry:** Bought **5 contracts** at **4083.1** at **20:05** (sell plan 1/2/2)
- **Stop:** 4075.4

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:25 | Stop | 5 | 4075.4 | -$385 |

- **Exit:** last contract out at **20:25**, average 4075.4
- **Result:** -$385 before fees, **-$390 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +1.00 points, and Target 1 needed 6.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 5.20 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Biggest move against you while in the trade: 9.40 points ($470 on paper). Best move for you: 1.00 points.

![Chart of this trade](charts/2026-10-27-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-27 | Nasdaq (MNQ) | Long | -$688
- **Session start (New York):** 2026-10-27 09:30
- **Why:** two 5-minute candles closed beyond the key high (29628.75)
- **Entry:** Bought **5 contracts** at **29649.5** at **09:40** (sell plan 1/2/2)
- **Stop:** 29581.25

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 09:45 | Stop | 5 | 29581.25 | -$682 |

- **Exit:** last contract out at **09:45**, average 29581.25
- **Result:** -$682 before fees, **-$688 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +28.25 points, and Target 1 needed 30.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - The entry was 20.75 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 10:30; re-entering 3 contracts at 29652.0 (stop 29606.75) would have made $8.
  - Biggest move against you while in the trade: 101.50 points ($1,015 on paper). Best move for you: 28.25 points.

![Chart of this trade](charts/2026-10-27-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-26 | Gold (MGC) | Short | -$329
- **Session start (New York):** 2026-10-25 20:00
- **Why:** two 5-minute candles closed beyond the key low (4003.1)
- **Entry:** Sold short **5 contracts** at **4001.5** at **20:05** (sell plan 1/2/2)
- **Stop:** 4011.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:00 | Target 1 | 1 | 3995.5 | $60 |
| 21:15 | Stop | 4 | 4011.1 | -$384 |

- **Exit:** last contract out at **21:15**, average 4007.98
- **Result:** -$324 before fees, **-$329 after fees**
- **What could have gone better:**
  - Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$324.
  - Biggest move against you while in the trade: 12.40 points ($620 on paper). Best move for you: 10.60 points.

![Chart of this trade](charts/2026-10-25-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-23 | Nasdaq (MNQ) | Long | -$748
- **Session start (New York):** 2026-10-23 09:30
- **Why:** two 5-minute candles closed beyond the key high (29145.0)
- **Entry:** Bought **5 contracts** at **29169.25** at **10:00** (sell plan 1/2/2)
- **Stop:** 29095.0

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:15 | Stop | 5 | 29095.0 | -$742 |

- **Exit:** last contract out at **10:15**, average 29095.0
- **Result:** -$742 before fees, **-$748 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +16.75 points, and Target 1 needed 30.
  - After the stop, price turned and reached +156.75 points by 10:50. The stop (74.25 points from entry) was too tight: a stop just past the key level (29145.0) would have kept you in.
  - The entry was 24.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 10:35; re-entering 3 contracts at 29225.0 (stop 29141.75) would have made $357.
  - Biggest move against you while in the trade: 87.50 points ($875 on paper). Best move for you: 16.75 points.

![Chart of this trade](charts/2026-10-23-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-23 | Gold (MGC) | Short | -$140
- **Session start (New York):** 2026-10-22 20:00
- **Why:** two 5-minute candles closed beyond the key low (4036.0)
- **Entry:** Sold short **5 contracts** at **4034.4** at **20:30** (sell plan 1/2/2)
- **Stop:** 4037.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:45 | Stop | 5 | 4037.1 | -$135 |

- **Exit:** last contract out at **20:45**, average 4037.1
- **Result:** -$135 before fees, **-$140 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +2.80 points, and Target 1 needed 6.
  - After the stop, price turned and reached +33.50 points by 22:00. The stop (2.70 points from entry) was too tight: a stop just past the key level (4036.0) would have kept you in.
  - Fakeout re-entry (switched off): price closed back beyond the entry at 21:00; re-entering 3 contracts at 4034.1 (stop 4045.5) would have made $357.
  - Biggest move against you while in the trade: 9.80 points ($490 on paper). Best move for you: 2.80 points.

![Chart of this trade](charts/2026-10-22-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-10-22 | Nasdaq (MNQ) | Short | $655
- **Session start (New York):** 2026-10-22 09:30
- **Why:** two 5-minute candles closed beyond the key low (29451.5)
- **Entry:** Sold short **5 contracts** at **29359.0** at **10:25** (sell plan 1/2/2)
- **Stop:** 29455.5

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:30 | Target 1 | 1 | 29329.0 | $60 |
| 10:30 | Target 2 | 2 | 29299.0 | $240 |
| 10:45 | Target 3 | 2 | 29269.0 | $360 |

- **Exit:** last contract out at **10:45**, average 29293.0
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 236.00 points past Target 3 (by 15:45). Letting the last 2 contract(s) run with a trailing stop could have made up to $944 more.
  - Biggest move against you while in the trade: 12.00 points ($120 on paper). Best move for you: 109.00 points.

![Chart of this trade](charts/2026-10-22-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-10-22 | Gold (MGC) | Short | $415
- **Session start (New York):** 2026-10-21 20:00
- **Why:** two 5-minute candles closed beyond the key low (4139.1)
- **Entry:** Sold short **5 contracts** at **4137.2** at **20:15** (sell plan 1/2/2)
- **Stop:** 4143.1

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 20:35 | Target 1 | 1 | 4131.2 | $60 |
| 21:25 | Target 2 | 2 | 4125.2 | $240 |
| 21:30 | Stop | 2 | 4131.2 | $120 |

- **Exit:** last contract out at **21:30**, average 4128.8
- **Result:** $420 before fees, **$415 after fees**
- **What could have gone better:**
  - The last contracts were stopped at Target 1, then price reached Target 3 by 01:45. A looser stop after Target 2 would have caught it.
  - Biggest move against you while in the trade: 0.80 points ($40 on paper). Best move for you: 13.50 points.

![Chart of this trade](charts/2026-10-21-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ❌ 2026-10-21 | Nasdaq (MNQ) | Short | -$252
- **Session start (New York):** 2026-10-21 09:30
- **Why:** two 5-minute candles closed beyond the key low (29832.75)
- **Entry:** Sold short **5 contracts** at **29818.5** at **10:15** (sell plan 1/2/2)
- **Stop:** 29843.25

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:20 | Stop | 5 | 29843.25 | -$248 |

- **Exit:** last contract out at **10:20**, average 29843.25
- **Result:** -$248 before fees, **-$252 after fees**
- **What could have gone better:**
  - Price never reached Target 1: the best it did was +25.75 points, and Target 1 needed 30.
  - The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.
  - Biggest move against you while in the trade: 41.75 points ($418 on paper). Best move for you: 25.75 points.

![Chart of this trade](charts/2026-10-21-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-10-20 | Nasdaq (MNQ) | Long | $655
- **Session start (New York):** 2026-10-20 09:30
- **Why:** two 5-minute candles closed beyond the key high (29636.0)
- **Entry:** Bought **5 contracts** at **29717.75** at **10:05** (sell plan 1/2/2)
- **Stop:** 29604.0

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 10:15 | Target 1 | 1 | 29747.75 | $60 |
| 10:15 | Target 2 | 2 | 29777.75 | $240 |
| 10:25 | Target 3 | 2 | 29807.75 | $360 |

- **Exit:** last contract out at **10:25**, average 29783.75
- **Result:** $660 before fees, **$655 after fees**
- **What could have gone better:**
  - Price kept going 95.75 points past Target 3 (by 10:30). Letting the last 2 contract(s) run with a trailing stop could have made up to $383 more.
  - Biggest move against you while in the trade: 25.75 points ($258 on paper). Best move for you: 165.25 points.

![Chart of this trade](charts/2026-10-20-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-10-20 | Gold (MGC) | Short | $415
- **Session start (New York):** 2026-10-19 20:00
- **Why:** two 5-minute candles closed beyond the key low (4150.7)
- **Entry:** Sold short **5 contracts** at **4150.6** at **20:55** (sell plan 1/2/2)
- **Stop:** 4152.4

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 21:00 | Target 1 | 1 | 4144.6 | $60 |
| 21:15 | Target 2 | 2 | 4138.6 | $240 |
| 21:40 | Stop | 2 | 4144.6 | $120 |

- **Exit:** last contract out at **21:40**, average 4142.2
- **Result:** $420 before fees, **$415 after fees**
- **What could have gone better:**
  - Moving the stop to Target 1 after Target 2 locked in the profit; price never reached Target 3 afterwards.
  - Biggest move against you while in the trade: -0.10 points (-$5 on paper). Best move for you: 16.10 points.

![Chart of this trade](charts/2026-10-19-gold.svg)

[Open Gold (MGC) on TradingView](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

### ✅ 2026-10-19 | Nasdaq (MNQ) | Long | $357
- **Session start (New York):** 2026-10-19 09:30
- **Why:** two 5-minute candles closed beyond the key high (29794.25)
- **Entry:** Bought **3 contracts** at **29841.25** at **10:15** (sell plan 1/1/1)
- **Stop:** 29694.0
- **Small size:** less than $1,500 was left before the $4,000 max drawdown, so it traded 1 contract per target.

| Time | What | Contracts | Price | Profit |
|---|---|---|---|---|
| 11:00 | Target 1 | 1 | 29871.25 | $60 |
| 11:15 | Target 2 | 1 | 29901.25 | $120 |
| 11:20 | Target 3 | 1 | 29931.25 | $180 |

- **Exit:** last contract out at **11:20**, average 29901.25
- **Result:** $360 before fees, **$357 after fees**
- **What could have gone better:**
  - Price kept going 52.25 points past Target 3 (by 11:35). Letting the last 1 contract(s) run with a trailing stop could have made up to $104 more.
  - Biggest move against you while in the trade: 81.00 points ($486 on paper). Best move for you: 104.00 points.

![Chart of this trade](charts/2026-10-19-nasdaq.svg)

[Open Nasdaq (MNQ) on TradingView](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) (add tradingview/breakout_strategy.pine to see this trade marked)

---

## Total

- **Total profit / loss after fees:** **-$5,510** over 66 trades
- **Winners:** 28 (42%), **losers:** 38
- **Before fees:** -$5,224, fees paid: $286
- **Nasdaq (MNQ):** -$5,128 over 28 trades
- **Gold (MGC):** -$381 over 38 trades
