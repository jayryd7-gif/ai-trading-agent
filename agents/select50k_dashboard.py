"""
select50k_dashboard.py - Dashboard for the Tradeify SELECT 50K evaluation (account ...2363),
traded live by "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)" through TradersPost.

Starts with the first live day, Tuesday 2026-12-15 (Mon Dec 14 was a paper test day). For every trade it shows why the script
took it, what happened at each target, what could have gone better, and advice; then
patterns and advice across all trades, which grow as the account ages.

Where the trades come from:
  - paper-trading/mamba.csv + mamba-details.json: MAMBA's permanent log (agents/mamba_log.py,
    run by the Paper Trading workflow every session). Same rules as the live script, on
    Yahoo prices, so a trade can differ a little from the real fills.
  - paper-trading/select50k-actual.csv (optional): the REAL result of a day from Tradovate /
    Tradeify. Columns: day,net,note. A day listed here replaces the log's estimate, so the
    balance, floor and consistency numbers match the real account. Ask Claude to add a day.

The account rules (Tradeify Select 50K evaluation, standard 40% consistency):
  $50,000 start, $3,000 profit target, $2,000 end-of-day trailing drawdown (locks at $50,100
  once the end-of-day balance reaches $52,100), best day at most 40% of the profit when
  passing, at least 3 trading days, 40 micros max. The script adds its own $1,250 daily stop.
  Live script: Nasdaq only, entries 9:30-11:00 AM New York, Monday to Thursday, 6 micros.

    python3 agents/select50k_dashboard.py

Writes SELECT-50K-DASHBOARD.md and reports/charts/select50k-balance.svg,
reports/charts/select50k-days.svg.
"""

import csv
import json
import os
from collections import Counter
from datetime import date, datetime
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_CSV = os.path.join(ROOT, "paper-trading", "mamba.csv")
DETAILS = os.path.join(ROOT, "paper-trading", "mamba-details.json")
ACTUAL = os.path.join(ROOT, "paper-trading", "select50k-actual.csv")
PAPER_ACTUAL = os.path.join(ROOT, "paper-trading", "select50k-paper.csv")   # TradersPost Paper results
OUT = os.path.join(ROOT, "SELECT-50K-DASHBOARD.md")
CHARTS = os.path.join(ROOT, "reports", "charts")
BALANCE_SVG = "reports/charts/select50k-balance.svg"
OVERVIEW_SVG = "reports/charts/select50k-overview.svg"
DAYS_SVG = "reports/charts/select50k-days.svg"

START_DAY = "2026-12-15"   # Dec 14 was a paper day (subscription off), live from Tue Dec 15
LIVE_END = "2026-12-16"    # the live evaluation (…2363) was blown on its first trade, Wed Dec 16
GOLD_PAPER = os.path.join(ROOT, "paper-trading", "gold-paper.csv")   # MAMBA GOLD on TradersPost Paper 2
GOLD_START = "2026-12-17"  # first gold paper night: Thu Dec 17, 8 PM New York
PAPER_START = "2026-12-17" # from Thu Dec 17 every trade is on the $50K TradersPost Paper account
START, TARGET, MAX_DD, LOCK = 50_000.0, 3_000.0, 2_000.0, 50_100.0
CONSISTENCY, MIN_DAYS, DAY_STOP = 0.40, 3, 1_250.0
STEP = 30                         # Nasdaq target spacing (points)
TV = "https://www.tradingview.com/chart/?symbol=CME_MINI%3AMNQ1%21&interval=5"

# chart colours: the dashboard's validated palette
BLUE, ORANGE, AQUA, RED, GREEN = "#2a78d6", "#eb6834", "#1baf7a", "#d64545", "#1baf7a"
PINK = "#d6336c"            # this account's colour on every dashboard chart
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e1"


def money(v, sign=True):
    v = round(v)
    s = f"${abs(v):,}"
    return (("+" if v > 0 else "−" if v < 0 else "") if sign else ("−" if v < 0 else "")) + s


# ---------------------------------------------------------------- data

