# Select 50K account (…2363): setup notes and decisions

Summary of the Claude chat of Dec 13-15, 2026 that set up this account. Read this before changing
anything about the Select 50K script, alert, TradersPost or dashboards.

> **We tested everything on Mon Dec 14, 2026 (paper day, TradersPost subscription off). The account
> officially started trading on Tue Dec 15, 2026.** The Dec 14 paper trade (+$337) does NOT count.

## The account
- Tradeify **Select 50K evaluation**, standard **40% consistency** (the 50% add-on was not bought;
  the backtest showed it would have been about $110 worse).
- Account **…2363** (full ID left out: public repo) on Tradovate.
- Rules: $3,000 target, $2,000 end-of-day trailing drawdown (during the EVALUATION it never locks; the $50,100
  lock is a funded-account rule, live scripts fixed Dec 15), best day ≤ 40% of profit, minimum 3 trading days, no daily loss limit.
  Days with no trade don't count as trading days.
- Funded (Select Flex): payout every 5 winning days of $150+, 50% of profit, max $2,500, 90/10 split.

## The script
- TradingView: **“MAMBA NQ - Tradeify Select 50K (fresh Dec 15)”**, saved version **5**; the alert
  runs this version. (Repo copy: `tradingview/mamba_nq_select50k_strategy.pine`, which still says
  “fresh Dec 14”; the start date input is the only real difference.)
- **Nasdaq only** (runtime error unless the symbol root is MNQ, so it can never trade gold).
- 5-minute MNQ1!, entries **9:30-11:00 AM New York**, **Monday-Thursday only (no Fridays)**.
- 6 micros: 2 / 2 / 1 at +30 / +60 / +90 points + 1 runner; stop moves up after each target;
  stop capped at 60 points; own $1,250 daily stop; keeps $250 above the drawdown floor.
- Start date **2026-12-15** so the Dec 14 paper trade is not counted.
- The trading rules were **not** changed because of the Dec 14 result.

## Alert and TradersPost
- One TradingView alert with a webhook: CME_MINI:MNQ1! 5m, script v5, message sends ticker
  **MNQH2027** (March 2027). Expires **Feb 10, 2027**. TradingView 2FA is on (needed for webhooks).
- TradersPost strategy **“MAMBA NQ Select 50K”**: long & short, market orders, quantity from the
  signal. Subscription to 2363 enabled. Old account 6217 disabled. “My First Strategy” disabled.
- The webhook URL is in TradersPost: keep it private, never commit it.
- Everything runs on TradingView's and TradersPost's servers: no phone or laptop needs to be on.

## Results so far
- Mon Dec 14 (paper): long 6 @ 26,922 at 9:35 → T1 +$118, T2 +$238, last 2 −$19 → +$337. All 5
  signals reached TradersPost cleanly (nothing placed: subscription off).
- Tue Dec 15 (first live day): **no trade**. No MAMBA setup 9:30-11:00. Growth / Alpha MAMBA also
  stayed out; only Opening Range traded (about −$1,000). Account still $50,000, 0 / 3 days.
- **Wed Dec 16: ACCOUNT FAILED on the first live trade.** Short 6 @ 26,200.25 at 9:55, stopped at 10:02
  (script result −$717, real −$728.52). The stop sent 4 exit alerts in the same second; TradersPost ran them in
  parallel and two "buy 2" partial exits filled after the account was flat, opening an accidental **long 4**
  @ 26,260.75 with no stop. Tradeify liquidated it at 11:09:55 @ 26,103.19 (−$1,260.48). Fees about $18.80.
  Total **−$2,007.80**, net liq **$47,992.20** ($7.80 under the $48,000 floor). Tradovate now answers 401.
  - Fix: script **v8** (TradingView) sends ONE `exit` per stop-out (exit can never open a position) and a price
    with every signal; TradersPost **trade locking ON**. Old live alert deleted.
  - Test: TradersPost **paper account reset to $50,000**, strategy "MAMBA NQ Select v7 PAPER TEST", alert
    "MAMBA Select 50K PAPER (v8, from Dec 17)", starting Thu Dec 17. Buy a new account only after paper follows the
    script with no errors (a partial-target trade and a full stop-out, always back to 0 contracts).
  - **Blown because of TradersPost, not the strategy.** Without the accidental long 4, the account would still be
    open at about $49,260 ($1,260 above the floor). **In talks with Tradeify's support team** (since Dec 16) to
    reinstate it at the −$717 result. Evidence + email: `tradeify-dispute-2026-12-16/` (kept out of git).

