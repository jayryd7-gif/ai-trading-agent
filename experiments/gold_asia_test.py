"""
gold_asia_test.py - Ideas to make MAMBA's gold (Asia session) trade earn more, tested
side by side with the current rules on Yahoo's last ~60 days of 5-minute GC=F candles.

Every idea keeps MAMBA's core: 5-minute chart, a strong candle closing past the recent
structure, 6 micros sold 2 / 2 / 1 at three targets + 1 runner, one win ends the night.
Over-fitting guard: each idea is also shown for the first and second half of the period.

Run: python3 experiments/gold_asia_test.py
"""
import os, sys
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "agents"), os.path.join(ROOT, "experiments")]
import mamba_test as M
import time_test as T
from mamba_log import SETTINGS

BASE = dict(SETTINGS["gold"])
C3 = {1: ("candle", 1), 2: ("candle", 1), 3: ("candle", 1)}

IDEAS = [
    ("Current gold rules (8-10 PM)", {}),
    ("Wait for a 2nd confirming candle", dict(confirm=True)),
    ("Start 7 PM (Tokyo open), 3 hours", dict(open_at=(19, 0), after=180)),
    ("Start 9 PM, 2 hours", dict(open_at=(21, 0))),
    ("8 PM, 3-hour window", dict(after=180)),
    ("8 PM, 1-hour window", dict(after=60)),
    ("Must break the 2-hour pre-open range", dict(levels="both")),
    ("Skip closes just past the pre-open range (<2 pts)", dict(near_key=2)),
    ("Bigger targets 8/16/24 + runner 80", dict(exits=("pts", [8, 16, 24, 80]))),
    ("Bigger targets 10/20/30 + runner 100", dict(exits=("pts", [10, 20, 30, 100]))),
    ("Targets sized to the stop: 1R/2R/3R + runner 6R", dict(exits=("R", [1, 2, 3, 6]))),
    ("Targets 0.75R/1.5R/2.5R + runner 5R", dict(exits=("R", [0.75, 1.5, 2.5, 5]))),
    ("Breakeven after Target 1", dict(moves={1: "entry", 2: ("candle", 1), 3: ("candle", 1)})),
    ("Stop capped at 8 points", dict(max_stop=8)),
    ("Structure of 12 candles (1 hour)", dict(lookback=12)),
    ("Push 1.5x (stronger candle)", dict(push=1.5)),
    ("Second try after a loss", dict(max_trades=2)),
]


def stats(details, days):
    by_day = defaultdict(float)
    for d in details:
        by_day[d["day"]] += d["net"]
    nets = [d["net"] for d in details]
    w = sum(x for x in nets if x > 0); l = -sum(x for x in nets if x < 0)
    run = peak = dd = 0.0
    for day in sorted(by_day):
        run += by_day[day]; peak = max(peak, run); dd = max(dd, peak - run)
    return {"net": sum(nets), "n": len(nets), "won": sum(x > 0 for x in nets),
            "pf": w / l if l else float("inf"), "dd": dd,
            "worst": min(by_day.values()) if by_day else 0, "best": max(by_day.values()) if by_day else 0,
            "by_day": by_day}


def run(kw, days, data):
    cfg = dict(BASE, **kw)
    M.mamba("gold", data, days, **cfg)
    return list(M.mamba.details)


if __name__ == "__main__":
    data = T.candles()
    rows = []
    for label, kw in IDEAS:
        d60 = run(kw, 60, data); d30 = [d for d in d60 if d["day"] >= (max(x["day"] for x in d60) if d60 else None)] if False else run(kw, 30, data)
        s60, s30 = stats(d60, 60), stats(d30, 30)
        days = sorted(s60["by_day"])
        half = days[len(days) // 2] if days else None
        h1 = sum(v for k, v in s60["by_day"].items() if k < half) if half else 0
        h2 = sum(v for k, v in s60["by_day"].items() if k >= half) if half else 0
        rows.append((label, s30, s60, h1, h2))
        print(f"| {label} | ${s30['net']:,.0f} ({s30['won']}/{s30['n']}) | ${s60['net']:,.0f} ({s60['won']}/{s60['n']}, PF {s60['pf']:.2f}) "
              f"| ${h1:,.0f} / ${h2:,.0f} | -${s60['dd']:,.0f} | ${s60['worst']:,.0f} | ${s60['best']:,.0f} |", flush=True)
