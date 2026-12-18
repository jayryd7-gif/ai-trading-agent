"""
select50k_analytics.py - Extra tracking, ratios and charts for the Select 50K dashboard
(used by agents/select50k_dashboard.py).

  Execution     slippage, signal-to-fill delay, rejected / missed orders
                (paper-trading/select50k-fills.csv, one row per order leg; ask Claude to fill it
                from TradersPost Signals + Tradovate after a trade)
  Trade quality MFE / MAE, R-multiple, target hit rates, time in trade, entry time
  Conditions    gap, 7:30-9:30 and 9:30-9:45 ranges, VIX, news days, no-trade reasons
                (paper-trading/select50k-context.json from agents/select50k_context.py)
  Eval          days-to-pass projection, consistency headroom, chance to pass / blow
                (simulation from this account's days plus MAMBA's log since October)
  Charts        R-multiples, profit by entry time, profit by weekday, MFE vs result,
                drawdown room, log vs real equity, rolling 10-trade stats
"""
import csv
import json
import math
import os
import random
from datetime import date, datetime, timedelta
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILLS = os.path.join(ROOT, "paper-trading", "select50k-fills.csv")
CONTEXT = os.path.join(ROOT, "paper-trading", "select50k-context.json")
LOG_CSV = os.path.join(ROOT, "paper-trading", "mamba.csv")
NEWS = os.path.join(ROOT, "paper-trading", "news-days.csv")

PT = 2.0          # $ per point per MNQ micro
SIZE = 6          # micros per trade
STOP_CAP = 60     # the live script's largest stop (points)
PRIOR_FROM = "2026-10-19"     # fallback: MAMBA's log used as the "backtest" sample
PRIOR_SCRIPT = "MAMBA NQ - Tradeify 50K Growth (automated)"   # same rules as the Select script
HOLIDAYS = {"2026-11-26", "2026-12-24", "2026-12-31", "2027-01-18", "2027-02-15"}

BLUE, ORANGE, AQUA, RED, GREEN = "#2a78d6", "#eb6834", "#1baf7a", "#d64545", "#1baf7a"
PINK, PURPLE = "#d6336c", "#7b61d1"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1"
CHART_FILES = {
    "r": "reports/charts/select50k-r-multiples.svg",
    "time": "reports/charts/select50k-entry-time.svg",
    "weekday": "reports/charts/select50k-weekday.svg",
    "mfe": "reports/charts/select50k-mfe.svg",
    "room": "reports/charts/select50k-room.svg",
    "equity": "reports/charts/select50k-log-vs-real.svg",
    "rolling": "reports/charts/select50k-rolling.svg",
}

# Market settings: the journal runs every section once for Nasdaq and once for gold (configure()).
NASDAQ = {
    "key": "nasdaq", "title": "Nasdaq (MNQ)", "pt": 2.0, "size": 6, "stop_cap": 60,
    "fills": "select50k-fills.csv", "context": "select50k-context.json", "chart_prefix": "select50k",
    "weekdays": [(0, "Mon"), (1, "Tue"), (2, "Wed"), (3, "Thu")], "days_label": "Mon-Thu",
    "cutoff": "11:00", "first_day": "first day Tue Dec 15",
    "buckets": [("9:30", "09:30", "09:45"), ("9:45", "09:45", "10:00"), ("10:00", "10:00", "10:15"),
                ("10:15", "10:15", "10:30"), ("10:30", "10:30", "10:45"), ("10:45", "10:45", "11:00")],
    "bucket_sub": "each 15-minute window of the 9:30-11:00 entry window",
    "weekday_sub": "Paper account only · backtest (Oct 19-Dec 11): Mon +$1,619, Tue +$4,112, Wed −$336, Thu +$3,102",
    "weekday_note": "Fridays are not traded. Compare with the backtest line above to see if Tuesday stays the strongest.",
    "targets": ("+30", "+60", "+90"), "cap_note": "the 60-point stop cap",
    "after_label": "by 12:00", "prior_json": None, "prior_script": PRIOR_SCRIPT, "prior_sym": "MNQ",
    "log_market": "nasdaq",
    "ctx_head": "| Day | Result | Gap | 7:30-9:30 range | 9:30-9:45 range | VIX | News | Why no trade (likely) |",
    "ctx_cols": [("gap", "{:+.0f} pts"), ("pre_range", "{:.0f} pts"), ("first15_range", "{:.0f} pts")],
    "ctx_note": "From Yahoo NQ=F (can differ a little from MNQ) and ^VIX, saved daily by agents/select50k_context.py",
}
GOLD = dict(NASDAQ, **{
    "key": "gold", "title": "Gold (MGC)", "pt": 10.0, "stop_cap": 10 ** 9,
    "fills": "gold-fills.csv", "context": "gold-context.json", "chart_prefix": "gold",
    "weekdays": [(6, "Sun"), (0, "Mon"), (1, "Tue"), (2, "Wed"), (3, "Thu")], "days_label": "Sun-Thu nights",
    "cutoff": "23:00", "first_day": "first night Thu Dec 17",
    "buckets": [("8:00", "20:00", "20:30"), ("8:30", "20:30", "21:00"), ("9:00", "21:00", "21:30"),
                ("9:30", "21:30", "22:00"), ("10:00", "22:00", "22:30"), ("10:30", "22:30", "23:00")],
    "bucket_sub": "each 30-minute window of the 8:00-11:00 PM entry window",
    "weekday_sub": "Paper account only · by the night the trade started (Sunday-Thursday nights)",
    "weekday_note": "Friday and Saturday nights are not traded. The 60-day test was strongest on Tuesday and Wednesday nights.",
    "targets": ("+6", "+12", "+18"), "cap_note": "the breakeven stop after Target 1",
    "after_label": "by 4:00 AM", "prior_json": "paper-trading/gold-backtest-days.json", "log_market": "gold",
    "ctx_head": "| Night | Result | 5 PM-8 PM gap | 6-8 PM range | 8:00-8:15 range | VIX | News | Why no trade (likely) |",
    "ctx_note": "From Yahoo GC=F (can differ a little from MGC) and ^VIX, saved daily by agents/select50k_context.py",
    "prior_warn": ("⚠️ The gold backtest sample is the Python test on Yahoo gold prices, which made about 1.5-3x "
                   "more than TradingView's backtest on real MGC prices (+$2,270 to +$5,133 over the same weeks). "
                   "Read these chances as too optimistic until gold has its own paper nights."),
})
CFG = NASDAQ