## Backtest (TradingView, Oct 19-Dec 11, no Fridays)
- +$8,497.50, 2 evals passed (Oct 19→Nov 5, Nov 9→Nov 19), 0 blown. Biggest day +$1,134, worst −$726.
- Weekdays: Mon +$1,619, Tue +$4,112 (6/6 won), Wed −$336, Thu +$3,102 (Fri +$396, not traded).

## Dashboards and tracking
- `AUTOMATED-TRADING-JOURNAL.md` (was SELECT-50K-DASHBOARD.md; Nasdaq + gold; built by `agents/select50k_dashboard.py` + `agents/select50k_analytics.py`):
  account box, 3 original charts, key ratios vs backtest, eval outlook (consistency headroom,
  days to pass, simulated chance to pass / blow), target hit rates, execution (slippage, delays,
  rejected orders), market conditions per day (gap, ranges, VIX, news, likely no-trade reason),
  7 more charts (R-multiples, entry time, weekday, MFE vs result, floor room, log vs real, rolling stats).
- Data files: `paper-trading/select50k-actual.csv` (real daily results), `select50k-fills.csv`
  (signal vs fill per leg: copy from TradersPost Signals + Tradovate after a trade),
  `select50k-context.json` (written by `agents/select50k_context.py` in the Paper Trading workflow),
  `news-days.csv` (CPI / FOMC / holidays).
- The main dashboard's charts colour this account pink.
- A Claude scheduled task (“Select 50K daily trade report”, Mon-Thu 12:27 PM Toronto) sends the
  day's result as a Claude app notification, and by email once Gmail is connected.

## Reminders
- After a trade: TradersPost Signals should say *completed*; Tradovate should show MNQH7 fills.
- ~Dec 22: TradersPost trial may end (Starter about $49/mo).
- Before Feb 10, 2027: renew the TradingView alert.
- ~Mar 11, 2027: roll the alert ticker from MNQH2027 to **MNQM2027**.

## Gold (separate script, Dec 17)
Gold is NOT in the Select Nasdaq script. It has its own script (MAMBA GOLD - Select 50K, v2), TradersPost strategy "MAMBA GOLD Select PAPER" and paper account "TradersPost Paper 2". Details: experiments/gold-asia-results-2026-12-17.md. Results: paper-trading/gold-paper.csv (real fills only).

### FLAGGED: gold, Mon Dec 28, 2026 (night session, New York time) - reviewed Dec 29
Both trades stay in every record exactly as they happened (TradingView, journal, app, backtests). This section is the
flag: what happened, the fix, and what every fix tested would have made.

**What happened (TradingView, MAMBA GOLD - Select 50K, 6 micros):**

| Time (Dec 28, NY) | What | Price | Result |
|---|---|---|---|
| 8:00 PM candle close | Buy 6 (closed above the last 6 candles; 3,417 contracts traded, about 5x normal) | 3,626.40 | |
| 8:05 PM | Next candle rejected; price then tested the lows, retested the highs and failed | | |
| 8:50 PM | Stopped, all 6 | 3,615.40 | **−$666** |
| 9:40 PM candle close | Second try: buy 6 again, same side, full size | 3,622.30 | |
| 10:30 PM | Stopped, all 6 | 3,616.50 | **−$354** |
| Night | | | **−$1,020** (−$1,068 after estimated slippage) |

