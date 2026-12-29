"""
mamba_test.py - A MambaFX-style breakout scalp, as described in public YouTube
tutorials of his breakout strategy (2026-11-04), tested next to the bot's rule.

What the tutorials describe (no official rule book was available):
  - 5-minute chart. Breakout lines on the most recent structure: the high and
    low price has been ranging in just before (here: the last LOOKBACK
    candles).
  - Enter when a candle CLOSES beyond the line with a push (here: its body at
    least PUSH times the average body of those candles), also before the
    official open ("I will enter on these breaks before the 9:30 open").
  - Stop below the structure, with room to breathe.
  - Target the previous structure, or a simple 1:1 to 1:2 risk-to-reward.
    In and out.
Fixed size (6 contracts, like the LIVE script's 2/2/2), $0.50 per contract
fees, no account limits; when a candle touches both the stop and the target,
the stop counts first. One trade per session.

Run: python3 experiments/mamba_test.py
"""
import os
import sys
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "agents"), os.path.join(ROOT, "experiments")]

import main as R
import time_test as T
from risk import INSTRUMENTS

CONTRACTS, FEE = 6, 0.5
OPENS = {"nasdaq": (9, 30), "gold": (20, 0)}


def trade(candles, i, d, stop, target_r, pv):
    """Play a trade entered at candles[i]'s close. Returns (dollars, exit time)."""
    entry = candles[i][1].close
    risk = abs(entry - stop)
    target = entry + d * target_r * risk
    for t, c in candles[i + 1:]:
        if (c.low <= stop) if d == 1 else (c.high >= stop):
            return -risk * pv * CONTRACTS - FEE * CONTRACTS, t
        if (c.high >= target) if d == 1 else (c.low <= target):
            return target_r * risk * pv * CONTRACTS - FEE * CONTRACTS, t
    last = candles[-1][1].close
    return d * (last - entry) * pv * CONTRACTS - FEE * CONTRACTS, candles[-1][0]


def trade_partials(candles, i, d, stop, targets, plan, moves, pv):
    """Like trade(), but sells plan[n] contracts at targets[n] (prices) and
    moves the stop after a target: moves = {1: "entry", 2: 1} means
    breakeven after Target 1, Target 1's price after Target 2; ("below", 2) = 2 points behind the entry."""
    entry = candles[i][1].close
    left, banked, hit = sum(plan), 0.0, 0
    fills = trade_partials.fills = []     # each sale: time, what, contracts, price, profit
    for t, c in candles[i + 1:]:
        if (c.low <= stop) if d == 1 else (c.high >= stop):
            banked += d * (stop - entry) * pv * left
            fills.append({"time": t, "what": "Stop", "contracts": left, "price": round(stop, 2),
                          "profit": round(d * (stop - entry) * pv * left, 2)})
            return banked - FEE * sum(plan), t
        while hit < len(targets) and ((c.high >= targets[hit]) if d == 1 else (c.low <= targets[hit])):
            banked += d * (targets[hit] - entry) * pv * plan[hit]
            left -= plan[hit]
            if plan[hit]:
                fills.append({"time": t, "what": f"T{hit + 1}" if hit < 3 else "Runner",
                              "contracts": plan[hit], "price": round(targets[hit], 2),
                              "profit": round(d * (targets[hit] - entry) * pv * plan[hit], 2)})
            hit += 1
            rule = moves.get(hit)
            if rule == "entry":
                new = entry
            elif isinstance(rule, tuple) and rule[0] == "below":   # ("below", pts): this many points behind the entry
                new = entry - d * rule[1]
            elif isinstance(rule, tuple):         # ("candle", room): under this candle's low
                new = (c.low if d == 1 else c.high) - d * rule[1]
            elif rule is not None:
                new = targets[rule - 1]
            else:
                continue
            if d * (new - stop) > 0:              # only ever tighten the stop
                stop = new
        if left == 0:
            return banked - FEE * sum(plan), t
    banked += d * (candles[-1][1].close - entry) * pv * left
    if left:
        fills.append({"time": candles[-1][0], "what": "Close", "contracts": left,
                      "price": round(candles[-1][1].close, 2),
                      "profit": round(d * (candles[-1][1].close - entry) * pv * left, 2)})
    return banked - FEE * sum(plan), candles[-1][0]


