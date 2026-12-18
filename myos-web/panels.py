#!/usr/bin/env python3
"""
panels.py - COPY of my-os/panels/build_panels.py for the phone version of My OS (myos-web/).
GitHub Actions builds it here (the my-os repo is only on the Mac). If a page changes in my-os,
copy the change here too. Differences: REPO / OUT come from MYOS_REPO / MYOS_OUT, and there is
no git pull on GitHub (the checkout is already the newest).

Original: build_panels.py - builds the two pages My OS shows in its panes.

    python3 build_panels.py brief     markets, crypto, calendar and news (free feeds, needs internet)
    python3 build_panels.py trading   Nasdaq Select 50K script: today's trade, charts, P&L, lessons
    python3 build_panels.py all       both

Everything here is free: Yahoo Finance prices, Google News RSS headlines and the
Forex Factory calendar feed. No AI calls, no API keys. The trading page only
reads files from the ai-trading-agent repo. Before building it fast-forwards
that repo (git pull --ff-only) so new trades from GitHub Actions show up; it never edits files.
Pages are written to panels/out/.
"""

import csv
import os
import html
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("MYOS_OUT", HERE / "out"))
REPO = Path(os.environ.get("MYOS_REPO", HERE.parent))
NY = ZoneInfo("America/New_York")
UA = {"User-Agent": "Mozilla/5.0 MyOS-panels/0.1"}

# ---------------- SETTINGS ----------------
MARKETS = [  # (Yahoo symbol, name)
    ("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow"), ("^RUT", "Russell 2000"),
    ("NQ=F", "Nasdaq futures"), ("^VIX", "VIX"), ("^TNX", "10-yr yield"), ("DX-Y.NYB", "Dollar"),
    ("GC=F", "Gold"), ("CL=F", "Oil"),
]
CRYPTO = [("BTC-USD", "Bitcoin"), ("ETH-USD", "Ethereum"), ("SOL-USD", "Solana"), ("XRP-USD", "XRP")]
NEWS = [  # (section title, Google News topic:NAME or a search, how many)
    ("World", "topic:WORLD", 6),
    ("Economy & the Fed", "Federal Reserve OR inflation OR jobs report OR economy when:1d", 5),
    ("Stocks", "stocks Wall Street S&P 500 Nasdaq when:1d", 6),
    ("Business", "topic:BUSINESS", 5),
    ("Crypto", "bitcoin OR ethereum OR crypto market when:1d", 6),
    ("Tech & AI", "topic:TECHNOLOGY", 5),
]
MNQ_POINT = 2.0           # dollars per point per micro Nasdaq contract
START_BALANCE = 50_000
DRAWDOWN = 2_000
PROFIT_TARGET = 3_000
CONSISTENCY = 0.40        # best day must be at most 40% of the profit
# ------------------------------------------


