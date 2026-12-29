# Select 50K account (…2363): setup notes and decisions

Summary of the Claude chat of Dec 13-15, 2026 that set up this account. Read this before changing
anything about the Select 50K script, alert, TradersPost or dashboards.

> **We tested everything on Mon Dec 14, 2026 (paper day, TradersPost subscription off). The account
> officially started trading on Tue Dec 15, 2026.** The Dec 14 paper trade (+$337) does NOT count.

## The account
- Tradeify **Select 50K evaluation**, standard **40% consistency** (the 50% add-on was not bought;
  the backtest showed it would have been about $110 worse).
- Account **TDFYSL50166792363** (“2363”) on Tradovate.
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

### Re-entry record (gold)
- **Mon Dec 28, 2026:** after the 8:00 PM buy was stopped (−$666), the script re-entered **buys at full size** (6 micros
  at 3,622.30, 9:40 PM) and was stopped again at 3,616.50 (10:30 PM): **−$354**, night −$1,020 in TradingView.
- **Dec 29, 2026 (user):** full-size re-entries are taken out of the script. From the **Dec 29 night on**, a try after a
  losing trade uses **half size: 3 micros** (1 at Target 1, 1 at Target 2, 1 runner). The Dec 28 trades stay in every
  record exactly as they happened; they are **flagged** here and in the fake-out watch below so the same thing is
  caught if it repeats. 60 days: +$6,930 vs +$7,920 with full-size re-entries, worst night −$963 vs −$1,122.

### Gold fake-out watch (nights the user says should NOT have been taken)
The trade stays in every record (TradingView, journal, app, backtests): this list is only a tally. If it keeps
happening (3 or more in about 15 nights), re-test the two filters below on the newest 60 days and change the script
only if they win.

| Night | Trade | Result | Why it should not have been taken |
|---|---|---|---|
| Mon Dec 28, 2026 | Buy 6 at 3626.4 (8:00 PM), stop 3615.4 (8:50) | −$666 | Closed under the 3629.5 high from about midnight Dec 27 (never broke it), and the next candle rejected straight away: no confirming green candle. |
| Mon Dec 28, 2026 (2nd try) | Buy 6 at 3622.3 (9:40 PM), stop 3616.5 (10:30) | −$354 | Bought again on the same side, at full size, right after a losing buy (night −$1,020). |

Filters already tested on Dec 28 (60 days, main script $7,650): buys must beat the night-before high $6,102 (dip $2,027,
over the drawdown); wait for a confirming candle $2,757-$4,079. The confirm-candle idea runs as the TradingView-only
tracker tradingview/mamba_gold_confirm_tracker.pine (no alert).
Second-try rules tested Dec 29 (60 days, main script $7,920, 8 second tries made +$2,326): no second try $5,594;
second try half size $6,757 (worst night −$963 vs −$1,122); only the other side $6,511; same side half size, other side
full $7,397. All lower, so the second try stays at 6 micros either side. Re-test these too if the tally reaches 3.
Also tested Dec 29: a volume check would NOT have stopped the Dec 28 buy (the 8:00 PM candle traded 3,417 contracts,
about 5x normal). Skipping the 8:00 PM candle: +$8,236 vs +$7,920 (dip $1,180 vs $1,127); the 9 trades taken on the
8:00 candle in 60 days made +$96 together (5 won, 4 lost). Too small an edge to change the script yet; watch it.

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