def mamba(instrument, data, days, lookback=12, push=1.0, before=60, after=60,
          target_r=1.0, stop_mode="structure", room=0.0, open_at=None, max_trades=1,
          exits=None, moves=None, plan=(2, 2, 2), levels="structure", margin=0.0, near_key=0.0,
          max_stop=0.0, only=0, confirm=False, buy_key=False, key_sells=False,
          retry_size=1.0, retry_same_size=None, retry_flip_only=False, vol_x=0.0, retry_plan=None):
    # After a losing trade: retry_size = size of any later try (0.5 = half); retry_same_size = size of a later try on
    # the SAME side as the loss (None = retry_size); retry_flip_only = later tries only on the other side.
    ev = R.timeline(data[instrument])
    last = ev[-1][0]
    first = (last - timedelta(days=days)).date()
    pv = INSTRUMENTS[instrument]["point_value"]
    hour, minute = open_at or OPENS[instrument]
    results = []
    mamba.details = []      # one dict per trade (day, side, entry, stop, net, times)
    mamba.skips = []        # setups a rule filtered out, with what they would have made (record only)

    def skipped(day, cs, i, c, d, top, bottom, kind, why):
        """Record a setup the rules saw but did not take, and what it would have made if taken.
        Changes nothing about the trades the rules do take."""
        side = "long" if d == 1 else "short"
        if not exits or any(x["day"] == day and x["kind"] == kind and x["direction"] == side for x in mamba.skips):
            return
        if stop_mode == "structure":
            stop = (bottom if d == 1 else top) - d * room
        elif stop_mode == "fixed":
            stop = c.close - d * room
        elif stop_mode.startswith("last"):
            xs = [x for _, x in cs[max(0, i - int(stop_mode[4:]) + 1): i + 1]]
            stop = (min(x.low for x in xs) if d == 1 else max(x.high for x in xs)) - d * room
        else:
            stop = (c.low if d == 1 else c.high) - d * room
        if max_stop and abs(c.close - stop) > max_stop:
            stop = c.close - d * max_stop
        k, steps = exits
        size = abs(c.close - stop) if k == "R" else 1.0
        targets = [c.close + d * x * size for x in steps]
        keep = getattr(trade_partials, "fills", None)
        net, _ = trade_partials(cs, i, d, stop, targets, list(plan), moves or {}, pv)
        trade_partials.fills = keep
        mamba.skips.append({"day": day, "direction": side, "time": cs[i][0], "entry": round(c.close, 2),
                            "stop": round(stop, 2), "kind": kind, "why": why, "net": round(net, 2)})
    by_day = {}
    for t, c in ev:
        by_day.setdefault(t.date(), []).append((t, c))
    days_seen = sorted(by_day)
    for day in days_seen:
        if day < first:
            continue
        start = datetime(day.year, day.month, day.day, hour, minute)
        lo, hi = start - timedelta(minutes=before), start + timedelta(minutes=after)
        # candles from the window start to 8 hours after the open (for exits)
        cs = [(t, c) for t, c in ev if lo - timedelta(minutes=5 * lookback) <= t
              <= start + timedelta(hours=8)]
        taken, busy_until, last_d = 0, None, 0
        for i in range(lookback, len(cs)):
            t, c = cs[i]
            if busy_until is not None and t <= busy_until:
                continue
            if t < lo:
                continue
            if t >= hi:
                break
            prior = [x for _, x in cs[i - lookback:i]]
            if len(prior) < lookback or (prior and (t - cs[i - lookback][0]) > timedelta(minutes=5 * lookback + 70)):
                continue     # a gap (market closed) inside the structure
            top, bottom = max(x.high for x in prior), min(x.low for x in prior)
            if levels in ("key", "both"):           # the 2 hours before the open
                pre = [x for tt, x in ev if start - timedelta(hours=2) <= tt < start]
                if len(pre) < 12:
                    break
                kt, kb = max(x.high for x in pre), min(x.low for x in pre)
                top, bottom = (kt, kb) if levels == "key" else (max(top, kt), min(bottom, kb))
            top, bottom = top + margin, bottom - margin
            body = abs(c.close - (c.open if c.open is not None else prior[-1].close))
            avg = sum(abs(x.close - (x.open if x.open is not None else x.close)) for x in prior) / lookback
            d = 1 if c.close > top else -1 if c.close < bottom else 0
            if d == 0 or body < push * avg or d * (c.close - (c.open or c.close)) <= 0:
                if d and push > 1 and avg * 1.0 <= body < push * avg and d * (c.close - (c.open or c.close)) > 0:
                    skipped(day, cs, i, c, d, top, bottom, "weak",
                            f"breakout candle too small (body {body / avg:.1f}× normal, needs {push:g}×)")
                continue
            if near_key:          # skip a close just past the 2-hour key level (not clear)
                pre = [x for tt, x in ev if start - timedelta(hours=2) <= tt < start]
                if pre:
                    key = max(x.high for x in pre) if d == 1 else min(x.low for x in pre)
                    if 0 <= d * (c.close - key) < near_key:
                        skipped(day, cs, i, c, d, top, bottom, "near_key",
                                f"closed only {d * (c.close - key):.1f} pts past the 7:30-9:30 "
                                f"{'high' if d == 1 else 'low'} (needs {near_key:g})")
                        continue
            if only and d != only:
                continue
            if vol_x:                 # the breakout candle must trade vol_x times the usual volume
                vs = [x.volume for x in prior if x.volume]
                if not vs or not c.volume or c.volume < vol_x * sum(vs) / len(vs):
                    continue
            if taken and retry_flip_only and d == last_d:
                continue              # already stopped out on this side tonight              # this side switched off (1 = buys only, -1 = sells only)
            if buy_key and (d == 1 or key_sells):   # must close past the pre-open high (buys) / low (sells)
                hrs = 2 if buy_key is True else buy_key
                pre = [x for tt, x in ev if start - timedelta(hours=hrs) <= tt < start]
                if pre:
                    key = max(x.high for x in pre) if d == 1 else min(x.low for x in pre)
                    if d * (c.close - key) <= 0:
                        continue
                    if d == 1:
                        top = max(top, key)
                    else:
                        bottom = min(bottom, key)
            if confirm and (confirm in (True, "close", "far") or confirm == d):   # wait for the next candle to close past the line too
                if i + 1 >= len(cs):
                    continue
                t2, c2 = cs[i + 1]
                # "close": it must also close past the breakout candle's close; "far": past its high (buys) / low (sells)
                need = c.close if confirm == "close" else (c.high if d == 1 else c.low) if confirm == "far" else (top if d == 1 else bottom)
                if d * (c2.close - need) <= 0 or d * (c2.close - (c2.open or c2.close)) <= 0:
                    skipped(day, cs, i, c, d, top, bottom, "confirm", "the next candle did not confirm the breakout")
                    continue
                i, t, c = i + 1, t2, c2
            if stop_mode == "structure":
                stop = (bottom if d == 1 else top) - d * room
            elif stop_mode == "fixed":               # a set number of points (room) from the entry
                stop = c.close - d * room
            elif stop_mode.startswith("last"):      # "last2": the far end of the breakout candle and the one(s) before it
                n = int(stop_mode[4:])
                xs = [x for _, x in cs[max(0, i - n + 1): i + 1]]
                stop = (min(x.low for x in xs) if d == 1 else max(x.high for x in xs)) - d * room
            else:                                   # the breakout candle's far end
                stop = (c.low if d == 1 else c.high) - d * room
            if max_stop and abs(c.close - stop) > max_stop:   # cap the stop distance
                stop = c.close - d * max_stop
            if exits:
                kind, steps = exits
                entry = c.close
                size = abs(entry - stop) if kind == "R" else 1.0
                targets = [entry + d * k * size for k in steps]
                net, out_at = trade_partials(cs, i, d, stop, targets, list(retry_plan if (taken and retry_plan) else plan),
                                             moves or {}, pv)
            else:
                net, out_at = trade(cs, i, d, stop, target_r, pv)
            if taken:
                k = retry_same_size if (retry_same_size is not None and d == last_d) else retry_size
                net = round(net * k, 2)
                if exits and k != 1:
                    trade_partials.fills = [dict(x, profit=round(x["profit"] * k, 2), contracts=x["contracts"] * k)
                                            for x in getattr(trade_partials, "fills", [])]
            last_d = d
            results.append(net)
            mamba.details.append({"day": day, "direction": "long" if d == 1 else "short",
                                  "entry_time": t, "entry": round(c.close, 2),
                                  "stop": round(stop, 2), "exit_time": out_at,
                                  "net": round(net, 2), "top": top, "bottom": bottom,
                                  "start": start, "targets": targets if exits else [],
                                  "fills": list(getattr(trade_partials, "fills", [])) if exits else [],
                                  "candles": cs})
            taken += 1
            if taken >= max_trades or net > 0:
                break             # a win ends the day; a loss allows another try
            busy_until = out_at
    return results


