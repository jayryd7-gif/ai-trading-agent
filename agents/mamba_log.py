"""
mamba_log.py - A permanent record of every MAMBA trade (tracking only).

TradingView's Strategy Tester only replays the bars a chart has loaded (about
2 months of 5-minute bars), so old MAMBA trades fall out of its Overview. This
keeps them: each run replays the last 60 days with the same rules as
tradingview/mamba_nq_strategy.pine (experiments/mamba_test.py) and ADDS any
finished session not already in paper-trading/mamba.csv. Rows are never
changed or removed, so the totals cover everything since the first run.

  Nasdaq: 9:30-11:00 AM, break of the last 30 minutes' structure on a strong
          close, skipped when it closes under 10 points past the 7:30-9:30
          high/low; 2/2/1 at 30/60/90 points + 1 runner to 300; stop 5 points
          past each target candle.
  Gold:   8-10 PM (night session), same entry; 2/2/1 at 6/12/18 points + 1
          runner to 60; stop 1 point past each target candle.
          Paused Dec 30, 2026 - Jan 2, 2027 (nothing recorded). From Sun Jan 3, 2027
          (fresh start): no entry on the 8:00 PM candle, the NEXT candle must confirm,
          3 micros sold 1 / 1 + 1 runner (a try after a loss: 1 + 1 runner). See CHANGES.

Yahoo's NQ=F / GC=F prices can differ a little from TradingView's MNQ / MGC,
so a trade here can now and then differ from the chart.

Run: python agents/mamba_log.py   (the paper trading workflow runs it)
"""
import csv
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "agents"), os.path.join(ROOT, "experiments")]

import mamba_test as M
from data import SYMBOLS, load_from_yahoo

CSV_PATH = os.path.join(ROOT, "paper-trading", "mamba.csv")
# Each trade's sales, notes ("what could have gone better") and chart, for the
# dashboard's trade journal (since 2026-11-29). Kept forever like the CSV.
DETAILS_PATH = os.path.join(ROOT, "paper-trading", "mamba-details.json")
CHART_DIR = os.path.join(ROOT, "paper-trading", "charts", "mamba")
STEP = {"nasdaq": 30, "gold": 6}
FIELDS = ["day", "market", "direction", "entry_time", "entry", "stop", "exit_time", "net"]
COMMON = dict(lookback=6, target_r=1.0, push=1.0, stop_mode="candle", before=0,
              plan=(2, 2, 1, 1))
