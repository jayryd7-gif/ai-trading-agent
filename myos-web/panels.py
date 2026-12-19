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
import math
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

_QUOTES = {}


def quote(symbol):
    """Last month of daily closes for one Yahoo symbol (cached for this build)."""
    if symbol in _QUOTES:
        return _QUOTES[symbol]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=2mo&interval=1d"
    res = json.loads(get(url))["chart"]["result"][0]
    meta = res["meta"]
    pairs = [(t, c) for t, c in zip(res.get("timestamp") or [], res["indicators"]["quote"][0]["close"]) if c is not None]
    closes = [c for _, c in pairs]
    price = meta.get("regularMarketPrice") or closes[-1]
    prev = closes[-2] if len(closes) > 1 else meta.get("chartPreviousClose") or price
    q = {"price": price, "change": (price - prev) / prev * 100 if prev else 0, "closes": closes}
    _QUOTES[symbol] = q
    return q


def prefetch(symbols):
    """Fetch many quotes at once (Yahoo answers in parallel); failures are left out."""
    from concurrent.futures import ThreadPoolExecutor

    def one(s):
        try:
            quote(s)
        except Exception:
            pass
    with ThreadPoolExecutor(max_workers=12) as ex:
        list(ex.map(one, [s for s in symbols if s not in _QUOTES]))


def q_or_none(sym):
    try:
        return quote(sym)
    except Exception:
        return None


