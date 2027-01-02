# MAMBA GOLD: script versions and the planned change

Every version is kept, so any of them can be put back on the chart later.

## Versions

| Version | File | Status | What it does differently |
|---|---|---|---|
| **In use from Sun Jan 3, 2027 (3 micros)** | `tradingview/mamba_gold_select50k_strategy.pine` | **The gold script now** (TradingView results; TradersPost off since Dec 23) | See Obsidian: Trading Records/Gold Rules.md |
| Old (6 micros) | `tradingview/archive/mamba_gold_select50k_2026-12-30_live.pine` | Replaced Jan 3, 2027 | Entries 8:00-11:00 PM NY, including the 8:00 PM candle |
| **Planned: skip the 8:00 PM candle** | `tradingview/mamba_gold_select50k_skip8pm_PLANNED.pine` | **Not live.** Ready to paste | Same script, but no entry on the 8:00 PM candle (entries from 8:05 PM). Setting "Skip the first this many minutes of the night" = 5; 0 makes it the live script again |
| Confirm-candle tracker | `tradingview/mamba_gold_confirm_tracker.pine` | TradingView-only tracker, no alert | Waits for the next candle to close past the breakout candle's high/low |

### The rules in use from Sun Jan 3, 2027
Kept in Obsidian: Trading Records/Gold Rules.md

### The OLD script's rules (Dec 30, 2026; replaced Jan 3, 2027)
- Micro gold (MGC), 5-minute chart, Sunday-Thursday nights, entries 8:00-11:00 PM New York, everything closed at 4:00 AM.
- Entry: a candle closes past the last 6 candles' high/low with a body at least 1.5x the average body.
- First stop: past the breakout candle AND the candle before it (since Dec 27).
- 6 micros: 2 at Target 1 (+6 pts), 2 at Target 2 (+12), 1 at Target 3 (+18), 1 runner (+60).
- After Target 1 the stop goes 2 points behind the entry (since Dec 24); after Targets 2 and 3, 1 point past that candle.
- Up to 2 trades a night (a win ends the night); a try after a loss is half size, 3 micros (since Dec 29).
- Select 50K rules: $1,250 daily stop, $250 above the drawdown floor.

## DECISION Dec 31, 2026: from Sun Jan 3 the gold script = skip 8 PM + confirm + 3 contracts
Picked by the user to stay well inside the $2,000 drawdown with profit every month (120 days: +$4,021, dip $1,468). Write-up: Obsidian Trading Records/Script Changes/2026-12-31 Gold 3 contracts skip 8PM confirm.md