SETTINGS = {
    "nasdaq": dict(COMMON, after=90, near_key=10, exits=("pts", [30, 60, 90, 300]),
                   moves={1: ("candle", 5), 2: ("candle", 5), 3: ("candle", 5)}),
    "gold": dict(COMMON, after=120, open_at=(20, 0), exits=("pts", [6, 12, 18, 60]),
                 moves={1: ("candle", 1), 2: ("candle", 1), 3: ("candle", 1)}),
}
# Rule changes, from a day on (New York date). Days before keep the old rule, so the log
# never rewrites what the rules did back then.
CHANGES = {
    # 2026-12-04: Nasdaq waits for the NEXT 5-minute candle to close past the line too
    # (no entries on rejection / fakeout candles). 60 days: $5,037 vs $2,061 before.
    "nasdaq": [("2026-12-05", dict(confirm=True))],
    # 2026-12-17: the new gold script (MAMBA GOLD - Select 50K v2, TradersPost paper): breakeven after
    # Target 1, push 1.5, entries 8-11 PM, up to 2 tries a night (none after a win). 60 days: +$7,662
    # vs +$2,360 before (experiments/gold-asia-results-2026-12-17.md).
    "gold": [("2026-12-17", dict(push=1.5, after=180, max_trades=2,
                                 moves={1: "entry", 2: ("candle", 1), 3: ("candle", 1)})),
             # 2026-12-24: after Target 1 the stop goes 2 points behind the entry, not breakeven (Dec 23 was
             # shaken out 0.7 points before Target 3). 60 days: +$5,954 vs +$5,078, same trades and biggest dip.
             ("2026-12-24", dict(moves={1: ("below", 2), 2: ("candle", 1), 3: ("candle", 1)})),
             # 2026-12-27: the first stop goes past the breakout candle AND the one before it (stop_mode "last2").
             # The old stop (3631.8) took the Dec 27 short out by 0.6 points; the new one (3635.6) keeps it in.
             # 60 days: +$8,222 vs +$5,793, 34 vs 30 green nights, biggest dip $1,127 vs $1,220.
             ("2026-12-27", dict(stop_mode="last2")),
             # 2026-12-29 (user): from tonight a try after a losing trade uses 3 micros (1 / 1 + runner) instead
             # of 6. Past nights keep what really happened (Dec 28's full-size re-entry, -$354, is flagged in
             # paper-trading/select50k-notes.md). 60 days: +$6,930 vs +$7,920, worst night -$963 vs -$1,122.
             ("2026-12-29", dict(retry_plan=(1, 1, 0, 1))),
             # 2027-01-03: MAMBA GOLD - Select 50K (fresh Jan 3), tradingview/mamba_gold_select50k_strategy.pine of
             # Dec 31: no entry on the 8:00 PM candle (the watch starts at 8:05), the NEXT candle must close past the
             # line in the same direction (entry on it), 3 micros sold 1 / 1 + 1 runner, a try after a loss 1 + 1
             # runner. First stop still past 2 candles (now the breakout and the confirming candle). 120 days in
             # the script's own test: +$4,021, biggest dip $1,468 (old 6 micros: +$8,422, dip $3,738).
             ("2027-01-03", dict(before=-5, confirm=True, plan=(1, 1, 0, 1),
                                 retry_plan=(1, 0, 0, 1)))],
}
# CHANGES holds only settings of experiments/mamba_test.py's mamba(), because the My OS Trading Lab
# (myos-web/panels.py) and agents/researcher.py pass configs(market)[-1][2] straight to it.
# Nights the script was switched off, [from, until) New York dates: nothing is recorded for them.
# 2026-12-30 (user): gold paused until the fresh start on Sun Jan 3.
PAUSED = {"gold": [("2026-12-30", "2027-01-03")]}
# Days a script starts fresh (new account, nothing counted before): gold on Sun Jan 3, 2027.
FRESH = {"gold": ["2027-01-03"]}


def paused(market, day):
    """True when the script was switched off on this New York date (YYYY-MM-DD)."""
    return any(a <= day < b for a, b in PAUSED.get(market, []))


def configs(market):
    """[(from day, until day, settings)] for one market."""
    steps, cfg = [("0000-00-00", SETTINGS[market])], SETTINGS[market]
    for since, kw in CHANGES.get(market, []):
        cfg = dict(cfg, **kw)
        steps.append((since, cfg))
    return [(a, steps[i + 1][0] if i + 1 < len(steps) else "9999-99-99", c) for i, (a, c) in enumerate(steps)]


# A session counts as finished (safe to record) this long after its open.
FINISHED_AFTER = {"nasdaq": timedelta(hours=6, minutes=30), "gold": timedelta(hours=8)}
OPENS = {"nasdaq": (9, 30), "gold": (20, 0)}


