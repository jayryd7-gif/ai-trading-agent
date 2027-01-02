# 🔎 Trade check

*Checked 2027-01-01 19:53 New York time by agents/trade_checker.py. Plain math, no AI.*

Every Select 50K session, Nasdaq and gold, against the script's own rules. ✅ right · 🟡 worth a look · ❌ a problem.

| Day | Market | Result | Check |
|---|---|---|---|
| 2026-12-31 | nasdaq new rules | +$114 | ✅ Followed the rules |
| 2026-12-31 | nasdaq 8 | +$172 | ✅ Followed the rules |
| 2026-12-31 | nasdaq | -$230 | ✅ Followed the rules |
| 2026-12-31 | gold | no trade | ✅ Market closed |
| 2026-12-30 | nasdaq stop to entry | -$336 | ✅ Followed the rules |
| 2026-12-30 | nasdaq 8 | -$448 | ✅ Followed the rules |
| 2026-12-30 | nasdaq | -$336 | ✅ Followed the rules |
| 2026-12-30 | gold | no trade | ✅ Script paused, no trade expected |
| 2026-12-29 | nasdaq 8 | -$30 | ✅ Followed the rules |
| 2026-12-29 | nasdaq | -$48 | ✅ Followed the rules |
| 2026-12-29 | gold | +$34 | 🟡 Worth a look |
| 2026-12-28 | nasdaq 8 | +$438 | ✅ Followed the rules |
| 2026-12-28 | nasdaq | +$260 | ✅ Followed the rules |
| 2026-12-28 | gold | -$1,020 | ✅ Followed the rules |
| 2026-12-27 | gold | +$649 | ✅ Followed the rules |
| 2026-12-24 | nasdaq 8 | +$818 | ✅ Followed the rules |
| 2026-12-24 | nasdaq | +$640 | 🟡 Worth a look |
| 2026-12-24 | gold | no trade | ✅ Market closed |
| 2026-12-23 | nasdaq 8 | -$33 | ✅ Followed the rules |
| 2026-12-23 | nasdaq | -$44 | ✅ Followed the rules |
| 2026-12-23 | gold | +$906 | 🟡 Worth a look |
| 2026-12-22 | nasdaq 8 | +$4 | ✅ Followed the rules |
| 2026-12-22 | nasdaq | -$14 | ✅ Followed the rules |
| 2026-12-22 | gold | -$234 | 🟡 Worth a look |
| 2026-12-21 | nasdaq 8 | +$807 | ✅ Followed the rules |
| 2026-12-21 | nasdaq | +$635 | ✅ Followed the rules |
| 2026-12-21 | gold | -$954 | ✅ Followed the rules |
| 2026-12-20 | gold | +$665 | ✅ Followed the rules |
| 2026-12-17 | nasdaq | +$1,140 | ✅ Followed the rules |
| 2026-12-17 | gold | +$670 | 🟡 Worth a look |
| 2026-12-16 | nasdaq | -$2,008 | ❌ Order problem on the live account |
| 2026-12-15 | nasdaq | no trade | ✅ No trade, correctly |

### 2026-12-31 · nasdaq new rules · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-31 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract NEW RULES tracker
- ✅ The legs add up to the saved result

### 2026-12-31 · nasdaq · TV estimate

