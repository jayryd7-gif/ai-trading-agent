"""
select50k_context.py - Market conditions for every Nasdaq trading day (and, in gold_main(), every
gold night from Dec 17, saved to paper-trading/gold-context.json) for the Automated Trading Journal.
Nasdaq: every Select 50K trading day (Mon-Thu from the
account's start), saved to paper-trading/select50k-context.json for the Select 50K dashboard.

For each day (traded or not) it keeps, from Yahoo's NQ=F 5-minute candles and ^VIX:
  - gap: the 9:30 open vs the previous session's 4:00 PM close (points)
  - premarket range: the 7:30-9:30 high / low (MAMBA's key levels) and its size
  - first 15 minutes range (9:30-9:45) and the 9:30-11:00 range (points)
  - VIX at the open
  - news: CPI / FOMC / holiday days from paper-trading/news-days.csv
  - no-trade days: the likely reason MAMBA stayed out (no breakout, too small, fakeout...)
  - trade days: MFE / MAE (best and worst point while in the trade, in points) and how far
    price kept going after the exit (by 12:00)

Yahoo's 5-minute data only goes back ~60 days, so each day is saved once it is finished and
never recomputed after that. Prices can differ a little from TradingView's MNQ.

    python agents/select50k_context.py     (the Paper Trading workflow runs it)
"""
import csv
import json
import os
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "agents")]

OUT = os.path.join(ROOT, "paper-trading", "select50k-context.json")
NEWS = os.path.join(ROOT, "paper-trading", "news-days.csv")
LOG_CSV = os.path.join(ROOT, "paper-trading", "mamba.csv")
START_DAY = "2026-12-15"
NY = ZoneInfo("America/New_York")
NEAR_KEY = 10          # MAMBA skips closes under 10 points past the 7:30-9:30 level