def lessons(market, t):
    """Plain notes on what could have gone better, from the candles around the trade."""
    d = 1 if t["direction"] == "long" else -1
    entry, step = t["entry"], STEP[market]
    cs = t["candles"]
    during = [c for tt, c in cs if t["entry_time"] < tt <= t["exit_time"]]
    after = [(tt, c) for tt, c in cs if tt > t["exit_time"]]
    best = max((d * ((c.high if d == 1 else c.low) - entry) for c in during), default=0)
    fills = t["fills"]
    hit = [f for f in fills if f["what"].startswith("T") or f["what"] == "Runner"]
    stopped = fills and fills[-1]["what"] == "Stop"
    notes = []
    if not hit:
        notes.append(f"Price never reached Target 1: the best it did was +{best:.2f} points, "
                     f"and Target 1 needed {step}.")
    if stopped and after:
        far, when = max(((d * ((c.high if d == 1 else c.low) - entry), tt) for tt, c in after),
                        key=lambda x: x[0])
        if not hit and far >= step:
            notes.append(f"After the stop, price turned and reached +{far:.2f} points by {when:%H:%M}. "
                         f"The stop ({abs(entry - t['stop']):.2f} points from the entry, at the breakout "
                         f"candle) was too tight that day.")
        elif hit and far >= len(hit) * step + step:
            notes.append(f"The last contracts were stopped at {fills[-1]['price']}, then price reached "
                         f"+{far:.2f} points by {when:%H:%M}. A looser stop after the targets would have "
                         "caught more.")
        elif hit:
            notes.append("Moving the stop after each target locked in the profit; price never reached "
                         "the next target afterwards.")
        else:
            notes.append("The breakout failed and price kept going the other way, so the stop did its "
                         "job and kept the loss small.")
    if any(f["what"] == "Runner" for f in fills):
        notes.append("Every target and the runner target paid: the best possible result for this plan.")
    key = t["top"] if d == 1 else t["bottom"]
    past = d * (entry - key)
    if past > step / 2:
        notes.append(f"The entry was {past:.2f} points past the breakout level ({key:.2f}), chasing a "
                     "stretched move. A smaller breakout candle would have meant a tighter stop.")
    return notes or ["Nothing to improve: the trade followed the plan."]


def chart(market, t, path):
    """The same chart as the paper trader's trades (agents/trade_review.py)."""
    import trade_review
    d = 1 if t["direction"] == "long" else -1
    result = {"session_start": t["start"], "exit_time": t["exit_time"], "instrument": market,
              "direction": t["direction"], "entry": t["entry"], "stop": t["stop"],
              "key_high": round(t["top"], 2), "key_low": round(t["bottom"], 2),
              "sell_plan": [2, 2, 1], "entry_time": t["entry_time"],
              "contracts": sum(f["contracts"] for f in t["fills"]) or 6,
              "fills": [{"time": f"{f['time']:%H:%M}", "price": f["price"], "profit": f["profit"],
                         "contracts": f["contracts"]} for f in t["fills"]],
              "date": t["day"].isoformat(), "profit": sum(f["profit"] for f in t["fills"])}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        return trade_review.draw(result, t["candles"], path)
    except Exception as error:      # a chart is nice to have, never worth failing the log
        print(f"No chart for {market} {t['day']}: {error}")
        return None


def why(market, t):
    """Plain reasons the rules took this trade (since 2026-12-13, for the Select 50K dashboard)."""
    d = 1 if t["direction"] == "long" else -1
    cs = t["candles"]
    line = t["top"] if d == 1 else t["bottom"]
    side = "high" if d == 1 else "low"
    idx = next((i for i, (tt, _) in enumerate(cs) if tt == t["entry_time"]), None)
    reasons = [f"{'Long' if d == 1 else 'Short'}: price broke the last 30 minutes' {side} "
               f"({line:.2f}) after the {t['start']:%H:%M} open."]
    # Nasdaq waits for the next candle to confirm since 2026-12-05, gold since 2027-01-03 (SETTINGS / CHANGES)
    waited = bool(next((c for a, b, c in configs(market) if a <= t["day"].isoformat() < b), {}).get("confirm"))
    if idx is not None and idx >= 7:
        b = idx - 1 if waited else idx  # the breakout candle: gold enters at its close
        prev = [c for _, c in cs[b - 6:b]]
        bt, bc = cs[b]
        avg = sum(abs(c.close - (c.open or c.close)) for c in prev) / len(prev)
        body = abs(bc.close - (bc.open or bc.close))
        if avg > 0:
            reasons.append(f"The {bt:%H:%M} breakout candle closed at {bc.close:.2f} with a body "
                           f"{body / avg:.1f}x the average of the 6 candles before it (strong push).")
        reasons.append(f"The next candle ({t['entry_time']:%H:%M}) also closed past the line, "
                       "confirming it was not a fakeout, so it entered there." if waited else
                       "It entered when that candle closed.")
    pre = [c for tt, c in cs if t["start"] - timedelta(hours=2) <= tt < t["start"]]
    if pre and market == "nasdaq":
        key = max(c.high for c in pre) if d == 1 else min(c.low for c in pre)
        reasons.append(f"It closed {d * (t['entry'] - key):+.2f} points past the 7:30-9:30 "
                       f"{side} ({key:.2f}); closes under 10 points past it are skipped.")
    reasons.append(f"Stop at the breakout candle's far end ({t['stop']:.2f}, "
                   f"{abs(t['entry'] - t['stop']):.2f} points of risk).")
    return reasons