def load_trades(start=START_DAY, end=None, actual_path=ACTUAL):
    """Nasdaq MAMBA trades from start to end (inclusive), Monday-Thursday (the script skips Fridays).
    Real results in actual_path replace the log's estimate."""
    rows = []
    if os.path.exists(LOG_CSV):
        with open(LOG_CSV, newline="") as f:
            for r in csv.DictReader(f):
                d = date.fromisoformat(r["day"])
                if (r["market"] == "nasdaq" and r["day"] >= start and (end is None or r["day"] <= end)
                        and d.weekday() <= 3):
                    rows.append(r)
    try:
        details = json.load(open(DETAILS))
    except (OSError, ValueError):
        details = {}
    actual = {}
    if os.path.exists(actual_path):
        with open(actual_path, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("day"):
                    actual[r["day"]] = (float(r["net"]), (r.get("note") or "").strip())
    trades = []
    for r in sorted(rows, key=lambda r: r["day"]):
        det = details.get(f"{r['day']}|nasdaq", {})
        est = float(r["net"])
        real = actual.pop(r["day"], None)
        trades.append({"day": r["day"], "side": r["direction"], "entry_time": r["entry_time"],
                       "entry": float(r["entry"]), "stop": float(r["stop"]), "exit": r["exit_time"][-5:],
                       "est": est, "net": real[0] if real else est, "real": real is not None,
                       "note": real[1] if real else "", "fills": det.get("fills", []),
                       "targets": det.get("targets", []), "why": det.get("why", []),
                       "lessons": det.get("lessons", []), "chart": det.get("chart", "")})
    for day, (net, note) in actual.items():       # a real day the log did not see
        if day >= start and (end is None or day <= end):
            trades.append({"day": day, "side": "–", "entry_time": "", "entry": 0, "stop": 0, "exit": "",
                           "est": None, "net": net, "real": True, "note": note, "fills": [], "targets": [],
                           "why": [], "lessons": [], "chart": ""})
    return sorted(trades, key=lambda t: t["day"])


def account(trades):
    """Replays the evaluation rules day by day."""
    bal, peak, best, days, history = START, START, 0.0, 0, []
    status, passed_on, blown_on = "in progress", None, None
    for t in trades:
        if status != "in progress":
            t["after"] = True
            continue
        floor = LOCK if peak >= LOCK + MAX_DD else peak - MAX_DD
        bal += t["net"]
        days += 1
        best = max(best, t["net"])
        profit = bal - START
        if bal <= floor:
            status, blown_on = "blown", t["day"]
        peak = max(peak, bal)
        new_floor = LOCK if peak >= LOCK + MAX_DD else peak - MAX_DD
        share = best / profit if profit > 0 else None
        ok_cons = profit > 0 and best <= CONSISTENCY * profit
        if status == "in progress" and profit >= TARGET and ok_cons and days >= MIN_DAYS:
            status, passed_on = "passed", t["day"]
        history.append({"day": t["day"], "net": t["net"], "bal": bal, "floor": new_floor, "best": best,
                        "share": share, "profit": profit})
    floor = LOCK if peak >= LOCK + MAX_DD else peak - MAX_DD
    profit = bal - START
    # profit needed so the best day is at most 40% of it
    need_cons = best / CONSISTENCY if best > 0 else 0.0
    return {"bal": bal, "floor": floor, "peak": peak, "best": best, "days": days, "profit": profit,
            "status": status, "passed_on": passed_on, "blown_on": blown_on, "history": history,
            "to_target": max(TARGET, need_cons) - profit, "need_cons": need_cons,
            "room": bal - floor}


# ---------------------------------------------------------------- advice

def trade_advice(t):
    """One piece of advice for this trade, from what happened."""
    hit = [f for f in t["fills"] if f["what"].startswith("T") or f["what"] == "Runner"]
    risk = abs(t["entry"] - t["stop"]) if t["entry"] else 0
    text = " ".join(t["lessons"])
    if not t["fills"]:
        return "Add the real fills (Tradovate) so this trade can be reviewed."
    if not hit and "too tight" in text:
        return ("Stopped out before Target 1, then price went the right way. If this keeps happening, "
                "test a stop a few points past the breakout level instead of the candle's end.")
    if not hit and "did its job" in text:
        return "A failed breakout: the stop kept the loss small. Nothing to change; this is part of the plan."
    if "looser stop" in text:
        return ("Price ran well past where the last contracts were stopped. Worth testing a runner that "
                "trails further (e.g. 10 points past the target candle instead of 5).")
    if "chasing" in text and risk > 60:
        return (f"The stop was {risk:.0f} points away because the breakout candle was big. On days like this, "
                "half size (3 micros) keeps the risk in line.")
    if any(f["what"] == "Runner" for f in t["fills"]):
        return "Perfect trade for the plan: every target and the runner paid. Change nothing."
    if hit:
        return "The plan worked: targets paid and moving the stop protected the profit."
    return "Followed the plan."


def patterns(trades, acc):
    """Advice across all trades so far: grows as the account ages."""
    if not trades:
        return ["No trades yet. Patterns show up here after a few trades: which entry times, sides and "
                "stop sizes work best for this account."]
    out = []
    won = [t for t in trades if t["net"] > 0]
    lost = [t for t in trades if t["net"] < 0]
    gw, gl = sum(t["net"] for t in won), -sum(t["net"] for t in lost)
    out.append(f"{len(won)} of {len(trades)} trades won ({len(won) / len(trades):.0%}); average win "
               f"{money(gw / len(won)) if won else '—'}, average loss {money(-gl / len(lost)) if lost else '—'}"
               + (f", profit factor {gw / gl:.2f}." if gl else "."))
    for side in ("long", "short"):
        s = [t for t in trades if t["side"] == side]
        if len(s) >= 2:
            out.append(f"{side.title()}s: {sum(t['net'] > 0 for t in s)}/{len(s)} won, {money(sum(t['net'] for t in s))}.")
    early = [t for t in trades if t["entry_time"] and t["entry_time"] < "10:00"]
    late = [t for t in trades if t["entry_time"] and t["entry_time"] >= "10:00"]
    if len(early) >= 2 and len(late) >= 2:
        e, l_ = sum(t["net"] for t in early), sum(t["net"] for t in late)
        better = "before 10:00" if e > l_ else "after 10:00"
        out.append(f"Entries before 10:00: {money(e)} over {len(early)}; after 10:00: {money(l_)} over "
                   f"{len(late)}. So far the {better} entries do better.")
    counts = Counter()
    for t in trades:
        text = " ".join(t["lessons"])
        for key, label in (("too tight", "stopped out just before price went the right way"),
                           ("looser stop", "price ran well past the stopped-out last contracts"),
                           ("chasing", "the entry was stretched far past the breakout level"),
                           ("never reached Target 1", "price never reached Target 1")):
            if key in text:
                counts[label] += 1
    for label, n in counts.most_common(3):
        if n >= 2:
            out.append(f"Seen {n} times: {label}.")
    big = [abs(t["entry"] - t["stop"]) for t in trades if t["entry"]]
    if len(big) >= 3:
        wins_r = [abs(t["entry"] - t["stop"]) for t in won if t["entry"]]
        loss_r = [abs(t["entry"] - t["stop"]) for t in lost if t["entry"]]
        if wins_r and loss_r:
            out.append(f"Average stop size: {sum(wins_r) / len(wins_r):.0f} points on winners vs "
                       f"{sum(loss_r) / len(loss_r):.0f} on losers.")
    if acc["best"] > 0 and acc["profit"] > 0 and acc["best"] > CONSISTENCY * acc["profit"]:
        out.append(f"Consistency: the best day ({money(acc['best'])}) is "
                   f"{acc['best'] / acc['profit']:.0%} of the profit. The account can't pass until the "
                   f"profit reaches {money(acc['need_cons'], False)}.")
    if acc["room"] < 700 and acc["status"] == "in progress":
        out.append(f"Only {money(acc['room'], False)} above the drawdown floor: one full-size loss could end "
                   "the evaluation. Consider half size (3 micros) until there is more room.")
    return out


# ---------------------------------------------------------------- charts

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


def balance_chart(acc):
    """Chart 1: balance after each trading day vs the trailing drawdown floor and the pass line."""
    w, h, left, right, top, bottom = 900, 360, 70, 150, 80, 300
    hist = acc["history"]
    title = "Select 50K: balance vs drawdown floor and pass line"
    sub = (f"Balance after each trading day · floor trails the best end-of-day balance by $2,000 "
           f"(locks at $50,100) · pass at $53,000")
    if not hist:
        return _svg(w, h, _empty(w, h, "Starts with the first trade (Tue Dec 15)"), title, sub)
    pts = [(START_DAY, START, START - MAX_DD)] + [(x["day"], x["bal"], x["floor"]) for x in hist]
    vals = [v for _, b, f in pts for v in (b, f)] + [START + TARGET]
    lo, hi = min(vals) - 250, max(vals) + 250
    n = len(pts)
    x = lambda i: left + (w - left - right) * (i / max(n - 1, 1))
    y = lambda v: bottom - (bottom - top) * (v - lo) / (hi - lo)
    body = []
    step = 500 if hi - lo <= 6000 else 1000
    g = int(lo // step + 1) * step
    while g < hi:
        body.append(f'<line x1="{left}" x2="{w - right}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="{GRID}"/>'
                    f'<text x="{left - 8}" y="{y(g) + 4:.1f}" font-size="11" fill="{MUTED}" '
                    f'text-anchor="end">${g:,.0f}</text>')
        g += step
    ty = y(START + TARGET)
    body.append(f'<line x1="{left}" x2="{w - right}" y1="{ty:.1f}" y2="{ty:.1f}" stroke="{AQUA}" '
                f'stroke-dasharray="6 4" stroke-width="1.5"/><text x="{w - right + 8}" y="{ty + 4:.1f}" '
                f'font-size="12" fill="{AQUA}">pass $53,000</text>')
    fl = " ".join(f"{x(i):.1f},{y(p[2]):.1f}" for i, p in enumerate(pts))
    body.append(f'<polyline points="{fl}" fill="none" stroke="{RED}" stroke-width="2" stroke-dasharray="2 3"/>'
                f'<text x="{w - right + 8}" y="{y(pts[-1][2]) + 4:.1f}" font-size="12" fill="{RED}">'
                f'floor {money(pts[-1][2], False)}</text>')
    bl = " ".join(f"{x(i):.1f},{y(p[1]):.1f}" for i, p in enumerate(pts))
    body.append(f'<polyline points="{bl}" fill="none" stroke="{BLUE}" stroke-width="2.5"/>')
    for i, p in enumerate(pts):
        body.append(f'<circle cx="{x(i):.1f}" cy="{y(p[1]):.1f}" r="3.5" fill="{BLUE}"/>')
    body.append(f'<text x="{w - right + 8}" y="{y(pts[-1][1]) - 8:.1f}" font-size="13" font-weight="600" '
                f'fill="{BLUE}">{money(pts[-1][1], False)}</text>')
    every = max(1, n // 8)
    for i, p in enumerate(pts):
        if i % every == 0 or i == n - 1:
            d = date.fromisoformat(p[0])
            lab = "Start" if i == 0 else f"{d:%b} {d.day}"
            body.append(f'<text x="{x(i):.1f}" y="{bottom + 18}" font-size="11" fill="{MUTED}" '
                        f'text-anchor="middle">{lab}</text>')
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">Blue = balance · red dotted = '
                f'drawdown floor (touching it fails the account) · green dashed = pass line. '
                f'Room above the floor now: {money(acc["room"], False)}.</text>')
    return _svg(w, h, "".join(body), title, sub)


def days_chart(acc):
    """Chart 2: result of each trading day vs the most a single day may make (40% rule)."""
    w, h, left, right, top, bottom = 900, 360, 70, 150, 80, 290
    hist = acc["history"]
    title = "Select 50K: daily results and the 40% consistency limit"
    sub = ("Green/red bars = each day's result · orange line = 40% of the total profit so far "
           "(a day above it blocks the pass until profit catches up)")
    if not hist:
        return _svg(w, h, _empty(w, h, "Starts with the first trade (Tue Dec 15)"), title, sub)
    caps = [max(x["profit"], 0) * CONSISTENCY for x in hist]
    vals = [x["net"] for x in hist] + caps + [0]
    lo, hi = min(vals) - 100, max(vals) + 100
    n = len(hist)
    slot = (w - left - right) / n
    y = lambda v: bottom - (bottom - top) * (v - lo) / (hi - lo)
    body = [f'<line x1="{left}" x2="{w - right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}"/>']
    for v in (lo + 100, hi - 100):
        body.append(f'<text x="{left - 8}" y="{y(v) + 4:.1f}" font-size="11" fill="{MUTED}" '
                    f'text-anchor="end">{money(v)}</text>')
    bw = min(40, slot * 0.6)
    for i, x_ in enumerate(hist):
        cx = left + slot * (i + 0.5)
        y0, y1 = sorted((y(0), y(x_["net"])))
        col = GREEN if x_["net"] >= 0 else RED
        body.append(f'<rect x="{cx - bw / 2:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(y1 - y0, 1):.1f}" '
                    f'fill="{col}" rx="2"/>')
        ly = y(x_["net"]) - 6 if x_["net"] >= 0 else y(x_["net"]) + 14
        body.append(f'<text x="{cx:.1f}" y="{ly:.1f}" font-size="11" fill="{INK2}" text-anchor="middle">'
                    f'{money(x_["net"])}</text>')
        d = date.fromisoformat(x_["day"])
        body.append(f'<text x="{cx:.1f}" y="{bottom + 18}" font-size="11" fill="{MUTED}" '
                    f'text-anchor="middle">{d:%a} {d:%b} {d.day}</text>')
    line = " ".join(f"{left + slot * (i + 0.5):.1f},{y(c):.1f}" for i, c in enumerate(caps))
    body.append(f'<polyline points="{line}" fill="none" stroke="{ORANGE}" stroke-width="2"/>')
    body.append(f'<text x="{w - right + 8}" y="{y(caps[-1]) + 4:.1f}" font-size="12" fill="{ORANGE}">'
                f'40% cap {money(caps[-1], False)}</text>')
    share = (f"= {acc['best'] / acc['profit']:.0%} of the profit (must be 40% or less to pass)"
             if acc["profit"] > 0 else "· no total profit yet, so the 40% cap is $0 for now")
    body.append(f'<text x="24" y="{h - 12}" font-size="11" fill="{MUTED}">Best day so far '
                f'{money(acc["best"])} {share}.</text>')
    return _svg(w, h, "".join(body), title, sub)


def overview_chart(trades):
    """Chart 3: the same overview style as the main dashboard's account charts, with only this
    account: running profit with the best / worst trades marked, plus cards."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import overview_chart as C
    series, run = [], 0.0
    for t in trades:
        run += t["net"]
        series.append((t["day"], run))
    wins = sorted([t for t in trades if t["net"] > 0], key=lambda t: -t["net"])
    losses = sorted([t for t in trades if t["net"] < 0], key=lambda t: t["net"])
    line = dict(series)
    markers = [(t["day"], line[t["day"]], kind, f"{money(t['net'])}")
               for kind, rows in (("best", wins[:2]), ("worst", losses[:2])) for t in rows]

    def mins(t):
        if not t["entry_time"] or not t["exit"]:
            return None
        a = datetime.strptime(t["entry_time"], "%H:%M")
        b = datetime.strptime(t["exit"], "%H:%M")
        return int((b - a).total_seconds() // 60) % 1440

    def row(t, arrow):
        d = date.fromisoformat(t["day"])
        m = mins(t)
        return (arrow, f"{d:%b} {d.day}", f"{money(t['net'])} ({t['net'] / START * 100:+.1f}%)",
                f"6 micros · {t['side']}" + (f" · {m} min" if m is not None else "")
                + (" · real" if t["real"] else " · estimate"))

    peak = dd = run2 = 0.0
    for t in trades:
        run2 += t["net"]
        peak = max(peak, run2)
        dd = max(dd, peak - run2)
    total = sum(t["net"] for t in trades)
    ms = [mins(t) for t in trades if mins(t) is not None]
    acct = {"name": "MAMBA Select 50K (live, …2363)", "short": "Select 50K", "color": PINK, "two_line": True,
            "sub": (f"{len(trades)} trades · {trades[0]['day'][5:]} to {trades[-1]['day'][5:]}" if trades
                    else "no trades yet · starts Tue Dec 15"),
            "series": series, "markers": markers,
            "headline": money(total) if trades else "—",
            "headline_sub": (f"{total / START * 100:+.1f}% of 50K · {len(wins)}/{len(trades)} won" if trades
                             else "starts with its first trade"),
            "chips": [c for c in ([f"avg {round(sum(ms) / len(ms))} min in trade" if ms else "",
                                   f"worst drop {money(-dd)}",
                                   f"{sum(t['side'] == 'long' for t in trades)} long / "
                                   f"{sum(t['side'] == 'short' for t in trades)} short"] if trades else []) if c],
            "sections": [("Best trades", [row(t, "▲") for t in wins[:3]]),
                         ("Worst trades", [row(t, "▼") for t in losses[:3]])]}
    hours = {}
    for t in trades:
        if t["entry_time"]:
            h = int(t["entry_time"][:2])
            b = hours.setdefault(h, [0.0, 0, 0])
            b[0] += t["net"]
            b[1] += 1
            b[2] += t["net"] > 0
    ranked = sorted(hours.items(), key=lambda kv: -kv[1][0])

    def hour_row(kv, arrow):
        h, (net, n, w) = kv
        return (arrow, f"{h % 12 or 12}{'pm' if h >= 12 else 'am'}", money(net), f"{w}/{n} won")

    win_m = [mins(t) for t in wins if mins(t) is not None]
    loss_m = [mins(t) for t in losses if mins(t) is not None]
    times = {"name": "Best times & trade length", "short": "", "color": C.NEUTRAL, "series": [], "markers": [],
             "sub": "this account · entry time in New York",
             "headline": f"{wins[0]['net'] / START * 100:+.1f}%" if wins else "—",
             "headline_sub": f"best trade ({wins[0]['day'][5:]})" if wins else "",
             "chips": [c for c in (f"winners avg {round(sum(win_m) / len(win_m))} min" if win_m else "",
                                   f"losers avg {round(sum(loss_m) / len(loss_m))} min" if loss_m else "") if c],
             "sections": [("Most money made (entry hour)", [hour_row(kv, "▲") for kv in ranked[:3] if kv[1][0] > 0]),
                          ("Most money lost (entry hour)",
                           [hour_row(kv, "▼") for kv in sorted(ranked, key=lambda kv: kv[1][0])[:3] if kv[1][0] < 0])]}
    return C.draw("MAMBA Select 50K (live account …2363): running profit",
                  f"From {START_DAY} · Nasdaq only, 9:30-11:00 AM New York, Mon-Thu · % = share of the 50K account",
                  [acct, times], unit="$",
                  footnote="Estimates from MAMBA's trade log until a day's real Tradovate result is added "
                           "(paper-trading/select50k-actual.csv).",
                  empty="Starts with the first trade (Tue Dec 15)")


# ---------------------------------------------------------------- page

def load_gold():
    """Gold paper nights: day,net,note copied from the TradersPost Paper 2 account (never estimated)."""
    rows = []
    if os.path.exists(GOLD_PAPER):
        with open(GOLD_PAPER) as f:
            for r in csv.DictReader(f):
                if r.get("day") and r["day"] >= GOLD_START:
                    rows.append({"day": r["day"], "net": float(r["net"]), "note": r.get("note", "")})
    return sorted(rows, key=lambda r: r["day"])


def gold_section():
    g = load_gold()
    acc = account([dict(t) for t in g])
    icon = {"in progress": "🟡", "passed": "✅", "blown": "❌"}[acc["status"]]
    L = ["## 🥇 Gold: MAMBA GOLD on TradersPost paper (from Thu Dec 17, Select 50K rules)", "",
         "Script: **MAMBA GOLD - Select 50K (TradersPost paper)** v2 → TradersPost strategy **MAMBA GOLD Select "
         "PAPER** → its own **$50,000 TradersPost Paper 2** account (kept apart from Nasdaq). Micro gold (MGC), "
         "6 micros 2 / 2 / 1 at 6 / 12 / 18 points + 1 runner (60 points), stop to breakeven after Target 1. "
         "Entries 8:00-11:00 PM New York, Sunday-Thursday nights, at most 2 tries a night (none after a win). "
         "Backtest on TradingView, last 30 days with Select rules: **+$3,205** (old gold rules: −$1,147).", "",
         "| | |", "|---|---|",
         f"| Status | {icon} **{acc['status']}** |",
         f"| Balance | **{money(acc['bal'], False)}** ({money(acc['profit'])}) |",
         f"| Drawdown floor | {money(acc['floor'], False)} · room {money(acc['room'], False)} |",
         f"| Best night / 40% rule | {money(acc['best'])}"
         + (f" = {acc['best'] / acc['profit']:.0%} of profit" if acc["profit"] > 0 else "") + " (max 40%) |",
         f"| Nights traded | {acc['days']} |", ""]
    if not g:
        L += ["*No gold nights yet. The first can come Thu Dec 17 between 8 and 11 PM New York.*", ""]
    else:
        L += ["| Night | Result | Note |", "|---|---|---|"]
        L += [f"| {t['day']} | {money(t['net'])} | {t['note']} |" for t in reversed(g)] + [""]
    L += ["*Only real TradersPost paper fills go in [gold-paper.csv](paper-trading/gold-paper.csv); "
          "nights with no trade are not listed.*", ""]
    return L


def fills_text(t):
    if not t["fills"]:
        return "–"
    return "<br>".join(f"{f['what']}: {f['contracts']} @ {f['price']}, {f['time']} ({money(f['profit'])})"
                       for f in t["fills"])


def build():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import select50k_analytics as X
    live_trades = load_trades(START_DAY, LIVE_END, ACTUAL)
    live_acc = account(live_trades)
    for t in live_trades:
        t["phase"] = "LIVE evaluation"
    X.enrich(live_trades, X.load_context(), X.load_fills())
    trades = load_trades(PAPER_START, None, PAPER_ACTUAL)
    for t in trades:
        t["phase"] = "TradersPost paper"
    acc = account(trades)
    extra = X.sections(trades, acc, PAPER_START)
    os.makedirs(CHARTS, exist_ok=True)
    with open(os.path.join(ROOT, BALANCE_SVG), "w") as f:
        f.write(balance_chart(acc))
    with open(os.path.join(ROOT, DAYS_SVG), "w") as f:
        f.write(days_chart(acc))
    with open(os.path.join(ROOT, OVERVIEW_SVG), "w") as f:
        f.write(overview_chart(trades))

    now = datetime.now(ZoneInfo("America/New_York"))
    icon = {"in progress": "🟡", "passed": "✅", "blown": "❌"}[acc["status"]]
    L = ["# 🎯 Select 50K dashboard: TradersPost paper (live evaluation …2363 blown Dec 16)", "",
         f"Last updated {now:%Y-%m-%d %H:%M} New York time. "
         "[← Back to the main dashboard](DASHBOARD.md)", "",
         "> **Where the trades go:** the **first trade (Wed Dec 16, 2026) was on the LIVE Tradeify Select 50K "
         "evaluation (…2363)**. That account was blown by a TradersPost order error (see Phase 1 below). "
         "**Every trade from Thu Dec 17, 2026 on is PAPER**: the same script sends the same signals through "
         "TradersPost to a **$50,000 TradersPost Paper account**, replayed here with the Select 50K evaluation "
         "rules. Once paper shows enough profit and steady consistency, we move back to a real Tradeify evaluation.", "",
         "Script: **MAMBA NQ - Tradeify Select 50K** (v8, TradingView) → TradersPost (trade locking on). "
         "Nasdaq only (6 micros: 2 / 2 / 1 at 30 / 60 / 90 points + 1 runner), entries 9:30-11:00 AM New York, "
         "Monday to Thursday (no Fridays).", "",
         "## Account: TradersPost paper (from Dec 17, Select 50K rules)", "",
         "| | |", "|---|---|",
         f"| Status | {icon} **{acc['status']}**"
         + (f" on {acc['passed_on']}" if acc["passed_on"] else "")
         + (f" on {acc['blown_on']}" if acc["blown_on"] else "") + " |",
         f"| Balance | **{money(acc['bal'], False)}** ({money(acc['profit'])}) |",
         f"| Drawdown floor | {money(acc['floor'], False)} · room {money(acc['room'], False)} |",
         f"| To pass | {money(max(acc['to_target'], 0), False)} more profit"
         + (" (consistency needs more than the $3,000 target)" if acc["need_cons"] > TARGET else "") + " |",
         f"| Best day / 40% rule | {money(acc['best'])}"
         + (f" = {acc['best'] / acc['profit']:.0%} of profit" if acc["profit"] > 0 else "") + " (max 40%) |",
         f"| Trading days | {acc['days']} of at least {MIN_DAYS} |", ""]
    L += [
         "*Paper numbers are the TradersPost Paper account's fills, copied into "
         "[select50k-paper.csv](paper-trading/select50k-paper.csv) (✔ = real paper fill); a day not copied yet uses "
         "MAMBA's log estimate on Yahoo prices. Paper fills are at the script's own prices and have no "
         "commissions or slippage, so a real account would do a little worse.*", ""]
    L += gold_section()
    # ---- Phase 1: the live evaluation
    licon = {"in progress": "🟡", "passed": "✅", "blown": "❌"}[live_acc["status"]]
    L += ["## Phase 1: LIVE Tradeify Select 50K evaluation (…2363), Dec 15-16", "",
          "| | |", "|---|---|",
          f"| Status | {licon} **{live_acc['status']}**"
          + (f" on {live_acc['blown_on']}" if live_acc["blown_on"] else "") + " |",
          f"| Final balance | **{money(live_acc['bal'], False)}** ({money(live_acc['profit'])}) |",
          f"| Drawdown floor | {money(live_acc['floor'], False)} |",
          f"| Trades | {len(live_trades)} (Dec 15 no setup, Dec 16 one trade) |", ""]
    why = next((t["note"] for t in live_trades if t["day"] == live_acc["blown_on"] and t["note"]), "")
    if why:
        L += [f"> ⚠️ **Why it was blown ({live_acc['blown_on']}):** {why}", ""]
    L += [
         "## Charts", "",
         f"![Select 50K running profit, best and worst trades]({OVERVIEW_SVG})", "",
         f"![Balance vs floor and pass line]({BALANCE_SVG})", "",
         f"![Daily results vs the 40% limit]({DAYS_SVG})", ""]
    L += extra
    L += ["## What the trades are teaching us", ""]
    L += [f"- {p}" for p in patterns(trades, acc)]
    L += ["", "## Every trade", "", "Newest first. Times are New York time. "
          "Each heading says whether it was on the LIVE evaluation or TradersPost paper.", ""]
    all_trades = live_trades + trades
    if not all_trades:
        L += ["*No trades yet. The first live trade can come Tuesday Dec 15 between 9:30 and 11:00 AM. "
              "Each trade shows up here after the session: why it was taken, every target, what could "
              "have gone better and advice.*"]
    for t in reversed(all_trades):
        d = date.fromisoformat(t["day"])
        res = ("✅" if t["net"] > 0 else "❌" if t["net"] < 0 else "➖") + f" **{money(t['net'])}**"
        real = " ✔ real" if t["real"] else " (estimate)"
        L += [f"### {d:%a %b} {d.day}, {d.year} · {t.get('phase', '')} · {t['side']} · {res}{real}", ""]
        if t["entry"]:
            L += [f"- **Entry:** {t['entry']} at {t['entry_time']} · **stop** {t['stop']} "
                  f"({abs(t['entry'] - t['stop']):.2f} points, about "
                  f"{money(abs(t['entry'] - t['stop']) * 2 * 6, False)} for 6 micros) · out {t['exit']}",
                  f"- **Targets:** {' / '.join(str(x) for x in t['targets']) or '–'}",
                  f"- **Fills:** {fills_text(t)}"]
        L += X.trade_lines(t)
        if t["real"] and t["est"] is not None:
            L.append(f"- **Real vs log:** real {money(t['net'])}, the log estimated {money(t['est'])}"
                     + (f" · {t['note']}" if t["note"] else ""))
        elif t["note"]:
            L.append(f"- **Note:** {t['note']}")
        if t["why"]:
            L += ["", "**Why it took the trade**", ""] + [f"- {x}" for x in t["why"]]
        if t["lessons"]:
            L += ["", "**What could have gone better**", ""] + [f"- {x}" for x in t["lessons"]]
        L += ["", f"**Advice:** {trade_advice(t)}", ""]
        links = [f"[TV]({TV})"]
        if t["chart"]:
            links.insert(0, f"[📈 chart]({t['chart']})")
            L += [f"![{t['day']} trade]({t['chart']})", ""]
        L += [" · ".join(links), ""]
    with open(OUT, "w") as f:
        f.write("\n".join(L) + "\n")
    print(f"Select 50K dashboard: live {len(live_trades)} trade(s) {live_acc['status']}; "
          f"paper {len(trades)} trade(s), status {acc['status']}, balance {acc['bal']:,.0f}")


if __name__ == "__main__":
    build()