def configure(cfg):
    """Switch every section and chart to one market (NASDAQ or GOLD)."""
    global CFG, PT, SIZE, STOP_CAP, FILLS, CONTEXT, CHART_FILES
    CFG, PT, SIZE, STOP_CAP = cfg, cfg["pt"], cfg["size"], cfg["stop_cap"]
    FILLS = os.path.join(ROOT, "paper-trading", cfg["fills"])
    CONTEXT = os.path.join(ROOT, "paper-trading", cfg["context"])
    pre = "reports/charts/" + cfg["chart_prefix"]
    CHART_FILES = {"r": pre + "-r-multiples.svg", "time": pre + "-entry-time.svg",
                   "weekday": pre + "-weekday.svg", "mfe": pre + "-mfe.svg", "room": pre + "-room.svg",
                   "equity": pre + "-log-vs-real.svg", "rolling": pre + "-rolling.svg"}


def money(v, sign=True):
    v = round(v)
    s = f"${abs(v):,}"
    return (("+" if v > 0 else "−" if v < 0 else "") if sign else ("−" if v < 0 else "")) + s


# ------------------------------------------------------------------ loading

def load_fills():
    rows = []
    if os.path.exists(FILLS):
        with open(FILLS, newline="") as f:
            rows = [r for r in csv.DictReader(f) if r.get("day")]
    return rows


def load_context():
    try:
        return json.load(open(CONTEXT))
    except (OSError, ValueError):
        return {}


