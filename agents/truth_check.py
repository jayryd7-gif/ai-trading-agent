"""
truth_check.py - replays the scripts' trades minute by minute to see how far the 5-minute replays can be trusted.

The what-ifs, the size map and the overnight researcher all replay 5-minute candles. A 5-minute candle hides the order things
happened in, and those replays fill a stop at its exact price even when the price had already gone past it. This does the same
trades on 1-minute prices, with the stop moved only when the script would really move it (at the close of the 5-minute candle
that touched a target) and filled at the worse price when the price jumped over it.

It also saves each session's 1-minute prices for good (paper-trading/minute/), because Yahoo deletes them after about 30 days,
and tests other chart sizes (1 and 10 minutes) next to the scripts. IT CHANGES NOTHING: no script, alert or account.

Run: python agents/truth_check.py      (.github/workflows/overnight-researcher.yml runs it every night)
Saved in paper-trading/truth.json; My OS shows it (Trading page, Truth check).
"""
import csv
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "agents"), str(ROOT / "experiments"), str(ROOT / "myos-web")]

import panels as P
import researcher as R
from data import Candle

DIR = ROOT / "paper-trading" / "minute"
FILE = ROOT / "paper-trading" / "truth.json"
OPEN = {"nasdaq": (9, 30), "gold": (20, 0)}
BEFORE, HOURS = 150, 8            # minutes kept before the open, hours after it
FULL = 400                        # fewer 1-minute candles than this after the open: too many holes to trust
FEE = .5


def start_of(mk, d):
    return datetime(d.year, d.month, d.day, *OPEN[mk])


def download(mk, now, back):
    """{New York minute: (open, high, low, close)}; Yahoo gives 1-minute prices 7 days at a time, about 29 days back."""
    import yfinance as yf
    out, end = {}, now.date() + timedelta(days=1)
    for i in range(back):
        b = end - timedelta(days=7 * i)
        a = max(b - timedelta(days=7), now.date() - timedelta(days=28))
        if a >= b:
            break
        try:
            h = yf.Ticker(P.LAB_YAHOO[mk]).history(interval="1m", start=a.isoformat(), end=b.isoformat())
        except Exception as e:
            print("1-minute prices", mk, a, type(e).__name__)
            continue
        for t, r in h.iterrows():
            out[t.tz_convert("America/New_York").replace(tzinfo=None)] = tuple(round(float(r[k]), 2) for k in ("Open", "High", "Low", "Close"))
    return out


def path(mk, d):
    return DIR / f"{d.isoformat()}-{mk}.csv"