## The planned change and when it goes live
- **Change:** skip the 8:00 PM candle (the night's first candle, often a big volume spike).
- **Trigger (user, Dec 30, 2026):** ONE more night that enters on the 8:00 PM candle and goes wrong. Before building it,
  show the newest 60-day numbers for both versions.
- **Why:** two nights in a row the 8:00 PM candle gave a trade that went wrong.

## Side by side

### 60-day backtest (micro gold, Oct 31 - Dec 29, 2026, run Dec 30)

| | Live (with the 8:00 PM candle) | Planned (skip it) |
|---|---|---|
| Profit | **$8,976** | $8,868 |
| Green nights | 34/40 | 33/40 |
| Biggest dip | $1,060 | $1,060 |
| Trades on the 8:00 PM candle | 9-10 (together about +$96 before Dec 29) | none |

Also tested: skip the 8:00 candle AND go back to breakeven after Target 1 = $9,434 (dip $963). Not planned: two changes
picked from the same 60 days is too likely to be luck.

### NEW 60-day backtest after the trigger night (micro gold, Nov 1 - Dec 30, 2026, run Dec 30 ~10:30 PM NY)
Dec 30 was the trigger: a third night in a row on the 8:00 PM candle, and it went wrong. Same engine, newest Yahoo data, Dec 30 night up to 10 PM.

| | Live (with the 8:00 PM candle) | Planned (skip it) |
|---|---|---|
| Profit | $10,109 | **$11,925** (+$1,816) |
| Green nights | 34/41 | 35/41 |
| Biggest dip | $1,016 | $952 |
| Worst night | −$913 | −$686 |
| Best night | $1,014 | $1,137 |
| Trades on the 8:00 PM candle | 10, together about +$113 | none |

Nights where the two differ (live → skip): Nov 9 +37 → −656, Nov 15 +576 → −501, Nov 22 +527 → +617, Dec 3 +116 → +1,137,
Dec 9 +962 → +37, Dec 17 +1,014 → +1,021, Dec 21 −913 → +37, Dec 28 −815 → +37, Dec 29 +37 → +525, Dec 30 −138 → +965.
Skip was better on 6 nights, worse on 3, the same on 1. Its edge is recent: the last 5 such nights all favour skipping.
The Dec 30 run before the trigger night had skip about $108 behind; tonight alone (+$1,103) turned it around, so the gap
is real but leans on a few nights. Raw numbers: paper-trading/gold-skip8pm-test-60d.json. Script NOT changed: waiting for the user's OK.

### 120-day backtest (Sep 1 - Dec 30, 2026, run Dec 30 ~11 PM NY, user asked)
Yahoo and TradingView only give 60 days of 5-minute gold, so Sep 1 - Oct 31 uses free Dukascopy spot gold (XAU/USD)
1-minute prices made into 5-minute candles; Nov 1 - Dec 30 uses the gold futures as before. Check: on the same 60 days
spot gave $9,707 vs futures $10,109 (live) and 34 of 39 nights within $150, so spot is a close stand-in, not exact.

| | Live (8 PM candle) | Skip the 8 PM candle | Next candle must confirm | Skip 8 PM + confirm |
|---|---|---|---|---|
| Profit, 120 days | $8,422 | **$9,664** | $5,470 | $7,996 |
| Sep - Oct | −$1,687 | −$2,260 | +$2,951 | +$3,321 |
| Nov - Dec | +$10,109 | +$11,925 | +$2,520 | +$4,675 |
| Green nights | 56/84 | 58/84 | 53/78 | 53/77 |
| Biggest dip | $3,738 | $3,771 | $3,086 | **$2,609** |
| Worst night | −$926 | −$928 | −$1,112 | −$1,112 |

By month (live / skip): Sep −1,711 / −1,743, Oct +24 / −517, Nov +7,915 / +6,235, Dec +2,194 / +5,690.
Reading: skipping the 8 PM candle is still ahead over 120 days (+$1,242), but ALL of that lead is December; in Sep - Oct it
was $573 behind. Both versions lost money in Sep - Oct and both have a ~$3,700 dip, bigger than a 50K prop account allows.
The "confirm" rules did best in Sep - Oct but much worse in Nov - Dec. Raw numbers: paper-trading/gold-skip8pm-test-120d.json.
Also tested (user idea, Dec 30): the Nasdaq NEW RULES "stronger confirm" (next candle must close past the breakout candle's far end):
alone $6,880 (Sep-Oct +$2,150, Nov-Dec +$4,730, dip $2,755, worst −$1,229); with skip 8 PM $6,533. Dec 30 night: +$727 instead of a loss.
Script NOT changed: waiting for the user's OK.

### Night by night (add a row every night the two versions differ)

| Night | Live: what it did | Live result | Planned: what it would have done | Planned result | Better |
|---|---|---|---|---|---|
| Mon Dec 28, 2026 | 8:00 PM buy 6 at 3,626.4, stopped 3,615.4 (8:50); 9:40 PM buy 6 at 3,622.3, stopped 3,616.5 (10:30) | −$1,020 | Skips the 8:00 buy; sells at 8:50 PM (3,615.2) instead, a small win that ends the night | about +$37 (backtest) | Planned |
| Tue Dec 29, 2026 | 8:00 PM sell 6 at 3,549.3; T1 2 at 3,543.3 (8:05, +$118); rest stopped 3,551.3 (8:15, −$84) | +$34 | Buy 6 at 3,562.1 (8:30 PM); T1 (midnight), T2 (12:10 AM), rest stopped 12:25 AM | about +$525 (backtest) | Planned |

Live results are TradingView's Strategy Report; planned results are the Python backtest on Yahoo micro gold prices
(within cents of TradingView).

## Dec 30, 2026: re-entries checked (user asked; no change)
- Since Dec 17 the 3 re-entries lost $537 (Dec 21 −$315, Dec 22 +$117, Dec 28 −$339; full size, before the Dec 29 half-size rule). First trades only +$870 vs +$333.
- 60 days (current rules): half-size re-entry $6,967 (dip $1,293, 6 of 8 re-entries won) vs none $5,631 (dip $1,699) vs full size $7,957 (dip $1,127).
- Decision: keep the half-size re-entry, watch it; retest if the next few re-entries lose.