def load_news():
    out = {}
    if os.path.exists(NEWS):
        with open(NEWS, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("day"):
                    out[r["day"]] = r.get("event", "").strip()
    return out


def eval_days(start, today=None):
    """Trading days (Mon-Thu for Nasdaq, Sun-Thu nights for gold) from the start up to today."""
    today = today or date.today()
    out, d = [], date.fromisoformat(start)
    allowed = {i for i, _ in CFG["weekdays"]}
    while d <= today:
        if d.weekday() in allowed:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def prior_days(start_day):
    """The backtest sample: one result per Mon-Thu eval day ($0 = no trade).
    Uses TradingView's Strategy Tester trades of the MAMBA 50K script (same entry, targets and
    60-point stop cap as the Select script) saved in tradingview/script-trades/, else MAMBA's log."""
    if CFG["prior_json"]:
        try:
            d = json.load(open(os.path.join(ROOT, CFG["prior_json"])))
            lo, hi = d["period"]
            days = [x for x in eval_days(lo, date.fromisoformat(min(hi, start_day))) if x < start_day]
            return [float(d["days"].get(x, 0.0)) for x in days], d.get("name", "backtest")
        except (OSError, ValueError, KeyError):
            return [], "no backtest"
    folder = os.path.join(ROOT, "tradingview", "script-trades")
    files = sorted(f for f in os.listdir(folder) if f.endswith(".json")) if os.path.isdir(folder) else []
    for name in reversed(files):
        try:
            d = json.load(open(os.path.join(folder, name)))
            trades = d[CFG["prior_sym"]][CFG["prior_script"]]["trades"]
            lo, hi = d["period"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        by_day = {}
        for t in trades:
            day = t[0][:10]
            if date.fromisoformat(day).weekday() <= 3 and day < start_day:
                by_day[day] = by_day.get(day, 0.0) + float(t[4])
        days = [x for x in eval_days(max(lo, "2026-10-19"), date.fromisoformat(hi)) if x not in HOLIDAYS]
        return [by_day.get(x, 0.0) for x in days], f"TradingView backtest {days[0][5:]} to {days[-1][5:]}"
    trades, last = {}, None
    if os.path.exists(LOG_CSV):
        with open(LOG_CSV, newline="") as f:
            for r in csv.DictReader(f):
                if r["market"] == CFG["log_market"] and PRIOR_FROM <= r["day"] < start_day \
                        and date.fromisoformat(r["day"]).weekday() <= 3:
                    trades[r["day"]] = trades.get(r["day"], 0.0) + float(r["net"])
                    last = max(last or r["day"], r["day"])
    if not last:
        return [], "no backtest"
    days = [x for x in eval_days(PRIOR_FROM, date.fromisoformat(last)) if x not in HOLIDAYS]
    return [trades.get(x, 0.0) for x in days], "MAMBA log"


# ------------------------------------------------------------------ per-trade numbers

def enrich(trades, context, fills):
    """Adds risk, R, target hits, minutes, MFE / MAE and execution numbers to each trade."""
    by_day = {}
    for f in fills:
        by_day.setdefault(f["day"], []).append(f)
    for t in trades:
        use_real_fills(t, by_day.get(t["day"], []))
        # the live script caps the stop at 60 points, so 1R is at most 60 points
        risk_pts = min(abs(t["entry"] - t["stop"]), STOP_CAP) if t["entry"] else 0
        t["risk_pts"] = risk_pts
        t["risk_usd"] = risk_pts * PT * SIZE
        t["r"] = t["net"] / t["risk_usd"] if t["risk_usd"] else None
        names = [f["what"] for f in t["fills"]]
        t["hits"] = {k: (k in names) for k in ("T1", "T2", "T3", "Runner")}
        t["runner_pnl"] = sum(f["profit"] for f in t["fills"] if f["what"] in ("Runner",)) or 0.0
        t["minutes"] = None
        if t["entry_time"] and t["exit"]:
            a = datetime.strptime(t["entry_time"], "%H:%M")
            b = datetime.strptime(t["exit"], "%H:%M")
            t["minutes"] = int((b - a).total_seconds() // 60) % 1440
        c = context.get(t["day"], {})
        t["mfe"] = c.get("mfe")
        t["mae"] = c.get("mae")
        t["ran_after"] = c.get("ran_after")
        t["mfe_usd"] = t["mfe"] * PT * SIZE if t["mfe"] is not None else None
        t["exec"] = execution(by_day.get(t["day"], []), t["side"])
    return trades


LEGS = ("entry", "T1", "T2", "T3", "Runner", "Stop", "Breakeven")


def use_real_fills(t, rows):
    """When a day has clean paper fills (every leg filled, normal legs only), the trade's entry, targets,
    fills and exit come from them instead of MAMBA's Yahoo-price estimate. The stop stays the log's level."""
    if not (t.get("real") and t["entry"] and rows):
        return
    if any((r.get("status") or "filled").strip().lower() != "filled" or r["leg"] not in LEGS for r in rows):
        return
    entry = next((r for r in rows if r["leg"] == "entry"), None)
    if not entry:
        return
    sgn = 1 if t["side"] == "long" else -1
    e = float(entry["fill_price"])
    fills = []
    for r in rows:
        if r["leg"] == "entry":
            continue
        n, p = int(r["contracts"]), float(r["fill_price"])
        fills.append({"what": r["leg"], "contracts": n, "price": p, "time": r["fill_time"][:5],
                      "profit": round((p - e) * sgn * PT * n, 2)})
    t.update(entry=e, entry_time=entry["fill_time"][:5], fills=fills, from_fills=True,
             exit=fills[-1]["time"] if fills else t["exit"],
             targets=[f["price"] for f in fills if f["what"] in ("T1", "T2", "T3")] or t["targets"])


def _secs(a, b):
    try:
        fa = "%H:%M:%S" if a.count(":") == 2 else "%H:%M"
        fb = "%H:%M:%S" if b.count(":") == 2 else "%H:%M"
        return (datetime.strptime(b, fb) - datetime.strptime(a, fa)).total_seconds()
    except (ValueError, AttributeError):
        return None


def execution(rows, side):
    """Slippage (points and $, + = worse than the signal), delays and problems for one day."""
    if not rows:
        return None
    d = 1 if side == "long" else -1
    slip_pts = slip_usd = 0.0
    delays, problems, legs = [], [], []
    for r in rows:
        status = (r.get("status") or "filled").strip().lower()
        if status != "filled":
            problems.append(f"{r['leg']} {status}" + (f" ({r['note']})" if r.get("note") else ""))
            continue
        try:
            sp, fp, n = float(r["signal_price"]), float(r["fill_price"]), int(r["contracts"] or 0)
        except (ValueError, TypeError, KeyError):
            continue
        worse = (fp - sp) * d if r["leg"].lower() == "entry" else (sp - fp) * d
        slip_pts += worse * n
        slip_usd += worse * PT * n
        legs.append((r["leg"], worse))
        s = _secs(r.get("signal_time", ""), r.get("fill_time", ""))
        if s is not None:
            delays.append(s)
    return {"slip_pts": slip_pts, "slip_usd": slip_usd, "legs": legs,
            "delay": sum(delays) / len(delays) if delays else None,
            "max_delay": max(delays) if delays else None, "problems": problems}


# ------------------------------------------------------------------ ratios + eval

def ratios(trades, acc, n_days):
    won = [t for t in trades if t["net"] > 0]
    lost = [t for t in trades if t["net"] < 0]
    gw, gl = sum(t["net"] for t in won), -sum(t["net"] for t in lost)
    total = sum(t["net"] for t in trades)
    peak = run = dd = 0.0
    for t in trades:
        run += t["net"]
        peak = max(peak, run)
        dd = max(dd, peak - run)
    rs = [t["r"] for t in trades if t["r"] is not None]
    n = len(trades)
    return {
        "trades": n, "eval_days": n_days,
        "win_rate": len(won) / n if n else None,
        "pf": gw / gl if gl else (math.inf if gw else None),
        "expectancy": total / n if n else None,
        "avg_win": gw / len(won) if won else None,
        "avg_loss": -gl / len(lost) if lost else None,
        "win_loss": (gw / len(won)) / (gl / len(lost)) if won and lost else None,
        "largest_share": acc["best"] / acc["profit"] if acc["profit"] > 0 else None,
        "recovery": total / dd if dd else None,
        "max_dd": dd,
        "avg_r": sum(rs) / len(rs) if rs else None,
        "trade_freq": n / n_days if n_days else None,
        "hit": {k: sum(t["hits"][k] for t in trades) / n if n else None for k in ("T1", "T2", "T3", "Runner")},
        "runner_total": sum(t["runner_pnl"] for t in trades),
        "avg_minutes": (sum(t["minutes"] for t in trades if t["minutes"] is not None) /
                        max(1, sum(t["minutes"] is not None for t in trades))) if trades else None,
    }


def consistency_headroom(acc, target=3000.0, cons=0.40):
    """Biggest single day that does NOT raise the profit needed to pass."""
    keep = max(acc["best"], cons * max(target, acc["need_cons"]))
    need = max(target, acc["need_cons"])
    return keep, need


def simulate(acc, live_days, prior, start=50_000.0, target=3_000.0, max_dd=2_000.0, lock=50_100.0,
             cons=0.40, min_days=3, runs=5000, horizon=250, seed=7):
    """Chance to pass / blow from today, drawing daily results (no-trade days = $0) from this
    account's days plus MAMBA's log since October. Same rules as the evaluation."""
    pool = list(prior) + list(live_days)
    if len(pool) < 5 or acc["status"] != "in progress":
        return None
    rng = random.Random(seed)
    passed = blown = 0
    days_to_pass = []
    for _ in range(runs):
        bal, peak, best, days = acc["bal"], acc["peak"], acc["best"], acc["days"]
        for step in range(1, horizon + 1):
            x = rng.choice(pool)
            if x == 0:
                continue
            floor = lock if peak >= lock + max_dd else peak - max_dd
            bal += x
            days += 1
            best = max(best, x)
            if bal <= floor:
                blown += 1
                break
            peak = max(peak, bal)
            profit = bal - start
            if profit >= target and best <= cons * profit and days >= min_days:
                passed += 1
                days_to_pass.append(step)
                break
    days_to_pass.sort()
    return {"pass": passed / runs, "blow": blown / runs, "open": 1 - (passed + blown) / runs,
            "median_days": days_to_pass[len(days_to_pass) // 2] if days_to_pass else None,
            "p25": days_to_pass[len(days_to_pass) // 4] if days_to_pass else None,
            "p75": days_to_pass[3 * len(days_to_pass) // 4] if days_to_pass else None,
            "pool": len(pool)}


def projection(acc, live_days, prior):
    """Eval days to pass at the live pace and at the backtest pace."""
    need = max(3000.0, acc["need_cons"]) - acc["profit"]
    out = {}
    for name, days in (("live", live_days), ("backtest", prior)):
        if len(days) >= 1 and sum(days) > 0:
            pace = sum(days) / len(days)
            out[name] = (pace, max(0, math.ceil(need / pace)) if need > 0 else 0)
        else:
            out[name] = (sum(days) / len(days) if days else None, None)
    return need, out


# ------------------------------------------------------------------ charts

def _svg(w, h, body, title, sub):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
            f'<rect width="{w}" height="{h}" fill="#fcfcfb"/>'
            f'<text x="24" y="34" font-size="18" font-weight="600" fill="{INK}">{escape(title)}</text>'
            f'<text x="24" y="56" font-size="12" fill="{INK2}">{escape(sub)}</text>{body}</svg>')


def _empty(w, h, msg):
    return (f'<rect x="24" y="80" width="{w - 48}" height="{h - 110}" fill="none" stroke="{GRID}" '
            f'stroke-dasharray="4 4"/><text x="{w / 2}" y="{h / 2 + 20}" font-size="14" fill="{MUTED}" '
            f'text-anchor="middle">{escape(msg)}</text>')


def _bars(w, h, labels, values, counts, title, sub, note, fmt=money, colors=None):
    """Vertical bars around a zero line with value labels and a small count line under each."""
    left, right, top, bottom = 70, 40, 80, h - 70
    lo, hi = min(values + [0]), max(values + [0])
    pad = (hi - lo) * 0.15 or 100
    lo, hi = lo - (pad if lo < 0 else 0), hi + pad
    y = lambda v: bottom - (bottom - top) * (v - lo) / (hi - lo)
    slot = (w - left - right) / len(labels)
    bw = min(70, slot * 0.6)
    body = [f'<line x1="{left}" x2="{w - right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}"/>']
    for i, (lab, v, c) in enumerate(zip(labels, values, counts)):
        cx = left + slot * (i + 0.5)
        y0, y1 = sorted((y(0), y(v)))
        col = (colors[i] if colors else (GREEN if v >= 0 else RED)) if c else GRID
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{y0:.1f}" width="{bw:.1f}" '
                    f'height="{max(y1 - y0, 1.5):.1f}" fill="{col}" rx="2"/>')
        if c:
            ly = y(v) - 6 if v >= 0 else y(v) + 14
            body.append(f'<text x="{cx:.1f}" y="{ly:.1f}" font-size="11" fill="{INK2}" '
                        f'text-anchor="middle">{escape(fmt(v))}</text>')
        body.append(f'<text x="{cx:.1f}" y="{bottom + 18}" font-size="12" fill="{INK}" '
                    f'text-anchor="middle">{escape(lab)}</text>'
                    f'<text x="{cx:.1f}" y="{bottom + 34}" font-size="11" fill="{MUTED}" '
                    f'text-anchor="middle">{escape(c or "no trades")}</text>')
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">{escape(note)}</text>')
    return _svg(w, h, "".join(body), title, sub)


def r_chart(trades):
    w, h = 900, 340
    title = CFG["title"] + ": R-multiples (result ÷ risk at entry)"
    sub = "How many 'risks' each trade made or lost · 1R = the stop distance × 6 micros"
    rs = [t["r"] for t in trades if t["r"] is not None]
    if not rs:
        return _svg(w, h, _empty(w, h, "Fills in after the first trade"), title, sub)
    edges = [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.0]
    labels = ["≤−1.5R", "−1.5…−1R", "−1…−0.5R", "−0.5…0R", "0…0.5R", "0.5…1R", "1…1.5R", "1.5…2R", "2…3R", "≥3R"]
    counts = [0] * len(labels)
    for r in rs:
        i = 0
        while i < len(edges) and r >= edges[i]:
            i += 1
        counts[max(0, min(len(labels) - 1, i - 1 if i else 0))] += 1
    left, right, top, bottom = 50, 30, 80, h - 60
    mx = max(counts)
    slot = (w - left - right) / len(labels)
    body = []
    for i, (lab, c) in enumerate(zip(labels, counts)):
        x0 = left + slot * i + 4
        hh = (bottom - top) * c / mx if mx else 0
        col = RED if i < 4 else GREEN
        body.append(f'<rect x="{x0:.1f}" y="{bottom - hh:.1f}" width="{slot - 8:.1f}" height="{hh:.1f}" '
                    f'fill="{col}" rx="2"/>')
        if c:
            body.append(f'<text x="{x0 + (slot - 8) / 2:.1f}" y="{bottom - hh - 6:.1f}" font-size="12" '
                        f'fill="{INK}" text-anchor="middle">{c}</text>')
        body.append(f'<text x="{x0 + (slot - 8) / 2:.1f}" y="{bottom + 18}" font-size="10.5" fill="{MUTED}" '
                    f'text-anchor="middle">{escape(lab)}</text>')
    avg = sum(rs) / len(rs)
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">{len(rs)} trades · average '
                f'{avg:+.2f}R · best {max(rs):+.2f}R · worst {min(rs):+.2f}R. Green = winners, red = losers.</text>')
    return _svg(w, h, "".join(body), title, sub)


def time_chart(trades):
    buckets = CFG["buckets"]
    vals, cnts = [], []
    for _, a, b in buckets:
        s = [t for t in trades if t["entry_time"] and a <= t["entry_time"] < b]
        vals.append(sum(t["net"] for t in s))
        cnts.append(f"{sum(t['net'] > 0 for t in s)}/{len(s)} won" if s else "")
    title = CFG["title"] + ": profit by entry time (New York)"
    sub = "Total result of trades that entered in " + CFG["bucket_sub"]
    if not trades:
        return _svg(900, 340, _empty(900, 340, "Fills in after the first trade"), title, sub)
    best = max(range(len(vals)), key=lambda i: vals[i])
    return _bars(900, 340, [b[0] for b in buckets], vals, cnts, title, sub,
                 f"Best window so far: {buckets[best][0]} ({money(vals[best])}). "
                 "Use this to decide whether to tighten the entry window.")


def weekday_chart(trades):
    names = [n for _, n in CFG["weekdays"]]
    vals, cnts = [], []
    for i, _ in CFG["weekdays"]:
        s = [t for t in trades if date.fromisoformat(t["day"]).weekday() == i]
        vals.append(sum(t["net"] for t in s))
        cnts.append(f"{sum(t['net'] > 0 for t in s)}/{len(s)} won" if s else "")
    title = CFG["title"] + ": profit by weekday"
    sub = CFG["weekday_sub"]
    if not trades:
        return _svg(900, 340, _empty(900, 340, "Fills in after the first trade"), title, sub)
    return _bars(900, 340, names, vals, cnts, title, sub,
                 CFG["weekday_note"])


def mfe_chart(trades):
    w, h, left, right, top, bottom = 900, 380, 80, 40, 80, 320
    title = CFG["title"] + ": best point in the trade (MFE) vs final result"
    sub = ("Each dot = a trade · right = how much it was up at its best (6 micros) · up = what it kept · "
           "far below the line = gave a lot back")
    pts = [(t["mfe_usd"], t["net"], t) for t in trades if t["mfe_usd"] is not None]
    if not pts:
        return _svg(w, h, _empty(w, h, "Fills in after the first trade (needs the market-data step)"), title, sub)
    xs = [p[0] for p in pts] + [0]
    ys = [p[1] for p in pts] + [0]
    xmax = max(xs) * 1.1 or 100
    ylo, yhi = min(ys + [-100]) * 1.15, max(max(ys), xmax) * 1.05
    x = lambda v: left + (w - left - right) * v / xmax
    y = lambda v: bottom - (bottom - top) * (v - ylo) / (yhi - ylo)
    body = [f'<line x1="{left}" x2="{w - right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}"/>',
            f'<line x1="{x(0):.1f}" y1="{y(0):.1f}" x2="{x(min(xmax, yhi)):.1f}" y2="{y(min(xmax, yhi)):.1f}" '
            f'stroke="{AQUA}" stroke-dasharray="6 4"/>',
            f'<text x="{x(min(xmax, yhi)) - 4:.1f}" y="{y(min(xmax, yhi)) + 14:.1f}" font-size="11" fill="{AQUA}" '
            f'text-anchor="end">kept everything</text>']
    for v in (0, xmax / 2, xmax):
        body.append(f'<text x="{x(v):.1f}" y="{bottom + 18}" font-size="11" fill="{MUTED}" '
                    f'text-anchor="middle">{money(v, False)}</text>')
    for v in (ylo, 0, yhi):
        body.append(f'<text x="{left - 8}" y="{y(v) + 4:.1f}" font-size="11" fill="{MUTED}" '
                    f'text-anchor="end">{money(v)}</text>')
    label = {id(t) for _, _, t in sorted(pts, key=lambda p: p[1] - p[0])[:4]}
    label |= {id(max(pts, key=lambda p: p[1])[2]), id(min(pts, key=lambda p: p[1])[2])}
    for mx_, net, t in pts:
        body.append(f'<circle cx="{x(mx_):.1f}" cy="{y(net):.1f}" r="6" fill="{GREEN if net >= 0 else RED}" '
                    f'fill-opacity="0.85"/>')
        d = date.fromisoformat(t["day"])
        if len(pts) > 8 and id(t) not in label:
            continue
        body.append(f'<text x="{x(mx_) + 9:.1f}" y="{y(net) + 4:.1f}" font-size="10.5" fill="{INK2}">'
                    f'{d:%b} {d.day}</text>')
    kept = [n / m for m, n, _ in pts if m > 0]
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">On average the trades kept '
                f'{(sum(kept) / len(kept) if kept else 0):.0%} of their best point. '
                f'Low numbers mean the targets / runner stop could be looser.</text>')
    return _svg(w, h, "".join(body), title, sub)


def room_chart(acc):
    w, h, left, right, top, bottom = 900, 340, 70, 150, 80, 280
    title = CFG["title"] + ": room above the drawdown floor"
    sub = "Distance from the balance to the trailing floor after each trading day · touching $0 fails the account"
    pts = [("Start", 2000.0)] + [(x["day"], x["bal"] - x["floor"]) for x in acc["history"]]
    if len(pts) == 1:
        return _svg(w, h, _empty(w, h, "Starts at $2,000 of room · fills in after the first trade"), title, sub)
    hi = max(max(v for _, v in pts), 2200)
    y = lambda v: bottom - (bottom - top) * v / hi
    slot = (w - left - right) / len(pts)
    bw = min(40, slot * 0.6)
    body = []
    for v, lab, col in ((2000, "full $2,000", MUTED), (700, "danger $700", RED)):
        body.append(f'<line x1="{left}" x2="{w - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{col}" '
                    f'stroke-dasharray="4 4"/><text x="{w - right + 8}" y="{y(v) + 4:.1f}" font-size="11" '
                    f'fill="{col}">{lab}</text>')
    for i, (d, v) in enumerate(pts):
        cx = left + slot * (i + 0.5)
        col = RED if v < 700 else ORANGE if v < 1200 else AQUA
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{y(v):.1f}" width="{bw:.1f}" height="{bottom - y(v):.1f}" '
                    f'fill="{col}" rx="2"/><text x="{cx:.1f}" y="{y(v) - 6:.1f}" font-size="10.5" fill="{INK2}" '
                    f'text-anchor="middle">{money(v, False)}</text>')
        lab = d if d == "Start" else f"{date.fromisoformat(d):%b} {date.fromisoformat(d).day}"
        body.append(f'<text x="{cx:.1f}" y="{bottom + 18}" font-size="10.5" fill="{MUTED}" '
                    f'text-anchor="middle">{lab}</text>')
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">The floor stops moving at $50,100 once the '
                f'balance closes a day at $52,100 or more. Under $700 of room: consider 3 micros.</text>')
    return _svg(w, h, "".join(body), title, sub)