def sparkline(values, up, w=110, h=32):
    if len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    pts = [(i * w / (len(values) - 1), h - 3 - (v - lo) / span * (h - 6)) for i, v in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    color = "#4ade80" if up else "#f87171"
    gid = f"g{abs(hash((tuple(values[:3]), up))) % 10**8}"
    return (f'<svg class="spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none">'
            f'<defs><linearGradient id="{gid}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{color}" '
            f'stop-opacity=".35"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>'
            f'<polygon points="0,{h} {line} {w},{h}" fill="url(#{gid})"/>'
            f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linejoin="round" stroke-linecap="round"/></svg>')


def fmt_price(sym, p):
    if sym == "^TNX":
        return f"{p:.2f}%"
    if p >= 1000:
        return f"{p:,.0f}"
    if p >= 10:
        return f"{p:,.2f}"
    return f"{p:,.4f}"


def badge(chg):
    up = chg >= 0
    return f'<span class="badge {"up" if up else "down"}">{"▲" if up else "▼"} {abs(chg):.2f}%</span>'


def tiles(symbols):
    out = []
    for sym, name in symbols:
        q = q_or_none(sym)
        if not q:
            out.append(f'<div class="tile"><div class="tname">{esc(name)}</div><div class="tprice dim">n/a</div></div>')
            continue
        out.append(
            f'<div class="tile"><div class="trow"><div class="tname">{esc(name)}</div>{badge(q["change"])}</div>'
            f'<div class="tprice">{fmt_price(sym, q["price"])}</div>'
            f'{sparkline(q["closes"][-22:], q["change"] >= 0)}</div>')
    return "".join(out)


def info(text):
    """The (i) note on a card: tap to read what the chart shows and how to read it."""
    return f'<details class="info"><summary>i</summary><div>{esc(text)}</div></details>'


def card(title, body, note="", cls="", cid=""):
    return (f'<section class="card {cls}"{f" id={cid!r}" if cid else ""}><div class="chead"><h2>{esc(title)}</h2>'
            f'{info(note) if note else ""}</div>{body}</section>')


# ---- world map with a glowing dot on each stock market
WORLD = [  # (Yahoo symbol, name, city, lat, lon)
    ("^GSPC", "S&P 500", "New York", 40.7, -74.0), ("^GSPTSE", "TSX", "Toronto", 43.7, -79.4),
    ("^MXX", "IPC", "Mexico City", 19.4, -99.1), ("^BVSP", "Bovespa", "São Paulo", -23.5, -46.6),
    ("^FTSE", "FTSE 100", "London", 51.5, -0.1), ("^FCHI", "CAC 40", "Paris", 48.9, 2.35),
    ("^GDAXI", "DAX", "Frankfurt", 50.1, 8.7), ("^BSESN", "Sensex", "Mumbai", 19.1, 72.9),
    ("000001.SS", "Shanghai", "Shanghai", 31.2, 121.5), ("^HSI", "Hang Seng", "Hong Kong", 22.3, 114.2),
    ("^KS11", "KOSPI", "Seoul", 37.6, 127.0), ("^N225", "Nikkei 225", "Tokyo", 35.7, 139.7),
    ("^AXJO", "ASX 200", "Sydney", -33.9, 151.2),
]

LAND = [  # rough coastlines (lon, lat) for the dot map: good enough to read the continents
    [(-168, 66), (-162, 70), (-140, 70), (-125, 72), (-95, 72), (-80, 73), (-62, 66), (-55, 52), (-66, 45),
     (-70, 42), (-76, 35), (-81, 30), (-80, 25), (-83, 29), (-90, 30), (-97, 26), (-97, 21), (-92, 18), (-88, 15),
     (-83, 9), (-78, 8), (-80, 8), (-86, 12), (-92, 15), (-105, 20), (-110, 24), (-112, 31), (-117, 33),
     (-121, 36), (-124, 40), (-124, 48), (-130, 55), (-140, 60), (-152, 58), (-160, 58), (-165, 62)],
    [(-55, 60), (-45, 60), (-20, 70), (-20, 80), (-40, 83), (-60, 82), (-70, 76), (-55, 68)],
    [(-24, 64), (-14, 64), (-14, 66), (-22, 66.5)],
    [(-80, 8), (-72, 12), (-62, 10), (-50, 2), (-35, -5), (-35, -10), (-40, -22), (-48, -27), (-58, -38),
     (-65, -42), (-68, -50), (-72, -54), (-75, -48), (-73, -38), (-71, -28), (-70, -18), (-76, -14), (-81, -5),
     (-80, 0), (-78, 7)],
    [(-10, 36), (-9, 43), (-2, 44), (-5, 48), (2, 51), (5, 53), (8, 54), (10, 57), (5, 58), (5, 62), (15, 69),
     (25, 71), (30, 70), (40, 68), (45, 68), (60, 68), (60, 45), (50, 45), (40, 41), (28, 41), (26, 39), (23, 36),
     (20, 40), (15, 38), (12, 44), (8, 44), (3, 43), (-1, 37)],
    [(-6, 50), (2, 51), (0, 53), (-2, 56), (-3, 58.5), (-6, 58), (-5, 54), (-5, 52)],
    [(-10, 52), (-6, 52), (-6, 55), (-8, 55.3), (-10, 54)],
    [(-17, 21), (-10, 30), (-6, 36), (10, 37), (11, 33), (20, 31), (32, 31), (35, 28), (43, 12), (51, 12),
     (51, 10), (40, -3), (40, -15), (35, -24), (32, -29), (27, -34), (20, -35), (18, -30), (12, -17), (13, -6),
     (9, -1), (9, 4), (5, 6), (-4, 5), (-8, 4), (-13, 8), (-17, 14)],
    [(44, -25), (47, -25), (50, -15), (49, -12), (44, -17)],
    [(26, 41), (36, 36), (35, 32), (34, 28), (43, 13), (52, 16), (57, 22), (60, 25), (67, 25), (72, 21), (77, 8),
     (80, 13), (80, 16), (87, 21), (92, 22), (94, 16), (98, 8), (100, 3), (104, 1), (103, 10), (106, 10),
     (109, 12), (108, 21), (117, 23), (122, 30), (121, 40), (126, 38), (129, 35), (130, 43), (135, 44),
     (141, 52), (140, 58), (150, 59), (156, 57), (163, 62), (180, 66), (180, 70), (140, 73), (110, 77),
     (100, 78), (80, 73), (68, 70), (60, 69), (60, 45), (50, 45), (40, 41)],
    [(130, 31), (135, 33), (141, 35), (142, 40), (141, 45), (144, 44), (140, 41), (136, 36), (131, 34)],
    [(95, 5), (98, 4), (106, -6), (104, -6), (96, 2)],
    [(109, 1), (110, -3), (116, -4), (119, 1), (117, 7), (113, 4)],
    [(106, -6), (114, -8), (106, -7.5)],
    [(131, -1), (141, -3), (150, -10), (141, -9), (134, -4)],
    [(120, 18), (122, 18), (126, 7), (122, 7), (120, 14)],
    [(114, -22), (114, -34), (118, -35), (124, -33), (131, -31), (138, -35), (141, -38), (147, -39),
     (150, -37), (153, -30), (153, -25), (146, -19), (142, -11), (136, -12), (131, -11), (126, -14), (122, -18)],
    [(172, -34), (178, -38), (174, -41), (167, -46), (171, -44)],
]


def _inside(x, y, poly):
    hit = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def world_map_svg(rows):
    """Dotted world map; each market is a glowing dot, green up / red down, bigger = bigger move."""
    W, H, top, bottom = 360, 150, 80, -58
    px = lambda lon: (lon + 180) / 360 * W
    py = lambda lat: (top - lat) / (top - bottom) * H
    dots = []
    for lat in range(top - 2, bottom, -3):
        for lon in range(-179, 180, 3):
            if any(_inside(lon, lat, p) for p in LAND):
                dots.append(f'<circle cx="{px(lon):.1f}" cy="{py(lat):.1f}" r="1.05"/>')
    marks = ""
    for r in rows:
        if r["q"] is None:
            continue
        chg = r["q"]["change"]
        col = "#4ade80" if chg >= 0 else "#f87171"
        rad = 2.2 + min(abs(chg), 3) * 1.1
        x, y = px(r["lon"]), py(r["lat"])
        marks += (f'<g><title>{esc(r["name"])} ({esc(r["city"])}) {chg:+.2f}%</title>'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad * 2.6:.1f}" fill="{col}" opacity=".18" filter="url(#blur)"/>'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" fill="{col}" opacity=".9"/></g>')
    return (f'<svg class="map" viewBox="0 0 {W} {H}"><defs><filter id="blur"><feGaussianBlur stdDeviation="2.2"/>'
            f'</filter></defs><g fill="rgba(255,255,255,.3)">{"".join(dots)}</g>{marks}</svg>')


def bar_list(rows):
    """The list beside the map: each market with a bar as long as its move."""
    top = max([abs(r["q"]["change"]) for r in rows if r["q"]] or [1]) or 1
    out = ""
    for r in sorted([r for r in rows if r["q"]], key=lambda r: -r["q"]["change"]):
        chg = r["q"]["change"]
        out += (f'<div class="bl"><span class="bln">{esc(r["name"])}<i>{esc(r["city"])}</i></span>'
                f'<span class="blbar"><b class="{"up" if chg >= 0 else "down"}" style="width:{abs(chg) / top * 100:.0f}%">'
                f'</b></span><span class="blv {"up" if chg >= 0 else "down"}">{chg:+.2f}%</span></div>')
    return out


# ---- sectors, market mood donut, heat grid, 20-day bars
SECTORS = [("XLK", "Tech"), ("XLC", "Communication"), ("XLY", "Consumer (wants)"), ("XLP", "Consumer (needs)"),
           ("XLF", "Banks & finance"), ("XLV", "Health"), ("XLI", "Industrials"), ("XLE", "Energy"),
           ("XLB", "Materials"), ("XLU", "Utilities"), ("XLRE", "Real estate")]
HEAT = [("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow"), ("^RUT", "Russell"), ("GC=F", "Gold"),
        ("CL=F", "Oil"), ("BTC-USD", "Bitcoin"), ("^TNX", "10-yr yield")]


def sector_svg(rows, w=360):
    rows = sorted([r for r in rows if r[2] is not None], key=lambda r: -r[2])
    if not rows:
        return '<div class="dim">Sector data unavailable right now.</div>'
    rh, lw = 22, 118
    h = rh * len(rows) + 8
    top = max(abs(r[2]) for r in rows) or 1
    mid = lw + (w - lw - 44) / 2
    half = (w - lw - 44) / 2
    out = f'<line x1="{mid}" x2="{mid}" y1="0" y2="{h}" stroke="rgba(255,255,255,.2)"/>'
    for i, (_, name, chg) in enumerate(rows):
        y = 4 + i * rh
        bw = abs(chg) / top * half
        col = "#4ade80" if chg >= 0 else "#f87171"
        x = mid if chg >= 0 else mid - bw
        out += (f'<text x="0" y="{y + 14}" font-size="11" fill="rgba(255,255,255,.75)">{esc(name)}</text>'
                f'<rect x="{x:.1f}" y="{y + 4}" width="{max(bw, 1.5):.1f}" height="13" rx="4" fill="{col}" opacity=".85"/>'
                f'<text x="{w}" y="{y + 14}" font-size="11" text-anchor="end" fill="{col}" '
                f'font-weight="600">{chg:+.2f}%</text>')
    return f'<svg class="chart" viewBox="0 0 {w} {h}">{out}</svg>'


def donut_svg(up, down):
    total = up + down or 1
    share = up / total
    r, c = 42, 2 * math.pi * 42
    mood = ("Mostly up" if share >= .65 else "Mostly down" if share <= .35 else "Mixed")
    return (f'<div class="donut"><svg viewBox="0 0 110 110"><circle cx="55" cy="55" r="{r}" fill="none" '
            f'stroke="#f87171" stroke-width="13" opacity=".85"/><circle cx="55" cy="55" r="{r}" fill="none" '
            f'stroke="#4ade80" stroke-width="13" stroke-dasharray="{share * c:.1f} {c:.1f}" '
            f'transform="rotate(-90 55 55)" stroke-linecap="butt"/>'
            f'<text x="55" y="55" text-anchor="middle" font-size="20" font-weight="700" fill="#fff">{share * 100:.0f}%</text>'
            f'<text x="55" y="71" text-anchor="middle" font-size="9.5" fill="rgba(255,255,255,.6)">went up</text></svg>'
            f'<div class="dleg"><div class="dmood">{mood}</div><div><i class="dot up"></i>{up} up</div>'
            f'<div><i class="dot down"></i>{down} down</div></div></div>')


def heat_grid(rows):
    """Last 5 daily moves of each asset as coloured cells (darker = bigger move)."""
    head = '<tr><th></th>' + "".join(f"<th>{c}</th>" for c in ("−4", "−3", "−2", "−1", "Last")) + "</tr>"
    body = ""
    for sym, name in rows:
        q = q_or_none(sym)
        if not q or len(q["closes"]) < 6:
            continue
        cl = q["closes"][-6:]
        cells = ""
        for a, b in zip(cl, cl[1:]):
            chg = (b - a) / a * 100
            k = min(abs(chg) / 2.5, 1)
            col = f"rgba(74,222,128,{.12 + k * .7:.2f})" if chg >= 0 else f"rgba(248,113,113,{.12 + k * .7:.2f})"
            cells += f'<td style="background:{col}">{chg:+.1f}</td>'
        body += f"<tr><th>{esc(name)}</th>{cells}</tr>"
    return f'<table class="heat">{head}{body}</table>' if body else '<div class="dim">Unavailable right now.</div>'


def bars_svg(sym, n=20, w=360, h=120):
    q = q_or_none(sym)
    if not q or len(q["closes"]) < n + 1:
        return '<div class="dim">Unavailable right now.</div>', 0
    cl = q["closes"][-(n + 1):]
    ch = [(b - a) / a * 100 for a, b in zip(cl, cl[1:])]
    top = max(abs(c) for c in ch) or 1
    mid = h / 2
    bw = w / n
    out = f'<line x1="0" x2="{w}" y1="{mid}" y2="{mid}" stroke="rgba(255,255,255,.2)"/>'
    for i, c in enumerate(ch):
        bh = abs(c) / top * (mid - 6)
        col = "#4ade80" if c >= 0 else "#f87171"
        out += (f'<rect x="{i * bw + bw * .18:.1f}" y="{(mid - bh) if c >= 0 else mid:.1f}" width="{bw * .64:.1f}" '
                f'height="{max(bh, 1):.1f}" rx="2.5" fill="{col}" opacity=".9"><title>{c:+.2f}%</title></rect>')
    return f'<svg class="chart" viewBox="0 0 {w} {h}">{out}</svg>', (cl[-1] - cl[0]) / cl[0] * 100


# ---- news: written stories from agents/myos_news.py (Claude Haiku on GitHub), headlines as a fallback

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
    return f"{mins}m ago" if mins < 60 else f"{mins // 60}h ago" if mins < 2880 else f"{mins // 1440}d ago"


def written_news(now):
    """reports/myos/news.json if it is less than 30 hours old, else None."""
    p = REPO / "reports" / "myos" / "news.json"
    try:
        d = json.loads(p.read_text())
        written = datetime.fromisoformat(d["written_utc"]).astimezone(NY)
    except Exception:
        return None
    if (now - written).total_seconds() > 30 * 3600 or not d.get("sections"):
        return None
    d["written"] = written
    return d


def story_html(s, now):
    try:
        when = datetime.fromisoformat(s["when"]).astimezone(NY) if s.get("when") else None
    except Exception:
        when = None
    mood = s.get("mood", "neutral")
    return (f'<article class="story"><div class="shead"><i class="mood {esc(mood)}"></i>'
            f'<h3>{esc(s["headline"])}</h3></div>'
            f'<p>{esc(s["what"])}</p>'
            f'<p class="why"><b>Why it matters:</b> {esc(s["why"])}</p>'
            f'<p class="next"><b>What\'s next:</b> {esc(s["next"])}</p>'
            f'<a class="src" href="{esc(s["link"])}">{esc(s["source"])} · {ago(when, now)} · read ↗</a></article>')


def news_cards(now):
    d = written_news(now)
    if d:
        cards = [card(sec["name"], "".join(story_html(s, now) for s in sec["stories"]),
                      note="Written by Claude Haiku from the publishers' own summaries (CNBC, BBC, MarketWatch, "
                           "Cointelegraph), 3 times a day. The dot: green = good news for markets, red = bad, "
                           "grey = neutral. Tap 'read' for the full article.")
                 for sec in d["sections"]]
        return d, cards
    cards = []
    for title, q, n in NEWS:
        try:
            items = headlines(q, n)
        except Exception:
            items = []
        rows = "".join(
            f'<a class="news" href="{esc(i["link"])}"><div class="ntitle">{esc(i["title"])}</div>'
            f'<div class="nmeta">{esc(i["source"])} · {ago(i["when"], now)}</div></a>' for i in items
        ) or '<div class="dim">Headlines unavailable right now.</div>'
        cards.append(card(title, rows))
    return None, cards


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
        try:
            when = datetime.strptime(t, "%I:%M%p").strftime("%-I:%M %p")
        except Exception:
            pass
        events.append({"day": "Today" if d == now.date() else "Tomorrow", "time": when,
                       "title": ev.findtext("title"), "impact": ev.findtext("impact"),
                       "forecast": ev.findtext("forecast") or "", "previous": ev.findtext("previous") or ""})
    return events[:8]


def build_brief():
    now = datetime.now(NY)
    prefetch([s for s, _ in MARKETS + CRYPTO + SECTORS] + [w[0] for w in WORLD])
    world = [{"sym": s, "name": n, "city": c, "lat": la, "lon": lo, "q": q_or_none(s)} for s, n, c, la, lo in WORLD]
    sectors = [(s, n, (q_or_none(s) or {}).get("change")) for s, n in SECTORS]
    moves = [q["change"] for q in (q_or_none(s) for s, _ in MARKETS + CRYPTO + SECTORS) if q] + \
            [r["q"]["change"] for r in world if r["q"]]
    up, down = sum(1 for m in moves if m >= 0), sum(1 for m in moves if m < 0)
    nas_bars, nas_20 = bars_svg("^IXIC")
    vix = q_or_none("^VIX")
    vix_word = ""
    if vix:
        v = vix["price"]
        vix_word = ("calm" if v < 15 else "normal" if v < 20 else "nervous" if v < 30 else "fearful")

    news, ncards = news_cards(now)
    overview = ""
    if news and news.get("overview"):
        overview = card("Today in one paragraph",
                        f'<p class="lead">{esc(news["overview"])}</p><div class="fine">Written '
                        f'{news["written"]:%-I:%M %p} NY by Claude Haiku from today\'s news feeds.</div>',
                        note="A short summary of the day across every news section below, written only from the "
                             "publishers' own summaries. Not investment advice.", cls="wide hero", cid="overview")

    cal = calendar(now)
    cal_rows = "".join(
        f'<div class="ev"><span class="evtime">{esc(e["day"])} {esc(e["time"])}</span>'
        f'<span class="evtitle"><i class="imp {e["impact"].lower()}"></i>{esc(e["title"])}</span>'
        f'<span class="evnum">{esc(e["forecast"]) and "f " + esc(e["forecast"])}'
        f'{" · p " + esc(e["previous"]) if e["previous"] else ""}</span></div>' for e in cal
    ) or '<div class="dim">No big US events today or tomorrow.</div>'

    chips = "".join(f'<a href="#{a}" target="_self">{t}</a>' for a, t in
                    (("markets", "Markets"), ("world", "World"), ("sectors", "Sectors"), ("news", "News"),
                     ("calendar", "Calendar")))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}</style></head><body>
<header><div><div class="kicker">DAILY BRIEF</div><h1>{now:%A, %B %-d}</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<nav class="chips">{chips}</nav>
<div class="dash">
{overview}
{card("Markets", f'<div class="grid">{tiles(MARKETS)}</div>',
      "Each tile: today's price, the % change from yesterday's close (green up, red down) and a line of the last "
      "month. VIX is the 'fear gauge': under 15 calm, 15-20 normal, 20-30 nervous, over 30 fearful"
      + (f" (now {vix['price']:.1f}, {vix_word})." if vix else "."), "wide", "markets")}
{card("Market mood", donut_svg(up, down),
      f"Of the {up + down} markets, sectors and coins on this page, how many are up today. Over 65% up is a broad "
      "rally; under 35% is a broad sell-off; in between, money is moving between areas rather than in or out.")}
{card("Nasdaq: last 20 days", nas_bars + f'<div class="fine">20 days: <b class="{"up" if nas_20 >= 0 else "down"}">'
      f'{nas_20:+.2f}%</b> · each bar is one day</div>',
      "Each bar is one trading day's % move of the Nasdaq Composite, oldest on the left. Tall bars = big days. "
      "A run of red bars means the trend has turned down; mixed small bars mean a quiet market.")}
{card("World markets", f'<div class="mapwrap">{world_map_svg(world)}<div class="blist">{bar_list(world)}</div></div>',
      "Each glowing dot is a country's main stock index, at its city. Green = up today, red = down, a bigger dot = a "
      "bigger move. Asia closes first, then Europe, then the US, so overnight moves in Asia and Europe often set the "
      "mood for the US open.", "wide", "world")}
{card("Sectors (S&P 500)", sector_svg(sectors),
      "The 11 parts of the S&P 500, best to worst today (SPDR sector funds). When tech leads, the Nasdaq usually "
      "does well. When 'needs', utilities and health lead while tech lags, investors are playing safe.",
      cid="sectors")}
{card("Last 5 days", heat_grid(HEAT),
      "Daily % moves for the last 5 sessions, oldest (−4) to newest (Last). Greener = bigger gain, redder = bigger "
      "loss. A row of one colour is a strong trend; a mix is choppy. The 10-yr yield row is rates: up = borrowing "
      "costs rising, which tends to weigh on tech.")}
{card("Crypto", f'<div class="grid">{tiles(CRYPTO)}</div>',
      "Coins trade 24/7, so 'today' is the last 24 hours. Bitcoin usually leads; the others tend to move more in "
      "both directions.", "wide")}
{card("Calendar", cal_rows,
      "US economic news today and tomorrow (New York time). Red dot = high impact, orange = medium. f = forecast, "
      "p = previous. High-impact releases (CPI, jobs, Fed) can move the Nasdaq and gold sharply in seconds.",
      "wide", "calendar")}
</div>
<div class="sechead" id="news"><div class="kicker">NEWS</div><h1>What happened, and why it matters</h1></div>
<div class="cols">{''.join(ncards)}</div>
<footer>Prices: Yahoo Finance (can be delayed). News: {"written by Claude Haiku from CNBC, BBC, MarketWatch and Cointelegraph summaries" if news else "Google News"}. Calendar: Forex Factory. Nothing here is investment advice.</footer>
</body></html>"""
    (OUT / "brief.html").write_text(page)


BRIEF_CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body { margin: 0; padding: 14px 14px 20px; background: transparent; color: #f3efe7;
       font: 13px/1.45 -apple-system, BlinkMacSystemFont, sans-serif; }
header { display: flex; justify-content: space-between; align-items: flex-end; margin: 2px 4px 10px; }
.kicker { font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h1 { margin: 2px 0 0; font: 400 24px/1.1 Georgia, serif; }
.updated { font-size: 11px; color: rgba(255,255,255,.5); }
.chips { position: sticky; top: 0; z-index: 5; display: flex; gap: 6px; overflow-x: auto; padding: 6px 2px 10px;
         margin: 0 -2px; scrollbar-width: none; }
.chips::-webkit-scrollbar { display: none; }
.chips a { flex: none; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; color: #fff;
           text-decoration: none; background: rgba(30,24,18,.55); border: 1px solid rgba(255,255,255,.16);
           -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); }
.dash { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 12px; margin-bottom: 12px; }
.dash .wide { grid-column: 1 / -1; }
.card { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.11); border-radius: 16px;
        padding: 12px 14px; position: relative; box-shadow: inset 0 1px 0 rgba(255,255,255,.06); scroll-margin-top: 52px; }
.cols .card { margin-bottom: 12px; }
.hero { background: linear-gradient(135deg, rgba(249,184,98,.16), rgba(255,255,255,.05)); border-color: rgba(249,184,98,.3); }
.chead { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
h2 { margin: 0 0 9px; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
     color: rgba(255,255,255,.6); }
.info { position: relative; }
.info summary { list-style: none; cursor: pointer; width: 18px; height: 18px; border-radius: 50%;
                border: 1px solid rgba(255,255,255,.35); color: rgba(255,255,255,.7); font: italic 700 11px/16px Georgia, serif;
                text-align: center; }
.info summary::-webkit-details-marker { display: none; }
.info[open] summary { background: #f9b862; color: #1b130b; border-color: #f9b862; }
.info div { position: absolute; right: 0; top: 24px; z-index: 6; width: min(290px, 80vw); padding: 10px 12px;
            border-radius: 12px; background: rgba(28,22,16,.96); border: 1px solid rgba(249,184,98,.35);
            font-size: 12px; line-height: 1.45; color: #f3efe7; box-shadow: 0 10px 30px rgba(0,0,0,.4); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(132px, 1fr)); gap: 8px; }
.tile { background: rgba(0,0,0,.22); border: 1px solid rgba(255,255,255,.06); border-radius: 12px; padding: 8px 10px 4px; }
.tname { font-size: 11px; color: rgba(255,255,255,.62); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.trow { display: flex; justify-content: space-between; align-items: center; gap: 6px; }
.tprice { font: 650 16px -apple-system, sans-serif; font-variant-numeric: tabular-nums; margin-top: 2px; }
.badge { font-size: 10px; font-weight: 700; padding: 2px 6px; border-radius: 999px; white-space: nowrap;
         font-variant-numeric: tabular-nums; }
.badge.up { background: rgba(74,222,128,.15); } .badge.down { background: rgba(248,113,113,.15); }
.up { color: #4ade80; } .down { color: #f87171; } .dim { color: rgba(255,255,255,.45); }
.spark { width: 100%; height: 30px; display: block; margin-top: 2px; }
.chart { width: 100%; height: auto; display: block; }
.fine { font-size: 11px; color: rgba(255,255,255,.5); margin-top: 6px; }
.lead { margin: 0; font: 15px/1.55 Georgia, serif; color: #fff; }
.mapwrap { display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(200px, 1fr); gap: 14px; align-items: center; }
.map { width: 100%; height: auto; display: block; }
.bl { display: grid; grid-template-columns: 96px 1fr 52px; gap: 8px; align-items: center; padding: 3px 0; font-size: 12px; }
.bln i { display: block; font-style: normal; font-size: 10px; color: rgba(255,255,255,.45); }
.blbar { height: 6px; border-radius: 3px; background: rgba(255,255,255,.08); overflow: hidden; }
.blbar b { display: block; height: 100%; border-radius: 3px; }
.blbar b.up { background: #4ade80; } .blbar b.down { background: #f87171; }
.blv { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; }
.donut { display: flex; align-items: center; gap: 16px; }
.donut svg { width: 120px; height: 120px; flex: none; }
.dleg { font-size: 12.5px; line-height: 1.9; }
.dmood { font: 18px Georgia, serif; color: #fff; }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
.dot.up { background: #4ade80; } .dot.down { background: #f87171; }
.heat { width: 100%; border-collapse: separate; border-spacing: 3px; font-size: 11px; font-variant-numeric: tabular-nums; }
.heat th { font-weight: 600; color: rgba(255,255,255,.55); text-align: left; font-size: 10.5px; white-space: nowrap; }
.heat td { text-align: center; padding: 5px 2px; border-radius: 6px; color: #fff; }
.sechead { margin: 6px 4px 10px; scroll-margin-top: 52px; }
.cols { columns: 2 320px; column-gap: 12px; }
.cols .card { break-inside: avoid; }
.story { padding: 10px 0; border-top: 1px solid rgba(255,255,255,.08); }
.story:first-of-type { border-top: 0; padding-top: 0; }
.shead { display: flex; gap: 8px; align-items: baseline; }
.story h3 { margin: 0 0 4px; font: 600 14px/1.35 -apple-system, sans-serif; color: #fff; }
.story p { margin: 0 0 5px; font-size: 12.8px; color: rgba(255,255,255,.82); }
.story p b { color: #f9b862; font-weight: 600; }
.mood { flex: none; width: 8px; height: 8px; border-radius: 50%; background: #9a958c; transform: translateY(-1px); }
.mood.up { background: #4ade80; box-shadow: 0 0 8px #4ade80; } .mood.down { background: #f87171; box-shadow: 0 0 8px #f87171; }
.src { font-size: 11px; color: rgba(255,255,255,.45); text-decoration: none; }
.src:hover { color: #f9b862; }
.news { display: block; text-decoration: none; color: inherit; padding: 7px 0; border-top: 1px solid rgba(255,255,255,.07); }
.news:first-of-type { border-top: 0; padding-top: 0; }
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
@media (max-width: 640px) {
  .mapwrap { grid-template-columns: 1fr; }
  .dash { grid-template-columns: 1fr; }
}
"""


# ====================================================================== LINKS

# The Links tab: shortcuts to everything used day to day. No account ids, keys or webhook URLs (public site).
REPO_URL = "https://github.com/jayryd7-gif/ai-trading-agent"
LINKS = [
    ("Trading", [
        ("📓", "Trading Journal", "Nasdaq + gold", f"{REPO_URL}/blob/main/AUTOMATED-TRADING-JOURNAL.md"),
        ("📈", "TradingView chart", "MAMBA scripts", "https://www.tradingview.com/chart/RNccOxP2/"),
        ("🔔", "TradingView alerts", "check they're on", "https://www.tradingview.com/chart/RNccOxP2/#alerts"),
        ("🔁", "TradersPost", "paper accounts + fills", "https://app.traderspost.io/app/dashboard"),
        ("🏦", "Tradeify", "prop account", "https://tradeify.co/"),
        ("📅", "Economic calendar", "Forex Factory", "https://www.forexfactory.com/calendar"),
        ("🥇", "Gold chart", "MGC 5-minute", "https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5"),
        ("📊", "Main dashboard", "all agents", f"{REPO_URL}/blob/main/DASHBOARD.md"),
    ]),
    ("Claude + code", [
        ("✳️", "Claude", "chat", "https://claude.ai/new"),
        ("💻", "Claude Code", "on the web", "https://claude.ai/code"),
        ("⚙️", "GitHub Actions", "is everything running?", f"{REPO_URL}/actions"),
        ("🗂️", "My GitHub", "all repos", "https://github.com/jayryd7-gif?tab=repositories"),
        ("🟣", "Obsidian", "notes vault", "obsidian://open?vault=Obsidian%20Vault"),
    ]),
    ("Business", [
        ("▶️", "YouTube Studio", "channels + views", "https://studio.youtube.com/"),
        ("📚", "Amazon KDP", "books", "https://kdp.amazon.com/en_US/bookshelf"),
        ("🧾", "Seller Central", "cancel the subscription!", "https://sellercentral.amazon.com/"),
        ("🛍️", "Etsy shop", "shop manager", "https://www.etsy.com/your/shops/me/dashboard"),
    ]),
]

LINKS_CSS = """
* { box-sizing: border-box; }
body { margin: 0; padding: 14px 14px 20px; color: #f3efe7;
       font: 13px/1.35 -apple-system, BlinkMacSystemFont, sans-serif; background: transparent; }
h1 { margin: 2px 4px 2px; font: 400 22px/1.1 Georgia, serif; color: #fff; }
.kicker { margin: 0 4px; font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h2 { margin: 18px 4px 8px; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
     color: rgba(255,255,255,.6); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
a { display: flex; gap: 10px; align-items: center; padding: 12px; border-radius: 14px; text-decoration: none;
    color: #fff; background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.14); }
a:active { background: rgba(249,184,98,.3); }
.i { font-size: 22px; width: 28px; text-align: center; }
.t { font-weight: 650; font-size: 13.5px; }
.s { font-size: 11px; color: rgba(255,255,255,.6); }
@media (max-width: 360px) { .grid { grid-template-columns: 1fr; } }
"""


def build_links():
    """The Links page: one-tap shortcuts (Mac right pane via Links / ⌘3, phone Links tab)."""
    secs = "".join(
        f'<h2>{esc(name)}</h2><div class="grid">' + "".join(
            f'<a href="{esc(url)}"><span class="i">{icon}</span><span><div class="t">{esc(title)}</div>'
            f'<div class="s">{esc(sub)}</div></span></a>' for icon, title, sub, url in items) + "</div>"
        for name, items in LINKS)
    (OUT / "links.html").write_text(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{LINKS_CSS}</style></head><body>'
        f'<div class="kicker">SHORTCUTS</div><h1>Everything in one tap</h1>{secs}</body></html>')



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
    if what in ("links", "all"):
        build_links()
    print("ok", what)