def news_days():
    out = {}
    if os.path.exists(NEWS):
        with open(NEWS, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("day"):
                    out[r["day"]] = r.get("event", "").strip()
    return out


def log_trades():
    out = {}
    if os.path.exists(LOG_CSV):
        with open(LOG_CSV, newline="") as f:
            for r in csv.DictReader(f):
                if r["market"] == "nasdaq":
                    out[r["day"]] = r
    return out


def _t(c):
    return datetime.strptime(c.time, "%Y-%m-%d %H:%M")


def day_context(day, candles, trade=None, vix=None, news=""):
    """All the numbers for one day from the 5-minute candles (times are New York)."""
    d = date.fromisoformat(day)
    today = [c for c in candles if _t(c).date() == d]
    if not today:
        return None
    hm = lambda c: _t(c).strftime("%H:%M")
    pre = [c for c in today if "07:30" <= hm(c) < "09:30"]
    open_c = [c for c in today if hm(c) == "09:30"]
    first15 = [c for c in today if "09:30" <= hm(c) < "09:45"]
    window = [c for c in today if "09:30" <= hm(c) < "11:00"]
    if not open_c or not window:
        return None
    prev = [c for c in candles if _t(c).date() < d and hm(c) < "16:00"]
    ctx = {"day": day, "news": news,
           "open": open_c[0].open if open_c[0].open is not None else open_c[0].close,
           "vix": round(vix, 2) if vix else None}
    if prev:
        ctx["gap"] = round(ctx["open"] - prev[-1].close, 2)
    if pre:
        hi, lo = max(c.high for c in pre), min(c.low for c in pre)
        ctx.update(pre_high=hi, pre_low=lo, pre_range=round(hi - lo, 2))
    ctx["first15_range"] = round(max(c.high for c in first15) - min(c.low for c in first15), 2)
    ctx["window_range"] = round(max(c.high for c in window) - min(c.low for c in window), 2)

    if trade:
        side = 1 if trade["direction"] == "long" else -1
        entry = float(trade["entry"])
        et, xt = trade["entry_time"], trade["exit_time"][-5:]
        inside = [c for c in today if et < hm(c) <= xt] or [c for c in today if hm(c) == et]
        best = max((c.high - entry) if side > 0 else (entry - c.low) for c in inside)
        worst = min((c.low - entry) if side > 0 else (entry - c.high) for c in inside)
        after = [c for c in today if xt < hm(c) <= "12:00"]
        ran = max(((c.high - entry) if side > 0 else (entry - c.low) for c in after), default=None)
        ctx.update(traded=True, mfe=round(max(best, 0), 2), mae=round(min(worst, 0), 2),
                   ran_after=round(ran, 2) if ran is not None else None)
    else:
        ctx.update(traded=False, reason=no_trade_reason(ctx, window))
    return ctx


def no_trade_reason(ctx, window):
    """Likely reason MAMBA stayed out (a simple replay of its main filters)."""
    if "pre_high" not in ctx:
        return "No 7:30-9:30 candles to set the key levels"
    hi, lo = ctx["pre_high"], ctx["pre_low"]
    for i, c in enumerate(window):
        for side, past in (("up", c.close - hi), ("down", lo - c.close)):
            if past > 0:
                if past < NEAR_KEY:
                    return (f"Breakout {side} closed only {past:.1f} pts past the 7:30-9:30 "
                            f"{'high' if side == 'up' else 'low'} (needs {NEAR_KEY}+)")
                nxt = window[i + 1] if i + 1 < len(window) else None
                if nxt and ((side == "up" and nxt.close <= hi) or (side == "down" and nxt.close >= lo)):
                    return f"Fakeout: broke {side} at {c.time[-5:]}, next candle closed back inside"
                return (f"Broke {side} at {c.time[-5:]} but the candle was not strong enough / "
                        "other MAMBA filter (check the chart)")
    return "No breakout: price stayed inside the 7:30-9:30 range until 11:00"


def main(now=None):
    now = now or datetime.now(NY)
    try:
        saved = json.load(open(OUT))
    except (OSError, ValueError):
        saved = {}
    trades = log_trades()
    news = news_days()
    days, d = [], date.fromisoformat(START_DAY)
    while d <= now.date():
        finished = d < now.date() or now.strftime("%H:%M") >= "12:05"
        key = d.isoformat()
        if d.weekday() <= 3 and finished:
            old = saved.get(key)
            # (re)do a day that is missing, or that has a trade the saved copy missed
            if not old or (key in trades and not old.get("traded")):
                days.append(key)
            elif old and news.get(key, "") != old.get("news", ""):
                old["news"] = news.get(key, "")
        d += timedelta(days=1)
    if days:
        try:
            from data import SYMBOLS, load_from_yahoo
            candles = load_from_yahoo(SYMBOLS["nasdaq"], "5m", "60d")
            import yfinance as yf
            vix = yf.Ticker("^VIX").history(period="3mo")
            vix_open = {ts.date().isoformat(): float(r["Open"]) for ts, r in vix.iterrows()}
        except Exception as error:      # never fail the workflow over this
            print(f"select50k_context: no market data ({error})")
            candles, vix_open = [], {}
        for key in days:
            try:
                ctx = day_context(key, candles, trades.get(key), vix_open.get(key), news.get(key, ""))
            except Exception as error:
                print(f"select50k_context: {key} failed ({error})")
                ctx = None
            if ctx:
                saved[key] = ctx
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(dict(sorted(saved.items())), f, indent=1)
    print(f"select50k_context: {len(saved)} day(s) saved, {len(days)} checked this run")


# ---------------------------------------------------------------- gold nights (MAMBA GOLD v2)

GOLD_OUT = os.path.join(ROOT, "paper-trading", "gold-context.json")
GOLD_START = "2026-12-17"


def gold_night(day, candles, trade=None, vix=None, news=""):
    """One gold night (keyed by its evening date): 5 PM close → 8 PM open gap, the 6-8 PM range,
    the 8:00-8:15 range, the 8-11 PM entry window, and MFE / MAE until 4 AM for a trade."""
    d = date.fromisoformat(day)
    at = lambda h, m=0, plus=0: datetime(d.year, d.month, d.day, h, m) + timedelta(days=plus)
    span = lambda a, b: [c for c in candles if a <= _t(c) < b]
    window = span(at(20), at(23))
    if not window:
        return None
    pre, first15 = span(at(18), at(20)), span(at(20), at(20, 15))
    before = [c for c in candles if _t(c) < at(17)]
    ctx = {"day": day, "news": news, "open": window[0].open if window[0].open is not None else window[0].close,
           "vix": round(vix, 2) if vix else None}
    if before and _t(before[-1]).date() == d:
        ctx["gap"] = round(ctx["open"] - before[-1].close, 2)
    if pre:
        hi, lo = max(c.high for c in pre), min(c.low for c in pre)
        ctx.update(pre_high=hi, pre_low=lo, pre_range=round(hi - lo, 2))
    if first15:
        ctx["first15_range"] = round(max(c.high for c in first15) - min(c.low for c in first15), 2)
    ctx["window_range"] = round(max(c.high for c in window) - min(c.low for c in window), 2)
    if trade:
        side = 1 if trade["direction"] == "long" else -1
        entry = float(trade["entry"])
        et = datetime.strptime(f"{day} {trade['entry_time']}", "%Y-%m-%d %H:%M")
        xt = datetime.strptime(trade["exit_time"], "%Y-%m-%d %H:%M")
        inside = span(et + timedelta(minutes=5), xt + timedelta(minutes=5)) or span(et, et + timedelta(minutes=5))
        best = max((c.high - entry) if side > 0 else (entry - c.low) for c in inside)
        worst = min((c.low - entry) if side > 0 else (entry - c.high) for c in inside)
        after = span(xt + timedelta(minutes=5), at(4, plus=1))
        ran = max(((c.high - entry) if side > 0 else (entry - c.low) for c in after), default=None)
        ctx.update(traded=True, mfe=round(max(best, 0), 2), mae=round(min(worst, 0), 2),
                   ran_after=round(ran, 2) if ran is not None else None)
    else:
        ctx.update(traded=False, reason=f"No MAMBA setup 8-11 PM (the 8-11 PM range was "
                                        f"{ctx['window_range']:.1f} pts; check the chart)")
    return ctx


def gold_main(now=None):
    now = now or datetime.now(NY).replace(tzinfo=None)
    try:
        saved = json.load(open(GOLD_OUT))
    except (OSError, ValueError):
        saved = {}
    trades = {}
    if os.path.exists(LOG_CSV):
        with open(LOG_CSV, newline="") as f:
            for r in csv.DictReader(f):
                if r["market"] == "gold" and r["day"] >= GOLD_START:
                    trades.setdefault(r["day"], r)       # first trade of the night
    news = news_days()
    days, d = [], date.fromisoformat(GOLD_START)
    while d <= now.date():
        key = d.isoformat()
        finished = now >= datetime(d.year, d.month, d.day, 4, 5) + timedelta(days=1)
        if d.weekday() in (6, 0, 1, 2, 3) and finished:
            old = saved.get(key)
            if not old or (key in trades and not old.get("traded")):
                days.append(key)
        d += timedelta(days=1)
    if days:
        try:
            from data import SYMBOLS, load_from_yahoo
            candles = load_from_yahoo(SYMBOLS["gold"], "5m", "60d")
            import yfinance as yf
            vix = yf.Ticker("^VIX").history(period="3mo")
            vix_open = {ts.date().isoformat(): float(r["Open"]) for ts, r in vix.iterrows()}
        except Exception as error:
            print(f"gold context: no market data ({error})")
            candles, vix_open = [], {}
        for key in days:
            try:
                ctx = gold_night(key, candles, trades.get(key), vix_open.get(key), news.get(key, ""))
            except Exception as error:
                print(f"gold context: {key} failed ({error})")
                ctx = None
            if ctx:
                saved[key] = ctx
    with open(GOLD_OUT, "w") as f:
        json.dump(dict(sorted(saved.items())), f, indent=1)
    print(f"gold context: {len(saved)} night(s) saved, {len(days)} checked this run")


if __name__ == "__main__":
    main()
    gold_main()