def equity_chart(trades, prior):
    w, h, left, right, top, bottom = 900, 360, 70, 160, 80, 300
    title = CFG["title"] + ": MAMBA log (backtest) vs real account"
    sub = ("Running profit · blue = MAMBA's log · pink = real paper results (log value until added) · "
           "grey = backtest pace")
    if not trades:
        return _svg(w, h, _empty(w, h, "Fills in after the first trade"), title, sub)
    est = [0.0]
    real = [0.0]
    for t in trades:
        est.append(est[-1] + (t["est"] if t["est"] is not None else t["net"]))
        real.append(real[-1] + t["net"])
    n = len(est)
    pace = (sum(prior) / len(prior)) if prior else 0
    tr_days = max(1, len(trades))
    pace_pts = [pace * i * (len(prior) / max(1, sum(1 for p in prior if p))) for i in range(n)] if prior and any(prior) else []
    vals = est + real + pace_pts + [0]
    lo, hi = min(vals) - 200, max(vals) + 200
    x = lambda i: left + (w - left - right) * i / max(n - 1, 1)
    y = lambda v: bottom - (bottom - top) * (v - lo) / (hi - lo)
    body = [f'<line x1="{left}" x2="{w - right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{GRID}"/>']
    used = []
    for series, col, dash, lab in ((pace_pts, MUTED, "5 4", "backtest pace"), (est, BLUE, "", "log"),
                                   (real, PINK, "", "real")):
        if not series:
            continue
        ly = y(series[-1]) + 4
        while any(abs(ly - u) < 15 for u in used):
            ly += 15
        used.append(ly)
        p = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(series))
        body.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="2.5" '
                    f'{"stroke-dasharray=" + chr(34) + dash + chr(34) if dash else ""}/>'
                    f'<text x="{w - right + 8}" y="{ly:.1f}" font-size="12" fill="{col}">'
                    f'{lab} {money(series[-1])}</text>')
    for i, t in enumerate(trades, start=1):
        d = date.fromisoformat(t["day"])
        if n <= 12 or i % max(1, n // 10) == 0:
            body.append(f'<text x="{x(i):.1f}" y="{bottom + 18}" font-size="10.5" fill="{MUTED}" '
                        f'text-anchor="middle">{d:%b} {d.day}</text>')
    gap = real[-1] - est[-1]
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">Real minus log so far: {money(gap)} '
                f'(slippage, fills and {CFG["cap_note"]}). {tr_days} trade(s).</text>')
    return _svg(w, h, "".join(body), title, sub)


