"""
select50k_context.py - Market conditions for every Select 50K trading day (Mon-Thu from the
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


if __name__ == "__main__":
    main()