def _ssl_context():
    """python.org Python ships without root certificates; fall back to certifi or macOS's own."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        if Path("/etc/ssl/cert.pem").exists():
            return ssl.create_default_context(cafile="/etc/ssl/cert.pem")
        return ssl.create_default_context()


SSL = _ssl_context()


def get(url, timeout=12):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout, context=SSL) as r:
        return r.read()


def esc(s):
    return html.escape(str(s))


def money(x, sign=True):
    s = f"${abs(x):,.0f}"
    if not sign:
        return s
    return ("+" if x > 0 else "−" if x < 0 else "") + s


# ====================================================================== BRIEF

def quote(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1mo&interval=1d"
    res = json.loads(get(url))["chart"]["result"][0]
    meta = res["meta"]
    closes = [c for c in res["indicators"]["quote"][0]["close"] if c is not None]
    price = meta.get("regularMarketPrice") or closes[-1]
    prev = closes[-2] if len(closes) > 1 else meta.get("chartPreviousClose") or price
    return {"price": price, "change": (price - prev) / prev * 100 if prev else 0, "closes": closes}


def sparkline(values, up, w=110, h=32):
    if len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(values) - 1):.1f},{h - 3 - (v - lo) / span * (h - 6):.1f}"
                   for i, v in enumerate(values))
    color = "#4ade80" if up else "#f87171"
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linejoin="round" stroke-linecap="round"/></svg>')


def fmt_price(sym, p):
    if sym == "^TNX":
        return f"{p:.2f}%"
    if p >= 1000:
        return f"{p:,.0f}"
    if p >= 10:
        return f"{p:,.2f}"
    return f"{p:,.4f}"


def tiles(symbols):
    out = []
    for sym, name in symbols:
        try:
            q = quote(sym)
        except Exception:
            out.append(f'<div class="tile"><div class="tname">{esc(name)}</div><div class="tprice dim">n/a</div></div>')
            continue
        up = q["change"] >= 0
        out.append(
            f'<div class="tile"><div class="tname">{esc(name)}</div>'
            f'<div class="trow"><div class="tprice">{fmt_price(sym, q["price"])}</div>'
            f'<div class="chg {"up" if up else "down"}">{"▲" if up else "▼"} {abs(q["change"]):.2f}%</div></div>'
            f'{sparkline(q["closes"][-22:], up)}</div>')
    return "".join(out)


def headlines(query, count):
    region = {"hl": "en-US", "gl": "US", "ceid": "US:en"}
    if query.startswith("topic:"):
        url = (f"https://news.google.com/rss/headlines/section/topic/{query[6:]}?"
               + urllib.parse.urlencode(region))
    else:
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": query, **region})
    root = ET.fromstring(get(url))
    items, seen = [], set()
    for it in root.iter("item"):
        title = it.findtext("title") or ""
        source = it.findtext("source") or ""
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        key = title.lower()[:60]
        if key in seen:
            continue
        seen.add(key)
        try:
            when = parsedate_to_datetime(it.findtext("pubDate")).astimezone(NY)
        except Exception:
            when = None
        items.append({"title": title, "source": source, "link": it.findtext("link") or "#", "when": when})
        if len(items) >= count:
            break
    return items


def ago(when, now):
    if not when:
        return ""
    mins = int((now - when).total_seconds() // 60)
    return f"{mins}m ago" if mins < 60 else f"{mins // 60}h ago"


def calendar(now):
    """High and medium impact US events today and tomorrow (Forex Factory weekly feed)."""
    try:
        root = ET.fromstring(get("https://nfs.faireconomy.media/ff_calendar_thisweek.xml"))
    except Exception:
        return []
    days = {now.date(), (now + timedelta(days=1)).date()}
    events = []
    for ev in root.iter("event"):
        if ev.findtext("country") != "USD" or ev.findtext("impact") not in ("High", "Medium"):
            continue
        try:
            d = datetime.strptime(ev.findtext("date"), "%m-%d-%Y").date()
        except Exception:
            continue
        if d not in days:
            continue
        t = (ev.findtext("time") or "").strip()
        when = t
        try:  # feed times are US Eastern already in this feed's US edition; show as given
            when = datetime.strptime(t, "%I:%M%p").strftime("%-I:%M %p")
        except Exception:
            pass
        events.append({"day": "Today" if d == now.date() else "Tomorrow", "time": when,
                       "title": ev.findtext("title"), "impact": ev.findtext("impact"),
                       "forecast": ev.findtext("forecast") or "", "previous": ev.findtext("previous") or ""})
    return events[:8]


def build_brief():
    now = datetime.now(NY)
    sections = []
    for title, q, n in NEWS:
        try:
            items = headlines(q, n)
        except Exception:
            items = []
        rows = "".join(
            f'<a class="news" href="{esc(i["link"])}"><div class="ntitle">{esc(i["title"])}</div>'
            f'<div class="nmeta">{esc(i["source"])} · {ago(i["when"], now)}</div></a>' for i in items
        ) or '<div class="dim">Headlines unavailable right now.</div>'
        sections.append(f'<section class="card"><h2>{esc(title)}</h2>{rows}</section>')

    cal = calendar(now)
    cal_rows = "".join(
        f'<div class="ev"><span class="evtime">{esc(e["day"])} {esc(e["time"])}</span>'
        f'<span class="evtitle"><i class="imp {e["impact"].lower()}"></i>{esc(e["title"])}</span>'
        f'<span class="evnum">{esc(e["forecast"]) and "f " + esc(e["forecast"])}'
        f'{" · p " + esc(e["previous"]) if e["previous"] else ""}</span></div>' for e in cal
    ) or '<div class="dim">No big US events today or tomorrow.</div>'

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}</style></head><body>
<header><div><div class="kicker">DAILY BRIEF</div><h1>{now:%A, %B %-d}</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<section class="card"><h2>Markets</h2><div class="grid">{tiles(MARKETS)}</div></section>
<section class="card"><h2>Crypto</h2><div class="grid">{tiles(CRYPTO)}</div></section>
<section class="card"><h2>Calendar</h2>{cal_rows}</section>
<div class="cols">{''.join(sections)}</div>
<footer>Prices: Yahoo Finance (can be delayed). Headlines: Google News. Calendar: Forex Factory.</footer>
</body></html>"""
    (OUT / "brief.html").write_text(page)