def rolling_chart(trades, window=10):
    w, h = 900, 450
    title = CFG["title"] + f": rolling stats (last {window} trades)"
    sub = "Win rate, profit factor and expectancy over the latest trades · shows if the edge is holding"
    if len(trades) < 2:
        return _svg(w, h, _empty(w, h, "Needs at least 2 trades"), title, sub)
    rows = []
    for i in range(len(trades)):
        s = trades[max(0, i - window + 1): i + 1]
        won = [t["net"] for t in s if t["net"] > 0]
        lost = [-t["net"] for t in s if t["net"] < 0]
        pf = sum(won) / sum(lost) if lost else (3.0 if won else 0.0)
        rows.append((len(won) / len(s), min(pf, 3.0), sum(t["net"] for t in s) / len(s)))
    panels = [("Win rate", 0, lambda v: f"{v:.0%}", BLUE, (0, 1), 0.5),
              ("Profit factor (capped at 3)", 1, lambda v: f"{v:.2f}", AQUA, (0, 3), 1.0),
              ("Expectancy per trade", 2, money, PURPLE, None, 0.0)]
    left, right = 70, 140
    ph, gap, top0 = 82, 32, 92
    n = len(rows)
    x = lambda i: left + (w - left - right) * i / max(n - 1, 1)
    body = []
    for k, (name, idx, fmt, col, rng, ref) in enumerate(panels):
        top = top0 + k * (ph + gap)
        vals = [r[idx] for r in rows]
        lo, hi = rng if rng else (min(vals + [0]) - 50, max(vals + [0]) + 50)
        y = lambda v, lo=lo, hi=hi, top=top: top + ph - ph * (v - lo) / (hi - lo)
        body.append(f'<rect x="{left}" y="{top}" width="{w - left - right}" height="{ph}" fill="none" '
                    f'stroke="{GRID}"/><text x="{left}" y="{top - 6}" font-size="11.5" font-weight="600" '
                    f'fill="{INK2}">{escape(name)}</text>'
                    f'<line x1="{left}" x2="{w - right}" y1="{y(ref):.1f}" y2="{y(ref):.1f}" stroke="{MUTED}" '
                    f'stroke-dasharray="3 3"/>')
        p = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals))
        body.append(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="2.2"/>'
                    f'<text x="{w - right + 8}" y="{y(vals[-1]) + 4:.1f}" font-size="12" font-weight="600" '
                    f'fill="{col}">{escape(fmt(vals[-1]))}</text>')
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">Dashed lines: 50% win rate, profit factor 1.0 '
                f'(break-even), $0 expectancy. Below them for a while = the edge is fading.</text>')
    return _svg(w, h, "".join(body), title, sub)