Why it should not have been taken: the 8:00 PM buy closed under the 3,629.5 high from about midnight Dec 27 (never broke
it) and had no confirming candle; then the script bought again at full size on the same side right after a losing buy.

**The fix (built Dec 29, from the Dec 29 night on):** a try after a losing trade is **half size: 3 micros** (1 at
Target 1, 1 at Target 2, 1 runner) instead of 6 (Pine input "After a losing trade: the next try is half size").

**Every fix tested (60 days of micro gold, Oct 29 - Dec 28, 2026, with the current script's other rules):**

| Fix | 60-day profit | Biggest dip | Dec 28 would have been | Decision and why |
|---|---|---|---|---|
| Nothing changed (script on Dec 28) | $7,920 | $1,127 | −$1,014 | Baseline |
| **Second try half size (3: 1 / 1 + runner)** | **$6,930** | $1,293 | **−$838** | **BUILT (user's choice):** keeps most of the profit, worst night −$963 instead of −$1,122 |
| Second try half size (3: 1 / 1 / 1, no runner) | $6,584 | $1,269 | −$838 | Not built: the runner version made more |
| Second try 2 micros | $6,369 | $1,420 | −$780 | Not built: gives up more profit |
| No second try at all | $5,594 | $1,699 | −$663 | Not built: second tries made +$2,326 over 60 days (8 tries) |
| Second try only on the other side | $6,511 | $1,593 | −$1,026 | Not built: less profit, bigger dip |
| Same side half, other side full | $7,397 | $1,228 | −$839 | Not built: user chose half size for every re-entry |
| Buys must beat the night-before high (the 3,629.5 line) | $6,102 | **$2,027** | −$129 (a short at 8:50 PM instead, still open when checked) | Not built: dip over the $2,000 drawdown = a blown Select 50K |
| Wait for a confirming candle (past the breakout high/low) | $4,079 | $1,164 | no trade, $0 | Not built: roughly halves the profit; runs as the TradingView-only tracker (no alert) |
| Breakout candle volume at least normal | $8,193 | $1,122 | −$1,026 | Not built: would NOT have stopped Dec 28 (that candle had 5x volume); edge too small |
| Skip the 8:00 PM candle (entries from 8:05) | $8,236 | $1,180 | +$37 | Not built yet: the 9 trades on the 8:00 candle in 60 days made +$96 together (5 won, 4 lost), too small an edge. First change to make if this repeats |

### Nasdaq watch: big move came after we were stopped out
| Day (NY) | What happened | Tested (60 days, NQ, TradingView estimate) | Decision |
|---|---|---|---|
| Wed Dec 30, 2026 | SELL 6 at 28,045 (9:35 close). Stop 28,072.5 (top of the 9:35 candle) hit at 9:40 (high 28,089): about -$336. Price bounced to 28,150 at 9:45, then broke the morning low at 10:30 and fell to about 27,630 by 3 PM. The script takes only 1 try a day, so it was not in for the drop. | Now (1 try, candle stop) $6,116, dip $1,619. Stop past last 2 candles $3,948 (Dec 30 -$1,023: 9:45 went above it too). 2nd try full $5,302, dip $3,260 (Dec 30 +$337). 2nd try half $5,656 (Dec 30 +$168). 2nd try other side only, half $5,218. 2nd try same side only, half $6,335 (+$219, 8 tries, Dec 30 +$84). | No change: the stop was normal and a second try loses money over 60 days. Same-side half retry is only +$219, too small to trust. Watch it: if more stop-then-big-move days come, retest. |
| Dec 30 (user's idea, voice) | Wait for a clearer confirm: the next candle must close past the breakout candle's LOW (sells) / HIGH (buys), not just past the line. | Stronger confirm: **$9,049 vs $6,116 now, dip $702 vs $1,619, 19/25 green days**. Dec 30: skips 9:35, shorts 10:30 at 27,973.75, +$337 (T1 + T2, then the moved stop at 10:50; T3 not reached). Starting at 10:00 / 10:15 / 10:30 instead: $1,304 / $230 / -$68 (worse). | **Dec 30, final decision: the live script stays the ORIGINAL.** It was briefly changed, then put back the same afternoon (TradingView replayed the new rule over past days and the balance no longer matched the app). The new rules (stronger confirm + stop to entry after Target 1; 60 days $10,734 vs $6,116) run in a separate TradingView-only tracker, "MAMBA NQ - Select 50K - NEW RULES (tracker)", from Thu Dec 31, no alert, compared day by day on the My OS tab "NQ new rules". Earlier note: Dec 30 stays as it happened: -$336. Old version kept: tradingview/archive/mamba_nq_select50k_2026-12-30_live.pine. Only 60 days of Yahoo data: review after ~20 sessions. |

### Gold fake-out watch (nights the user says should NOT have been taken)
**Versions and side-by-side comparison:** paper-trading/gold-script-versions.md (live script saved as
tradingview/archive/mamba_gold_select50k_2026-12-30_live.pine; the planned version is
tradingview/mamba_gold_select50k_skip8pm_PLANNED.pine; the My OS what-if lab shows both every day).
**Decision Dec 30, 2026 (user):** if ONE more night enters on the 8:00 PM candle and it goes wrong (2 so far: Dec 28,
Dec 29), build "skip the 8:00 PM candle" (entries from 8:05) in the gold script, after showing the newest 60-day numbers.
Trades stay in every record; this list is only a tally. If it keeps happening (3 or more in about 15 nights), re-test
the fixes in the table above on the newest 60 days and change the script only if they win.

| Night | Trade | Result | Why it should not have been taken |
|---|---|---|---|
| Mon Dec 28, 2026, 8:00 PM | Buy 6 at 3,626.4, stopped 3,615.4 at 8:50 PM | −$666 | Under the 3,629.5 high from about midnight Dec 27; next candle rejected straight away |
| Mon Dec 28, 2026, 9:40 PM | Buy 6 at 3,622.3, stopped 3,616.5 at 10:30 PM | −$354 | Same side again at full size right after a losing buy (fixed Dec 29: half size) |
| Tue Dec 29, 2026, 8:00 PM | Sell 6 at 3,549.3; T1 2 at 3,543.3 (8:05, +$118); rest stopped at 3,551.3 (8:15, −$84) | +$34 | Second night in a row entered on the 8:00 PM candle (4,169 contracts); price then ran up 34 points. Skipping the 8:00 candle would have bought at 3,562.1 (8:30) for about +$525; breakeven after T1 (old rule) would have made +$117. 60 days (Oct 31 - Dec 29): script $8,976, skip 8:00 $8,868, breakeven after T1 $8,852 - too close to change on |
| Wed Dec 30, 2026, 8:00 PM (NOT a recorded trade: the fresh script starts Jan 3; replay of the same rules on TradingView's own candles, read 10:10 PM) | Sell 6 at 3,521.7 on the 8:00 PM candle (4,318 contracts), stopped 3,532.8 at 8:20 PM; half-size re-entry buy 3 at 3,545.5 (8:45), still open at 10 PM | −$669 then about +$482 open = about −$188 | Third night in a row entering on the 8:00 PM candle, and this one went wrong. Skipping the 8:00 candle: buy 6 at 3,537.5 at 8:20 PM, about +$920 open at 10 PM. Per the Dec 30 decision this is the trigger to re-test 'skip the 8:00 PM candle' on the newest 60 days and show the numbers before any change |

## Tracker: Nasdaq Select at 8 contracts (TradingView only, from Mon Dec 21, 2026)
- Added Dec 19, 2026 from the My OS What-if lab's 60-day "best safe pick": same Nasdaq Select script, **8 contracts**
  (3 / 3 / 1 + 1 runner instead of 2 / 2 / 1 + 1), 60-point stop cap, $1,250 daily stop, Select 50K rules.
  What-if (60 days, Yahoo replay): +$9,929, 18 of 28 days won, worst day −$964, worst drawdown $1,461, 2 passed / 0 blown
  (vs +$7,446 at 6 contracts).
- Its own saved script **"MAMBA NQ - Select 50K - 8 CONTRACTS (tracker)"** (TradingView USER;f75a9510d48e4183b3f1a3b656583ca6,
  a copy of the live v8 script with defaults 3/3/1/1, start Mon Dec 21 9:00 AM NY, grey account panel turned OFF on the chart
  at the user's request Dec 19; results come from its Strategy Report) on layout RNccOxP2 (study id PYI3T0). **No alert, nothing sent to TradersPost.** The live copy (meCMk0,
  2/2/1/1, panel top right) and both TradersPost 50K paper accounts are unchanged. Chart has only these 3 scripts
  (gold W606i8, Nasdaq live meCMk0, this tracker); Opening Range removed Dec 19.
- Review after ~15-20 Nasdaq sessions: only if it beats the 6-contract script without more blow-up risk, move it to a
  TradersPost paper account first.

**Dec 30, 2026: switched to the NEW RULES at 8 contracts** (counted from Thu Dec 31). TradingView name "MAMBA NQ - Select 50K - 8 CONTRACTS (tracker) - NEW RULES". Why: 60-day backtest +$13,364 vs +$7,696, worst day -$936 vs -$1,948, dip $936 vs $2,132 (paper-trading/nq-8-contracts-backtest-60d.json). Dec 21-30 stay as recorded (old rules).

## Stop to entry after Target 1 (tracker, from Dec 30, 2026)
- The live v8 script with ONE change: when Target 1 is hit the stop moves to the entry price, not 5 points past that candle.
  Built because Dec 22, 23 and 29 all reached Target 1 and then gave the profit back. The live script is unchanged.
- TradingView test, Nov 2 - Dec 29 (29 trades, same entries in every version, $0.50 a contract each way, no slippage):

| Stop after Target 1 | Profit | First half / second half | Won | Biggest dip | Worst day |
|---|---|---|---|---|---|
| 5 points past the candle (live) | $8,516 | 6,099 / 2,418 | 18 of 29 | $901 | -$726 |
| **At the entry (tracker)** | **$9,229** | 6,587 / 2,643 | 23 of 29 | $726 | -$726 |
| 5 points behind the entry | $9,554 | 6,547 / 3,008 | 23 of 29 | $726 | -$726 |

- It differs from the live script on 10 of the 29 days: better on 8, worse on 2 (Nov 18 -$82, Dec 24 -$526).
  The 5-points-behind version avoided the Dec 24 loss. The lead is small, so it is tracked, not switched on.
- TradingView script "MAMBA NQ - Select 50K - STOP TO ENTRY AFTER T1 (tracker)" (USER;4bc5d55d10704c9d965b8e65ec2edbdb), study
  kBdmWz on layout RNccOxP2, no alert. Code: tradingview/tradingview-copies/mamba_nq_stop_to_entry_tracker.pine.
- Results: nq-stop-to-entry-tracker.csv, added by the 12:30 PM Nasdaq check; My OS > Trading > "NQ stop to entry".
  Review after 20 sessions (about Feb 2, 2027).

### Gold fresh start (Dec 30, 2026, user's decision)
Gold starts fresh from **Sun Jan 3, 2027** with exactly the same rules: new TradingView script "MAMBA GOLD - Select 50K (fresh Jan 3)" (only the start date and name changed). The app's Gold page shows nights from Jan 3 only (TRADE_MARKETS gold "reset"). Everything before is kept in paper-trading/archive/gold-2026-12-17_to_2026-12-30/ and the Obsidian note "Gold Record Dec 17-30, 2026 (archived)". As it happened Dec 17-29: +$716 (the app showed +$1,055 from the Dec 29 TradingView re-read; Dec 28 −$1,020 real vs −$843 re-read). Replay Dec 17-29: never changed −$911, full-size re-entries +$270, half-size from the start +$298, no re-entries +$351.