def line(label, nets):
    w = sum(x for x in nets if x > 0)
    l = -sum(x for x in nets if x < 0) or 1
    won = sum(x > 0 for x in nets)
    return (f"{T.money(sum(nets))} ({won}/{len(nets)} won, "
            f"{won / len(nets):.0%}, PF {w / l:.2f})" if nets else "no trades")


if __name__ == "__main__":
    data = T.candles()
    options = []
    for stop_mode, room in (("candle", 0.0), ("structure", 0.0)):
        for target_r in (1.0, 1.5, 2.0):
            options.append((f"stop at {stop_mode}, target {target_r}R", dict(stop_mode=stop_mode, target_r=target_r, room=room)))
    options.append(("stop at candle, 1R, structure 6 candles", dict(stop_mode="candle", target_r=1.0, lookback=6)))
    options.append(("stop at candle, 1R, no push filter", dict(stop_mode="candle", target_r=1.0, push=0.0)))
    print("| Mamba-style option | Nasdaq 30d | gold 30d | Nasdaq 60d | gold 60d |")
    print("|---|---|---|---|---|")
    for label, kw in options:
        cells = [line(label, mamba(m, data, days, **kw)) for days in (30, 60) for m in ("nasdaq", "gold")]
        print(f"| {label} | " + " | ".join(cells) + " |", flush=True)