def write_charts(trades, acc, prior):
    os.makedirs(os.path.join(ROOT, "reports", "charts"), exist_ok=True)
    out = {"r": r_chart(trades), "time": time_chart(trades), "weekday": weekday_chart(trades),
           "mfe": mfe_chart(trades), "room": room_chart(acc), "equity": equity_chart(trades, prior),
           "rolling": rolling_chart(trades)}
    for k, svg in out.items():
        with open(os.path.join(ROOT, CHART_FILES[k]), "w") as f:
            f.write(svg)


# ------------------------------------------------------------------ page sections

def _pct(v):
    return "—" if v is None else f"{v:.0%}"


def _num(v, f="{:.2f}"):
    return "—" if v is None else ("∞" if v == math.inf else f.format(v))


def sections(trades, acc, start_day, today=None):
    """Markdown lines for the new dashboard sections, and writes the new charts."""
    context = load_context()
    fills = load_fills()
    news = load_news()
    enrich(trades, context, fills)
    from zoneinfo import ZoneInfo
    now = datetime.now(ZoneInfo("America/New_York"))
    today = today or now.date()
    days = [d for d in eval_days(start_day, today) if d not in HOLIDAYS and
            (d < today.isoformat() or now.strftime("%H:%M") >= CFG["cutoff"])]
    traded = {t["day"] for t in trades}
    live_days = [sum(t["net"] for t in trades if t["day"] == d) for d in days]
    prior, prior_name = prior_days(start_day)
    rt = ratios(trades, acc, len(days))
    keep, need = consistency_headroom(acc)
    need_left, proj = projection(acc, live_days, prior)
    sim = simulate(acc, live_days, prior)
    write_charts(trades, acc, prior)
    prior_rt = None
    if prior:
        pw = [p for p in prior if p > 0]
        pl = [-p for p in prior if p < 0]
        prior_rt = {"win": len(pw) / max(1, len(pw) + len(pl)), "pf": sum(pw) / sum(pl) if pl else None,
                    "exp": sum(prior) / max(1, len(pw) + len(pl)), "freq": (len(pw) + len(pl)) / len(prior)}

    L = ["## Key ratios", "",
         f"| Ratio | This account | Backtest ({prior_name}, {CFG['days_label']}) |", "|---|---|---|",
         f"| Trades / eval days | {rt['trades']} / {rt['eval_days']} ({_pct(rt['trade_freq'])} of days) | "
         + (f"{_pct(prior_rt['freq'])} of days |" if prior_rt else "— |"),
         f"| Win rate | {_pct(rt['win_rate'])} | {_pct(prior_rt['win']) if prior_rt else '—'} |",
         f"| Profit factor | {_num(rt['pf'])} | {_num(prior_rt['pf']) if prior_rt else '—'} |",
         f"| Expectancy per trade | {money(rt['expectancy']) if rt['expectancy'] is not None else '—'} | "
         f"{money(prior_rt['exp']) if prior_rt else '—'} |",
         f"| Average win ÷ average loss | {_num(rt['win_loss'])} "
         f"({money(rt['avg_win']) if rt['avg_win'] else '—'} / {money(rt['avg_loss']) if rt['avg_loss'] else '—'}) | |",
         f"| Average R per trade | {_num(rt['avg_r'], '{:+.2f}R')} | |",
         f"| Largest day / total profit (40% rule) | {_pct(rt['largest_share'])} (max 40%) | |",
         f"| Recovery factor (profit ÷ worst drop) | {_num(rt['recovery'])} (worst drop {money(-rt['max_dd'])}) | |",
         f"| Average time in trade | {_num(rt['avg_minutes'], '{:.0f} min')} | |", "",
         "## Eval outlook", ""]
    L.append(f"- **Consistency headroom:** a single day up to **{money(keep, False)}** keeps the pass line at "
             f"{money(need, False)} profit. A bigger day raises the profit needed to day ÷ 0.40 "
             f"(e.g. a $1,500 day → $3,750 needed; the backtest's biggest day was {money(max(prior or [0]), False)}). The script does not cap a day, so this is to know, not to act on.")
    live_p, bt_p = proj["live"], proj["backtest"]
    L.append(f"- **Profit still needed:** {money(max(need_left, 0), False)}."
             + (f" At this account's pace ({money(live_p[0])} per eval day) that is about **{live_p[1]} more "
                f"eval days**." if live_p[1] is not None else " No live pace yet.")
             + (f" At the backtest pace ({money(bt_p[0])} per eval day): about **{bt_p[1]} eval days**."
                if bt_p[1] is not None else "")
             + f" (At least {max(0, 3 - acc['days'])} more trading day(s) are needed either way.)")
    if sim:
        L.append(f"- **Chance from here** ({sim['pool']} sample days, 5,000 runs of the eval rules): "
                 f"**pass {sim['pass']:.0%}**, **blow {sim['blow']:.0%}**"
                 + (f", still open after 250 days {sim['open']:.0%}" if sim['open'] >= 0.01 else "")
                 + (f". Typical pass in **{sim['median_days']} eval days** (half of the runs between "
                    f"{sim['p25']} and {sim['p75']})." if sim["median_days"] else "."))
    else:
        L.append("- **Chance to pass / blow:** shows once there is enough data.")
    if CFG.get("prior_warn"):
        L.append("- " + CFG["prior_warn"])
    L += ["", "*The simulation re-draws real days (no-trade days included) from this account and the backtest, "
          "so it improves as the account ages. It is an estimate, not a promise.*", ""]

    L += ["## Target hit rates", "",
          f"| | T1 ({CFG['targets'][0]}) | T2 ({CFG['targets'][1]}) | T3 ({CFG['targets'][2]}) | Runner | Runner total |", "|---|---|---|---|---|---|",
          f"| Trades that got there | {_pct(rt['hit']['T1'])} | {_pct(rt['hit']['T2'])} | "
          f"{_pct(rt['hit']['T3'])} | {_pct(rt['hit']['Runner'])} | {money(rt['runner_total'])} |", ""]

    L += ["## Execution (paper fills vs the script)", ""]
    ex = [t for t in trades if t["exec"]]
    if ex:
        L += ["| Day | Slippage | Avg / max delay | Problems |", "|---|---|---|---|"]
        for t in reversed(ex):
            e = t["exec"]
            legs = ", ".join(f"{n} {v:+.2f}" for n, v in e["legs"])
            L.append(f"| {t['day']} | {money(-e['slip_usd'])} ({legs or '–'} pts) | "
                     f"{_num(e['delay'], '{:.1f}s')} / {_num(e['max_delay'], '{:.1f}s')} | "
                     f"{', '.join(e['problems']) or 'none'} |")
        tot = sum(t["exec"]["slip_usd"] for t in ex)
        L += ["", f"Total slippage so far: **{money(-tot)}** over {len(ex)} trade(s) "
              "(per leg: + points = filled worse than the signal, − = better)."]
    else:
        L += ["*No fills logged yet. After a trade, ask Claude to copy the signals and fills from TradersPost "
              f"into [{CFG['fills']}](paper-trading/{CFG['fills']}) "
              "(one row per entry / exit: signal price and time, fill price and time, filled / rejected / "
              "missed). TradersPost's signal-to-fill time is shown there too.*"]
    L.append("")

    L += ["## Market conditions each day", "",
          CFG["ctx_head"],
          "|---|---|---|---|---|---|---|---|"]
    shown = 0
    for d in reversed(days):
        c = context.get(d, {})
        res = next((money(t["net"]) for t in trades if t["day"] == d), "no trade")
        L.append(f"| {date.fromisoformat(d):%a %b} {date.fromisoformat(d).day} | {res} | "
                 + "".join(f"{_num(c.get(k), f)} | " for k, f in CFG["ctx_cols"])
                 + f"{_num(c.get('vix'), '{:.1f}')} | "
                 f"{news.get(d, '') or '–'} | {'' if d in traded else c.get('reason', 'waiting for market data')} |")
        shown += 1
    if not shown:
        L.append(f"| – | {CFG['first_day']} | | | | | | |")
    upcoming = [f"{date.fromisoformat(d):%a %b} {date.fromisoformat(d).day}: {e}" for d, e in sorted(news.items())
                if d >= today.isoformat()][:4]
    L += ["", f"*{CFG['ctx_note']}. News days come from "
          "[news-days.csv](paper-trading/news-days.csv)"
          + (f". Next: {'; '.join(upcoming)}" if upcoming else "") + ".*", ""]

    L += ["## More charts", "",
          f"![R-multiples]({CHART_FILES['r']})", "",
          f"![Profit by entry time]({CHART_FILES['time']})", "",
          f"![Profit by weekday]({CHART_FILES['weekday']})", "",
          f"![MFE vs result]({CHART_FILES['mfe']})", "",
          f"![Room above the floor]({CHART_FILES['room']})", "",
          f"![Log vs real]({CHART_FILES['equity']})", "",
          f"![Rolling stats]({CHART_FILES['rolling']})", ""]
    return L



def trade_lines(t):
    """Extra lines for one trade in the 'Every trade' list."""
    out = []
    bits = []
    if t.get("r") is not None:
        bits.append(f"**{t['r']:+.2f}R** (risk {money(t['risk_usd'], False)})")
    if t.get("mfe") is not None:
        bits.append(f"best point +{t['mfe']:.0f} pts ({money(t['mfe_usd'], False)}), worst {t['mae']:.0f} pts")
    if t.get("ran_after") is not None:
        bits.append(f"{CFG['after_label']} price had gone {t['ran_after']:+.0f} pts from the entry")
    if t.get("minutes") is not None:
        bits.append(f"{t['minutes']} min in the trade")
    if bits:
        out.append("- **Quality:** " + " · ".join(bits))
    e = t.get("exec")
    if e:
        legs = ", ".join(f"{n} {v:+.2f} pts" for n, v in e["legs"])
        out.append(f"- **Execution:** slippage cost {money(-e['slip_usd'])} ({legs or 'no fills'})"
                   + (f" · avg delay {e['delay']:.1f}s" if e["delay"] is not None else "")
                   + (f" · ⚠️ {', '.join(e['problems'])}" if e["problems"] else ""))
    return out