- ✅ Right side, right candle (9:35 AM) and right price (within 0.75 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 27,661.25 (9:55 AM), the replay's at 27,661.25 (9:55 AM)
- ✅ The legs add up to the saved result (-$230)

### 2026-12-30 · nasdaq stop to entry · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-30 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-30 · nasdaq · TV estimate

- ✅ Right side, right candle (9:35 AM) and right price (within 0.00 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 28,072.50 (9:40 AM), the replay's at 28,072.50 (9:40 AM)
- ✅ The legs add up to the saved result (-$336)

### 2026-12-30 · gold

- ✅ The gold script was paused this night, so no trade was expected

### 2026-12-29 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-29 · nasdaq · TV estimate

- ✅ Right side, right candle (9:35 AM) and right price (within 0.25 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 28,161.25 (9:45 AM), the replay's at 28,161.25 (9:45 AM)
- ✅ The legs add up to the saved result (-$48)

### 2026-12-29 · gold · TV estimate

- ✅ Right side, right candle (8:00 PM) and right price (within 0.10 points)
- 🟡 6 contracts instead of 4: right at the script's limit near the drawdown floor (risk $738, allowed $730), so a small price difference decides it
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 3,551.30 (8:15 PM), the replay's at 3,551.30 (8:15 PM)
- ✅ The legs add up to the saved result (+$34)

### 2026-12-28 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-28 · nasdaq · TV estimate

- ✅ Right side, right candle (9:35 AM) and right price (within 0.50 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 28,007.00 (9:50 AM), the replay's at 28,007.00 (9:50 AM)
- ✅ The legs add up to the saved result (+$260)

### 2026-12-28 · gold · TV estimate

- ✅ Trade 1: Right side, right candle (8:00 PM) and right price (within 0.00 points)
- ✅ Trade 1: 6 contracts, the right size
- ✅ Trade 1: Every contract was closed, back to 0
- ✅ Trade 1: Targets and stop were right: last exit at 3,615.40 (8:50 PM), the replay's at 3,615.40 (8:50 PM)
- ✅ Trade 2: Right side, right candle (9:40 PM) and right price (within 0.00 points)
- ✅ Trade 2: 6 contracts, the right size
- ✅ Trade 2: Every contract was closed, back to 0
- ✅ Trade 2: Targets and stop were right: last exit at 3,616.50 (10:30 PM), the replay's at 3,616.50 (10:30 PM)
- ✅ The legs add up to the saved result (-$1,020)

### 2026-12-27 · gold · TV replay

- ✅ Right side, right candle (8:45 PM) and right price (within 0.30 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 3,613.00 (11:30 PM), the replay's at 3,613.00 (11:30 PM)
- ✅ The legs add up to the saved result (+$649)

### 2026-12-24 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-24 · nasdaq · TV estimate

- 🟡 Can't confirm the entry: Yahoo is missing 120 minutes of prices before it. Check it on the TradingView chart
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 28,346.00 (11:35 AM), the replay's at 28,346.00 (11:35 AM)
- ✅ The legs add up to the saved result (+$640)

### 2026-12-23 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-23 · nasdaq · paper fills

- ✅ Right side, right candle (9:45 AM) and right price (within 0.25 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 27,941.00 (10:05 AM), the replay's at 27,941.00 (10:05 AM)
- ✅ The legs add up to the saved result (-$44)

### 2026-12-23 · gold · TV replay

- ✅ Right side, right candle (8:40 PM) and right price (within 0.10 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- 🟡 Can't confirm the exits: Yahoo is missing prices during the trade. Check them on the TradingView chart
- ✅ The legs add up to the saved result (+$906)

### 2026-12-22 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-22 · nasdaq · paper fills

- ✅ Right side, right candle (9:35 AM) and right price (within 0.75 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 27,776.75 (9:45 AM), the replay's at 27,776.75 (9:45 AM)
- ✅ The legs add up to the saved result (-$14)

### 2026-12-22 · gold · paper fills

- ✅ Trade 1: Right side, right candle (8:10 PM) and right price (within 0.00 points)
- ✅ Trade 1: 6 contracts, the right size
- ✅ Trade 1: Every contract was closed, back to 0
- ✅ Trade 1: Targets and stop were right: last exit at 3,617.70 (8:51 PM), the replay's at 3,617.70 (8:50 PM)
- ✅ Trade 2: Right side, right candle (9:05 PM) and right price (within 0.00 points)
- 🟡 Trade 2: 4 contracts instead of 6: right at the script's limit near the drawdown floor (risk $480, allowed $484), so a small price difference decides it
- ✅ Trade 2: Every contract was closed, back to 0
- ✅ Trade 2: Targets and stop were right: last exit at 3,620.30 (9:22 PM), the replay's at 3,620.30 (9:20 PM)
- ✅ The legs add up to the saved result (-$234)

### 2026-12-21 · nasdaq 8 · TV tracker

- ✅ Same entry as the 6-contract script
- ✅ The legs add up to the saved result

### 2026-12-21 · nasdaq · paper fills

- ✅ Right side, right candle (9:40 AM) and right price (within 0.00 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 28,083.25 (10:00 AM), the replay's at 28,083.25 (10:00 AM)
- ✅ The legs add up to the saved result (+$635)

### 2026-12-21 · gold · paper fills

- ✅ Trade 1: Right side, right candle (8:00 PM) and right price (within 0.00 points)
- ✅ Trade 1: 6 contracts, the right size
- ✅ Trade 1: Every contract was closed, back to 0
- ✅ Trade 1: Targets and stop were right: last exit at 3,632.10 (8:35 PM), the replay's at 3,632.10 (8:35 PM)
- ✅ Trade 2: Right side, right candle (10:15 PM) and right price (within 0.00 points)
- ✅ Trade 2: 6 contracts, the right size
- ✅ Trade 2: Every contract was closed, back to 0
- ✅ Trade 2: Targets and stop were right: last exit at 3,633.30 (10:40 PM), the replay's at 3,633.30 (10:40 PM)
- ✅ The legs add up to the saved result (-$954)

### 2026-12-20 · gold · paper fills

- ✅ Right side, right candle (8:00 PM) and right price (within 0.00 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 3,683.80 (11:44 PM), the replay's at 3,683.80 (11:40 PM)
- ✅ The legs add up to the saved result (+$665)

### 2026-12-17 · nasdaq · paper fills

- ✅ Right side, right candle (9:35 AM) and right price (within 0.50 points)
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 27,452.25 (11:15 AM), the replay's at 27,452.25 (11:15 AM)
- ✅ The legs add up to the saved result (+$1,140)

### 2026-12-17 · gold · paper fills

- 🟡 The replay does not take this trade: its body was 1.46x the average (needs 1.5x). That is close enough to be the difference between price feeds
- ✅ 6 contracts, the right size
- ✅ Every contract was closed, back to 0
- ✅ Targets and stop were right: last exit at 3,703.90 (9:50 PM), the replay's at 3,703.90 (9:50 PM)
- ✅ The legs add up to the saved result (+$670)

### 2026-12-16 · nasdaq · live account

- ❌ stop (2 partial-exit signals): 4 contracts traded with nothing open, which opened an accidental position
- ❌ stop (2 partial-exit signals): wrong: opened a long 4
- ❌ Tradeify liquidation: liquidated by Tradeify
- 🟡 The rules gave a short from 26,198.75 on the 9:50 candle that day

### 2026-12-15 · nasdaq

- ✅ No trade, and the rules gave none
- ✅ Skipped on purpose: a short at 9:45 AM, the next candle did not confirm the breakout