def keep(mk, days, px):
    """Saves finished sessions that aren't saved yet: minutes from the open, then prices."""
    n = 0
    for d in days:
        s = start_of(mk, d)
        rows = [(int((t - s).total_seconds() // 60), *px[t]) for t in sorted(px) if s - timedelta(minutes=BEFORE) <= t <= s + timedelta(hours=HOURS)]
        if path(mk, d).exists() or sum(r[0] >= 0 for r in rows) < FULL:
            continue
        DIR.mkdir(parents=True, exist_ok=True)
        with open(path(mk, d), "w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([("minute", "open", "high", "low", "close"), *((r[0], *(f"{x:g}" if x < 1e5 else x for x in r[1:])) for r in rows)])
        n += 1
    return n


def minutes(mk, d):
    s = start_of(mk, d)
    with open(path(mk, d)) as f:
        return [(s + timedelta(minutes=int(r["minute"])), *(float(r[k]) for k in ("open", "high", "low", "close"))) for r in csv.DictReader(f)]


def play(t, bars, plan, moves, pv, every=5):
    """One trade minute by minute. The stop moves when a candle of `every` minutes that touched a target closes, as in the script.
    -> (result, fills, dollars lost because the price had jumped past a stop, minutes that touched both stop and target)"""
    d, entry, stop, targets = 1 if t["direction"] == "long" else -1, t["entry"], t["stop"], t["targets"]
    left, bank, hit, moved, jump, both, fills = sum(plan), 0.0, 0, 0, 0.0, 0, []
    slot = lambda x: x.replace(minute=x.minute - x.minute % every)
    first, lo, hi, px = t["entry_time"] + timedelta(minutes=5), None, None, entry
    cur = None

    def close():
        """The candle just closed: move the stop the way the script does (only ever tighter)."""
        nonlocal stop, moved
        if hit > moved and lo is not None:
            rule = moves.get(hit)
            new = (entry if rule == "entry" else entry - d * rule[1] if isinstance(rule, tuple) and rule[0] == "below" else
                   (lo if d == 1 else hi) - d * rule[1] if isinstance(rule, tuple) else targets[rule - 1] if rule else stop)
            if d * (new - stop) > 0:
                stop = new
            moved = hit
    for m, o, h, l, c in bars:
        if m < first:
            continue
        if m > t["start"] + timedelta(hours=HOURS):
            break
        if slot(m) != cur:
            close()
            cur, lo, hi = slot(m), l, h
        lo, hi = min(lo, l), max(hi, h)
        far, near = (l, h) if d == 1 else (h, l)
        stopped, reached = d * (far - stop) <= 0, hit < len(targets) and d * (near - targets[hit]) >= 0
        if stopped:
            both += bool(reached)
            px = o if d * (o - stop) < 0 else stop              # already past the stop when the minute opened: the worse price
            bank += d * (px - entry) * pv * left
            jump += d * (stop - px) * pv * left
            fills.append(("Stop", left, round(d * (px - entry) * pv * left)))
            return bank - FEE * sum(plan), fills, jump, both
        while hit < len(targets) and d * (near - targets[hit]) >= 0:
            bank += d * (targets[hit] - entry) * pv * plan[hit]
            left -= plan[hit]
            fills.append((f"T{hit + 1}" if hit < 3 else "Runner", plan[hit], round(d * (targets[hit] - entry) * pv * plan[hit])))
            hit += 1
        if not left:
            return bank - FEE * sum(plan), fills, jump, both
        px = c
    bank += d * (px - entry) * pv * left
    fills.append(("Close", left, round(d * (px - entry) * pv * left)))
    return bank - FEE * sum(plan), fills, jump, both


def trades(mkt, cfg):
    mkt.run(cfg)
    ok = set(mkt.days)
    return [t for t in mkt.M.mamba.details if t["day"] in ok]


def compare(mkt, cfg, days, bars, every=5):
    """The same trades both ways. -> rows of (day, 5-minute result, 1-minute result, jump cost, unclear minutes, fills)"""
    pv, plan, out, seen = P.POINT_VALUE[mkt.mk], list(cfg.get("plan", (2, 2, 2))), [], {}
    for t in trades(mkt, cfg):
        if t["day"] not in days:
            continue
        n, fills, jump, both = play(t, bars[t["day"]], plan, cfg.get("moves") or {}, pv, every)
        seen[t["day"]] = seen.get(t["day"], 0) + 1
        out.append({"day": t["day"].isoformat(), "try": seen[t["day"]], "side": t["direction"], "time": f'{t["entry_time"]:%H:%M}', "five": round(t["net"]), "one": round(n), "jump": round(jump),
                    "both": both, "f5": [(x["what"], x["contracts"], round(x["profit"])) for x in t["fills"]], "f1": fills})
    return out


def candles(bars, size):
    """1-minute prices as candles of `size` minutes for the replay engine."""
    out = {}
    for m, o, h, l, c in bars:
        k = m.replace(minute=m.minute - m.minute % size)
        x = out.setdefault(k, [o, h, l, c])
        x[1], x[2], x[3] = max(x[1], h), min(x[2], l), c
    return [Candle(time=k.strftime("%Y-%m-%d %H:%M"), open=v[0], high=v[1], low=v[2], close=v[3]) for k, v in sorted(out.items())]


def chart_size(mkt, cfg, days, bars, size):
    """The script's rules on another chart size: the range still covers the same 30 minutes, everything else is unchanged."""
    line = mkt.M.R.timeline(candles([b for d in days for b in bars[d]], size))
    old = mkt.line
    mkt.line = line
    try:
        c = dict(cfg, lookback=max(round(cfg["lookback"] * 5 / size), 2))
        res = [t for t in trades(mkt, c) if t["day"] in days]
    finally:
        mkt.line = old
    return res


def total(nets, mk, trades_n):
    """Dollars after slippage."""
    return round(sum(nets) - trades_n * 2 * R.SLIP[mk] * R.SIZE)


def sizes(mkt, cfg, days, bars, rows=None):
    """Other chart sizes on the same days, after slippage. With rows: played minute by minute. Without: 60 days of 5-minute prices, so no 1-minute tests."""
    mk, pv, plan, out = mkt.mk, P.POINT_VALUE[mkt.mk], list(cfg["plan"]), []

    def add(name, nets, risk):
        out.append({"name": name, "net": total(nets, mk, len(nets)), "n": len(nets), "won": sum(x > 12 * R.SLIP[mk] for x in nets), "worst": round(min(nets)) if nets else 0,
                    "risk": round(sum(risk) / len(risk)) if risk else 0})
    base = [t for t in trades(mkt, cfg) if t["day"] in days]
    risk = lambda ts: [abs(t["entry"] - t["stop"]) * pv * sum(plan) for t in ts]
    add("Your script (5-minute chart)", [r["one"] for r in rows] if rows else [play(t, bars[t["day"]], plan, cfg["moves"], pv)[0] for t in base], risk(base))
    if rows:
        add("5-minute entries, stops moved on 1-minute candles", [play(t, bars[t["day"]], plan, cfg["moves"], pv, 1)[0] for t in base], risk(base))
        one = chart_size(mkt, cfg, days, bars, 1)
        # a 1-minute trade starts at the close of its own 1-minute candle, so shift the clock play() uses
        add("Everything on the 1-minute chart", [play(dict(t, entry_time=t["entry_time"] - timedelta(minutes=4)), bars[t["day"]], plan, cfg["moves"], pv, 1)[0] for t in one], risk(one))
    ten = chart_size(mkt, cfg, days, bars, 10)
    add("Everything on the 10-minute chart", [play(dict(t, entry_time=t["entry_time"] + timedelta(minutes=5)), bars[t["day"]], plan, cfg["moves"], pv, 10)[0] for t in ten], risk(ten))
    # 10-minute agreement: the last finished 10-minute candle must point the same way
    agree = []
    for t in base:
        at = t["entry_time"] + timedelta(minutes=5)
        done = [c for c in candles(bars[t["day"]], 10) if datetime.strptime(c.time, "%Y-%m-%d %H:%M") + timedelta(minutes=10) <= at]
        if done and (done[-1].close - done[-1].open) * (1 if t["direction"] == "long" else -1) > 0:
            agree.append(t)
    add("Your script, only when the 10-minute candle agrees", [play(t, bars[t["day"]], plan, cfg["moves"], pv)[0] for t in agree], risk(agree))
    return out


def market(mk, now, back):
    M, L, _, load = P._engine()
    mkt = R.Market(mk, M, load(P.LAB_YAHOO[mk], "5m", "60d"), now)
    base = R.base_settings(L, mk)
    added = keep(mk, mkt.days, download(mk, now, back))
    days = {d for d in mkt.days if path(mk, d).exists()}
    bars = {d: minutes(mk, d) for d in days}
    rows = compare(mkt, base, days, bars)
    out = {"days": len(days), "from": min(days).isoformat() if days else None, "to": max(days).isoformat() if days else None, "trades": rows, "added": added,
           "sizes": sizes(mkt, base, days, bars, rows) if days else [], "ideas": []}
    five = {}
    for t, c in mkt.line:                      # the full 60 days, on 5-minute prices
        for d in (t.date(), t.date() - timedelta(days=1)):
            if start_of(mk, d) - timedelta(minutes=BEFORE) <= t <= start_of(mk, d) + timedelta(hours=HOURS):
                five.setdefault(d, []).append((t, c.open if c.open is not None else c.close, c.high, c.low, c.close))
    long = {d for d in mkt.days if d in five}
    out.update(long=len(long), sizes60=sizes(mkt, base, long, five))
    try:                                       # the researcher's ideas on trial: does their lead survive the finer look?
        m = R.menu(mk, base)
        for t in json.loads(R.FILE.read_text())["markets"][mk]["trials"]:
            if t["status"] in ("running", "passed"):
                r = compare(mkt, R.settings(base, m, t["idea"]), days, bars)
                out["ideas"].append({"words": t["words"], "status": t["status"], "five": sum(x["five"] for x in r), "one": sum(x["one"] for x in r), "n": len(r)})
    except Exception as e:
        print("ideas on trial", mk, type(e).__name__, str(e)[:120])
    return out


def main():
    now = datetime.now(P.NY)
    old = json.loads(FILE.read_text()) if FILE.exists() else {}
    out = {"at": now.isoformat(timespec="seconds"), "markets": {}}
    for mk in ("nasdaq", "gold"):
        have = sorted(DIR.glob(f"*-{mk}.csv"))
        recent = have and (now.date() - date.fromisoformat(have[-1].name[:10])).days <= 5
        try:
            r = market(mk, now, 1 if recent else 4)
        except Exception as e:                  # keep yesterday's page rather than lose it
            print("truth check", mk, type(e).__name__, str(e)[:160])
            if mk in old.get("markets", {}):
                out["markets"][mk] = old["markets"][mk]
            continue
        # trades older than the 60 days of 5-minute prices stay on record
        first = (now.date() - timedelta(days=59)).isoformat()
        past = [t for t in old.get("markets", {}).get(mk, {}).get("trades", []) if t["day"] < first]
        r["trades"] = past + r["trades"]
        out["markets"][mk] = r
        f, o = sum(t["five"] for t in r["trades"]), sum(t["one"] for t in r["trades"])
        print(mk, f'{r["days"]} days, {len(r["trades"])} trades | 5-minute {f:+,} | 1-minute {o:+,} | jumped stops {sum(t["jump"] for t in r["trades"]):,} | unclear minutes {sum(t["both"] for t in r["trades"])}')
    if out["markets"]:
        FILE.write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
