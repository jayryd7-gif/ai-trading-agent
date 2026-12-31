# Agent dashboard

Last updated 2026-12-30 21:41 New York time. Everything here is written by software and AI agents. It can be wrong, so check anything you plan to act on.

**[📓 Open the Automated Trading Journal (Nasdaq + gold, TradersPost paper) →](AUTOMATED-TRADING-JOURNAL.md)** · **[🪙 Open the Crypto Dashboard →](CRYPTO-DASHBOARD.md)** · **[𝕏 Open the X Brief Dashboard →](X-DASHBOARD.md)**

## Reminders

- ⏰ When your broker is connected: log every trade in trade-journal.md with a heading like `### Trade #1 | 2026-10-16` (swap the `__` in the template for the trade number) and keep the `- **Session:**` line, so the post-session reviewer can see your trades. Or ask Claude to build automatic trade logging into the paper trading agent.
- ⏰ Before trading real money: make this repo private (GitHub → Settings → Danger Zone → Change visibility). First run `git cherry-pick 0f7e3a2` so the paper trader checks less often and stays under GitHub's 2,000 free Actions minutes a month for private repos (it is public now to keep Actions free and unlimited).
- ⏰ 𝕏 **Turn on X auto-posting once @cashflowbrief00 gets traction:** 500+ followers, OR any post with 10,000+ views, OR 1,000+ views a day for a week (check the account's Analytics). Then tell Claude "turn on X auto-posting". It needs X API keys from developer.x.com (about $2.50-3/month for 5-6 posts a day, within the $25 AI budget) and X's "automated account" label.

[Edit reminders](REMINDERS.md)

## Agent status

| | Agent | What it does | Last ran | Runs |
|---|---|---|---|---|
| 🔴 | Market brief: nasdaq | Writes the brief before the New York session | 42 days ago | weekdays about 7-8 AM New York time |
| 🔴 | Market brief: gold | Writes the brief before the Asia session | 44 days ago | Sun-Thu evenings about 6-7 PM New York time |
| 🔴 | World news brief | Overnight news and today's events: politics, economy, war, trade | 42 days ago | daily about 5-6 AM New York time |
| 🔴 | Crypto research brief | Pumping coins, whales, government and adoption news | 42 days ago | daily about 5:30-6:30 AM New York time |
| 🔴 | Stock research brief | Movers, AI, nuclear, minerals, earnings dates and estimates | 42 days ago | Mon, Wed, Fri about 6-7 AM New York time |
| 🟢 | Paper trader | Paper trades every session with your rules and runs a practice prop challenge | under an hour ago | after each session ends |
| 🟢 | Scorer | Checks each lean against what price did | under an hour ago | after each session ends |

🟢 ran recently  🟡 a bit late  🔴 check it  ⚪ never ran

## ⚠️ Problems

- ❌ **World news brief** failed on its last run: `anthropic.BadRequestError: 400 Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits. (request_id: req_011CiLnddDCFdoLPHJqsDP94, path:` ([full log](reports/news/last-run-log.txt))
- ❌ **Crypto brief** failed on its last run: `anthropic.BadRequestError: 400 Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits. (request_id: req_011CiLovToVSHcTGBXmcGjh5, path:` ([full log](reports/crypto/last-run-log.txt))
- ❌ **Stock brief** failed on its last run: `anthropic.BadRequestError: 400 Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits. (request_id: req_011CiJwCYdTPJt5rKha2qHp3, path:` ([full log](reports/stocks/last-run-log.txt))

Open the repo's Actions tab on GitHub for more detail.

## 📒 Trade journal (paper): MAMBA 50K

- **MAMBA 50K account (micros, 2/2/1 + 1 runner): balance $61,240** (+$11,240) over 143 trades since 2026-09-20 · 81 won (57%) · profit factor 1.37
- Best day $2,151 (2026-12-17) · worst day -$1,635 (2026-12-04) · biggest drop from a high -$5,988 · best day = 19% of the profit

Newest first. Times are New York time. Nasdaq trades 9:30-11:00 AM, gold 8-10 PM. 6 micro contracts: 2 / 2 / 1 sold at the 3 targets and 1 runner. Each sale shows contracts @ price, time. The 📈 link opens a chart of the trade; TV opens the same market on TradingView (add [the MAMBA script](tradingview/mamba_nq_strategy.pine) to see each trade marked). From MAMBA's permanent log on Yahoo prices, so a trade can differ a little from TradingView. [Every trade](paper-trading/mamba.csv)

| Date | Market | Side | Lots | Entry | Target 1 | Target 2 | Target 3 / out | Result | What could have gone better | See it |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-30 | Nasdaq | short | 6 | 28044.5 @ 09:35<br>stop 28072.25 | – | – | stop: 6 @ 28072.25, 09:40 (-$333) | ❌ **-$336**<br>out 09:40 | • Price never reached Target 1: the best it did was +21.50 points, and Target 1 needed 30.<br>• After the stop, price turned and reached +413.50 points by 14:40. The stop (27.75 points from the entry, at the breakout candle) was too tight that day.<br>• The entry was 37.25 points past the breakout level (28081.75), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-30-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-29 | Nasdaq | long | 6 | 28181.25 @ 09:35<br>stop 28152.5 | 2 @ 28211.25, 09:40 ($120) | – | stop: 4 @ 28161.0, 09:45 (-$162) | ❌ **-$45**<br>out 09:45 | • Moving the stop after each target locked in the profit; price never reached the next target afterwards.<br>• The entry was 30.00 points past the breakout level (28151.25), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-29-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-29 | Gold | short | 6 | 3549.5 @ 20:00<br>stop 3561.5 | 2 @ 3543.5, 20:05 ($120) | – | stop: 4 @ 3551.5, 20:15 (-$80) | ✅ **$37**<br>out 20:15 | • Moving the stop after each target locked in the profit; price never reached the next target afterwards.<br>• The entry was 4.30 points past the breakout level (3553.80), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-29-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-28 | Nasdaq | short | 6 | 27983.0 @ 09:35<br>stop 28069.0 | 2 @ 27953.0, 09:40 ($120) | 2 @ 27923.0, 09:40 ($240) | stop: 2 @ 28006.0, 09:50 (-$92) | ✅ **$265**<br>out 09:50 | • Moving the stop after each target locked in the profit; price never reached the next target afterwards.<br>• The entry was 90.75 points past the breakout level (28073.75), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-28-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-28 | Gold | long | 6 | 3622.0 @ 21:40<br>stop 3616.4 | – | – | stop: 6 @ 3615.4, 20:50 (-$642) | ❌ **-$339**<br>out 22:30 | • Price never reached Target 1: the best it did was +1.90 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +11.60 points by 03:40. The stop (10.70 points from the entry, at the breakout candle) was too tight that day.<br>• The entry was 6.80 points past the breakout level (3619.30), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-28-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-28 | Gold | long | 6 | 3626.1 @ 20:00<br>stop 3615.4 | – | – | stop: 6 @ 3615.4, 20:50 (-$642) | ❌ **-$645**<br>out 20:50 | • Price never reached Target 1: the best it did was +1.90 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +11.60 points by 03:40. The stop (10.70 points from the entry, at the breakout candle) was too tight that day.<br>• The entry was 6.80 points past the breakout level (3619.30), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-28-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-27 | Gold | short | 6 | 3624.3 @ 20:45<br>stop 3635.3 | 2 @ 3618.3, 21:30 ($120) | 2 @ 3612.3, 21:50 ($240) | T3: 1 @ 3606.3, 21:55 ($180)<br>stop: 1 @ 3612.8, 23:30 ($115) | ✅ **$652**<br>out 23:30 | • The last contracts were stopped at 3612.8, then price reached +24.30 points by 02:50. A looser stop after the targets would have caught more.<br>• The entry was 6.60 points past the breakout level (3630.90), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-27-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-23 | Nasdaq | long | 6 | 27961.25 @ 09:45<br>stop 27900.0 | 2 @ 27991.25, 10:00 ($120) | – | stop: 4 @ 27941.0, 10:05 (-$162) | ❌ **-$45**<br>out 10:05 | • The last contracts were stopped at 27941.0, then price reached +243.75 points by 16:40. A looser stop after the targets would have caught more.<br>• The entry was 142.25 points past the breakout level (27819.00), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-23-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-23 | Gold | long | 6 | 3635.2 @ 20:40<br>stop 3627.4 | 2 @ 3641.2, 21:00 ($120) | – | stop: 4 @ 3635.2, 21:35 ($0) | ✅ **$117**<br>out 21:35 | • The last contracts were stopped at 3635.2, then price reached +22.90 points by 23:55. A looser stop after the targets would have caught more.<br>• The entry was 3.20 points past the breakout level (3632.00), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-23-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-22 | Nasdaq | short | 6 | 27761.0 @ 09:35<br>stop 27834.25 | 2 @ 27731.0, 09:40 ($120) | – | stop: 4 @ 27776.75, 09:45 (-$126) | ❌ **-$9**<br>out 09:45 | • The last contracts were stopped at 27776.75, then price reached +183.25 points by 12:30. A looser stop after the targets would have caught more.<br>• The entry was 20.50 points past the breakout level (27781.50), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-22-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-22 | Gold | long | 6 | 3620.3 @ 21:05<br>stop 3612.7 | – | – | stop: 6 @ 3617.5, 20:50 (-$282) | ✅ **$117**<br>out 21:20 | • Price never reached Target 1: the best it did was +4.90 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +15.90 points by 23:55. The stop (4.70 points from the entry, at the breakout candle) was too tight that day. | [📈 chart](paper-trading/charts/mamba/2026-12-22-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-22 | Gold | short | 6 | 3612.8 @ 20:10<br>stop 3617.5 | – | – | stop: 6 @ 3617.5, 20:50 (-$282) | ❌ **-$285**<br>out 20:50 | • Price never reached Target 1: the best it did was +4.90 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +15.90 points by 23:55. The stop (4.70 points from the entry, at the breakout candle) was too tight that day. | [📈 chart](paper-trading/charts/mamba/2026-12-22-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-21 | Nasdaq | short | 6 | 28130.0 @ 09:40<br>stop 28199.75 | 2 @ 28100.0, 09:45 ($120) | 2 @ 28070.0, 09:45 ($240) | T3: 1 @ 28040.0, 09:55 ($180)<br>stop: 1 @ 28083.25, 10:00 ($94) | ✅ **$630**<br>out 10:00 | • The last contracts were stopped at 28083.25, then price reached +157.50 points by 10:05. A looser stop after the targets would have caught more.<br>• The entry was 70.25 points past the breakout level (28200.25), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-21-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-21 | Gold | long | 6 | 3638.7 @ 22:15<br>stop 3633.5 | – | – | stop: 6 @ 3632.2, 20:35 (-$642) | ❌ **-$315**<br>out 22:40 | • Price never reached Target 1: the best it did was +0.70 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +16.40 points by 02:05. The stop (10.70 points from the entry, at the breakout candle) was too tight that day.<br>• The entry was 6.30 points past the breakout level (3627.80), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-21-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-21 | Gold | short | 6 | 3621.5 @ 20:00<br>stop 3632.2 | – | – | stop: 6 @ 3632.2, 20:35 (-$642) | ❌ **-$645**<br>out 20:35 | • Price never reached Target 1: the best it did was +0.70 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +16.40 points by 02:05. The stop (10.70 points from the entry, at the breakout candle) was too tight that day.<br>• The entry was 6.30 points past the breakout level (3627.80), chasing a stretched move. A smaller breakout candle would have meant a tighter stop. | [📈 chart](paper-trading/charts/mamba/2026-12-21-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |

**Latest trade:**

![Latest MAMBA trade](paper-trading/charts/mamba/2026-12-30-nasdaq.svg)

<details>
<summary><b>Session Breakout bot: Tradeify 50K practice evaluation (no longer the tracked account)</b></summary>

#### Session Breakout trade journal

- **Tradeify 50K evaluation: balance $49,835**, $1,835 above the drawdown floor, $3,165 to pass; today -$165, $1,085 left before the daily loss limit. [Details](paper-trading/summary.md)
- 📐 Opening range (9:30-10:00, tracked, not traded): $1,532 over 27 trades in 41 sessions since 2026-11-02, vs -$5,082 for the real Nasdaq rule (ahead). [Details](paper-trading/summary.md)
- 🐍 **MAMBA (tracking, kept forever): $11,240** over 143 trades since 2026-09-20, 81 won. Last: 2026-12-30 nasdaq short -$336. [Every trade](paper-trading/mamba.csv)

Newest first. Times are New York time. Each sale shows contracts @ price, time. The 📈 link opens a chart of the trade; TV opens the same market on TradingView (add [the strategy](tradingview/breakout_strategy.pine) to see each trade marked).

| Date | Market | Side | Lots | Entry | Target 1 | Target 2 | Target 3 / out | Result | What could have gone better | See it |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-31 | Gold | short | 5 | 3530.7 @ 18:45<br>stop 3533.9 | – | – | stop: 5 @ 3533.9, 19:40 (-$160) | ❌ **-$165**<br>out 19:40 | • Price never reached Target 1: the best it did was +4.00 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +11.30 points by 20:00. The stop (3.20 points from entry) was too tight: a stop just past the key level (3532.10009765625) would have kept you in.<br>• Fakeout re-entry (switched off): price closed back beyond the entry at 19:55; re-entering 3 contracts at 3530.2 (stop 3532.7) would have made $7. | [📈 chart](paper-trading/charts/2026-12-30-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-30 | Nasdaq | – | 0 | skipped: risk too big | | | | $0 | Breakout short at 09:35, but even the small size risked $508 and only $68 could be lost today without breaking the daily loss limit or the drawdown, so it was skipped. | [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-30 | Gold | short | 5 | 3548.0 @ 20:05<br>stop 3560.3 | – | – | stop: 5 @ 3560.3, 20:30 (-$615) | ❌ **-$620**<br>out 20:30 | • Price never reached Target 1: the best it did was +3.20 points, and Target 1 needed 6.<br>• The breakout failed and price kept going the other way, so the stop did its job and kept the loss small. | [📈 chart](paper-trading/charts/2026-12-29-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-29 | Nasdaq | long | 3 | 28181.25 @ 09:35<br>stop 28087.75 | 1 @ 28211.25, 09:40 ($60) | – | stop: 2 @ 28087.75, 12:05 (-$374) | ❌ **-$317**<br>out 12:05 | • Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$314.<br>• The entry was 29.50 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk. | [📈 chart](paper-trading/charts/2026-12-29-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-29 | Gold | long | 5 | 3622.4 @ 20:15<br>stop 3616.3 | – | – | stop: 5 @ 3616.3, 20:50 (-$305) | ❌ **-$310**<br>out 20:50 | • Price never reached Target 1: the best it did was +5.60 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +6.90 points by 22:50. The stop (6.10 points from entry) was too tight: a stop just past the key level (3621.39990234375) would have kept you in.<br>• Fakeout re-entry (switched off): price closed back beyond the entry at 21:45; re-entering 3 contracts at 3623.0 (stop 3621.7) would have made -$42. | [📈 chart](paper-trading/charts/2026-12-28-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-28 | Nasdaq | – | 0 | no breakout, no trade | | | | $0 | No confirmed breakout in the first 60 minutes. Key high 28112.25, low 27948.25. | [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-28 | Gold | short | 5 | 3624.4 @ 20:50<br>stop 3632.3 | – | – | stop: 5 @ 3632.3, 21:00 (-$395) | ❌ **-$400**<br>out 21:00 | • Price never reached Target 1: the best it did was +1.20 points, and Target 1 needed 6.<br>• After the stop, price turned and reached +26.90 points by 23:00. The stop (7.90 points from entry) was too tight: a stop just past the key level (3629.5) would have kept you in.<br>• The entry was 5.10 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.<br>• Fakeout re-entry (switched off): price closed back beyond the entry at 21:15; re-entering 3 contracts at 3621.1 (stop 3624.5) would have made -$105. | [📈 chart](paper-trading/charts/2026-12-27-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-24 | Gold | short | 5 | 3633.3 @ 18:50<br>stop 3639.3 | 1 @ 3627.3, 19:55 ($60) | – | stop: 4 @ 3639.3, 20:45 (-$240) | ❌ **-$185**<br>out 20:45 | • Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$180. | [📈 chart](paper-trading/charts/2026-12-23-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-23 | Nasdaq | – | 0 | skipped: risk too big | | | | $0 | Breakout long at 09:45, but even the small size risked $1,012 and only $73 could be lost today without breaking the daily loss limit or the drawdown, so it was skipped. | [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-23 | Gold | short | 5 | 3609.2 @ 20:35<br>stop 3615.1 | – | – | stop: 5 @ 3615.1, 20:50 (-$295) | ❌ **-$300**<br>out 20:50 | • Price never reached Target 1: the best it did was +1.30 points, and Target 1 needed 6.<br>• The breakout failed and price kept going the other way, so the stop did its job and kept the loss small.<br>• The entry was 4.70 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk. | [📈 chart](paper-trading/charts/2026-12-22-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-22 | Nasdaq | short | 5 | 27686.0 @ 10:05<br>stop 27758.5 | – | – | stop: 5 @ 27758.5, 10:15 (-$725) | ❌ **-$730**<br>out 10:15 | • Price never reached Target 1: the best it did was +20.00 points, and Target 1 needed 30.<br>• After the stop, price turned and reached +108.25 points by 12:30. The stop (72.50 points from entry) was too tight: a stop just past the key level (27713.25) would have kept you in.<br>• The entry was 27.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.<br>• Fakeout re-entry (switched off): price closed back beyond the entry at 11:10; re-entering 3 contracts at 27677.0 (stop 27698.75) would have made -$30. | [📈 chart](paper-trading/charts/2026-12-22-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-22 | Gold | short | 5 | 3625.7 @ 20:05<br>stop 3632.7 | – | – | stop: 5 @ 3632.7, 20:35 (-$350) | ❌ **-$355**<br>out 20:35 | • Price never reached Target 1: the best it did was +4.00 points, and Target 1 needed 6.<br>• The breakout failed and price kept going the other way, so the stop did its job and kept the loss small. | [📈 chart](paper-trading/charts/2026-12-21-gold.svg) · [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-21 | Nasdaq | short | 3 | 28130.0 @ 09:40<br>stop 28282.0 | 1 @ 28100.0, 09:45 ($60) | 1 @ 28070.0, 09:45 ($120) | stop: 1 @ 28100.0, 09:50 ($60) | ✅ **$237**<br>out 09:50 | • The last contracts were stopped at Target 1, then price reached Target 3 by 10:05. A looser stop after Target 2 would have caught it. | [📈 chart](paper-trading/charts/2026-12-21-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |
| 2026-12-21 | Gold | – | 0 | no breakout, no trade | | | | $0 | No confirmed breakout in the first 60 minutes. Key high 3705.50, low 3682.50. | [TV](https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5) |
| 2026-12-18 | Nasdaq | long | 3 | 27716.25 @ 09:45<br>stop 27602.5 | 1 @ 27746.25, 09:50 ($60) | – | stop: 2 @ 27602.5, 10:00 (-$455) | ❌ **-$398**<br>out 10:00 | • Target 1 paid $60, but the stop stayed at the start. Moving it to breakeven after Target 1 would have ended this trade at about $60 instead of -$395.<br>• The entry was 72.25 points past the key level, chasing a stretched move. Waiting for a pullback toward the level would have meant a better price and a smaller risk.<br>• Fakeout re-entry (switched off): price closed back beyond the entry at 10:20; re-entering 3 contracts at 27776.75 (stop 27654.75) would have made $357. | [📈 chart](paper-trading/charts/2026-12-18-nasdaq.svg) · [TV](https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5) |

**Latest trade:**

![Latest paper trade](paper-trading/charts/2026-12-30-gold.svg)

[Full journal with every fill](paper-trading/paper-journal.md)


</details>

## 👔 CEO check

**❌ 7 broken rule(s)** ([read the full check](reports/ceo/latest.md))

<details>
<summary><b>What the CEO checked</b></summary>

##### Futures paper trader

- ❌ Tradeify practice evaluation failed: reset on 2026-10-28: only $96 above the floor, too close for any trade.
- ❌ Tradeify practice evaluation failed: reset on 2026-11-02: only $299 above the floor, too close for any trade.
- ❌ Tradeify practice evaluation failed: reset on 2026-11-26: only $324 above the floor, too close for any trade.
- ❌ Tradeify practice evaluation failed: reset on 2026-12-03: only $264 above the floor, too close for any trade.
- ❌ Tradeify practice evaluation failed: reset on 2026-12-10: only $189 above the floor, too close for any trade.
- ❌ Tradeify practice evaluation failed: reset on 2026-12-24: only $173 above the floor, too close for any trade.
- ❌ Tradeify practice evaluation failed: reset on 2026-12-31: only $168 above the floor, too close for any trade.
- ✅ Tradeify practice evaluation: $1,835 above the $2,000 trailing drawdown floor.

##### Your trade journal

- ✅ All 1 of your trades followed the rules.

##### Crypto bots

- ✅ Rotation bot: 8 trades, buys only at weekly checks, never more than 4 coins at once.
- ✅ Buy-and-hold bot has never sold.

##### Alpaca copy

- ✅ All 10 Alpaca orders were for the bot's coins and within the limit.

##### Costs

- ✅ Spent $0.00 so far this month on 0 AI runs; on pace for about $0 (budget $50).

##### Agent health

- ✅ Paused on purpose to save money: World brief, Crypto brief, Stock brief.

##### Ready to run on its own?

- ✅ 52 of 15 trading days on the paper record
- ⏳ 7 rule problem(s) in the paper trader above
- ⏳ the Tradeify practice account never failed
- ⏳ the Tradeify practice evaluation has not passed yet
- ⏳ profit factor 0.67 (needs 1.3 or more), total $-6,164 over 65 trades
- ✅ worst trading day $-1,148 (needs $-1,250 or better)
- ⏳ You: Tradeify confirms in writing that TradersPost automation is allowed on the Select 50K
- ⏳ You: 2+ weeks of the live 50K alerts traded by hand with no rule broken
- ⏳ You + Claude: 2-3 sessions on a TradersPost paper account matching the chart

</details>

## 📅 Weekly report

<details>
<summary><b>Week ending 2026-12-27</b></summary>

#### The week in one look

- **Futures paper:** -$1,333 this week
- **Rotation bot:** $0.00 this week
- **Buy-and-hold bot:** +$18.61 this week
- **AI costs:** $0.00 this week

#### Futures paper trading

- **This week:** -$1,333 after fees, 5 trades (1 wins, 4 losses), 2 sessions with no trade
- **Since paper trading began:** -$4,352 over 60 trades
- Nasdaq (MNQ): -$493 over 2 trades
- Gold (MGC): -$840 over 3 trades

| Day | Market | Side | Entry | Result |
|---|---|---|---|---|
| 2026-12-21 | nasdaq | short | 28130.0 at 09:40 | +$237 |
| 2026-12-22 | gold | short | 3625.7 at 20:05 | -$355 |
| 2026-12-22 | nasdaq | short | 27686.0 at 10:05 | -$730 |
| 2026-12-23 | gold | short | 3609.2 at 20:35 | -$300 |
| 2026-12-24 | gold | short | 3633.3 at 18:50 | -$185 |

#### TradingView strategy

| Market | Export date | Forward test (since paper start) | Whole export |
|---|---|---|---|
| Nasdaq (MNQ) | 2026-10-18 | 0 trades, $0 | 25 trades, +$3,684, 56% wins |
| Gold (MGC) | 2026-10-18 | 0 trades, $0 | 22 trades, +$699, 32% wins |

Export the List of trades from each chart and say "update TradingView" to refresh these numbers.

#### Crypto paper bots

| Bot | Start of week | End of week | Change | Since it started ($1,000) |
|---|---|---|---|---|
| Rotation bot | $979.35 | $979.35 | $0.00 (+0.0%) | -$20.65 |
| Buy-and-hold bot | $593.13 | $611.74 | +$18.61 (+3.1%) | -$388.26 |

**Alpaca copy:** 0 order(s) this week.

#### Market briefs (Nasdaq and gold)

No briefs scored this week.

#### CEO check

**❌ Rules were broken this week.** 18 checks ran. [Latest CEO check](../ceo/latest.md)

#### AI costs this week

No AI runs logged this week.

[Main dashboard](../../DASHBOARD.md) · [Crypto dashboard](../../CRYPTO-DASHBOARD.md)

</details>

[All weekly reports](reports/weekly/)

## Paper trading

### 🏁 Scoreboard: your TradingView scripts since 11/15 (read 2026-12-13)

| Market | Script | Trades | Won | Profit factor | Total |
|---|---|---|---|---|---|
| Nasdaq | MAMBA 50K (Growth) | 16 | 10 (62%) | 2.74 | **$3,257** |
| Nasdaq | Opening Range | 13 | 6 (46%) | 0.79 | **-$822** |
| Nasdaq | MAMBA Alpha 100K Flex | 4 | 2 (50%) | 1.57 | **$1,228** |
| Gold | Opening Range | 13 | 7 (54%) | 1.22 | **$649** |
| Gold | MAMBA Alpha 100K Flex | 3 | 2 (67%) | 2.43 | **$2,265** |

*Ask Claude to refresh from TradingView.*

### 🐍 MAMBA, every trade kept forever (since Sep 20, updates by itself)

| Market | Trades | Won | Profit factor | Total |
|---|---|---|---|---|
| Nasdaq | 69 | 39 (57%) | 1.25 | $4,898 |
| Gold (night) | 74 | 42 (57%) | 1.58 | $6,341 |
| **Total** | 143 | 81 (57%) | 1.37 | $11,240 |

[Every MAMBA trade](paper-trading/mamba.csv) · Yahoo prices, can differ a little from TradingView

- Total after fees: **-$6,164** over 65 trades (100 sessions watched)
- Trading days with a trade: **48**, profitable: **17**, losing: 31
- Win rate: 42%
- Profit factor: 0.67
- Biggest drop from a high (max drawdown): $8,409
- Room left before the $4,000 max drawdown: **$0**
- Progress toward a prop demo: **48 of 20** trading days

![Nasdaq since Nov 15: every account](reports/charts/nasdaq-scripts-live.svg)

![Gold since Nov 15: every account](reports/charts/gold-scripts-live.svg)

*Every account on Nasdaq and gold from Nov 15 on, each in its own colour: blue MAMBA 50K (Growth), orange Opening Range, green MAMBA Alpha 100K Flex, pink MAMBA Select 50K (live account …2363, from Dec 14). Read from TradingView's Strategy Tester (saved in `tradingview/script-trades/`; ask Claude to refresh them). The purple **MAMBA log** line is MAMBA's permanent trade log (`paper-trading/mamba.csv`): it updates every day on its own.*

**Results so far (Sep 20 - Nov 15):**

![nasdaq-scripts.svg](reports/charts/nasdaq-scripts.svg)

![gold-scripts.svg](reports/charts/gold-scripts.svg)

<details>
<summary><b>Challenge simulation, results by market, and daily results</b></summary>

#### By market

| Market | Trades | Wins | Total after fees |
|---|---|---|---|
| nasdaq | 27 | 12 | -$5,784 |
| gold | 38 | 15 | -$381 |


#### Daily results

| Trading day | Sessions | Result after fees |
|---|---|---|
| 2026-12-31 | gold short | -$165 |
| 2026-12-30 | gold short, nasdaq skipped, risk too big for today's limits | -$620 |
| 2026-12-29 | gold long, nasdaq long | -$627 |
| 2026-12-28 | gold short, nasdaq no trade | -$400 |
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

[Every paper trade](paper-journal.md) · [Raw data](trades.csv)


</details>

[Paper trading journal](paper-trading/paper-journal.md) · [TradingView strategy](tradingview/breakout_strategy.pine)

## 🎡 Options wheel (paper)

Two paper accounts run side by side: **ours** ($10K CAD, cheaper stocks) and a **Ryan-style** copy (Options With Ryan's rules, pretend $200K USD on his stocks). Compare them by **%**, since the sizes differ. [Rules and research](experiments/wheel-strategy-research.md)

![All three options accounts, live](reports/charts/options-accounts-live.svg)

*Live paper results, updated every weekday after the 2:37 PM run.*

<details>
<summary><b>Past-year backtest of all three accounts</b></summary>

![All three options accounts over the past year](reports/charts/options-accounts-year.svg)

*Backtest with estimated option prices. Rebuild it with `PYTHONPATH=agents:experiments python3 experiments/options_accounts_chart.py`.*

</details>

| Account | Up / down % | Wins / losses | Open | Since |
|---|---|---|---|---|
| Ours ($10K CAD) | **+0.1%** | 5 / 1 | 4 | 2026-11-16 |
| Ryan-style ($200K USD) | **+0.9%** | 3 / 0 | 1 | 2026-11-16 |

### Ours ($10K CAD)

Updated 2026-12-30 19:37 New York. Started 2026-11-16.

| | |
|---|---|
| Account value | **$10,008 CAD** ($6,993 USD) |
| Up / down | **+8 CAD** (+0.1%) |
| Closed trades | 5 wins, 1 losses |
| Cash | $8,316 CAD, of which $4,938 CAD is set aside to cover the puts |

![Account profit / loss](paper-trading/wheel/value.svg)

![Holdings](paper-trading/wheel/holdings.svg)

| Stock | Holding | Sold put on | Bought shares on | Got / paid | Option worth now | Stock now | Expiry | Up / down CAD | Up / down % |
|---|---|---|---|---|---|---|---|---|---|
| F | 1 put $11.5 | 2026-12-21 | - | got $0.15 | $0.12 | $12.43 | 2027-01-29 | 🟢 +4 | +0.2% |
| NU | 1 put $11.5 | 2026-12-21 | - | got $0.13 | $0.12 | $12.81 | 2027-01-29 | 🟢 +2 | +0.1% |
| RIVN | 1 put $11.5 | 2026-12-25 | - | got $0.26 | $0.38 | $12.73 | 2027-01-29 | 🔴 -18 | -1.1% |
| SOFI | 100 shares + 1 call $14.5 | 2026-11-16 | 2026-12-18 | paid $14.00/share | $0.27 | $12.70 | 2027-01-29 | 🔴 -90 | -4.5% |

[Account](paper-trading/wheel/summary.md) · [Every move](paper-trading/wheel/journal.md)

### Ryan-style ($200K USD, his stocks)

Updated 2026-12-30 19:37 New York. Started 2026-11-16.

| | |
|---|---|
| Account value | **$201,880 USD** |
| Up / down | **+1,880 USD** (+0.9%) |
| Closed trades | 3 wins, 0 losses |
| Cash | $193,184 USD, of which $0 USD is set aside to cover the puts |

![Account profit / loss](paper-trading/wheel-ryan/value.svg)

![Holdings](paper-trading/wheel-ryan/holdings.svg)

| Stock | Holding | Sold put on | Bought shares on | Got / paid | Option worth now | Stock now | Expiry | Up / down USD | Up / down % |
|---|---|---|---|---|---|---|---|---|---|
| CRDO | 100 shares + 1 call $105 | 2026-11-16 | 2026-12-18 | paid $105.00/share | $1.27 | $88.23 | 2027-01-15 | 🔴 -572 | -5.4% |

[Account](paper-trading/wheel-ryan/summary.md) · [Every move](paper-trading/wheel-ryan/journal.md)

## 💰 Iron condor income account (paper, $10K CAD)

A separate cash-flow test: SPY/QQQ iron condors, about 30 days out. Backtest: about $100-250 CAD a month, with drops of 16-30% along the way.

Updated 2026-12-30 19:37 New York. Started 2026-11-16. Goal: steady monthly cash flow from SPY/QQQ iron condors.

| | |
|---|---|
| Account value | **$9,812 CAD** ($6,856 USD) |
| Up / down | **-188 CAD** (-1.9%) |
| Closed this month (2026-12) | **-369 CAD** |
| Closed trades | 4 wins, 2 losses |
| Money at risk now | $3,137 CAD (limit 36% of the account) |


![Condor account profit / loss](paper-trading/condor/value.svg)

![Open condors](paper-trading/condor/holdings.svg)

| Underlying | Condor | Opened | Price then / now | Credit | Worth now | Up / down CAD | Max loss CAD |
|---|---|---|---|---|---|---|---|
| QQQ | 1x 633/647 puts + 711/725 calls exp 2027-01-29 | 2026-12-28 | $678.67 / $669.63 | $3.49 | $3.59 | 🔴 -18 | 1,508 |
| SPY | 1x 686/701 puts + 754/769 calls exp 2027-01-22 | 2026-12-21 | $727.39 / $729.61 | $3.64 | $2.23 | 🟢 +199 | 1,629 |

| Month | Profit / loss |
|---|---|
| 2026-12 | 🔴 -369 |

[Account](paper-trading/condor/summary.md) · [Every move](paper-trading/condor/journal.md)

## 📈 TradingView strategy results

From the latest **List of trades** export of each chart. One trade = one entry (TradingView counts each target as a separate trade). Forward test = trades from 2026-10-19 on.

| Market | Export date | Trades | Wins / losses | Win rate | Total | Profit factor | Max drawdown | Forward test |
|---|---|---|---|---|---|---|---|---|
| Nasdaq (MNQ) | 2026-10-18 (trades since 2026-08-25) | 25 | 14 / 11 | 56% | **$3,684** | 1.99 | $1,066 | 0 trades, $0 |
| Gold (MGC) | 2026-10-18 (trades since 2026-08-24) | 22 | 7 / 15 | 32% | **$699** | 1.30 | $1,559 | 0 trades, $0 |
| **Both** | | 47 | 21 / 26 | 45% | **$4,384** | 1.72 | | |

<details>
<summary><b>Latest 10 TradingView trades</b></summary>

| Entry (New York) | Market | Side | Entry price | Contracts | Result |
|---|---|---|---|---|---|
| 2026-10-15 09:35 | Nasdaq (MNQ) | short | 29,830.00 | 5 | ❌ -$68 |
| 2026-10-14 20:05 | Gold (MGC) | short | 4,138.90 | 5 | ❌ -$105 |
| 2026-10-14 09:35 | Nasdaq (MNQ) | short | 30,578.50 | 5 | ❌ -$192 |
| 2026-10-13 09:35 | Nasdaq (MNQ) | short | 30,757.25 | 5 | ❌ -$20 |
| 2026-10-12 20:05 | Gold (MGC) | short | 4,187.60 | 5 | ✅ $420 |
| 2026-10-12 09:45 | Nasdaq (MNQ) | short | 30,969.50 | 5 | ✅ $660 |
| 2026-10-08 20:05 | Gold (MGC) | long | 4,168.70 | 5 | ❌ -$20 |
| 2026-10-07 20:05 | Gold (MGC) | short | 4,131.60 | 5 | ❌ -$250 |
| 2026-10-07 09:35 | Nasdaq (MNQ) | short | 31,180.50 | 5 | ❌ -$704 |
| 2026-10-06 20:05 | Gold (MGC) | long | 4,191.20 | 5 | ❌ -$8 |

</details>

To refresh: export the List of trades from each chart in TradingView, double-click `tradingview/update-exports.command`, then push in GitHub Desktop.

## Latest briefs

Click a brief to read it here. The summary is at the top of each.

<details>
<summary><b>🌍 World news brief, 2026-11-18, event risk High</b></summary>

#### Top things for today
1. **Iran-Gulf escalation.** Iran said it targeted US drone and missile sites at Kuwait's Ali Al Salem base overnight. This followed a US strike on Qeshm Island in the Strait of Hormuz, and Bahrain also reported intercepting attacks (Reuters, AP). Why it matters: oil and shipping risk, and safe-haven demand.
2. **Trump–Xi–Putin summit.** Trump landed in Shenzhen for APEC. The three-way talks are set for Thursday, with hopes for a trade truce beyond January 2027 (CNBC). Why it matters: US-China trade, tariffs and risk appetite.
3. **FOMC minutes at 2:00 PM.** Why it matters: rate expectations and the dollar.
4. **UK inflation and Bailey.** UK inflation hit a one-year high (Yahoo Finance UK, headline only), and BOE Governor Bailey speaks twice today. Why it matters: global rate expectations and the pound.
5. **US tech outages.** Vance scrapped his schedule to address the outages, and the administration says they are not linked (CNBC, headline only). Why it matters: operational risk for banks and infrastructure.

#### Today's schedule (New York time)
| Time | Event | Who or where | Confirmed? |
|---|---|---|---|
| 2:00 AM | CPI y/y (forecast 3.6%, previous 3.5%) | UK (GBP) | Yes (already released) |
| 2:30 AM | BOE Governor Bailey speaks | UK (GBP) | Yes |
| 10:00 AM | BOE Governor Bailey speaks | UK (GBP) | Yes |
| 2:00 PM | FOMC Meeting Minutes | US (USD) | Yes |
| Not announced | Trump at APEC summit | Shenzhen, China | Event confirmed; times (unconfirmed) |
| Thursday, time (unconfirmed) | Trump–Xi–Putin trilateral; Trump–Putin one-on-one (a US official confirmed this to CNN) | Shenzhen, China | Trilateral planned; times (unconfirmed) |

Coming up this week: The calendar lists no further high-impact events. Thursday Nov 19 has two medium-impact US releases at 8:30 AM:
- Philly Fed Manufacturing Index (forecast 19.2, previous 20.9).
- Unemployment Claims (forecast 199K, previous 200K).

#### Event risk today
High - The FOMC minutes and Bailey's two speeches fall on the same day as active US-Iran strikes and Trump's China summit.

#### Politics and policy
- **Trump in China:** Xi greeted Trump on the tarmac, which was a rare move (CNN, NBC). Trump has said he wants to discuss nuclear weapons and Ukraine, though aides had earlier said Ukraine was not on the agenda (TNND). Why it matters: trade and geopolitics.
- **Iran:** Trump said the US takes seriously a possible Iranian plot, after a CNN report on a possible dirty-bomb scheme (Reuters). He has also said the conflict is "effectively over" while not ruling out major combat (The Hill). AP says he is sending a third carrier and more troops.
- **Philippines:** Philippine officials said no deal is signed yet, tempering Trump's claim of a "very big" trade pact (KTUL, headline only).
- **Congress:**
  - Democrat Mary Peltola flipped the Alaska Senate seat, giving Democrats a 56-44 edge (Washington Post, headline only).
  - A leading House Democrat is targeting Trump's inner circle in first investigations (Washington Post, headline only).
  - A Senate panel advanced Trump's FCC nominee (Reuters, headline only).
- **Fed/Treasury:** Nothing found beyond today's FOMC minutes.

#### Economics
- **UK:** Inflation hit a one-year high (Yahoo Finance UK, headline only). The exact figure is not in the sources. The calendar forecast was 3.6%.
- **Italy:** Prometeia says growth is slowing as inflation hits 5.4% (FinTech Global, headline only).
- **Europe:** Breakingthenews.net reported that Europe closed after inflation data (headline only).
- **US:** No US data was released overnight.

#### SEC, CFTC and hearings
- **SEC:** Nothing in the last 2 days.
- **CFTC:** It announced the agenda for a December roundtable on 24/7 trading (official release, Tue Nov 17). The date and time were not in the feed.
- **Nvidia/Commerce:** Sen. Tim Scott says Nvidia CEO Jensen Huang and Commerce Secretary Lutnick agreed to testify before the Senate (CNBC, headline only). UPI also reports that Huang will testify (headline only). The date and time are (unconfirmed).
- **CFTC nominees:** They declined to give a verdict on sports betting at a hearing (DeFi Rate, headline only).

#### War, trade and tariffs
- **US-Iran:** The US hit an Iranian missile launch site on Qeshm Island on Tuesday evening. It said this was in response to Iranian attacks on US assets (Reuters).
  - Iran then fired on Kuwait, its first attack on Kuwait since September. Bahrain said it intercepted Iranian attacks for a third time in a week (Reuters).
  - Neither country reported damage (AP).
  - Iran's army chief said any response to new US attacks would be "more devastating" (New Arab).
  - Qatar has been mediating indirect talks. Gulf leaders reportedly asked Trump not to attack Iran (New Arab).
  - Why it matters: Hormuz shipping and energy risk.
- **US-China:** Trump and Xi will hold bilateral talks, with hopes for a trade truce beyond January 2027. Expectations for concrete outcomes are low (CNBC). Calls to curb Nvidia chip sales are also in the background (CNBC).
- **Lebanon:** A World Bank official said reconstruction is making slow progress (Al Jazeera, headline only).

#### Country briefs
- **China:**
  - Shenzhen hosts APEC. Xi opened the summit with calls for free trade and AI cooperation (CNBC).
  - Xi and Putin met ahead of Trump's arrival (NBC).
- **European Union:**
  - Italy's inflation hit 5.4% (FinTech Global, headline only).
  - Europe closed after inflation data (Breakingthenews.net, headline only).
- **United Kingdom:**
  - Inflation hit a one-year high, and mining stocks dragged the FTSE 100 lower (Yahoo Finance UK, headline only).
  - Bailey speaks at 2:30 AM and 10:00 AM.
- **Japan:** Nothing found.
- **India:** Nothing found.
- **Russia:**
  - Putin is in Shenzhen and held talks with Xi (NBC).
  - Trump may meet him one-on-one on Thursday. A US official confirmed this to CNN, but it was not on the original schedule (TNND, CNN).
- **Canada:** Nothing found.

[Read the full brief with all the details](reports/news/2026-11-18-world-brief.md) · [All news briefs](reports/news/)

</details>

<details>
<summary><b>🪙 Crypto brief, 2026-11-18</b></summary>

#### Top things today

1. **Bitcoin is near $62,750 and the Fear and Greed Index is 11.** BTC fell from $75,495 on Nov. 9 to $64,520 by Nov. 16 (Decibel via TheStreet). The weekend sell-off pushed BTC close to $62,000 and triggered about $2B in liquidations, mostly leveraged longs (Altcoinbuzz). Why it matters: forced selling is still shaping price.
2. **Whales are sending BTC to exchanges.** Lookonchain and Whale Alert data shows about 8,407 BTC (~$540M) moved to Binance, Coinbase and Kraken since Nov. 16 (Bitbase). A deposit does not prove the holder sold (Finwire). Why it matters: coins on exchanges can be sold.
3. **Spot Bitcoin ETFs keep losing money.** US spot Bitcoin ETFs had $239.9M in net outflows on Nov. 17 (Bitbase). Funds had about $1.9B in outflows over seven sessions (Bitcoin.com). Why it matters: it shows steady institutional selling.
4. **SEC and CFTC nominee hearings start this week.** The Senate Banking Committee hears SEC nominees Kristin Johnson and Steven Levine at 10 a.m. Thursday (Cryptonews.net). Why it matters: it decides who staffs the regulators while the market structure bill is stuck.
5. **Pieverse is up 61% on a thin story.** As of Nov. 3, 25 whales controlled 96.73% of its market cap (Interactive Crypto). Why it matters: a few holders can move the price.

#### Coins to research

| Coin | 24h move | Why it is moving | Red flags |
|---|---|---|---|
| Pieverse (PIEVERSE) | +61.2% (7d +94.2%) | Earlier rallies were tied to the AI-agent story and a derivatives squeeze (KuCoin). I found no news for today's jump (unconfirmed). | A Nov. 14 unlock added 33.4M tokens (Coinedition). Holders are concentrated. Futures open interest is high (Coinedition). |
| Pearl (PEARL) | +16.5% (7d +49.2%) | No cause found. | Pump with no news found. 24h volume is only ~5% of market cap. |
| Momentum (MMT) | +80.3% (trending) | No cause found. | Rank 410, so small and thin. Pump with no news found. |
| Bitway (BTW) | +10.9% (7d -54.4%) | No cause found. | Down 54% on the week, so this may be a bounce. Volume is low. |
| Pudgy Penguins (PENGU) | +3.7% (trending) | No news found. | Still down 26.5% on the week. |
| WASTED / Wanted Star (WSTAR) | +0.0% | Trending only. Rank ~978 and ~945. | Tiny, unknown coins with no price move. I found no information on them. |

#### Whale watch

| When | Coin | Amount (USD) | Who | Direction |
|---|---|---|---|---|
| Nov. 17 (time not given) | BTC | $99.64M (1,562 BTC) | Unidentified wallet (Whale Alert) | Onto an exchange (Coinbase Institutional) |
| Past 24h to Nov. 18 | BTC | $67.17M (1,040 BTC) | Whale wallet bc1q7s (Lookonchain) | Onto an exchange (Binance) |
| Nov. 16–18 | BTC | ~$540M total, six transfers | Various (Whale Alert) | Onto an exchange (Binance, Coinbase, Kraken) |
| About 1 day ago (unconfirmed) | ETH to BTC | $136.8M (74,880 ETH) | Wallet Lookonchain labels as the Binance attacker | Swapped via THORChain |

#### Government and regulation

- **CLARITY Act (market structure bill):** It failed a Senate cloture vote 49-50 on Sept. 15 and dies Jan. 3 unless the lame-duck session revives it (Cryptonews.net). Sen. Lummis blamed Democrats. Industry groups see little chance of a broad law before Democrats take control on Jan. 3 (BigGo).
- **SEC and CFTC nominees:** Trump sent four names on Nov. 12: Johnson and Levine for the SEC, Anonick and Rowland for the CFTC (CoinTurk). The Senate Agriculture Committee is set to hear the CFTC pair, and the CFTC has only one sitting commissioner (Cryptonews.net). The CFTC hearing date is reported inconsistently: Tuesday in one source, "not yet scheduled" in another.
- **Mining-related bill:** A separate energy permitting bill passed the Senate with wide bipartisan support. It would speed project approvals and raise grid-upgrade costs for large data centers (CoinTurk). One report says it could affect Bitcoin mining (Analytics Insight).
- **Courts:** The Supreme Court declined to hear Custodia Bank's Fed master account case (Caleb & Brown).
- **GENIUS Act (stablecoins):** It takes effect on the earlier of Jan. 18, 2027 or 120 days after final rules (Evernorth S-1). Treasury proposed rules on Aug. 18 and the Fed on Sept. 29, and comment periods had not closed as of that filing.
- **Other countries:** Nothing found.

#### Who is buying and adopting

- **Strategy:** It bought 485 BTC ($33.4M), bringing holdings to 850,849 BTC (Caleb & Brown). The same source says MSCI will drop Strategy from its indexes.
- **Twenty One Capital (Tether-controlled):** It paid cash for 154.32 BTC (~$10M) and holds about 43,668 BTC (BeInCrypto).
- **Strive:** It added 251 BTC, reaching 43,404 BTC (Coinjuice).
- **Scale check:** These buys total about $57.7M, versus ETF outflows roughly 16 times larger (Coinjuice).
- **BitMine:** A headline says it will stop buying ETH at 5% of supply (Caleb & Brown). I have no details.
- **Governments and stablecoin payments:** Nothing new found.

#### Next 7 days

| Date | Event | Coin or topic |
|---|---|---|
| Wed, Nov. 18 | Fed minutes release (IBTimes); time not found | Macro / BTC |
| Thu, Nov. 19, 10 a.m. ET | Senate Banking hearing on SEC nominees Johnson and Levine | SEC / regulation |
| Date unconfirmed | Senate Agriculture hearing on CFTC nominees | CFTC / regulation |

I found no token unlocks or ETF deadlines in the next 7 days.

[Read the full brief with all the details](reports/crypto/2026-11-18-crypto-brief.md) · [All crypto briefs](reports/crypto/)

</details>

<details>
<summary><b>📈 Stocks brief, 2026-11-18</b></summary>

#### Top things today
1. **Nvidia beat, then faded.** Nvidia topped Q3 expectations, announced a $150 billion buyback, and gave a stronger Q4 outlook than analysts expected. The stock then fell over 2%, extending a rout that has erased $2 trillion from its October record, and the S&P 500 fell for a fifth straight day (Bloomberg). Why it matters: good news is not lifting AI stocks.
2. **Anthropic prices its IPO tonight.** It is offering 825 million shares at $70 to $78 each (Benzinga). The WSJ reported it could price above $80. Why it matters: it tests demand for AI.
3. **SEC inquiry into Nvidia.** The WSJ reported a civil inquiry into whether Nvidia's disclosures misled investors. This follows CEO Jensen Huang's Nov. 12 resignation (Motley Fool). Why it matters: leadership and governance risk sits on the biggest AI stock.
4. **Copper and gold sold off hard.** Copper had its heaviest selloff in eight months as AI-linked bets unwound (Mining.com). Why it matters: FCX, SCCO and NEM fell 5% to 6% in the live data.
5. **Security software and TJX jumped.** TJX rose on strong sales and higher guidance, and BellRing also gained (Benzinga). Why it matters: money is moving to stocks with clear results.

#### Stocks to research
| Ticker | Theme | Move | Why | Red flags |
|---|---|---|---|---|
| MP | Rare earths | +5.2% (5d -0.1%) | Bounced while peers fell. Needham resumed coverage (Quantisnow). Trump-Xi meeting is a catalyst. | Cause of the bounce not confirmed. Sector is volatile. |
| USAR | Rare earths | +3.2% (5d -17.2%) | Holds $1.2B cash. | Q3 revenue of $3M missed the $13.55M consensus. Down 37% in a month. |
| NNE | Nuclear | +0.3% (5d -9.2%) | Only watchlist earnings date: Nov. 30. | Small company. Pre-revenue. Sector weak. |
| TENB | Cybersecurity | +13.4% | Moved with QLYS, S and NTSK (all up 9% to 11%). | I found no company-specific news. |
| BRBR | Consumer | +23.7% | Better-than-expected quarterly sales (Benzinga). | Small cap ($1.6B). Big one-day jump. |
| ANT (Anthropic) | AI IPO | Not yet trading | Offering roughly eight times oversubscribed (Insider Paper). | New stock. Pricing and first-day volatility unknown. |

#### AI and tech
- **Nvidia results.** Revenue grew more than 100% year over year to $115.84 billion, yet the stock traded 2.12% lower at midday (Motley Fool). Q4 revenue guidance is about $130 billion. Semiconductor ETFs were up about 2.8% in premarket trading (CNBC). Live data shows AMD, AVGO and SMCI up 3% to 4% at the last close.
- **Nvidia governance.** The board created a National Security and Export Control Oversight Committee (Benzinga). Huang said many people have asked him to return as CEO. The scope of the SEC probe includes scrutiny of chip sales in Asia (newsletter).
- **Anthropic private placement.** Seven tech companies, including Google, Nvidia, AMD and Microsoft, agreed to buy $26 billion of non-voting shares at the IPO price (AFP).
- **AI financing strain.** Nvidia-backed Nscale said in an amended prospectus that it will need more financing to meet 2027 obligations. That fits the weak CRWV and SMCI five-day moves.

#### Nuclear and critical minerals
- **Metals selloff.** London copper fell as much as 4% to $12,700 a ton, a seven-month low (Bloomberg, via Price Group). Eleven large copper-exposed miners have lost a combined $141 billion in a month (Mining.com). December COMEX gold was down $92.80 to $3,771.40. A firmer dollar and higher-for-longer rate expectations weigh on gold.
- **Rare earths.** The selloff came ahead of a Trump-Xi meeting, with no company-specific news (24/7 Wall St). Chinese suppliers were also reported refusing some U.S. buyers. Today's bounce in MP and USAR has no news I could find.
- **Uranium and nuclear.** Cameco fell 12% in a week to a 52-week low with no news of its own, as AI-linked nuclear stocks sold off (Yahoo Finance). Long-term uranium hit a record $96/lb in early October, yet shares fell. NuScale hit a 52-week low in an earlier session.
- **Government deals and export limits.** Nothing new found today. Earlier this month, Constellation highlighted a conditional Energy Department loan commitment of up to $5 billion for nuclear uprates.

#### Earnings
**Results since yesterday**
- **Nvidia (after the close Tuesday):** revenue was $115.84B against roughly $109B expected. Wall Street expected about $109 billion (Coinpaper). It rose after hours, then fell more than 2% Wednesday. I did not find the EPS comparison.
- **TJX (before the open):** EPS of $1.34 met consensus, and sales of $15.952B beat $15.839B (Benzinga). FY27 adjusted EPS guidance is now $5.17 to $5.20 (Investing.com). The stock rose about 11%.
- **BellRing:** sales beat estimates and the stock jumped about 24%. I did not find the figures.
- **Cybersecurity names (TENB, QLYS, S, NTSK):** all rose 9% to 13%. I could not confirm a catalyst.

| Date | Ticker | Timing | EPS estimate | Revenue estimate |
|---|---|---|---|---|
| 2026-11-30 | NNE | Not known | $-0.26 | $1.5M |

#### Smart money
- **Duquesne (Druckenmiller) 13F:** New Q3 stakes worth $129.1M in three major gold miners, and exits from copper, steel, aluminum and semiconductor stocks (regulatory filing). It also sold out of Southern Copper (Mining.com).
- **Oklo:** Shares fell 3.8% after an analyst downgrade (Defense World). I could not confirm which firm issued it.
- **Rare earths:** Needham resumed coverage of MP Materials with a new price target (Quantisnow). I did not find the target.
- Insider buying and Congress trades: nothing found.

[Read the full brief with all the details](reports/stocks/2026-11-18-stock-brief.md) · [All stocks briefs](reports/stocks/)

</details>

<details>
<summary><b>📊 Nasdaq 100 futures market brief, 2026-11-18</b></summary>

#### Price data used

```
PRICE DATA (Nasdaq 100 futures, Yahoo Finance, New York time, may be delayed)
Latest price: 27130.25 at 2026-11-18 14:50
Previous New York session (2026-11-17 09:30 to 16:00): high 27351.00, low 26658.50, close 27086.25, volume 714,186
Highest high of the last 5 New York sessions: 28697.00
Lowest low of the last 5 New York sessions: 26658.50
Since that session closed: high 27609.75, low 26921.75.
Latest price is INSIDE the previous range (220.75 below the high, 471.75 above the low).
Volume: the previous session traded 1.34x the average of the 5 session(s) before it.
```

**Nasdaq 100 futures brief, Wed Nov 18, 2026**

**Timing note:** Your price block's latest print is 14:50 on Nov 18. That is still inside today's cash session. I cover the rest of today and the next session on Thursday, Nov 19, 9:30 AM.

**1. What is driving the market**
- Nasdaq and S&P 500 futures rose Wednesday after Nvidia beat third-quarter estimates and gave a strong revenue outlook.
- Nvidia raised its guidance for the fiscal year ending January 2028, projecting 75% year-on-year growth.
- This follows a weak Tuesday. The Nasdaq Composite fell 0.7% and touched its lowest level since April.
- Rates are a headwind. Odds of a December hike are near 95%. Sources differ on the exact pricing.
- Investors are also focused on the Anthropic IPO. It is set to price Wednesday and start trading Thursday.
- I could not verify how markets reacted to the 2:00 PM FOMC minutes.

**2. Scheduled events (New York time)**
- Today, Wed Nov 18:
  - FOMC minutes at 2:00 PM. These are already out, but I did not find the reaction.
  - Williams at 2:30 PM and Kashkari at 4:15 PM.
  - Palo Alto Networks reports after the close.
  - Anthropic IPO pricing is expected after the US close.
- Thu Nov 19:
  - Philly Fed (forecast 19.2) and jobless claims (forecast 199K), both at 8:30 AM.
  - Walmart reports at 7:00 AM.
  - Fed speakers: Jefferson, Goolsbee, Barkin and Barr. I did not verify their times.
  - Anthropic (ANT) begins trading Thursday. I did not verify the exact time.
  - Intuit reports after the close.

**3. Key levels (from your price data)**
- Previous session high: 27351.00
- Previous session low: 26658.50
- Previous session close: 27086.25
- Since that close: high 27609.75, low 26921.75
- Five-session high: 28697.00
- Latest price: 27130.25. It sits mid-range, a little closer to the high (220.75 away) than the low (471.75 away). It is near neither resistance nor support. It is also close to the prior close.
- Price traded above the previous high since that close, then came back inside the range.

**4. Volume**
The previous session traded 714,186 contracts, which is 1.34x the average of the five sessions before it. That signals strong participation. Tuesday was a down day, so the heavy volume points to real selling. Volume alone does not show direction.

**5. Directional lean: Neutral | Confidence: Low**
The signals conflict. The Nvidia beat is a positive, and price has bounced from the 26921.75 low. But price is mid-range after failing to hold above the previous high. The prior session was heavy-volume and down. Rate-hike fears and the AI-IPO supply worry remain. The lean would turn Bullish if price held above 27351.00 and above the since-close high of 27609.75, with strong volume and a calm Anthropic debut. It would turn Bearish if price lost 26658.50 on heavy volume or Thursday's data and Fed speakers pushed rate-hike fears higher. This is a probability-based lean, not a prediction or a trade instruction.

**6. Event risk: High**
Thursday has Walmart, jobless claims, Philly Fed, Fed speakers and the Anthropic debut, all with a December rate hike priced in.

**7. Sources**
CNBC, Trad

[Open the file](reports/2026-11-18-nasdaq-brief.md)

</details>

<details>
<summary><b>📊 Gold futures market brief, 2026-11-16</b></summary>

#### Price data used

```
PRICE DATA (Gold futures, Yahoo Finance, New York time, may be delayed)
Latest price: 3874.10 at 2026-11-16 23:40
Previous Asia session (2026-11-15 20:00 to 04:00): high 3892.60, low 3835.20, close 3863.40, volume 57,377
Highest high of the last 5 Asia sessions: 4150.70
Lowest low of the last 5 Asia sessions: 3835.20
Since that session closed: high 3892.60, low 3843.70.
Latest price is INSIDE the previous range (18.50 below the high, 38.90 above the low).
Volume: the previous session traded 1.53x the average of the 5 session(s) before it.
```

**Gold futures brief: Asia session, 2026-11-16**

**1. What is driving gold**
- Gold opened Monday at its lowest in over a year. A strong dollar and high 10-year yields are driving it, and a December Fed rate hike looks near certain.
- CME FedWatch showed a 93.4% chance of a hike after the December 8-9 meeting.
- Spot gold fell to $3,832 in early Asian trade, its lowest since October 2025, then recovered to about $3,872.
- Kitco reports gold fell back below $4,000 last week.
- Gold is down 6.64% over the past month.
- FXStreet says momentum is weak, and recovery attempts are likely to be capped by nearby resistance.
- I could not verify what Fed Chair Warsh said in his 12:00 PM ET speech today, or how gold reacted.

**2. Scheduled events (New York time)**
- Mon 6:10 PM: Fed's Barr and Barkin speak.
- Mon 9:00 PM: NZD inflation expectations.
- Tue 8:30 AM: US retail sales, forecast 0.2% against 0.8% before. This is after the session ends at 4:00 AM, but positioning may build ahead of it.
- Tue 9:10 AM: Fed's Waller speaks.
- Wed 2:00 PM: FOMC minutes.
- I did not find any other scheduled Asia-hours releases. Unscheduled headlines are still possible.

**3. Key levels (from the price data)**
- Previous session high: 3892.60.
- Previous session low: 3835.20.
- Low since that session closed: 3843.70.
- Previous session close: 3863.40.
- Highest high of the last 5 Asia sessions: 4150.70. This is far above current price, and it shows how much gold has dropped.
- The latest price is 3874.10. That is 18.50 below the high and 38.90 above the low, so it is in the upper part of the range. It is closer to resistance (the 3892.60 high) than to support (the 3835.20 low), but it is not at either.
- The data's timestamp is 23:40 on Nov 16, so the session may already be under way.

**4. Volume**
The previous session traded 1.53x the average of the 5 sessions before it. That is strong participation. It happened on a selloff to a 13-month low, so the heavy volume sits with the sellers. Participation was strong, but the data does not show whether buyers or sellers will win next.

**5. Directional lean: Neutral | Confidence: Low**
The news and trend are bearish. The dollar is firm, rate-hike bets are high, and gold is at multi-month lows. Price has bounced off the low and sits inside the previous range, with no breakout in either direction. Volume was heavy, but it does not show who will win from here. Because these signals conflict, I stay Neutral with Low confidence. I also could not verify the market's reaction to Warsh's speech.

The lean would turn Bearish if price breaks below 3835.20 with strong volume, or if hawkish Fed talk lifts the dollar further. It would turn Bullish if price breaks above 3892.60 and holds, especially if retail sales or Fed comments soften hike expectations. This is a probability-based lean, not a prediction or a trade instruction.

**6. Event risk: Medium**
Few scheduled releases fall inside the session. The market is very sensitive to Fed headlines, though, and gold is at a 13-month low, so surprises can move it quickly.

**7. Sources**
Yahoo Finance, FinanceFeeds (citing FXStreet and Reuters), FXStreet, Trading Economics, Kitco, Newsquawk, Investing.com, TradeDupe, FedRateCalc, Fortune, MetalsDaily.

BIAS: Neutral | CONFIDENCE: Low

[Open the file](reports/2026-11-16-gold-brief.md)

</details>

## Latest lean for each market

| Market | Brief written | Lean | Confidence | Event risk | Price then | Full brief |
|---|---|---|---|---|---|---|
| nasdaq | 2026-11-18 15:03 | ? Unknown | Unknown | High | 27130.25 | [read it](reports/2026-11-18-nasdaq-brief.md) |
| gold | 2026-11-16 23:56 | ◆ Neutral | Low | Medium | 3874.10 | [read it](reports/2026-11-16-gold-brief.md) |

A lean is a probability-based view, not a prediction. ▲ Bullish  ▼ Bearish  ◆ Neutral

## Scorecard

- Briefs scored: **32** (Bullish or Bearish calls: 6)
- Right: 3, Wrong: 3, Session ended flat: 0
- Hit rate when the session was decisive: **50%**
- For comparison, price went up in 47% of decisive sessions
- ⚠️ Only 6 directional calls so far. Treat the numbers as noise until there are at least 30.

By confidence:

| Confidence | Right | Wrong | Flat | Hit rate |
|---|---|---|---|---|
| High | 0 | 0 | 0 | n/a |
| Medium | 2 | 2 | 0 | 50% |
| Low | 1 | 1 | 0 | 50% |

[Full scorecard](reports/scorecard.md)

## Charts

![Results by confidence](reports/charts/results-by-confidence.svg)

![Running hit rate](reports/charts/running-hit-rate.svg)

![Recent sessions](reports/charts/recent-sessions.svg)

## Recent results

| Brief | Market | Lean | Confidence | Session moved | Result |
|---|---|---|---|---|---|
| 2026-11-16 | gold | ◆ Neutral | Low | Down (-1.18%) | Moved |
| 2026-11-14 | nasdaq | ◆ Neutral | Low | Down (-1.36%) | Moved |
| 2026-11-13 | nasdaq | ◆ Neutral | Low | Down (-1.24%) | Moved |
| 2026-11-12 | gold | ▼ Bearish | Medium | Up (0.29%) | Wrong |
| 2026-11-11 | gold | ▼ Bearish | Medium | Down (-1.65%) | Right |
| 2026-11-11 | nasdaq | ◆ Neutral | Low | Up (0.46%) | Moved |
| 2026-11-10 | gold | ▼ Bearish | Medium | Up (0.64%) | Wrong |
| 2026-11-10 | nasdaq | ◆ Neutral | Low | Up (0.33%) | Moved |
| 2026-11-09 | gold | ◆ Neutral | Low | Down (-0.26%) | Moved |
| 2026-11-06 | nasdaq | ◆ Neutral | Low | Down (-0.34%) | Moved |

## Your journals

- Trades logged: **1**. [Open the trade journal](trade-journal.md)
- No-trade sessions explained: **3**. [Open the no-trade journal](no-trade-journal.md)

<details>
<summary><b>Your latest trades</b></summary>

##### Trade #1 | 2026-12-16
- **Session:** New York
- **Instrument:** MNQ (Micro Nasdaq), MNQH2027. Tradeify Select 50K evaluation (account …2363), automated: TradingView → TradersPost → Tradovate
- **Direction:** Short, 6 micros
- **Entry time:** 9:55 AM New York
- **Entry price:** 26,200.25
- **Stop loss:** about 26,260 (59.75 points; planned risk about $717)
- **Take profit:** +30 / +60 / +90 points (2 / 2 / 1) + 1 runner
- **Exit time:** 10:02 AM (the stop), then 11:09:55 AM (Tradeify closed the accidental long)
- **Exit price:** short covered at 26,260.96; accidental long 4 bought at 26,260.75 and liquidated at 26,103.19
- **Profit / Loss:** $-2,007.80 (short −$728.52, accidental long −$1,260.48, fees about $18.80). **Account FAILED:** net liquidation $47,992.20, $7.80 under the $48,000 floor.
- **Why I took the trade:** MAMBA's 5-minute breakout short in the 9:30-11:00 window, sent automatically by the script.
- **How it went:** The trade itself lost the planned amount (the script's own result was −$717). When the stop hit, the script sent 4 exit alerts in the same second. TradersPost processed them at the same time: the "flat" alert closed all 6 contracts, and two "buy 2" partial exits were then filled after the account was already flat, which OPENED a long of 4 contracts the script never asked for. That long had no stop, and Tradeify liquidated it at the floor about an hour later.
- **Account status:** Blown **because of TradersPost, not the strategy.** The strategy's trade was the planned −$717 stop. Without TradersPost opening the extra 4 contracts, the account would still be open today at about $49,260 ($1,260 above the floor). **In talks with Tradeify's support team** (since Dec 16) to reinstate it at the −$717 result.
- **What could have gone better:** The full order path (TradersPost subscription to a real account) was never tested before going live, only the connection. Fixed the same day: script v7/v8 sends ONE exit signal per stop-out ("exit" can never open a position), TradersPost trade locking is on, and the setup now runs on a $50K TradersPost paper account from Dec 17 until it follows the script with no errors. Then a new account. Dispute email to Tradeify drafted (tradeify-dispute-2026-12-16/).

</details>

<details>
<summary><b>Latest no-trade sessions</b></summary>

##### No-trade session | 2026-10-18 | Asia
- **Instrument:** Gold futures
- **What happened:** No signal. The rules gave no entry.
- **Why:** No 5-minute candle closed above the previous high (4211.20) or below the previous low (4167.50) in the first 30 minutes after the 20:00 open. (Previous Asia session was 2026-10-15.)
- **First 30 minutes, candle by candle:**
  - 20:00 candle: close 4205.50, closed inside the range (5.70 below the high, 38.00 above the low).
  - 20:05 candle: close 4204.40, closed inside the range (6.80 below the high, 36.90 above the low).
  - 20:10 candle: close 4201.70, closed inside the range (9.50 below the high, 34.20 above the low).
  - 20:15 candle: close 4199.00, closed inside the range (12.20 below the high, 31.50 above the low).
  - 20:20 candle: close 4196.40, closed inside the range (14.80 below the high, 28.90 above the low).
  - 20:25 candle: close 4196.00, closed inside the range (15.20 below the high, 28.50 above the low).
- **Closest call:** Price got within 2.80 of the previous high (its highest point was 4208.40) but never reached it.
- **After the window:** No candle closed beyond either level for the rest of the session.
- **What the market was showing:** The session range was 25.60 points, 60% of the average of the last 5 (a quiet session). Open to close it moved -12.30 points (-0.29%).
- **The morning brief said:** Neutral (Low confidence), event risk Medium.
- **Verdict:** Consistent with your rules. There was no setup, so staying out was correct under the rules.
- **Your notes:**

##### No-trade session | 2026-10-16 | New York
- **Instrument:** Nasdaq 100 futures
- **What happened:** No signal. The rules gave no entry.
- **Why:** No 5-minute candle closed above the previous high (30196.75) or below the previous low (29622.50) in the first 15 minutes after the 09:30 open. (Previous New York session was 2026-10-15.)
- **First 15 minutes, candle by candle:**
  - 09:30 candle: close 29969.75, closed inside the range (227.00 below the high, 347.25 above the low).
  - 09:35 candle: close 29895.25, closed inside the range (301.50 below the high, 272.75 above the low).
  - 09:40 candle: close 29936.25, closed inside the range (260.50 below the high, 313.75 above the low).
- **Closest call:** Price got within 151.00 of the previous high (its highest point was 30045.75) but never reached it.
- **After the window:** A candle first closed below the previous low at 12:45, but that was after the 15-minute window, so the rules did not allow an entry.
- **What the market was showing:** The session range was 777.00 points, 219% of the average of the last 5 (a busy session). Open to close it moved -644.75 points (-2.15%).
- **The morning brief said:** Neutral (Low confidence), event risk Medium.
- **Verdict:** Consistent with your rules. There was no setup, so staying out was correct under the rules.
- **Your notes:**

##### No-trade session | 2026-10-15 | Asia
- **Instrument:** Gold futures
- **What happened:** No signal. The rules gave no entry.
- **Why:** No 5-minute candle closed above the previous high (4183.30) or below the previous low (4152.70) in the first 15 minutes after the 21:00 open. (Previous Asia session was 2026-10-14.)
- **First 15 minutes, candle by candle:**
  - 21:00 candle: close 4176.50, closed inside the range (6.80 below the high, 23.80 above the low).
  - 21:05 candle: close 4178.00, closed inside the range (5.30 below the high, 25.30 above the low).
  - 21:10 candle: close 4178.50, closed inside the range (4.80 below the high, 25.80 above the low).
- **Closest call:** Price got within 1.60 of the previous high (its highest point was 4181.70) but never reached it.
- **After the window:** A candle first closed above the previous high at 22:30, but that was after the 15-minute window, so the rules did not allow an entry.
- **What the market was showing:** The session range was 43.70 points, 98% of the average of the last 5 (a normal session). Open to close it moved +33.70 points (+0.81%).
- **The morning brief said:** Neutral (Low confidence), event risk High.
- **Verdict:** Consistent with your rules. There was no setup, so staying out was correct under the rules.
- **Your notes:**

</details>

## Still to build

| Agent | Purpose | Status |
|---|---|---|
| Product selling agent (separate repo) | Main Agent from your Obsidian notes: what to sell, sourcing, advertising | ⚪ not built yet |
| Live demo trading | Sends the TradingView strategy's orders to a Tradovate demo or prop challenge account, behind a risk gatekeeper | ⚪ not built yet |

## Links

- [All reports](reports/)
- [Trading rules](trading-rules.md)
- [Bias log](reports/bias-log.csv)