def detail(market, t):
    key = f"{t['day'].isoformat()}|{market}"
    path = os.path.join(CHART_DIR, f"{t['day'].isoformat()}-{market}.svg")
    drawn = chart(market, t, path)
    try:
        reasons = why(market, t)
    except Exception as error:          # never worth failing the log
        print(f"No 'why' for {market} {t['day']}: {error}")
        reasons = []
    return key, {"fills": [{"time": f"{f['time']:%H:%M}", "what": f["what"], "contracts": f["contracts"],
                            "price": f["price"], "profit": f["profit"]} for f in t["fills"]],
                 "targets": [round(x, 2) for x in t["targets"][:3]],
                 "why": reasons,
                 "lessons": lessons(market, t),
                 "chart": os.path.relpath(path, ROOT) if drawn is not False and os.path.exists(path) else ""}


def read_details():
    try:
        with open(DETAILS_PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def read_rows():
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, newline="") as f:
        return list(csv.DictReader(f))


def new_rows(now, done, details=None):
    rows = []
    for market in SETTINGS:
        data = {market: load_from_yahoo(SYMBOLS[market], "5m", "60d")}
        trades = []
        for since, until, cfg in configs(market):
            M.mamba(market, data, 60, **cfg)
            trades += [t for t in M.mamba.details if since <= t["day"].isoformat() < until
                       and not paused(market, t["day"].isoformat())]   # the script was paused: record nothing
        for t in trades:
            key = (t["day"].isoformat(), market)
            hour, minute = OPENS[market]
            opened = datetime(t["day"].year, t["day"].month, t["day"].day, hour, minute)
            if opened + FINISHED_AFTER[market] > now:
                continue
            if details is not None and f"{key[0]}|{market}" not in details and \
                    (key not in done or done[key] == round(float(t["net"]), 2)):
                k, v = detail(market, t)       # only when it is the same trade as the log's
                details[k] = v
            if key in done:
                continue
            rows.append({"day": key[0], "market": market, "direction": t["direction"],
                         "entry_time": f"{t['entry_time']:%H:%M}", "entry": t["entry"],
                         "stop": t["stop"], "exit_time": f"{t['exit_time']:%Y-%m-%d %H:%M}",
                         "net": t["net"]})
    return rows


def summary(rows):
    """One line per market and in total, for the dashboard."""
    out = []
    for market in ("nasdaq", "gold", None):
        mine = [float(r["net"]) for r in rows if market is None or r["market"] == market]
        if not mine:
            continue
        won = sum(n > 0 for n in mine)
        gw, gl = sum(n for n in mine if n > 0), -sum(n for n in mine if n < 0)
        pf = f"{gw / gl:.2f}" if gl else "no losses"
        name = {"nasdaq": "Nasdaq", "gold": "Gold (night)", None: "**Total**"}[market]
        net = sum(mine)
        out.append(f"| {name} | {len(mine)} | {won} ({won / len(mine):.0%}) | {pf} | "
                   f"{'-$' if net < 0 else '$'}{abs(net):,.0f} |")
    return out


def main(now=None):
    now = now or datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None)
    rows = read_rows()
    done = {(r["day"], r["market"]): round(float(r["net"]), 2) for r in rows}
    details = read_details()
    added = new_rows(now, done, details)
    with open(DETAILS_PATH, "w") as f:
        json.dump(details, f, indent=1, sort_keys=True)
    rows = sorted(rows + added, key=lambda r: (r["day"], r["market"]))
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    with open(CSV_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"MAMBA log: {len(added)} new trade(s), {len(rows)} in total.")


if __name__ == "__main__":
    main()
