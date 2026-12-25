"""
crash_lab.py - runs the Nasdaq and gold scripts through harder markets than the last 60 days, to see what breaks first.

The 60-day replay only knows one kind of market. This bends those same days: bigger swings (sized from what 2008, 2020 and 2022
really looked like), quiet markets, days with no trends, prices that jump past the stop, and bad days that arrive in a row.
Plain math, no AI. IT CHANGES NOTHING: no script, alert or account.

Run: python agents/crash_lab.py      (.github/workflows/overnight-researcher.yml runs it every night)
Saved in paper-trading/crash.json; My OS shows it (Trading page, Crash lab).
"""
import json
import random
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "agents"), str(ROOT / "experiments"), str(ROOT / "myos-web")]

import numpy as np

import panels as P
import researcher as R
from data import Candle

FILE = ROOT / "paper-trading" / "crash.json"
OPEN = {"nasdaq": (9, 30), "gold": (20, 0)}
JUMP = {"nasdaq": [10, 30], "gold": [2, 6]}          # points a stop fills past its price
PAST = {"nasdaq": ("^NDX", [("The 2008 crash", "2008-09-15", "2008-12-01"), ("The 2020 crash", "2020-02-24", "2020-04-10"), ("The 2022 slide", "2022-04-01", "2022-07-01")]),
        "gold": ("GC=F", [("The 2008 crash", "2008-09-15", "2008-12-01"), ("Gold's 2013 crash", "2013-04-10", "2013-07-01"), ("The 2020 crash", "2020-02-24", "2020-04-10")])}
SHUFFLES = 12


def swings(mk):
    """How many times bigger a normal day's swing was back then than over the last 60 days (daily high to low, in percent)."""
    import yfinance as yf
    sym, times = PAST[mk]
    h = yf.Ticker(sym).history(start="2008-01-01", interval="1d")
    size = (h["High"] - h["Low"]) / h["Close"] * 100
    size = size[size > 0]
    now = float(size.iloc[-42:].median())
    return round(now, 2), [(n, round(float(size.loc[a:b].median()) / now, 2)) for n, a, b in times]


def sessions(mkt):
    """Each script day's own candles, from 3 hours before the open to 8 hours after."""
    out = {}
    for t, c in mkt.line:
        for d in (t.date(), t.date() - timedelta(days=1)):
            s = datetime(d.year, d.month, d.day, *OPEN[mkt.mk])
            if d in mkt.dayset and s - timedelta(hours=3) <= t <= s + timedelta(hours=8):
                out.setdefault(d, []).append((t, c))
    return out


def bend(ses, k=1.0, rng=None):
    """The same days with every move k times as big. With rng: each candle's direction is a coin flip, so nothing trends."""
    out = []
    for d, cs in ses.items():
        px = prev = cs[0][1].open if cs[0][1].open is not None else cs[0][1].close
        for t, c in cs:
            o = c.open if c.open is not None else prev
            f = k * (rng.choice((-1, 1)) if rng else 1)
            a, b, e, g = (px + f * (x - prev) for x in (o, c.high, c.low, c.close))
            out.append((t, Candle(time=t.strftime("%Y-%m-%d %H:%M"), open=a, high=max(b, e), low=min(b, e), close=g)))
            px, prev = g, c.close
    return sorted(out, key=lambda x: x[0])


def play(mkt, line, cfg):
    old, mkt.line = mkt.line, line
    try:
        mkt.run(cfg)
        return [t for t in mkt.M.mamba.details if t["day"] in mkt.dayset]
    finally:
        mkt.line = old


def score(mkt, ts, slip=None, jump=0.0):
    """What a set of trades would have meant for a Select 50K account."""
    pv, slip, per = P.POINT_VALUE[mkt.mk], R.SLIP[mkt.mk] if slip is None else slip, {}
    for t in ts:
        cost = 2 * slip * R.SIZE + sum(f["contracts"] for f in t["fills"] if f["what"] == "Stop") * jump * pv
        per[t["day"]] = per.get(t["day"], 0) + t["net"] - cost
    days = [(d.isoformat(), round(per.get(d, 0), 2)) for d in mkt.days]
    run = top = dip = streak = worst = 0
    for _, n in days:
        run += n
        top = max(top, run)
        dip = max(dip, top - run)
        streak = streak + 1 if n < 0 else 0 if n > 0 else streak
        worst = max(worst, streak)
    p, b = R.sim(mkt.days, {d: [per.get(d, 0)] for d in mkt.days})
    risk = [abs(t["entry"] - t["stop"]) * pv * R.SIZE for t in ts]
    return {"net": round(run), "n": len(ts), "won": round(sum(n > 0 for _, n in days) / max(sum(bool(n) for _, n in days), 1) * 100), "dip": round(dip), "day": round(min(n for _, n in days)),
            "streak": worst, "pass": p, "lost": b, "risk": round(mean(risk)) if risk else 0, "maxrisk": round(max(risk)) if risk else 0}