BRIEF_CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; padding: 14px 14px 20px; background: transparent; color: #f3efe7;
       font: 13px/1.4 -apple-system, BlinkMacSystemFont, sans-serif; }
header { display: flex; justify-content: space-between; align-items: flex-end; margin: 2px 4px 12px; }
.kicker { font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h1 { margin: 2px 0 0; font: 400 24px/1.1 Georgia, serif; }
.updated { font-size: 11px; color: rgba(255,255,255,.5); }
.card { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.10); border-radius: 14px;
        padding: 12px 14px; margin-bottom: 12px; }
h2 { margin: 0 0 8px; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
     color: rgba(255,255,255,.55); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)); gap: 8px; }
.tile { background: rgba(0,0,0,.22); border-radius: 10px; padding: 8px 10px 4px; }
.tname { font-size: 11px; color: rgba(255,255,255,.6); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.trow { display: flex; justify-content: space-between; align-items: baseline; gap: 6px; }
.tprice { font: 600 15px -apple-system; font-variant-numeric: tabular-nums; }
.chg { font-size: 11px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
.up { color: #4ade80; } .down { color: #f87171; } .dim { color: rgba(255,255,255,.45); }
.spark { width: 100%; height: 30px; display: block; margin-top: 2px; }
.cols { columns: 2 300px; column-gap: 12px; }
.cols .card { break-inside: avoid; }
.news { display: block; text-decoration: none; color: inherit; padding: 7px 0; border-top: 1px solid rgba(255,255,255,.07); }
.news:first-of-type { border-top: 0; padding-top: 0; }
.news:hover .ntitle { color: #f9b862; }
.ntitle { font-size: 13px; line-height: 1.35; }
.nmeta { font-size: 11px; color: rgba(255,255,255,.45); margin-top: 2px; }
.ev { display: grid; grid-template-columns: 118px 1fr auto; gap: 8px; padding: 5px 0;
      border-top: 1px solid rgba(255,255,255,.07); font-size: 12.5px; }
.ev:first-of-type { border-top: 0; }
.evtime { color: rgba(255,255,255,.55); font-variant-numeric: tabular-nums; }
.evnum { color: rgba(255,255,255,.5); font-size: 11.5px; }
.imp { display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 7px; }
.imp.high { background: #f87171; } .imp.medium { background: #f9b862; }
footer { font-size: 10.5px; color: rgba(255,255,255,.35); margin: 4px 4px 0; }
"""


# ==================================================================== TRADING

def read_csv(path):
    p = REPO / path
    return list(csv.DictReader(p.open())) if p.exists() else []


def num(s):
    return float(s.replace(",", ""))


def parse_note(note):
    """Pull entry and exit legs out of a TradersPost paper note."""
    entry = re.search(r"(long|short) (\d+)(?: [A-Z0-9]+)? @ ([\d,]+\.?\d*) \((\d+:\d+)", note)
    legs = []
    for m in re.finditer(r"(T1|T2|T3|runner) (\d+)(?: exit)? @ ([\d,]+\.?\d*) \((\d+:\d+)[^)]*?([+\-−]\$[\d,]+)\)", note):
        legs.append({"leg": m.group(1).capitalize() if m.group(1) == "runner" else m.group(1),
                     "contracts": int(m.group(2)), "price": num(m.group(3)), "time": m.group(4),
                     "profit": num(m.group(5).replace("$", "").replace("−", "-").replace("+", ""))})
    if not entry:
        return None
    return {"side": entry.group(1), "contracts": int(entry.group(2)), "price": num(entry.group(3)),
            "time": entry.group(4), "legs": legs}


def chart_levels(svg):
    """Read entry / stop / target labels off a trade chart."""
    lv = {}
    for name in ("entry", "stop", "T1", "T2", "T3"):
        m = re.search(rf">{name} ([\d.]+)<", svg)
        if m:
            lv[name] = float(m.group(1))
    return lv


def inline_svg(path, title=None):
    p = REPO / path
    if not p.exists():
        return ""
    svg = p.read_text()
    svg = re.sub(r"<\?xml[^>]*>", "", svg)
    svg = re.sub(r'(<svg[^>]*?) width="\d+" height="\d+"', r'\1', svg, count=1)  # let CSS size it
    if title:
        svg = re.sub(r'(<text[^>]*font-weight="bold"[^>]*>)[^<]*(</text>)', rf"\g<1>{esc(title)}\g<2>", svg, count=1)
    return svg


TRADE_MARKETS = {
    "nasdaq": {"key": "nasdaq", "name": "Nasdaq", "label": "Nasdaq (MNQ)", "point": None,
               "kicker": "NASDAQ SCRIPT · SELECT 50K", "title": "MAMBA NQ runnings",
               "files": (("paper-trading/select50k-actual.csv", "Live eval"),
                         ("paper-trading/select50k-paper.csv", "Paper")),
               "net_sub": "live + paper", "since": "Dec 17",
               "charts": ("reports/charts/select50k-days.svg", "reports/charts/select50k-r-multiples.svg",
                          "reports/charts/select50k-mfe.svg")},
    "gold": {"key": "gold", "name": "Gold", "label": "Gold (MGC)", "point": 10.0,
             "kicker": "GOLD SCRIPT · PAPER 2 · 8-11 PM", "title": "MAMBA GOLD runnings",
             "files": (("paper-trading/gold-paper.csv", "Paper"),),
             "net_sub": "paper", "since": "Dec 17",
             "charts": ("reports/charts/gold-days.svg", "reports/charts/gold-r-multiples.svg",
                        "reports/charts/gold-mfe.svg")},
}


def trades(m=None):
    """Every Select 50K trade of one market: for Nasdaq the live eval day(s), then TradersPost paper;
    for gold, TradersPost Paper 2 nights."""
    m = m or TRADE_MARKETS["nasdaq"]
    key = m["key"]
    point = m["point"] or MNQ_POINT
    details = {}
    p = REPO / "paper-trading" / "mamba-details.json"
    if p.exists():
        details = json.loads(p.read_text())
    mamba = {(r["day"], r["market"]): r for r in read_csv("paper-trading/mamba.csv")}

    rows = []
    for src, kind in m["files"]:
        for r in read_csv(src):
            day, net, note = r["day"], float(r["net"]), r["note"]
            t = {"day": day, "net": net, "note": note, "kind": kind, "lessons": [], "legs": [],
                 "side": None, "entry": None, "stop": None, "contracts": 6, "time": None}
            d = details.get(f"{day}|{key}", {})
            lg = mamba.get((day, key))
            if lg:
                t.update(side=lg["direction"], entry=float(lg["entry"]), stop=float(lg["stop"]), time=lg["entry_time"])
            t["lessons"] = d.get("lessons", [])
            t["chart"] = d.get("chart") or (f"paper-trading/charts/{day}-{key}.svg"
                                            if (REPO / f"paper-trading/charts/{day}-{key}.svg").exists() else None)
            parsed = parse_note(note)
            if parsed:
                t.update(side=parsed["side"], entry=parsed["price"], contracts=parsed["contracts"],
                         time=parsed["time"], legs=parsed["legs"])
            if t["chart"] and t["stop"] is None:
                t["stop"] = chart_levels((REPO / t["chart"]).read_text()).get("stop")
            if t["entry"] and t["stop"]:
                t["risk_pts"] = abs(t["entry"] - t["stop"])
                t["risk"] = t["risk_pts"] * point * t["contracts"]
            else:
                t["risk_pts"] = t["risk"] = None
            rows.append(t)
    return sorted(rows, key=lambda t: t["day"])


def equity_svg(paper, w=900, h=300):
    """Running paper balance with the drawdown floor and the pass line."""
    pts, bal, peak = [("start", START_BALANCE)], START_BALANCE, START_BALANCE
    floors = [START_BALANCE - DRAWDOWN]
    for t in paper:
        bal += t["net"]
        peak = max(peak, bal)
        pts.append((t["day"][5:], bal))
        floors.append(peak - DRAWDOWN)
    pass_line = START_BALANCE + PROFIT_TARGET
    lo = min(min(f for f in floors), min(b for _, b in pts)) - 300
    hi = max(pass_line, max(b for _, b in pts)) + 300
    L, R, T, B = 70, 30, 50, 40
    x = lambda i: L + (w - L - R) * (i / max(1, len(pts) - 1))
    y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))
    grid = ""
    step = 500
    v = int(lo // step + 1) * step
    while v < hi:
        grid += (f'<line x1="{L}" x2="{w - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#eceae6"/>'
                 f'<text x="{L - 8}" y="{y(v) + 4:.1f}" font-size="11" fill="#8a8782" text-anchor="end">${v:,}</text>')
        v += step
    line = " ".join(f"{x(i):.1f},{y(b):.1f}" for i, (_, b) in enumerate(pts))
    area = f"{x(0):.1f},{y(lo):.1f} {line} {x(len(pts) - 1):.1f},{y(lo):.1f}"
    floor = " ".join(f"{x(i):.1f},{y(f):.1f}" for i, f in enumerate(floors))
    dots = "".join(
        f'<circle cx="{x(i):.1f}" cy="{y(b):.1f}" r="4.5" fill="#fff" stroke="#1a7f37" stroke-width="2.5"/>'
        f'<text x="{x(i):.1f}" y="{h - 16}" font-size="11" fill="#8a8782" text-anchor="middle">{esc(d)}</text>'
        for i, (d, b) in enumerate(pts))
    return f"""<svg viewBox="0 0 {w} {h}" font-family="-apple-system, Helvetica, sans-serif">
<rect width="{w}" height="{h}" rx="14" fill="#ffffff"/>
<text x="24" y="30" font-size="15" font-weight="700" fill="#111">Paper balance vs the floor and the pass line</text>
{grid}
<line x1="{L}" x2="{w - R}" y1="{y(pass_line):.1f}" y2="{y(pass_line):.1f}" stroke="#1a7f37" stroke-dasharray="5 4"/>
<text x="{w - R}" y="{y(pass_line) - 6:.1f}" font-size="11" fill="#1a7f37" text-anchor="end">pass ${pass_line:,}</text>
<polyline points="{floor}" fill="none" stroke="#cf222e" stroke-width="1.6" stroke-dasharray="5 4"/>
<text x="{w - R}" y="{y(floors[-1]) + 15:.1f}" font-size="11" fill="#cf222e" text-anchor="end">floor ${floors[-1]:,.0f}</text>
<polygon points="{area}" fill="#1a7f37" fill-opacity=".08"/>
<polyline points="{line}" fill="none" stroke="#1a7f37" stroke-width="2.5" stroke-linejoin="round"/>
{dots}</svg>"""


def risk_bars_svg(ts, w=900, h=260):
    """Per trade: what was risked (stop) vs what was made or lost."""
    ts = [t for t in ts if t["risk"]]
    if not ts:
        return ""
    L, R, T, B = 70, 20, 50, 46
    top = max(max(t["risk"] for t in ts), max(abs(t["net"]) for t in ts)) * 1.15
    y0 = T + (h - T - B) / 2
    sc = (h - T - B) / 2 / top
    slot = (w - L - R) / len(ts)
    bw = min(46, slot / 3)
    out = ""
    for i, t in enumerate(ts):
        cx = L + slot * (i + .5)
        out += (f'<rect x="{cx - bw - 3:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{t["risk"] * sc:.1f}" rx="4" fill="#f1c6c6"/>'
                f'<text x="{cx - bw / 2 - 3:.1f}" y="{y0 + t["risk"] * sc + 14:.1f}" font-size="11" fill="#cf222e" text-anchor="middle">−{money(t["risk"], False)}</text>')
        hh = abs(t["net"]) * sc
        color = "#1a7f37" if t["net"] >= 0 else "#cf222e"
        yy = y0 - hh if t["net"] >= 0 else y0
        ly = y0 - hh - 6 if t["net"] >= 0 else y0 + hh + 14
        out += (f'<rect x="{cx + 3:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{hh:.1f}" rx="4" fill="{color}"/>'
                f'<text x="{cx + bw / 2 + 3:.1f}" y="{ly:.1f}" font-size="11" font-weight="600" fill="{color}" text-anchor="middle">{money(t["net"])}</text>'
                f'<text x="{cx:.1f}" y="{h - 14}" font-size="11" fill="#8a8782" text-anchor="middle">{t["day"][5:]} · {t["kind"].lower()}</text>')
    return f"""<svg viewBox="0 0 {w} {h}" font-family="-apple-system, Helvetica, sans-serif">
<rect width="{w}" height="{h}" rx="14" fill="#ffffff"/>
<text x="24" y="30" font-size="15" font-weight="700" fill="#111">Risked vs result, per trade</text>
<text x="{w - 24}" y="30" font-size="11" fill="#8a8782" text-anchor="end">pink = what the stop risked · solid = what we made or lost</text>
<line x1="{L}" x2="{w - R}" y1="{y0:.1f}" y2="{y0:.1f}" stroke="#d6d3cd"/>{out}</svg>"""


def lessons_for(ts, paper, m=None):
    """Plain-English 'what we could do better' points from the numbers."""
    out = []
    room = DRAWDOWN
    if paper:
        bal = START_BALANCE + sum(t["net"] for t in paper)
        peak = max([START_BALANCE] + [START_BALANCE + sum(p["net"] for p in paper[: i + 1]) for i in range(len(paper))])
        room = bal - (peak - DRAWDOWN)
    last = ts[-1] if ts else None
    if last and last["risk"]:
        pct = last["risk"] / DRAWDOWN * 100
        if pct >= 60:
            out.append(("warn", f"Stop size: the {last['day'][5:]} trade risked {money(last['risk'], False)} "
                                f"({last['risk_pts']:.0f} points × {last['contracts']} micros), {pct:.0f}% of the "
                                f"{money(DRAWDOWN, False)} drawdown. One full stop-out like that nearly ends an eval. "
                                f"Test capping the stop (or using fewer micros when the stop is wide)."))
        r = last["net"] / last["risk"]
        out.append(("info", f"Reward vs risk on the {last['day'][5:]} trade: {money(last['net'])} for "
                            f"{money(last['risk'], False)} risked = {r:+.2f}R."))
    if last and last["legs"]:
        runner = sum(l["profit"] for l in last["legs"] if l["leg"] == "Runner")
        if last["net"] > 0 and runner:
            out.append(("good", f"The runner made {money(runner)} of the {money(last['net'])} "
                                f"({runner / last['net'] * 100:.0f}%). Keep the runner: it carries the big days."))
    wins = [t for t in paper if t["net"] > 0]
    profit = sum(t["net"] for t in paper)
    if wins and profit > 0:
        best = max(t["net"] for t in paper)
        share = best / profit * 100
        if share > CONSISTENCY * 100:
            need = max(PROFIT_TARGET, best / CONSISTENCY)
            out.append(("info", f"Consistency: the best day is {share:.0f}% of the profit (max 40%). "
                                f"Passing needs at least {money(need, False)} total profit, so a few smaller green days are the goal now."))
    risks = [t["risk"] for t in ts if t["risk"]]
    if risks:
        avg = sum(risks) / len(risks)
        out.append(("info", f"Room above the floor: {money(room, False)}. The average stop so far risks "
                            f"{money(avg, False)}, so the account can take about {room / avg:.1f} full stop(s) in a row."))
    for t in ts:
        for l in t["lessons"][:2]:
            out.append(("past", f"{t['day'][5:]}: {l}"))
    if any(t["kind"] == "Live eval" and "TRADERSPOST" in t["note"].upper() for t in ts):
        out.append(("past", "12-16: the live eval was lost to a TradersPost order bug (4 same-second exits opened a "
                            "long), not the strategy. Fixed in v8: one exit per stop, trade locking on."))
    return out


def sync_repo(min_minutes=15):
    """Fetch the newest trades GitHub Actions pushed (fast-forward only, so local work is never touched).
    Runs at most every min_minutes; any problem (offline, local changes in the way) just skips it."""
    import subprocess
    import time
    if os.environ.get("GITHUB_ACTIONS"):
        return
    stamp = OUT / ".last-pull"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < min_minutes * 60:
        return
    stamp.touch()
    try:
        subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only", "--quiet"],
                       timeout=60, capture_output=True)
    except Exception:
        pass


def build_trading():
    sync_repo()
    now = datetime.now(NY)
    parts = "".join(market_html(m, now) for m in TRADE_MARKETS.values())
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{TRADING_CSS}</style></head><body>
<nav class="seg">{"".join(f'<button data-m="{k}">{esc(m["name"])}</button>' for k, m in TRADE_MARKETS.items())}</nav>
{parts}
<footer>From ai-trading-agent: the paper and live CSVs, mamba logs and charts (synced from GitHub, never edited).</footer>
<script>
function pick(k) {{
  document.querySelectorAll('.mkt').forEach(e => e.hidden = e.id !== 'm-' + k);
  document.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.m === k));
  try {{ localStorage.setItem('myos-market', k); }} catch (e) {{}}
}}
document.querySelectorAll('.seg button').forEach(b => b.onclick = () => pick(b.dataset.m));
let k0 = 'nasdaq'; try {{ k0 = localStorage.getItem('myos-market') || k0; }} catch (e) {{}}
pick(document.getElementById('m-' + k0) ? k0 : 'nasdaq');
</script>
</body></html>"""
    (OUT / "trading.html").write_text(page)


def market_html(m, now):
    """One market's block of the trading page."""
    ts = trades(m)
    if not ts:
        return (f'<div class="mkt" id="m-{m["key"]}"><header><div><div class="kicker">{esc(m["kicker"])}</div>'
                f'<h1>{esc(m["title"])}</h1></div></header><section class="card"><p class="note">No trades yet.'
                f'</p></section></div>')
    paper = [t for t in ts if t["kind"] == "Paper"]
    profit = sum(t["net"] for t in paper)
    bal = START_BALANCE + profit
    peak, run = START_BALANCE, START_BALANCE
    for t in paper:
        run += t["net"]
        peak = max(peak, run)
    floor = peak - DRAWDOWN
    best = max([t["net"] for t in paper] or [0])
    need = max(PROFIT_TARGET, best / CONSISTENCY) - profit
    wins = [t for t in ts if t["net"] > 0]
    losses = [t for t in ts if t["net"] < 0]
    risked = sum(t["risk"] or 0 for t in ts)
    total = sum(t["net"] for t in ts)
    gross_win = sum(t["net"] for t in wins)
    gross_loss = -sum(t["net"] for t in losses)
    pf = f"{gross_win / gross_loss:.2f}" if gross_loss else "∞"
    rs = [t["net"] / t["risk"] for t in ts if t["risk"]]
    today = ts[-1] if ts else None
    is_today = today and today["day"] == now.strftime("%Y-%m-%d")

    kpis = [
        ("Paper balance", money(bal, False), f"{money(profit)} since {m['since']}", "good" if profit >= 0 else "bad"),
        ("Today" if is_today else f"Last trade · {today['day'][5:]}" if today else "Last trade",
         money(today["net"]) if today else "—", today["kind"] if today else "", "good" if today and today["net"] >= 0 else "bad"),
        ("Room to floor", money(bal - floor, False), f"floor {money(floor, False)}", ""),
        ("To pass", money(max(0, need), False), "incl. 40% rule", ""),
        ("Win rate", f"{len(wins) / len(ts) * 100:.0f}%" if ts else "—", f"{len(wins)}W · {len(losses)}L", ""),
        ("Profit factor", pf, f"avg R {sum(rs) / len(rs):+.2f}" if rs else "", ""),
        ("Total risked", money(risked, False), "sum of stop sizes", ""),
        ("Net result", money(total), m["net_sub"], "good" if total >= 0 else "bad"),
    ]
    kpi_html = "".join(f'<div class="kpi"><div class="klabel">{esc(a)}</div><div class="kval {c}">{esc(b)}</div>'
                       f'<div class="ksub">{esc(s)}</div></div>' for a, b, s, c in kpis)

    today_html = ""
    if today:
        title = (f"{m['label']} {today['side'] or ''} {today['day']} · {today['kind'].lower()} "
                 f"{money(today['net'])} ({today['contracts']} micros)")
        chart = inline_svg(today["chart"], title) if today["chart"] else ""
        legs = "".join(f'<tr><td>{esc(l["leg"])}</td><td>{l["contracts"]}</td><td>{l["price"]:,.2f}</td>'
                       f'<td>{esc(l["time"])}</td><td class="{"good" if l["profit"] >= 0 else "bad"}">{money(l["profit"])}</td></tr>'
                       for l in today["legs"])
        entry_row = (f'<tr class="entry"><td>Entry ({esc(today["side"])})</td><td>{today["contracts"]}</td>'
                     f'<td>{today["entry"]:,.2f}</td><td>{esc(today["time"] or "")}</td><td></td></tr>') if today["entry"] else ""
        risk_line = ""
        if today["risk"]:
            risk_line = (f'<div class="pills"><span>Stop {today["stop"]:,.2f}</span>'
                         f'<span>Risk {today["risk_pts"]:.0f} pts = {money(today["risk"], False)}</span>'
                         f'<span class="{"good" if today["net"] >= 0 else "bad"}">Result {money(today["net"])} = '
                         f'{today["net"] / today["risk"]:+.2f}R</span></div>')
        table = (f'<table><tr><th>Leg</th><th>Qty</th><th>Price</th><th>Time</th><th>P&L</th></tr>{entry_row}{legs}</table>'
                 if legs or entry_row else f'<p class="note">{esc(today["note"])}</p>')
        today_html = f"""<section class="card"><h2>{"Today's trade" if is_today else "Latest trade"}</h2>
<div class="chart">{chart}</div>{risk_line}{table}
<p class="fine">Chart: 5-minute candles from the script's own log (Yahoo prices), so its markers can differ a little
from the real paper fills in the table.</p></section>"""

    log_rows = "".join(
        f'<tr><td>{t["day"][5:]}</td><td>{esc(t["kind"])}</td><td>{esc(t["side"] or "")}</td>'
        f'<td>{money(t["risk"], False) if t["risk"] else "—"}</td>'
        f'<td class="{"good" if t["net"] >= 0 else "bad"}">{money(t["net"])}</td>'
        f'<td>{f"{t["net"] / t["risk"]:+.2f}R" if t["risk"] else "—"}</td></tr>' for t in reversed(ts))

    icons = {"warn": "⚠️", "good": "✅", "info": "💡", "past": "📌"}
    lessons = "".join(f'<li class="{k}"><span>{icons[k]}</span><div>{esc(s)}</div></li>' for k, s in lessons_for(ts, paper, m))

    more = "".join(f'<div class="chart">{inline_svg(p)}</div>' for p in m["charts"] if (REPO / p).exists())

    return f"""<div class="mkt" id="m-{m['key']}">
<header><div><div class="kicker">{esc(m['kicker'])}</div><h1>{esc(m['title'])}</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<div class="kpis">{kpi_html}</div>
{today_html}
<section class="card"><h2>What we could do better</h2><ul class="lessons">{lessons}</ul></section>
<section class="card"><div class="chart">{equity_svg(paper)}</div></section>
<section class="card"><div class="chart">{risk_bars_svg(ts)}</div></section>
<section class="card"><h2>Every trade</h2><table><tr><th>Day</th><th>Account</th><th>Side</th><th>Risked</th>
<th>Result</th><th>R</th></tr>{log_rows}</table></section>
<section class="card"><h2>More charts</h2>{more}</section>
</div>"""


TRADING_CSS = """
* { box-sizing: border-box; }
body { margin: 0; padding: 14px 14px 20px; background: transparent; color: #1b1a18;
       font: 13px/1.45 -apple-system, BlinkMacSystemFont, sans-serif; }
header { display: flex; justify-content: space-between; align-items: flex-end; margin: 2px 4px 12px; color: #fff; }
.kicker { font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h1 { margin: 2px 0 0; font: 400 24px/1.1 Georgia, serif; }
.updated { font-size: 11px; color: rgba(255,255,255,.55); }
.kpis { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; margin-bottom: 12px; }
.kpi { background: #fff; border-radius: 12px; padding: 10px 12px; box-shadow: 0 1px 0 rgba(0,0,0,.04); }
.klabel { font-size: 10.5px; font-weight: 600; color: #8a8782; text-transform: uppercase; letter-spacing: .06em; }
.kval { font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; margin-top: 2px; }
.ksub { font-size: 11px; color: #8a8782; }
.good { color: #1a7f37; } .bad { color: #cf222e; }
.card { background: #fff; border-radius: 16px; padding: 14px 16px; margin-bottom: 12px; }
h2 { margin: 0 0 10px; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: #8a8782; }
.chart svg { width: 100%; height: auto; display: block; }
.chart + .chart { margin-top: 10px; }
.pills { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0 8px; }
.pills span { background: #f4f2ee; border-radius: 999px; padding: 4px 10px; font-size: 12px; font-weight: 600; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th { text-align: left; font-size: 10.5px; color: #8a8782; font-weight: 600; text-transform: uppercase;
     letter-spacing: .05em; padding: 6px 6px; border-bottom: 1px solid #eceae6; }
td { padding: 7px 6px; border-bottom: 1px solid #f3f1ed; font-size: 12.5px; }
tr.entry td { font-weight: 600; }
.lessons { list-style: none; padding: 0; margin: 0; }
.lessons li { display: flex; gap: 10px; padding: 8px 10px; border-radius: 10px; margin-bottom: 6px; background: #f7f6f3; }
.lessons li.warn { background: #fff4e5; } .lessons li.good { background: #ecf8ef; }
.lessons li.past { background: #f3f3f6; color: #55534f; }
.fine, footer { font-size: 10.5px; color: #8a8782; margin: 8px 0 0; }
footer { color: rgba(255,255,255,.4); margin: 4px 4px 0; }
.note { font-size: 12px; color: #55534f; }
.seg { display: flex; gap: 4px; width: max-content; margin: 0 4px 12px; padding: 3px; border-radius: 999px;
       background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.18); }
.seg button { border: 0; background: none; color: rgba(255,255,255,.8); font: 600 12.5px -apple-system, sans-serif;
              padding: 6px 16px; border-radius: 999px; cursor: pointer; }
.seg button.on { background: #f9b862; color: #1b1a18; }
"""


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("brief", "all"):
        build_brief()
    if what in ("trading", "all"):
        build_trading()
    print("ok", what)