def blend(xs):
    return {k: round(mean(x[k] for x in xs), 1 if k in ("pass", "lost", "streak") else None) for k in xs[0]}


def streaks(mkt, ts, rng):
    """Losing days in a row over the next 3 months, if the replay's days came in random order, and how many it takes to lose an account."""
    per = {}
    for t in ts:
        per[t["day"]] = per.get(t["day"], 0) + t["net"] - 2 * R.SLIP[mkt.mk] * R.SIZE
    traded = [v for v in per.values()]
    share, n = len(traded) / len(mkt.days), round(13 * len(P.WINDOWS[mkt.mk]["days"]))
    seen = []
    for _ in range(4000):
        cur = best = 0
        for _ in range(round(n * share)):
            cur = cur + 1 if rng.choice(traded) < 0 else 0
            best = max(best, cur)
        seen.append(best)
    c = Counter(seen)
    losses = sorted(v for v in traded if v < 0)
    room, typical = P.ACCT50["dd"] - P.ACCT50["buffer"], median(losses)
    return {"odds": {str(k): round(sum(v for s, v in c.items() if s >= k) / 40) for k in range(2, 9)}, "typical": round(-typical), "kill": int(-(-room // -typical)), "room": room,
            "bad": int(-(-room // -losses[len(losses) // 5]))}


def market(mk, now):
    M, L, _, load = P._engine()
    mkt = R.Market(mk, M, load(P.LAB_YAHOO[mk], "5m", "60d"), now)
    mkt.dayset = set(mkt.days)
    cfg, ses, rng = R.base_settings(L, mk), None, random.Random(11)
    ses = sessions(mkt)
    base = play(mkt, bend(ses), cfg)
    typical, times = swings(mk)
    out = {"days": len(mkt.days), "swing": typical, "rows": []}
    add = lambda name, what, s, kind: out["rows"].append(dict(s, name=name, what=what, kind=kind))
    add("The last 60 days", "What the replay shows, after slippage", score(mkt, base), "base")
    for n, k in times:
        add(n, f"Swings {k:g}x today's size", score(mkt, play(mkt, bend(ses, k), cfg)), "past")
    add("A sleepy market", "Swings half of today's size", score(mkt, play(mkt, bend(ses, .5), cfg)), "market")
    add("No trends at all", "Same swings, but each candle's direction is a coin flip", blend([score(mkt, play(mkt, bend(ses, 1, rng), cfg)) for _ in range(SHUFFLES)]), "market")
    add("Slippage triples", f"${R.SLIP[mk] * 3:g} a contract each way", score(mkt, base, slip=R.SLIP[mk] * 3), "fills")
    for j in JUMP[mk]:
        add(f"Stops fill {j} points late", "The price jumps past every stop", score(mkt, base, jump=j), "fills")
    worst = max(times, key=lambda x: x[1])
    add("Everything at once", f"{worst[0].replace('The ', 'the ')} swings, and every stop {JUMP[mk][0]} points late", score(mkt, play(mkt, bend(ses, worst[1]), cfg), jump=JUMP[mk][0]), "fills")
    out["streak"] = streaks(mkt, base, rng)
    # where does it tip over? the smallest change that turns the 60 days into a loss
    ok = lambda s: s["net"] > 0
    out["tip"] = {"slip": next((x for x in np.arange(R.SLIP[mk], 60, .5) if not ok(score(mkt, base, slip=float(x)))), None),
                  "jump": next((float(x) for x in np.arange(0, 200, 1 if mk == "nasdaq" else .5) if not ok(score(mkt, base, jump=float(x)))), None)}
    out["tip"]["slip"] = float(out["tip"]["slip"]) if out["tip"]["slip"] is not None else None
    return out


def main():
    now = datetime.now(P.NY)
    old = json.loads(FILE.read_text()) if FILE.exists() else {}
    out = {"at": now.isoformat(timespec="seconds"), "markets": {}}
    for mk in ("nasdaq", "gold"):
        try:
            out["markets"][mk] = market(mk, now)
        except Exception as e:
            print("crash lab", mk, type(e).__name__, str(e)[:160])
            if mk in old.get("markets", {}):
                out["markets"][mk] = old["markets"][mk]
            continue
        for r in out["markets"][mk]["rows"]:
            print(f'{mk:7}{r["name"]:26}{r["net"]:>8,}  won {r["won"]}%  trades {r["n"]}  dip {r["dip"]:,}  worst day {r["day"]:,}  risk {r["risk"]}/{r["maxrisk"]}  passed {r["pass"]} lost {r["lost"]}  | {r["what"]}')
        print("   streaks", out["markets"][mk]["streak"], "tips at", out["markets"][mk]["tip"])
    if out["markets"]:
        FILE.write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
