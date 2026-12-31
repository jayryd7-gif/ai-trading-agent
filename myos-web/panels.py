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


def web(u):
    """A link from a feed, only if it is a normal web page (http or https). Anything else goes nowhere ("#")."""
    u = str(u or "").strip()
    return u if re.match(r"https?://[^/\s]", u, re.I) else "#"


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
    qd = res["indicators"]["quote"][0]
    pairs = [(t, c) for t, c in zip(res.get("timestamp") or [], qd["close"]) if c is not None]
    vols = [v for v in (qd.get("volume") or []) if v]
    hl = [(h, l) for h, l in zip(qd.get("high") or [], qd.get("low") or []) if h and l]
    closes = [c for _, c in pairs]
    price = meta.get("regularMarketPrice") or closes[-1]
    prev = closes[-2] if len(closes) > 1 else meta.get("chartPreviousClose") or price
    q = {"price": price, "change": (price - prev) / prev * 100 if prev else 0, "closes": closes,
         "volume": vols[-1] if vols else meta.get("regularMarketVolume"),
         "highs": [h for h, _ in hl], "lows": [l for _, l in hl]}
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


# ---- chart links: coins open on Coinbase, everything else on TradingView
TV_SYMBOLS = {"^GSPC": "SP:SPX", "^IXIC": "NASDAQ:IXIC", "^DJI": "DJ:DJI", "^RUT": "TVC:RUT", "NQ=F": "CME_MINI:NQ1!",
              "^VIX": "CBOE:VIX", "^TNX": "TVC:US10Y", "DX-Y.NYB": "TVC:DXY", "GC=F": "COMEX:GC1!", "CL=F": "NYMEX:CL1!", "SI=F": "COMEX:SI1!", "HG=F": "COMEX:HG1!",
              "PL=F": "NYMEX:PL1!", "PA=F": "NYMEX:PA1!",
              "^GSPTSE": "TSX:TSX", "^MXX": "BMV:ME", "^BVSP": "BMFBOVESPA:IBOV", "^FTSE": "TVC:UKX", "^FCHI": "EURONEXT:PX1",
              "^GDAXI": "XETR:DAX", "^BSESN": "BSE:SENSEX", "000001.SS": "SSE:000001", "^HSI": "TVC:HSI",
              "^KS11": "TVC:KOSPI", "^N225": "TVC:NI225", "^AXJO": "ASX:XJO", "BRK-B": "NYSE:BRK.B"}


def coin_url(name):
    slug = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return f"https://www.coinbase.com/price/{slug}"


def chart_url(sym, name=""):
    """Yahoo-style symbol -> its chart: Coinbase for coins (BTC-USD), TradingView for everything else."""
    if sym.endswith("-USD"):
        return coin_url(name or sym[:-4])
    tv = TV_SYMBOLS.get(sym) or sym.replace("^", "").replace("-", ".")
    return "https://www.tradingview.com/chart/?symbol=" + urllib.parse.quote(tv, safe=":!")


def chart_link(url):
    where = "Coinbase" if "coinbase.com" in url else "CoinGecko" if "coingecko.com" in url else "TradingView"
    return f'<a class="pchart" href="{esc(url)}">Open the chart on {where} ↗</a>'


def tiles(symbols):
    out = []
    for sym, name in symbols:
        q = q_or_none(sym)
        if not q:
            out.append(f'<div class="tile"><div class="tname">{esc(name)}</div><div class="tprice dim">n/a</div></div>')
            continue
        out.append(
            f'<a class="tile" href="{esc(chart_url(sym, name))}"><div class="trow"><div class="tname">{esc(name)}</div>{badge(q["change"])}</div>'
            f'<div class="tprice">{fmt_price(sym, q["price"])}</div>'
            f'{sparkline(q["closes"][-22:], q["change"] >= 0)}</a>')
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
        pop = (f'<div class="ph"><i class="dot" style="background:{col}"></i>{esc(r["name"])}</div>'
               f'<div class="pm">{esc(r["city"])} · today <b class="{"up" if chg >= 0 else "down"}">{chg:+.2f}%</b> · '
               f'{r["q"]["price"]:,.2f}</div>' + chart_link(chart_url(r["sym"])))
        marks += (f'<g class="pin" data-pop="{esc(pop)}"><circle cx="{x:.1f}" cy="{y:.1f}" r="9" fill="transparent"/>'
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
        pop = (f'<div class="ph"><i class="dot {"up" if chg >= 0 else "down"}"></i>{esc(r["name"])}</div>'
               f'<div class="pm">{esc(r["city"])} · today <b class="{"up" if chg >= 0 else "down"}">{chg:+.2f}%</b> · '
               f'{r["q"]["price"]:,.2f}</div>' + chart_link(chart_url(r["sym"])))
        out += (f'<div class="bl pin" data-pop="{esc(pop)}"><span class="bln">{esc(r["name"])}<i>{esc(r["city"])}</i></span>'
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
    for i, (sym, name, chg) in enumerate(rows):
        y = 4 + i * rh
        bw = abs(chg) / top * half
        col = "#4ade80" if chg >= 0 else "#f87171"
        x = mid if chg >= 0 else mid - bw
        url = chart_url(sym) if sym.isupper() else f"https://www.coingecko.com/en/categories/{sym}"
        pop = (f'<div class="ph"><i class="dot {"up" if chg >= 0 else "down"}"></i>{esc(name)}</div>'
               f'<div class="pm">{esc(sym if sym.isupper() else "Crypto sector")} · <b class="{"up" if chg >= 0 else "down"}">'
               f'{chg:+.2f}%</b> today</div>' + chart_link(url))
        out += (f'<g class="pin" data-pop="{esc(pop)}"><rect x="0" y="{y}" width="{w}" height="{rh}" fill="transparent"/>'
                f'<text x="0" y="{y + 14}" font-size="11" fill="rgba(255,255,255,.75)">{esc(name)}</text>'
                f'<rect x="{x:.1f}" y="{y + 4}" width="{max(bw, 1.5):.1f}" height="13" rx="4" fill="{col}" opacity=".85"/>'
                f'<text x="{w}" y="{y + 14}" font-size="11" text-anchor="end" fill="{col}" '
                f'font-weight="600">{chg:+.2f}%</text></g>')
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
        moves = [(b - a) / a * 100 for a, b in zip(cl, cl[1:])]
        pop = (f'<div class="ph"><i class="dot {"up" if sum(moves) >= 0 else "down"}"></i>{esc(name)}</div>'
               f'<div class="pm">Last 5 days: <b class="{"up" if sum(moves) >= 0 else "down"}">{sum(moves):+.2f}%</b> in all · '
               f'now {fmt_price(sym, q["price"])}</div>' + chart_link(chart_url(sym, name)))
        body += f'<tr class="pin" data-pop="{esc(pop)}"><th>{esc(name)}</th>{cells}</tr>'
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
            f'<a class="src" href="{esc(web(s["link"]))}">{esc(s["source"])} · {ago(when, now)} · read ↗</a></article>')


PUB_FEEDS = [  # (section, [(publisher, RSS feed)]) - free; each story shows the publisher's own summary
    ("World", [("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml")]),
    ("Economy & the Fed", [("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html")]),
    ("Stocks", [("CNBC", "https://www.cnbc.com/id/15839069/device/rss/rss.html"),
                ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories")]),
    ("Business", [("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
                  ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml")]),
    ("Crypto", [("Cointelegraph", "https://cointelegraph.com/rss")]),
    ("Tech & AI", [("CNBC", "https://www.cnbc.com/id/19854910/device/rss/rss.html")]),
]


def _clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def publisher_news(now, per_section=5):
    """[(section, [story])] straight from the publishers' RSS feeds: headline + their own short summary."""
    out = []
    for name, feeds in PUB_FEEDS:
        items, seen = [], set()
        for source, url in feeds:
            try:
                root = ET.fromstring(get(url, timeout=15))
            except Exception:
                continue
            for it in list(root.iter("item"))[:12]:
                title, desc = _clean(it.findtext("title")), _clean(it.findtext("description"))
                if not title or len(desc) < 40 or title.lower()[:50] in seen:
                    continue
                seen.add(title.lower()[:50])
                try:
                    when = parsedate_to_datetime(it.findtext("pubDate")).astimezone(NY)
                except Exception:
                    when = None
                if len(desc) > 420:
                    desc = desc[:420].rsplit(" ", 1)[0] + "…"
                items.append({"title": title, "desc": desc, "source": source,
                              "link": (it.findtext("link") or "#").strip(), "when": when})
        items.sort(key=lambda i: i["when"] or datetime(2000, 1, 1, tzinfo=NY), reverse=True)
        out.append((name, items[:per_section]))
    return out


def pub_story(i, now):
    return (f'<article class="story"><div class="shead"><h3>{esc(i["title"])}</h3></div><p>{esc(i["desc"])}</p>'
            f'<a class="src" href="{esc(web(i["link"]))}">{esc(i["source"])} · {ago(i["when"], now)} · read ↗</a></article>')


def news_cards(now):
    d = written_news(now)
    if d:
        cards = [card(sec["name"], "".join(story_html(s, now) for s in sec["stories"]),
                      note="Written by Claude Haiku from the publishers' own summaries (CNBC, BBC, MarketWatch, "
                           "Cointelegraph), 3 times a day. The dot: green = good news for markets, red = bad, "
                           "grey = neutral. Tap 'read' for the full article.")
                 for sec in d["sections"]]
        return d, cards
    pub = publisher_news(now)
    if sum(len(v) for _, v in pub) >= 6:
        return None, [card(name, "".join(pub_story(i, now) for i in items) or '<div class="dim">Unavailable right now.</div>',
                           note=f"The newest {name.lower()} stories with the publisher's own summary (free RSS feeds from "
                                "BBC, CNBC, MarketWatch and Cointelegraph). Tap 'read' for the full article.")
                      for name, items in pub]
    cards = []
    for title, q, n in NEWS:
        try:
            items = headlines(q, n)
        except Exception:
            items = []
        rows = "".join(
            f'<a class="news" href="{esc(web(i["link"]))}"><div class="ntitle">{esc(i["title"])}</div>'
            f'<div class="nmeta">{esc(i["source"])} · {ago(i["when"], now)}</div></a>' for i in items
        ) or '<div class="dim">Headlines unavailable right now.</div>'
        cards.append(card(title, rows))
    return None, cards


def calendar(now):
    """High and medium impact US events today and tomorrow (Forex Factory; its feed is in UTC, shown here in NY time)."""
    days = {now.date(): "Today", (now + timedelta(days=1)).date(): "Tomorrow"}
    return [{"day": days[e["dt"].date()], "time": e["time"], "title": e["title"], "impact": e["impact"],
             "forecast": e["forecast"], "previous": e["previous"]} for e in ff_events(now) if e["dt"].date() in days][:8]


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

    stocks = stock_bubbles()
    curve, curve_note = yield_curve()
    news, ncards = news_cards(now)
    overview = ""
    if news and news.get("overview"):
        overview = card("Today in one paragraph",
                        f'<p class="lead">{esc(news["overview"])}</p><div class="fine">Written '
                        f'{news["written"]:%-I:%M %p} NY by Claude Haiku from today\'s news feeds.</div>',
                        note="A short summary of the day across every news section below, written only from the "
                             "publishers' own summaries. Not investment advice.", cls="wide hero", cid="overview")

    cal = calendar(now)
    since_c, watch_c, clock_c, more_js = brief_extras()
    glance_c = safe_card(lambda: glance_card(now, ncards, cal), "Today at a glance")
    rotation_c = safe_card(rotation_card, "Sector rotation")
    insiders_c = safe_card(lambda: insiders_card(now), "Insider moves")
    cal_rows = "".join(
        f'<div class="ev"><span class="evtime">{esc(e["day"])} {esc(e["time"])}</span>'
        f'<span class="evtitle"><i class="imp {e["impact"].lower()}"></i>{esc(e["title"])}</span>'
        f'<span class="evnum">{esc(e["forecast"]) and "f " + esc(e["forecast"])}'
        f'{" · p " + esc(e["previous"]) if e["previous"] else ""}</span></div>' for e in cal
    ) or '<div class="dim">No big US events today or tomorrow.</div>'

    chips = "".join(f'<a href="#{a}" target="_self">{t}</a>' for a, t in
                    (("glance", "Today"), ("since", "Since last look"), ("watch", "Watchlist"), ("markets", "Markets"), ("vol", "Volatility"), ("stocks", "Stocks"), ("insiders", "Insiders"), ("world", "World"), ("bonds", "Bonds"), ("sectors", "Sectors"), ("rotation", "Rotation"), ("news", "News"),
                     ("clock", "Market hours"), ("calendar", "Calendar")))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}{EXTRA_CSS}{BRIEF_MORE_CSS}{VOL_CSS}{BRIEF5_CSS}{LOOK_CSS}{FRONT_CSS}</style></head><body>
<header><div><div class="kicker">DAILY BRIEF</div><h1>{now:%A, %B %-d}</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY<br><button class="sw" id="readbtn">Aa Reading view</button></div></header>
<nav class="chips">{chips}</nav>
<div class="dash">
{glance_c}
{since_c}
{overview}
{watch_c}
{card("Markets", f'<div class="grid">{tiles(MARKETS)}</div>',
      "Each tile: today's price, the % change from yesterday's close (green up, red down) and a line of the last "
      "month. VIX is the 'fear gauge': under 15 calm, 15-20 normal, 20-30 nervous, over 30 fearful"
      + (f" (now {vix['price']:.1f}, {vix_word})." if vix else "."), "wide", "markets")}
{card("Market mood", donut_svg(up, down),
      f"Of the {up + down} markets, sectors and coins on this page, how many are up today. Over 65% up is a broad "
      "rally; under 35% is a broad sell-off; in between, money is moving between areas rather than in or out.")}
{card("Volatility", vol_gauge(),
      "How wild the market is. VIX is the options market's fear gauge. The range is how far Nasdaq futures moved "
      "from high to low in the last session, compared with the last 20 sessions. Wild days (VIX 25+ or a range 1.4× "
      "normal or more) are when stops get hit fast and scripts misbehave; calm days often mean small, choppy moves.",
      cid="vol")}
{card("Nasdaq: last 20 days", nas_bars + f'<div class="fine">20 days: <b class="{"up" if nas_20 >= 0 else "down"}">'
      f'{nas_20:+.2f}%</b> · each bar is one day</div>',
      "Each bar is one trading day's % move of the Nasdaq Composite, oldest on the left. Tall bars = big days. "
      "A run of red bars means the trend has turned down; mixed small bars mean a quiet market.")}
{card("World markets", f'<div class="mapwrap">{world_map_svg(world)}<div class="blist">{bar_list(world)}</div></div>',
      "Each glowing dot is a country's main stock index, at its city. Green = up today, red = down, a bigger dot = a "
      "bigger move. Asia closes first, then Europe, then the US, so overnight moves in Asia and Europe often set the "
      "mood for the US open.", "wide", "world")}
{card("Biggest US stocks today", stocks,
      "36 of the biggest US companies. Bubble size = how many dollars of the stock traded today (where the action "
      "is); green = up, red = down, stronger colour = bigger move. Hover or long-press a bubble for the numbers.",
      "wide", "stocks")}
{insiders_c}
{card("Bond yields (US Treasury)", curve + curve_note,
      "The interest the US government pays to borrow for 3 months up to 30 years (gold = latest, grey = a month ago). "
      "Normally longer loans pay more, so the line slopes up. When short rates are above long rates (10y − 2y below "
      "zero, 'inverted') markets expect cuts or a slowdown. Rising long yields tend to weigh on tech stocks and gold.",
      cid="bonds")}
{card("Sectors (S&P 500)", sector_svg(sectors),
      "The 11 parts of the S&P 500, best to worst today (SPDR sector funds). When tech leads, the Nasdaq usually "
      "does well. When 'needs', utilities and health lead while tech lags, investors are playing safe.",
      cid="sectors")}
{rotation_c}
{card("Last 5 days", heat_grid(HEAT),
      "Daily % moves for the last 5 sessions, oldest (−4) to newest (Last). Greener = bigger gain, redder = bigger "
      "loss. A row of one colour is a strong trend; a mix is choppy. The 10-yr yield row is rates: up = borrowing "
      "costs rising, which tends to weigh on tech.")}
{card("Crypto", f'<div class="grid">{tiles(CRYPTO)}</div>',
      "Coins trade 24/7, so 'today' is the last 24 hours. Bitcoin usually leads; the others tend to move more in "
      "both directions.", "wide")}
{clock_c}
{card("Calendar", cal_rows,
      "US economic news today and tomorrow (New York time). Red dot = high impact, orange = medium. f = forecast, "
      "p = previous. High-impact releases (CPI, jobs, Fed) can move the Nasdaq and gold sharply in seconds.",
      "wide", "calendar")}
</div>
<div class="sechead" id="news"><div class="kicker">NEWS</div><h1>What happened, and why it matters</h1></div>
<div class="cols">{''.join(ncards)}</div>
<footer>Prices: Yahoo Finance (can be delayed). News: {"written by Claude Haiku from CNBC, BBC, MarketWatch and Cointelegraph summaries" if news else "the publishers' own summaries (BBC, CNBC, MarketWatch, Cointelegraph)"}. Calendar: Forex Factory. Nothing here is investment advice.</footer>
{POP_JS}{more_js}
</body></html>"""
    (OUT / "brief.html").write_text(page)


# ---------------------------------------------------------------- Brief batch 5: glance, rotation, insiders
def safe_card(fn, title):
    try:
        return fn()
    except Exception as e:
        return card(title, f'<div class="dim">Unavailable right now ({esc(type(e).__name__)}).</div>')


LOOK_CSS = """
/* the look every page shares except Trading (Dec 26, 2026): more room, plain headings, darker cards. Goes before a page's own CSS */
.dash { gap: 20px; margin-bottom: 20px; grid-template-columns: repeat(auto-fit, minmax(min(300px, 100%), 1fr)); }
.card { padding: 20px; border-radius: 20px; min-width: 0; } .dash > .card, .cols .card { background: rgba(16,13,10,.62) !important; } .cols .card { margin-bottom: 20px; }
header { margin: 6px 4px 16px; } h1 { font-size: 32px; letter-spacing: -.02em; } .updated { color: rgba(255,255,255,.85); }
h2 { font: 650 16px/1.2 -apple-system, sans-serif; letter-spacing: -.01em; text-transform: none; color: #fff; margin-bottom: 14px; }
.info summary { opacity: .5; transition: opacity .15s ease-in-out; } .info summary:hover, .info[open] summary { opacity: 1; }
.grid { gap: 12px; } .tile { border-radius: 14px; padding: 12px 14px 8px; background: rgba(0,0,0,.24); transition: transform .15s ease-in-out, background .15s ease-in-out; } .tname { color: rgba(255,255,255,.72); } .tprice { font-size: 18px; letter-spacing: -.01em; }
.chips { gap: 2px; padding: 5px 8px; margin: 0 0 16px; border-radius: 999px; background: rgba(20,16,12,.55); -webkit-backdrop-filter: blur(16px); backdrop-filter: blur(16px); }
.chips a { padding: 6px 10px; color: rgba(255,255,255,.78); background: transparent !important; border-color: transparent !important; box-shadow: none !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; }
@media (hover: hover) { .tile:hover { transform: scale(1.02); background: rgba(0,0,0,.4); } .chips a:hover { color: #fff; background: rgba(255,255,255,.12) !important; } }
a:focus-visible, button:focus-visible, summary:focus-visible { outline: 2px solid #f9b862; outline-offset: 2px; }
@media (max-width: 640px) { .card { padding: 16px; } h1 { font-size: 28px; }
  .grid, .dash .kgrid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
"""
FRONT_CSS = """
/* the front screen only: the balance that matters most is big */
.glgrid { grid-template-columns: repeat(4, minmax(0, 1fr)); grid-auto-flow: dense; gap: 12px; }
.gl { border: 0; border-radius: 16px; padding: 14px 16px; background: rgba(0,0,0,.26); display: flex; flex-direction: column; justify-content: center; }
.gll { font-size: 12px; font-weight: 500; letter-spacing: 0; text-transform: none; color: rgba(255,255,255,.7); } .gls { font-size: 12px; color: rgba(255,255,255,.66); } .glv { font-size: 18px; letter-spacing: -.01em; }
.g-main { grid-column: span 2; grid-row: span 2; padding: 22px; background: linear-gradient(140deg, rgba(249,184,98,.2), rgba(0,0,0,.3)); } .g-main .gll, .g-main .gls { font-size: 14px; }
.g-main .glv { font-size: 44px; line-height: 1.1; letter-spacing: -.03em; margin: 6px 0; } .g-main .glv.up { color: #fff; }
.g-next, .g-mood, .g-news { grid-column: span 2; } .g-next .glv { font-size: 22px; color: #f9b862; }
.glnews { margin-top: 18px; padding-top: 16px; border-top: 1px solid rgba(255,255,255,.08); font-size: 17px; }
@media (max-width: 640px) { .glgrid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; } .gl { padding: 13px 14px; } .g-main { grid-row: auto; padding: 18px; } .g-mood, .g-news { grid-column: auto; } }
"""
BIZ_DARK_CSS = """
/* Business: the same dark cards as the other pages (the Trading page keeps its white ones) */
body { color: #f3efe7; } .good { color: #4ade80; } .bad { color: #f87171; } footer { color: rgba(255,255,255,.6); }
.card { background: rgba(16,13,10,.62) !important; border: 1px solid rgba(255,255,255,.14); margin-bottom: 20px; }
.kpi { background: rgba(0,0,0,.26); border-radius: 16px; padding: 14px 16px; box-shadow: none; } .card.kpi, .kpis .kpi { background: rgba(16,13,10,.62); } .kpis { gap: 12px; margin-bottom: 20px; } .kgrid { gap: 12px; }
.klabel { font-size: 12px; font-weight: 500; text-transform: none; letter-spacing: 0; } .klabel, .ksub, .fine, .note, .ks2, th, .cw, .legend2, .bzh span, .bz .pn span, .inh span, .inc summary, .inr small, .inr.on > span:last-child, .inr.on label span, .ina, .inr button { color: rgba(255,255,255,.68); }
th { font-size: 12px; font-weight: 500; text-transform: none; letter-spacing: 0; } th, td, .bz, .inr { border-color: rgba(255,255,255,.1); } .bz .pn, .bz a { color: #f3efe7; }
.pills span, .lessons li, .lessons li.warn, .lessons li.good, .lessons li.past { background: rgba(255,255,255,.08); color: #f3efe7; }
.gbar, .tbb, .inb, .sbbar { background: rgba(255,255,255,.13); } .gbar i { background: #fff; } .inr.on .ina { color: #4ade80; }
.sbadge { background: rgba(255,255,255,.12); color: rgba(255,255,255,.8); } .sbadge.good { background: rgba(74,222,128,.18); color: #86efac; } .sbadge.warnb { background: rgba(249,184,98,.2); color: #f9b862; }
.sw { background: rgba(255,255,255,.08); border-color: rgba(255,255,255,.16); color: rgba(255,255,255,.85); } .sw.on { background: #f9b862; border-color: #f9b862; color: #1b130b; }
.inc input[type=number], .inc form input { background: rgba(0,0,0,.35); border-color: rgba(255,255,255,.2); color: #fff; } .inc form button { background: #f9b862; color: #1b130b; }
"""


GLANCE_KEYS = {"Nasdaq paper": "g-main", "Next trade window": "g-next", "Crypto mood": "g-mood", "Big US news today": "g-news"}


def glance_card(now, ncards, cal):
    """One card at the top: balances, the next trade window, the top story, crypto mood and today's big news."""
    tiles = []
    for label, m in (("Nasdaq paper", TRADE_MARKETS["nasdaq"]), ("Gold paper", TRADE_MARKETS["gold"]),
                     ("NQ 6× new rules", TRACKERS["nqnew"]), ("NQ 8× new rules", TRACKERS["nq8"])):
        ts = [t for t in trades(m) if t["kind"] in ACCOUNT_KINDS]
        bal = START_BALANCE + sum(t["net"] for t in ts)
        last = ts[-1] if ts else None
        sub = f"last {last['day'][5:]} {money(last['net'])}" if last else f"starts {m['since']}"
        tiles.append((label, money(bal, False), sub, "up" if bal >= START_BALANCE else "down"))
    nxt = []
    for key, name in (("nasdaq", "Nasdaq"), ("gold", "Gold")):
        try:
            st, _ = next_windows(key, now, 1)[0]
            nxt.append((st, name))
        except Exception:
            pass
    nxt.sort()
    if nxt:
        st, name = nxt[0]
        tiles.append(("Next trade window", f"{name} {st:%a %-I:%M %p}",
                      " · ".join(f"{n} {s:%a %-I:%M %p}" for s, n in nxt[1:]) or "NY time", ""))
    btc = q_or_none("BTC-USD")
    mood, mcls = "", ""
    try:
        f = json.loads(get("https://api.alternative.me/fng/?limit=1"))["data"][0]
        mood = f'{f["value_classification"]} ({f["value"]})'
        mcls = "down" if int(f["value"]) < 40 else "up" if int(f["value"]) > 60 else ""
    except Exception:
        pass
    if btc:
        tiles.append(("Crypto mood", mood or "—", f"Bitcoin {btc['change']:+.1f}% · ${btc['price']:,.0f}", mcls))
    hi = [e for e in cal if e["impact"] == "High" and e["day"] == "Today"]
    tiles.append(("Big US news today", str(len(hi)) if hi else "None",
                  ", ".join(f'{e["time"]} {e["title"]}' for e in hi[:2]) or "a normal day", "down" if hi else ""))
    top = re.search(r"<h3>(.*?)</h3>", "".join(ncards), re.S)
    tiles_html = "".join(f'<div class="gl {GLANCE_KEYS.get(a, "")}"><div class="gll">{esc(a)}</div><div class="glv {c}">{esc(b)}</div>'
                         f'<div class="gls">{esc(x)}</div></div>' for a, b, x, c in tiles)
    story = f'<div class="glnews"><span class="gll">Top story</span><br>{top.group(1).strip()}</div>' if top else ""
    return card("Today at a glance", f'<div class="glgrid">{tiles_html}</div>{story}',
                "Balances are the paper accounts (and the TradingView-only 8-contract tracker) since they started. "
                "The next window is when each script can open a trade (New York time). Crypto mood is the alternative.me "
                "Fear and Greed score. The headline is the first story in today's news below.", "wide hero", "glance")


# The biggest companies in each sector fund (approximate, they change slowly), shown when you tap a sector.
SECTOR_LEADERS = {
    "XLK": ("Chips, software and computers", [("NVDA", "Nvidia"), ("AAPL", "Apple"), ("MSFT", "Microsoft"), ("AVGO", "Broadcom"), ("ORCL", "Oracle")]),
    "XLC": ("Internet, social media, TV and phone companies", [("META", "Meta"), ("GOOGL", "Alphabet (Google)"), ("NFLX", "Netflix"), ("DIS", "Disney"), ("TMUS", "T-Mobile")]),
    "XLY": ("Things people want but can skip: shopping, cars, travel, eating out", [("AMZN", "Amazon"), ("TSLA", "Tesla"), ("HD", "Home Depot"), ("MCD", "McDonald's"), ("BKNG", "Booking")]),
    "XLP": ("Things people buy no matter what: food, drinks, cleaning", [("WMT", "Walmart"), ("COST", "Costco"), ("PG", "Procter & Gamble"), ("KO", "Coca-Cola"), ("PEP", "PepsiCo")]),
    "XLF": ("Banks, card networks, insurers and investment firms", [("BRK-B", "Berkshire Hathaway"), ("JPM", "JPMorgan"), ("V", "Visa"), ("MA", "Mastercard"), ("BAC", "Bank of America")]),
    "XLV": ("Drug makers, health insurers and medical devices", [("LLY", "Eli Lilly"), ("JNJ", "Johnson & Johnson"), ("ABBV", "AbbVie"), ("UNH", "UnitedHealth"), ("MRK", "Merck")]),
    "XLI": ("Planes, machines, railroads, defense and transport", [("GE", "GE Aerospace"), ("CAT", "Caterpillar"), ("RTX", "RTX (Raytheon)"), ("UBER", "Uber"), ("HON", "Honeywell")]),
    "XLE": ("Oil and gas producers and oil services", [("XOM", "Exxon Mobil"), ("CVX", "Chevron"), ("COP", "ConocoPhillips"), ("EOG", "EOG Resources"), ("SLB", "SLB")]),
    "XLB": ("Chemicals, paint, mining and packaging", [("LIN", "Linde"), ("SHW", "Sherwin-Williams"), ("ECL", "Ecolab"), ("FCX", "Freeport-McMoRan (copper)"), ("NEM", "Newmont (gold)")]),
    "XLU": ("Power and water companies", [("NEE", "NextEra Energy"), ("SO", "Southern Co"), ("DUK", "Duke Energy"), ("CEG", "Constellation"), ("VST", "Vistra")]),
    "XLRE": ("Landlords: warehouses, cell towers, data centers, malls", [("PLD", "Prologis"), ("AMT", "American Tower"), ("WELL", "Welltower"), ("EQIX", "Equinix"), ("SPG", "Simon Property")]),
}


def sector_pop(sym, name, mo, wk, quad):
    """Popup for one sector: what it is, how it did vs the S&P, and its biggest companies (tap to chart)."""
    what, cos = SECTOR_LEADERS.get(sym, ("", []))
    rows = ""
    for t, n in cos:
        q = q_or_none(t)
        ch = f'<b class="{"up" if q["change"] >= 0 else "down"}">{q["change"]:+.2f}%</b> today · ' if q else ""
        rows += f'<a class="pn" href="{esc(chart_url(t, n))}"><b>{esc(t)}</b> {esc(n)}<span>{ch}open chart ↗</span></a>'
    return (f'<div class="ph">{esc(name)} <span class="tag">{esc(quad)}</span></div>'
            f'<div class="pm">{esc(what)}. vs the S&amp;P: {wk:+.1f}% this week, {mo:+.1f}% this month. Biggest companies:</div>'
            + rows + chart_link(chart_url(sym, name)).replace("Open the chart", f"Open the {esc(sym)} fund chart"))


def rotation_card():
    """Each sector's move vs the S&P 500 over 1 week (up/down) and 1 month (left/right): a simple rotation map."""
    prefetch([t for _, cos in SECTOR_LEADERS.values() for t, _ in cos])
    spx = q_or_none("^GSPC")
    if not spx or len(spx["closes"]) < 23:
        raise ValueError("no S&P data")
    b = spx["closes"]
    pts = []
    for sym, name in SECTORS:
        q = q_or_none(sym)
        if not q or len(q["closes"]) < 23:
            continue
        c = q["closes"]
        wk = (c[-1] / c[-6] - b[-1] / b[-6]) * 100
        mo = (c[-1] / c[-22] - b[-1] / b[-22]) * 100
        pts.append((name, mo, wk))
    if not pts:
        raise ValueError("no sector data")
    sym_of = {n: s for s, n in SECTORS}
    W, H, L, R, T, B = 640, 560, 20, 20, 30, 44
    mx = max(1.0, max(abs(m) for _, m, _ in pts)) * 1.12
    my = max(1.0, max(abs(w) for _, _, w in pts)) * 1.12
    fx = lambda v: L + (W - L - R) * (v + mx) / (2 * mx)
    fy = lambda v: T + (H - T - B) * (1 - (v + my) / (2 * my))
    svg = (f'<rect x="{fx(0)}" y="{T}" width="{W - R - fx(0)}" height="{fy(0) - T}" fill="rgba(74,222,128,.08)"/>'
           f'<rect x="{L}" y="{fy(0)}" width="{fx(0) - L}" height="{H - B - fy(0)}" fill="rgba(248,113,113,.08)"/>'
           f'<line x1="{L}" x2="{W - R}" y1="{fy(0)}" y2="{fy(0)}" stroke="rgba(255,255,255,.25)"/>'
           f'<line x1="{fx(0)}" x2="{fx(0)}" y1="{T}" y2="{H - B}" stroke="rgba(255,255,255,.25)"/>')
    for txt, x, y, anc, col in (("LEADING", W - R - 6, T + 22, "end", "#4ade80"), ("IMPROVING", L + 6, T + 22, "start", "#f9b862"),
                                ("LAGGING", L + 6, H - B - 10, "start", "#f87171"), ("WEAKENING", W - R - 6, H - B - 10, "end", "#f9b862")):
        svg += f'<text x="{x}" y="{y}" font-size="18" font-weight="800" letter-spacing="1.5" fill="{col}" text-anchor="{anc}" opacity=".75">{txt}</text>'
    quad = lambda mo, wk: ("Leading" if mo >= 0 and wk >= 0 else "Weakening" if mo >= 0 else "Improving" if wk >= 0 else "Lagging")
    colors = {"Leading": "#4ade80", "Lagging": "#f87171", "Weakening": "#f9b862", "Improving": "#f9b862"}
    placed, dots, labels = [], "", ""
    for name, mo, wk in sorted(pts, key=lambda p: -p[2]):
        x, y = fx(mo), fy(wk)
        col = colors[quad(mo, wk)]
        right = x < W * 0.62
        wid = 10.5 * len(name) + 6
        lx = x + 14 if right else x - 14
        x0 = lx if right else lx - wid
        ly = y + 7
        for off in (0, 24, -24, 48, -48, 72, -72, 96, -96, 120, -120, 144):
            cand = y + 7 + off
            if T + 18 <= cand <= H - B - 4 and not any(x0 < bx1 and x0 + wid > bx0 and abs(cand - by) < 23
                                                      for bx0, bx1, by in placed):
                ly = cand
                break
        placed.append((x0, x0 + wid, ly))
        if abs(ly - (y + 7)) > 3:
            labels += f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{lx - (4 if right else -4):.1f}" y2="{ly - 7:.1f}" stroke="rgba(255,255,255,.3)"/>'
        pop = esc(sector_pop(sym_of[name], name, mo, wk, quad(mo, wk)))
        dots += (f'<g class="pin" data-pop="{pop}"><circle cx="{x:.1f}" cy="{y:.1f}" r="20" fill="transparent"/>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{col}"/></g>')
        labels += (f'<text class="pin" data-pop="{pop}" x="{lx:.1f}" y="{ly:.1f}" font-size="20" fill="#f3efe7" '
                   f'text-anchor="{"start" if right else "end"}">{esc(name)}</text>')
    svg += labels + dots
    svg += (f'<text x="{W - R}" y="{H - 12}" font-size="17" fill="rgba(255,255,255,.55)" text-anchor="end">1 month vs S&amp;P →</text>'
            f'<text x="{L}" y="{H - 12}" font-size="17" fill="rgba(255,255,255,.55)">↑ 1 week vs S&amp;P</text>')
    groups = {}
    for name, mo, wk in pts:
        groups.setdefault(quad(mo, wk), []).append(
            f'<span class="pin rqn" data-pop="{esc(sector_pop(sym_of[name], name, mo, wk, quad(mo, wk)))}">{esc(name)}</span>')
    glist = "".join(f'<div class="rq"><b style="color:{colors[g]}">{g}</b> {", ".join(groups[g])}</div>'
                    for g in ("Leading", "Improving", "Weakening", "Lagging") if g in groups)
    into = [n for n, _, w in sorted(pts, key=lambda p: -p[2]) if w > 0][:3]
    out = [n for n, _, w in sorted(pts, key=lambda p: p[2]) if w < 0][:3]
    tech = next((p for p in pts if p[0] == "Tech"), None)
    line = (f'<div class="fine">This week money moved <b class="up">into {esc(", ".join(into) or "nothing")}</b> and '
            f'<b class="down">out of {esc(", ".join(out) or "nothing")}</b> (vs the S&amp;P 500).'
            + (f' Tech is {"leading" if tech[1] >= 0 and tech[2] >= 0 else "lagging" if tech[1] < 0 and tech[2] < 0 else "turning"}'
               f' ({tech[2]:+.1f}% week, {tech[1]:+.1f}% month vs the S&amp;P), which matters most for the Nasdaq.' if tech else "")
            + '</div>')
    return card("Sector rotation", f'<svg class="chart" viewBox="0 0 {W} {H}">{svg}</svg>{glist}{line}',
                "Where money is moving between the 11 parts of the S&P 500. Right = beat the S&P over the last month; "
                "up = beat it over the last week. Leading (top right) = strong and still getting stronger. Weakening "
                "(bottom right) = strong month but cooling this week. Lagging (bottom left) = weak. Improving (top left) = "
                "weak month but picking up. Sectors usually travel round the map clockwise. Tap a sector to see its biggest "
                "companies and how they did today.", "wide", "rotation")


NQ_HEAVY = {"NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "AVGO", "TSLA", "NFLX", "COST"}


def short_co(name):
    """'Taiwan Semiconductor Manufacturing Company Limited' -> 'Taiwan Semiconductor Manufacturing'."""
    n = re.sub(r"\s*[-,]?\s*(Class [A-Z]|Incorporated|Corporation|Company|Corp\.?|Inc\.?|Limited|Ltd\.?|Holdings?|"
               r"Naamloze Vennootschap|N\.?V\.?|Plc|Co\b|The)\b", "", name, flags=re.I).strip(" ,-")
    return n if len(n) <= 30 else n[:29].rsplit(" ", 1)[0]


def insider_rows(url):
    raw = get(url, timeout=20).decode("utf-8", "ignore")
    i = [m.start() for m in re.finditer('class="tinytable"', raw)][-1]
    t = raw[i:raw.find("</table>", i)]
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)[1:]:
        c = [html.unescape(re.sub("<[^>]+>", "", x)).replace("\xa0", " ").strip()
             for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) < 13:
            continue
        try:
            val = float(re.sub(r"[^\d.\-]", "", c[12]) or 0)
        except ValueError:
            continue
        out.append({"date": c[2], "sym": c[3].split(">")[-1].strip(), "co": c[4], "who": c[5], "title": c[6],
                    "price": c[8], "value": abs(val)})
    return out


def insiders_card(now):
    st = load_state("insiders", None)
    try:
        fresh = st and (now - datetime.fromisoformat(st["t"])).total_seconds() < 6 * 3600
    except Exception:
        fresh = False
    if not fresh:
        try:
            st = {"t": now.isoformat(), "buys": insider_rows("http://openinsider.com/latest-insider-purchases-25k"),
                  "sells": insider_rows("http://openinsider.com/latest-insider-sales-25k")}
            save_state("insiders", st)
        except Exception:
            if not st:
                raise
    since = (now - timedelta(days=14)).strftime("%Y-%m-%d")

    def block(items, n, cls):
        seen, keep = set(), []
        for x in sorted(items, key=lambda x: -x["value"]):
            k = (x["sym"], x["who"])
            if x["date"] >= since and k not in seen:
                seen.add(k)
                keep.append(x)
        def ipop(x):
            return esc(f'<div class="ph">{esc(x["sym"])} · {esc(x["co"][:40])}</div>'
                       f'<div class="pm">{esc(x["who"][:40])} ({esc(x["title"][:30])}) {"bought" if cls == "up" else "sold"} '
                       f'${x["value"]:,.0f} on {esc(x["date"])} at {esc(x["price"])}</div>' + chart_link(chart_url(x["sym"])))
        return "".join(
            f'<div class="ins pin" data-pop="{ipop(x)}"><div><b>{esc(x["sym"])}</b> <span class="dim">{esc(x["co"][:30])}</span>'
            f'<div class="fine" style="margin:1px 0 0">{esc(x["who"][:34])} · {esc(x["title"][:22])} · {esc(x["date"][5:])} at {esc(x["price"])}</div></div>'
            f'<b class="{cls}">${x["value"] / 1e6:,.1f}M</b></div>' if x["value"] >= 1e6 else
            f'<div class="ins pin" data-pop="{ipop(x)}"><div><b>{esc(x["sym"])}</b> <span class="dim">{esc(x["co"][:30])}</span>'
            f'<div class="fine" style="margin:1px 0 0">{esc(x["who"][:34])} · {esc(x["title"][:22])} · {esc(x["date"][5:])} at {esc(x["price"])}</div></div>'
            f'<b class="{cls}">${x["value"] / 1e3:,.0f}K</b></div>' for x in keep[:n]) or '<div class="dim">None in the last 14 days.</div>'
    body = switcher([("Biggest buys", block(st["buys"], 8, "up")), ("Biggest sells", block(st["sells"], 8, "down"))], "ins")
    return card("Insider moves · 14 days", body,
                "Company bosses, directors and 10%+ owners must report their own share trades to the SEC within 2 business "
                "days (via OpenInsider). Buys are the stronger signal: people sell for many reasons (taxes, a house), but "
                "usually buy only when they think the stock will rise. '10%' = a big outside owner such as a fund. "
                "Not investment advice.", "", "insiders")


BRIEF5_CSS = """
.glgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
.gl { background: rgba(0,0,0,.22); border: 1px solid rgba(255,255,255,.07); border-radius: 12px; padding: 8px 10px; }
.gll { font-size: 10px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: rgba(255,255,255,.55); }
.glv { font: 650 16px -apple-system, sans-serif; margin-top: 2px; font-variant-numeric: tabular-nums; }
.gls { font-size: 11px; color: rgba(255,255,255,.55); margin-top: 1px; }
.glnews { margin-top: 10px; font: 14px/1.45 Georgia, serif; color: #fff; }
.ins { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 6px 0;
       border-bottom: 1px solid rgba(255,255,255,.07); font-size: 12.5px; }
.ins:last-child { border-bottom: 0; }
.rq { font-size: 12.5px; padding: 3px 0; } .rq b { display: inline-block; min-width: 82px; }
"""


# ---------------------------------------------------------------- search across every page
SEARCH_PAGES = [("brief", "Brief"), ("daily", "Daily"), ("weather", "Weather"), ("learn", "Learn"), ("crypto", "Crypto"), ("metals", "Metals"), ("world", "World"), ("insights", "Insights"), ("earnings", "Earnings"), ("agents", "Agents"), ("journal", "Trade Journal"),
                ("trading", "Trading"), ("business", "Business"), ("links", "Links")]
CARD_RE = re.compile(r'<(section|div|article)( class="(?:card|story)(?:\s[^"]*)?")(\s+id=["\'][^"\']*["\'])?')
HASH_JS = """<script id="hashgo">(() => {
  const go = () => {
    const id = decodeURIComponent(location.hash.slice(1)); if (!id) return;
    const el = document.getElementById(id); if (!el) return;
    if (el.tagName === 'DETAILS') el.open = true;
    for (let p = el; p && p !== document.body; p = p.parentElement) {
      if (p.classList && p.classList.contains('mkt') && p.id && p.id.startsWith('m-') && typeof pick === 'function') pick(p.id.slice(2));
      if (p.classList && p.classList.contains('swp') && p.hidden) {
        const b = document.querySelector('.sw[data-k="' + p.dataset.k + '"][data-i="' + p.dataset.i + '"]'); if (b) b.click(); }
    }
    setTimeout(() => { el.style.scrollMarginTop = '64px'; el.scrollIntoView({block: 'start'}); el.style.outline = '2px solid #f9b862'; el.style.outlineOffset = '3px';
      setTimeout(() => { el.style.outline = ''; }, 2500); }, 80);
  };
  addEventListener('hashchange', go);
  if (document.readyState !== 'loading') go(); else addEventListener('DOMContentLoaded', go);
})();</script>"""


def _plain(h):
    h = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", h, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


# Gel glass: the painting is drawn inside each page, lined up with the app's own, so every box can blur what is
# behind it (a page in a frame can't blur the app's painting by itself). The app calls setWall(); without it the
# boxes are still tinted glass.
GEL_HTML = """<style id="gelcss">
#wall { position: fixed; z-index: -1; pointer-events: none; background-position: center; background-size: cover; background-repeat: no-repeat; }
#wall::after { content: ""; position: absolute; inset: 0; }
#wall.phone::after { background: linear-gradient(rgba(0,0,0,.10), rgba(0,0,0,.28)); }
#wall.mac::after { background: radial-gradient(ellipse at center, rgba(0,0,0,0) 30%, rgba(0,0,0,.42) 100%); }
body.gel header, body.gel h1, body.gel .kicker, body.gel .updated, body.gel > h2 { text-shadow: 0 1px 8px rgba(0,0,0,.65); }
body.gel .card, body.gel .story, body.gel .tile, body.gel .chips a, body.gel .grid > a {
  -webkit-backdrop-filter: blur(16px) saturate(1.5); backdrop-filter: blur(16px) saturate(1.5); }
body.gel .card { background: linear-gradient(155deg, rgba(255,255,255,.13), rgba(255,255,255,.02) 55%), rgba(16,12,9,.42);
  border: 1px solid rgba(255,255,255,.22); box-shadow: 0 10px 30px rgba(0,0,0,.22), inset 0 1px 0 rgba(255,255,255,.22); }
body.gel.light .card, body.gel.light .kpi { background: linear-gradient(155deg, rgba(255,255,255,.82), rgba(255,255,255,.62));
  border: 1px solid rgba(255,255,255,.6); box-shadow: 0 10px 30px rgba(0,0,0,.18), inset 0 1px 0 rgba(255,255,255,.9);
  -webkit-backdrop-filter: blur(18px) saturate(1.6); backdrop-filter: blur(18px) saturate(1.6); }
body.gel nav.seg { background: rgba(16,12,9,.40); border: 1px solid rgba(255,255,255,.2); border-radius: 18px; padding: 6px;
  -webkit-backdrop-filter: blur(16px) saturate(1.5); backdrop-filter: blur(16px) saturate(1.5); }
body.gel header .sw, body.gel .updated .sw { background: rgba(16,12,9,.40); border-color: rgba(255,255,255,.25);
  -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); }
body.gel header, body.gel h1, body.gel .kicker, body.gel .updated { text-shadow: 0 1px 3px rgba(0,0,0,.8), 0 0 14px rgba(0,0,0,.55); }
body.gel .grid > a { background: linear-gradient(155deg, rgba(255,255,255,.16), rgba(255,255,255,.04)), rgba(16,12,9,.35);
  border-color: rgba(255,255,255,.22); }
</style>
<script id="geljs">
window.setWall = (url, x, y, w, h, kind) => {
  let el = document.getElementById('wall');
  if (!el) { el = document.createElement('div'); el.id = 'wall'; document.body.prepend(el); }
  document.body.classList.add('gel');
  if (getComputedStyle(document.body).color === 'rgb(27, 26, 24)') document.body.classList.add('light');
  el.className = kind || '';
  Object.assign(el.style, {left: -x + 'px', top: -y + 'px', width: w + 'px', height: h + 'px', backgroundImage: 'url("' + url + '")'});
};
try { if (window.frameElement && parent.myosWall) parent.myosWall(window); } catch (e) {}
</script>"""


def build_search():
    """Gives every card on every page an id, adds the jump-to-card script, and writes search.html with an index."""
    idx = []
    for page, label in SEARCH_PAGES:
        f = OUT / f"{page}.html"
        if not f.exists():
            continue
        src = f.read_text()
        n = [0]

        def tag(m):
            if m.group(3):
                return m.group(0)
            n[0] += 1
            return f'<{m.group(1)}{m.group(2)} id="q{page[0]}{n[0]}"'
        src = CARD_RE.sub(tag, src)
        if 'id="hashgo"' not in src:
            src = src.replace("</body>", HASH_JS + "</body>", 1)
        if 'id="geljs"' not in src:
            src = src.replace("</body>", GEL_HTML + "</body>", 1)
        f.write_text(src)
        segs = dict(re.findall(r'<button data-m="([^"]+)">([^<]+)</button>', src))
        mk = [(m.start(), m.group(1)) for m in re.finditer(r'<div class="mkt" id="m-([^"]+)"', src)]
        starts = [(m.start(), re.search(r'id=["\']([^"\']+)', m.group(0)).group(1)) for m in CARD_RE.finditer(src)]
        for i, (pos, cid) in enumerate(starts):
            chunk = src[pos:starts[i + 1][0] if i + 1 < len(starts) else len(src)]
            if chunk.startswith("<article") and idx and idx[-1]["p"] == page:
                pass
            t = re.search(r"<h[123][^>]*>(.*?)</h[123]>", chunk, re.S)
            title = _plain(t.group(1)) if t else ""
            text = _plain(chunk)[:1400]
            if not text:
                continue
            seg = next((k for p0, k in reversed(mk) if p0 < pos), None)
            where = label + (f" · {html.unescape(segs.get(seg, seg))}" if seg and page == "trading" else "")
            idx.append({"p": page, "id": cid, "w": where, "t": title[:90] or text[:60], "x": text})
    (OUT / "search.html").write_text(SEARCH_PAGE.replace("__IDX__", json.dumps(idx, ensure_ascii=False).replace("</", "<\\/")))
    return len(idx)


SEARCH_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
:root { color-scheme: dark; } * { box-sizing: border-box; }
body { margin: 0; padding: 14px 14px 20px; background: transparent; color: #f3efe7; font: 13px/1.45 -apple-system, BlinkMacSystemFont, sans-serif; }
.kicker { font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h1 { margin: 2px 0 16px; font: 400 32px/1.1 Georgia, serif; letter-spacing: -.02em; }
#q { width: 100%; padding: 14px 16px; border-radius: 14px; border: 1px solid rgba(249,184,98,.45); background: rgba(0,0,0,.35);
     color: #fff; font: 16px -apple-system, sans-serif; outline: none; }
.hint { font-size: 11px; color: rgba(255,255,255,.5); margin: 6px 2px 12px; }
.r { display: block; width: 100%; text-align: left; cursor: pointer; margin: 0 0 12px; padding: 14px 16px; border-radius: 16px;
     background: rgba(16,13,10,.62); border: 1px solid rgba(255,255,255,.11); color: inherit; font: inherit; }
.r:hover { border-color: rgba(249,184,98,.5); }
.w { font-size: 10px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: #f9b862; }
.t { font-weight: 650; font-size: 14px; margin: 2px 0; }
.x { font-size: 12px; color: rgba(255,255,255,.65); }
mark { background: rgba(249,184,98,.35); color: #fff; border-radius: 3px; padding: 0 1px; }
</style></head><body>
<div class="kicker">SEARCH</div><h1>Find anything in My OS</h1>
<input id="q" type="search" placeholder="A coin, country, stock, trade date (12-17)…" autocomplete="off" autofocus>
<div class="hint" id="hint">Searches every card on every page. Tap a result to jump straight to it.</div>
<div id="res"></div>
<script>
const IDX = __IDX__;
const q = document.getElementById('q'), res = document.getElementById('res'), hint = document.getElementById('hint');
const esc = s => s.replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const go = (p, id) => { if (window.parent !== window && parent.myosGo) parent.myosGo(p, id); else location.href = p + '.html#' + id; };
function run() {
  const words = q.value.toLowerCase().trim().split(/\\s+/).filter(Boolean);
  if (!words.length) { res.innerHTML = ''; hint.textContent = 'Searches every card on every page (' + IDX.length + ' cards). Tap a result to jump straight to it.'; return; }
  const hits = [];
  for (const e of IDX) {
    const T = e.t.toLowerCase(), X = e.x.toLowerCase();
    if (!words.every(w => T.includes(w) || X.includes(w) || e.w.toLowerCase().includes(w))) continue;
    hits.push([words.filter(w => T.includes(w)).length * 10 + words.reduce((a, w) => a + X.split(w).length - 1, 0), e]);
  }
  hits.sort((a, b) => b[0] - a[0]);
  hint.textContent = hits.length ? hits.length + ' result' + (hits.length > 1 ? 's' : '') : 'Nothing found.';
  const re = new RegExp('(' + words.map(w => w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&')).join('|') + ')', 'gi');
  res.innerHTML = hits.slice(0, 40).map(([_, e]) => {
    const X = e.x.toLowerCase(); let i = Math.min(...words.map(w => { const k = X.indexOf(w); return k < 0 ? 1e9 : k; }));
    if (i === 1e9) i = 0;
    const a = Math.max(0, i - 60), snip = (a ? '…' : '') + e.x.slice(a, a + 170) + (a + 170 < e.x.length ? '…' : '');
    return '<button class="r" data-p="' + e.p + '" data-id="' + e.id + '"><div class="w">' + esc(e.w) + '</div><div class="t">' +
      esc(e.t).replace(re, '<mark>$1</mark>') + '</div><div class="x">' + esc(snip).replace(re, '<mark>$1</mark>') + '</div></button>';
  }).join('');
  res.querySelectorAll('.r').forEach(b => b.onclick = () => go(b.dataset.p, b.dataset.id));
}
q.addEventListener('input', run); run();
</script></body></html>"""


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


# ====================================================================== SHARED: dot maps, bubbles

def dot_map(land, lon0, lon1, lat0, lat1, step, markers, W=360, dot_r=1.0, insets="", layers=None):
    """A dotted map of the given land shapes, with glowing markers.
    markers: dicts with lat, lon, size (0-1), color, title, label (optional)."""
    H = W * (lat1 - lat0) / (lon1 - lon0) * 1.25
    px = lambda lon: (lon - lon0) / (lon1 - lon0) * W
    py = lambda lat: (lat1 - lat) / (lat1 - lat0) * H
    dots = []
    lat = lat1 - step / 2
    while lat > lat0:
        lon = lon0 + step / 2
        while lon < lon1:
            if any(_inside(lon, lat, p) for p in land):
                dots.append(f'<circle cx="{px(lon):.1f}" cy="{py(lat):.1f}" r="{dot_r}"/>')
            lon += step
        lat -= step
    def render(ms):
      marks = ""
      for m in sorted(ms, key=lambda m: m["size"]):
        x, y = px(m["lon"]), py(m["lat"])
        r = 2.2 + m["size"] * 6
        marks += (f'<g class="pin" data-pop="{esc(m.get("pop") or esc(m["title"]))}">'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{max(r, 9):.1f}" fill="transparent"/>'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.4:.1f}" fill="{m["color"]}" opacity=".2" filter="url(#mblur)"/>'
                  f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{m["color"]}" opacity=".92"/>'
                  + (f'<text x="{x + r + 2:.1f}" y="{y + 3:.1f}" font-size="7.5" fill="#fff" opacity=".85">'
                     f'{esc(m["label"])}</text>' if m.get("label") else "") + "</g>")
      return marks
    marks = render(markers) + "".join(f'<g class="lyr" data-i="{i}" display="{"inline" if i == 0 else "none"}">{render(ls)}</g>'
                                      for i, ls in enumerate(layers or []))
    return (f'<svg class="map" viewBox="0 0 {W} {H:.0f}"><defs><filter id="mblur"><feGaussianBlur stdDeviation="2.4"/>'
            f'</filter></defs><g fill="rgba(255,255,255,.28)">{"".join(dots)}</g>{insets}{marks}</svg>')


def pack_bubbles(items, W=360, H=230, fill=0.56):
    """Circle packing: items = [(weight, payload)]; returns [(x, y, r, payload)] inside W x H."""
    items = sorted([i for i in items if i[0] > 0], key=lambda i: -i[0])
    if not items:
        return []
    total = sum(w for w, _ in items)
    scale = math.sqrt(fill * W * H / math.pi / total)
    for _ in range(10):
        placed, ok = [], True
        for w, p in items:
            r = max(math.sqrt(w) * scale, 7)
            spot = None
            for k in range(2600):
                a = k * 0.35
                d = 0.9 * math.sqrt(k) * 2.2
                x = W / 2 + math.cos(a) * d * (W / H)
                y = H / 2 + math.sin(a) * d
                if x - r < 1 or x + r > W - 1 or y - r < 1 or y + r > H - 1:
                    continue
                if all((x - px_) ** 2 + (y - py_) ** 2 >= (r + pr + 1.6) ** 2 for px_, py_, pr, _ in placed):
                    spot = (x, y)
                    break
            if not spot:
                ok = False
                break
            placed.append((spot[0], spot[1], r, p))
        if ok:
            return placed
        scale *= 0.9
    return placed


def pop_text(tip, chg, url=None):
    name, _, rest = tip.partition(": ")
    return (f'<div class="ph"><i class="dot {"up" if chg >= 0 else "down"}"></i>{esc(name)}</div>'
            f'<div class="pm">{esc(rest)}</div>' + (chart_link(url) if url else ""))


def pop_news(name, items, now, color, note, anchor):
    """Popup for a map dot: name, count, top 3 headlines, and a link to the full list."""
    rows = "".join(f'<a class="pn" href="{esc(web(i["link"]))}">{esc(i["title"])}<span>{esc(i["source"])} · {ago(i["when"], now)}</span></a>'
                   for i in items[:3])
    more = f'<a class="pall" href="#{anchor}" data-open="{anchor}">See all {len(items)} stories ›</a>' if len(items) > 3 else ""
    return (f'<div class="ph"><i class="dot" style="background:{color}"></i>{esc(name)}</div>'
            f'<div class="pm">{len(items)} {"story" if len(items) == 1 else "stories"} · {esc(note)}</div>{rows}{more}'
            f'<button class="fol" data-f="{anchor}" data-n="{esc(name)}">☆ Follow</button>')


def bubble_svg(items, W=360, H=230):
    """items: [(weight, label, change %, tooltip[, chart url])] -> green/red bubbles, bigger = bigger weight."""
    out = ""
    for x, y, r, (label, chg, tip, url) in pack_bubbles([(it[0], (it[1], it[2], it[3], it[4] if len(it) > 4 else None))
                                                          for it in items], W, H):
        up = chg >= 0
        col = "74,222,128" if up else "248,113,113"
        k = min(abs(chg) / 8, 1)
        out += (f'<g class="pin" data-pop="{esc(pop_text(tip, chg, url))}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" '
                f'fill="rgba({col},{.16 + k * .45:.2f})" stroke="rgb({col})" stroke-opacity=".75" stroke-width="1"/>')
        if r >= 11:
            fs = max(7, min(r * .42, 17))
            out += (f'<text x="{x:.1f}" y="{y + (0 if r >= 17 else fs * .35):.1f}" text-anchor="middle" '
                    f'font-size="{fs:.1f}" font-weight="700" fill="#fff">{esc(label)}</text>')
            if r >= 17:
                out += (f'<text x="{x:.1f}" y="{y + fs * .95:.1f}" text-anchor="middle" font-size="{fs * .72:.1f}" '
                        f'fill="rgb({col})" font-weight="600">{chg:+.1f}%</text>')
        out += "</g>"
    return f'<svg class="chart bubbles" viewBox="0 0 {W} {H}">{out}</svg>'


def switcher(views, key):
    """Chips that switch between several views of one card (no page reload)."""
    chips = "".join(f'<button class="sw{" on" if i == 0 else ""}" data-k="{key}" data-i="{i}">{esc(n)}</button>'
                    for i, (n, _) in enumerate(views))
    panes = "".join(f'<div class="swp" data-k="{key}" data-i="{i}"{"" if i == 0 else " hidden"}>{v}</div>'
                    for i, (_, v) in enumerate(views))
    return f'<div class="swrow">{chips}</div>{panes}'


POP_JS = """<div id="pop" hidden></div><script>
(() => {
  const pop = document.getElementById('pop');
  const hide = () => { pop.hidden = true; };
  document.addEventListener('click', e => {
    const all = e.target.closest('[data-open]');
    if (all) {
      e.preventDefault(); hide();
      const d = document.getElementById(all.dataset.open);
      if (d) { d.open = true; d.scrollIntoView({behavior: 'smooth', block: 'center'}); }
      return;
    }
    if (e.target.closest('.px')) { hide(); return; }
    const pin = e.target.closest('.pin');
    if (!pin) { if (!e.target.closest('#pop')) hide(); return; }
    pop.innerHTML = '<button class="px" aria-label="Close">×</button>' + pin.dataset.pop;
    pop.hidden = false;
    if (window.folMark) window.folMark();
    const w = pop.offsetWidth, h = pop.offsetHeight, vw = innerWidth, vh = innerHeight;
    let x = Math.min(Math.max(e.clientX - w / 2, 12), vw - w - 12);
    let y = e.clientY + 14;
    if (y + h > vh - 90) y = Math.max(e.clientY - h - 14, 12);
    pop.style.left = x + 'px'; pop.style.top = y + 'px';
  });
  addEventListener('scroll', hide, {passive: true});
})();
</script>"""

SWITCH_JS = """<script>
document.querySelectorAll('button.sw').forEach(b => b.onclick = () => {
  document.querySelectorAll('button.sw[data-k="' + b.dataset.k + '"]').forEach(x => x.classList.toggle('on', x === b));
  document.querySelectorAll('.swp[data-k="' + b.dataset.k + '"]').forEach(p => p.hidden = p.dataset.i !== b.dataset.i);
});
</script>"""

EXTRA_CSS = """
.swrow { display: flex; gap: 5px; flex-wrap: wrap; margin: 0 0 8px; }
.sw { border: 1px solid rgba(255,255,255,.16); background: rgba(255,255,255,.06); color: rgba(255,255,255,.8);
      font: 600 11.5px -apple-system, sans-serif; padding: 4px 10px; border-radius: 999px; cursor: pointer; }
.sw.on { background: #f9b862; color: #1b130b; border-color: #f9b862; }
.bubbles { max-height: 420px; }
.gauge { display: block; width: 100%; max-width: 230px; margin: 0 auto 6px; }
.kgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
.k { background: rgba(0,0,0,.22); border: 1px solid rgba(255,255,255,.06); border-radius: 12px; padding: 9px 11px; }
.kl { font-size: 11px; color: rgba(255,255,255,.6); }
.kv { font: 650 18px -apple-system, sans-serif; font-variant-numeric: tabular-nums; margin: 2px 0; }
.ks { font-size: 11px; color: rgba(255,255,255,.5); }
.movers { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.mv { display: flex; justify-content: space-between; padding: 4px 0; border-top: 1px solid rgba(255,255,255,.07); font-size: 12.5px; }
.mv:first-of-type { border-top: 0; }
.mv i { font-style: normal; color: rgba(255,255,255,.45); font-size: 11px; margin-left: 5px; }
.hot { border-top: 1px solid rgba(255,255,255,.08); padding: 7px 0; }
.hot:first-of-type { border-top: 0; }
.hot summary { cursor: pointer; list-style: none; display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 600; }
.hot summary::-webkit-details-marker { display: none; }
.hot summary .n { margin-left: auto; font-size: 11px; font-weight: 500; color: rgba(255,255,255,.5); }
.hot summary::after { content: "›"; color: rgba(255,255,255,.4); transition: transform .15s; }
.hot[open] summary::after { transform: rotate(90deg); }
.hot .news { padding-left: 16px; }
.tag { font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 999px; background: rgba(255,255,255,.1);
       color: rgba(255,255,255,.7); margin-right: 5px; }
.pin { cursor: pointer; }
a.tile, a.mv { color: inherit; text-decoration: none; cursor: pointer; }
a.tile { display: block; }
a.tile:active, a.mv:active, tr.pin:active, div.pin:active { opacity: .7; }
#pop .pchart { display: block; color: #f9b862; text-decoration: none; font-weight: 600; font-size: 12.5px; padding: 7px 0 1px;
               border-top: 1px solid rgba(255,255,255,.08); margin-top: 4px; }
.pin:hover circle:not([fill="transparent"]) { stroke: #fff; stroke-width: .8; }
#pop { position: fixed; z-index: 50; width: min(300px, calc(100vw - 24px)); background: rgba(24,20,16,.96);
       border: 1px solid rgba(249,184,98,.45); border-radius: 14px; padding: 11px 13px 9px; color: #fff;
       box-shadow: 0 12px 34px rgba(0,0,0,.55); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
       font: 13px -apple-system, sans-serif; }
#pop[hidden] { display: none; }
#pop .px { position: absolute; top: 6px; right: 9px; background: none; border: 0; color: rgba(255,255,255,.6);
           font-size: 18px; cursor: pointer; }
#pop .ph { font-weight: 700; font-size: 14.5px; display: flex; align-items: center; gap: 7px; padding-right: 18px; }
#pop .pm { color: rgba(255,255,255,.65); font-size: 12px; margin: 3px 0 6px; }
#pop .pn { display: block; color: #fff; text-decoration: none; padding: 6px 0; border-top: 1px solid rgba(255,255,255,.08);
           font-size: 12.5px; line-height: 1.3; }
#pop .pn span { display: block; color: rgba(255,255,255,.5); font-size: 11px; margin-top: 2px; }
#pop .pall { display: block; color: #f9b862; text-decoration: none; font-weight: 600; font-size: 12px; padding-top: 6px;
             border-top: 1px solid rgba(255,255,255,.08); }
.rqn { text-decoration: underline dotted rgba(255,255,255,.35); text-underline-offset: 3px; }
text.pin { cursor: pointer; }
.legend { display: flex; gap: 12px; flex-wrap: wrap; font-size: 11px; color: rgba(255,255,255,.55); margin-top: 6px; }
"""


# ====================================================================== BRIEF EXTRAS: stock bubbles, bond yields

BIG_STOCKS = ["NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "AVGO", "TSLA", "BRK-B", "JPM", "LLY", "V", "WMT",
              "ORCL", "MA", "NFLX", "XOM", "COST", "AMD", "PLTR", "UNH", "HD", "BAC", "JNJ", "CRM", "PG", "KO",
              "CVX", "ABBV", "MU", "INTC", "COIN", "MSTR", "UBER", "ARM", "SMCI"]


def stock_bubbles():
    prefetch(BIG_STOCKS)
    items = []
    for s in BIG_STOCKS:
        q = q_or_none(s)
        if q and q.get("volume"):
            dv = q["volume"] * q["price"]
            items.append((dv ** 0.7, s.replace("-B", ""), q["change"], f"{s}: {q['change']:+.2f}% · ${dv / 1e9:.1f}B traded",
                          chart_url(s)))
    return bubble_svg(items, 360, 240) if items else '<div class="dim">Unavailable right now.</div>'


def yield_curve():
    """US Treasury yield curve today vs about a month ago (treasury.gov daily CSV)."""
    now = datetime.now(NY)
    rows = []
    for yr in (now.year, now.year - 1):
        try:
            url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                   f"{yr}/all?type=daily_treasury_yield_curve&field_tdr_date_value={yr}&page&_format=csv")
            rows += list(csv.DictReader(get(url, timeout=20).decode().splitlines()))
        except Exception:
            pass
        if len(rows) > 25:
            break
    if len(rows) < 2:
        return '<div class="dim">Unavailable right now.</div>', ""
    cols = [("3 Mo", "3m"), ("6 Mo", "6m"), ("1 Yr", "1y"), ("2 Yr", "2y"), ("5 Yr", "5y"), ("10 Yr", "10y"),
            ("20 Yr", "20y"), ("30 Yr", "30y")]
    def vals(r):
        return [float(r[c]) if r.get(c) not in (None, "", "N/A") else None for c, _ in cols]
    today, month = rows[0], rows[min(21, len(rows) - 1)]
    a, b = vals(today), vals(month)
    allv = [v for v in a + b if v is not None]
    lo, hi = min(allv) - .15, max(allv) + .15
    W, H, L, B = 360, 150, 30, 20
    x = lambda i: L + i * (W - L - 10) / (len(cols) - 1)
    y = lambda v: 10 + (H - B - 10) * (1 - (v - lo) / (hi - lo))
    def line(vs, col, wid):
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vs) if v is not None)
        dots = "".join(f'<circle cx="{x(i):.1f}" cy="{y(v):.1f}" r="2.4" fill="{col}"/>' for i, v in enumerate(vs) if v is not None)
        return f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{wid}"/>{dots}'
    grid = "".join(f'<text x="{L - 4}" y="{y(v) + 3:.1f}" font-size="8" fill="rgba(255,255,255,.45)" text-anchor="end">{v:.1f}</text>'
                   f'<line x1="{L}" x2="{W - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="rgba(255,255,255,.07)"/>'
                   for v in [lo + (hi - lo) * k / 3 for k in range(4)])
    labels = "".join(f'<text x="{x(i):.1f}" y="{H - 5}" font-size="8.5" fill="rgba(255,255,255,.55)" text-anchor="middle">{n}</text>'
                     for i, (_, n) in enumerate(cols))
    svg = (f'<svg class="chart" viewBox="0 0 {W} {H}">{grid}{labels}{line(b, "rgba(255,255,255,.4)", 1.4)}'
           f'{line(a, "#f9b862", 2.4)}</svg>')
    two, ten = a[3], a[5]
    note = ""
    if two is not None and ten is not None:
        spread = ten - two
        note = (f'<div class="legend"><span><i class="dot" style="background:#f9b862"></i>{esc(today["Date"])}</span>'
                f'<span><i class="dot" style="background:rgba(255,255,255,.4)"></i>{esc(month["Date"])}</span>'
                f'<span>10y − 2y: <b class="{"up" if spread >= 0 else "down"}">{spread:+.2f}</b> '
                f'({"normal" if spread >= 0 else "inverted"})</span></div>')
    return svg, note


# ====================================================================== CRYPTO PAGE

STABLE = {"usdt", "usdc", "usde", "dai", "fdusd", "usds", "pyusd", "tusd", "usdd", "usd1", "rlusd", "frax", "usdtb",
          "bfusd", "susds", "gho", "usdx", "eurc", "usd0", "lusd", "crvusd", "usdy", "buidl", "usyc", "ustb", "susde",
          "usdf", "usdg", "syrupusdc", "usdai", "usdb"}
WRAPPED = {"wbtc", "weth", "steth", "wsteth", "weeth", "cbbtc", "wbeth", "reth", "ezeth", "jitosol", "msol", "bnsol",
           "lbtc", "solvbtc", "wbnb", "rseth", "meth", "sweth", "tbtc", "clbtc", "btcb", "oseth", "jupsol", "xsolvbtc",
           "fbtc", "ebtc", "pumpbtc", "rsweth", "lseth", "cmeth", "wsol", "whype", "khype", "sthype"}


def cg(path, ttl=600):
    """CoinGecko's free API, cached for ttl seconds (it allows only a few calls a minute)."""
    import time
    cache = OUT / ".cache" / (re.sub(r"[^a-z0-9]+", "_", path.lower())[:90] + ".json")
    if cache.exists() and time.time() - cache.stat().st_mtime < ttl:
        return json.loads(cache.read_text())
    try:
        time.sleep(1.3)
        data = json.loads(get("https://api.coingecko.com/api/v3/" + path, timeout=20))
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(data))
        return data
    except Exception:
        if cache.exists():
            return json.loads(cache.read_text())
        raise


def real_coins(rows):
    """Leave out stablecoins and wrapped / staked copies (they would hide the real moves)."""
    out = []
    for c in rows or []:
        s, name = (c.get("symbol") or "").lower(), c.get("name") or ""
        if s in STABLE or s in WRAPPED or not re.fullmatch(r"[a-z0-9]{2,10}", s) or \
                any(w in name for w in ("Wrapped", "Staked", "Bridged", "Restaked", "Tokenized", "HELOC", "Treasury")):
            continue
        if c.get("current_price") and 0.97 < c["current_price"] < 1.03 and "usd" in s:
            continue
        out.append(c)
    return out


def pct(c, k):
    v = c.get(f"price_change_percentage_{k}_in_currency")
    if v is None and k == "24h":
        v = c.get("price_change_percentage_24h")
    return v or 0.0


def coin_price(p):
    if p is None:
        return "n/a"
    return f"{p:,.0f}" if p >= 1000 else f"{p:,.2f}" if p >= 1 else f"{p:.4f}" if p >= 0.01 else f"{p:.3g}"


def big(v):
    return f"${v / 1e12:.2f}T" if v >= 1e12 else f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"


def coin_bubbles(rows, k, n=50):
    rows = real_coins(rows)[:n]
    # size on a softer scale (market value ^ 0.6) so Bitcoin doesn't swallow every other coin
    return bubble_svg([((c["market_cap"] or 0) ** 0.6, c["symbol"].upper(), pct(c, k),
                        f"{c['name']}: {pct(c, k):+.2f}% ({k}) · cap {big(c['market_cap'] or 0)}", coin_url(c["name"])) for c in rows])


def fng_gauge(v, label):
    a = math.pi * (1 - v / 100)
    nx, ny = 60 + 44 * math.cos(a), 62 - 44 * math.sin(a)
    segs = ""
    cols = ["#f87171", "#fb923c", "#facc15", "#a3e635", "#4ade80"]
    for i, c in enumerate(cols):
        a0, a1 = math.pi * (1 - i / 5), math.pi * (1 - (i + 1) / 5)
        x0, y0, x1, y1 = 60 + 50 * math.cos(a0), 62 - 50 * math.sin(a0), 60 + 50 * math.cos(a1), 62 - 50 * math.sin(a1)
        segs += f'<path d="M{x0:.1f},{y0:.1f} A50,50 0 0 1 {x1:.1f},{y1:.1f}" stroke="{c}" stroke-width="9" fill="none" opacity=".85"/>'
    return (f'<svg viewBox="0 0 120 80" class="gauge">{segs}<line x1="60" y1="62" x2="{nx:.1f}" y2="{ny:.1f}" '
            f'stroke="#fff" stroke-width="2.5" stroke-linecap="round"/><circle cx="60" cy="62" r="4" fill="#fff"/>'
            f'<text x="60" y="78" text-anchor="middle" font-size="11" fill="#fff" font-weight="700">{v} · {esc(label)}</text></svg>')


def line_svg(vals, color="#f9b862", W=360, H=110, fmt="{:.0f}"):
    if len(vals) < 2:
        return '<div class="dim">Unavailable right now.</div>'
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    pts = [(8 + i * (W - 16) / (len(vals) - 1), 10 + (H - 24) * (1 - (v - lo) / span)) for i, v in enumerate(vals)]
    line = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    return (f'<svg class="chart" viewBox="0 0 {W} {H}"><polygon points="8,{H - 14} {line} {W - 8},{H - 14}" fill="{color}" '
            f'opacity=".12"/><polyline points="{line}" fill="none" stroke="{color}" stroke-width="2"/>'
            f'<text x="8" y="{H - 2}" font-size="9" fill="rgba(255,255,255,.5)">low {fmt.format(lo)}</text>'
            f'<text x="{W - 8}" y="{H - 2}" font-size="9" fill="rgba(255,255,255,.5)" text-anchor="end">high {fmt.format(hi)}'
            f' · now {fmt.format(vals[-1])}</text></svg>')


CG_SECTORS = [("layer-1", "Layer 1"), ("layer-2", "Layer 2"), ("decentralized-finance-defi", "DeFi"),
              ("meme-token", "Memes"), ("artificial-intelligence", "AI"), ("real-world-assets-rwa", "Real-world assets"),
              ("gaming", "Gaming"), ("exchange-based-tokens", "Exchange tokens"), ("solana-ecosystem", "Solana ecosystem"),
              ("decentralized-exchange", "DEX"), ("perpetuals", "Perps")]


def build_crypto():
    now = datetime.now(NY)
    q = "coins/markets?vs_currency=usd&order=market_cap_desc&per_page={n}&page=1&sparkline=true&price_change_percentage=1h,24h,7d,30d"
    try:
        top = cg(q.format(n=100))
    except Exception:
        top = []
    try:
        glob = cg("global").get("data", {})
    except Exception:
        glob = {}
    try:
        cats = {c["id"]: c for c in cg("coins/categories", ttl=1800)}
    except Exception:
        cats = {}
    try:
        fng = json.loads(get("https://api.alternative.me/fng/?limit=30"))["data"]
    except Exception:
        fng = []
    views = {}
    for cid, name in (("meme-token", "Memes"), ("artificial-intelligence", "AI"), ("layer-1", "Layer 1"),
                      ("decentralized-finance-defi", "DeFi")):
        try:
            views[name] = cg(q.format(n=40) + f"&category={cid}", ttl=1200)
        except Exception:
            views[name] = []

    coins = real_coins(top)
    total = (glob.get("total_market_cap") or {}).get("usd", 0)
    vol = (glob.get("total_volume") or {}).get("usd", 0)
    dom = glob.get("market_cap_percentage") or {}
    cap_chg = glob.get("market_cap_change_percentage_24h_usd") or 0
    stables = sum(c["market_cap"] or 0 for c in top if (c.get("symbol") or "").lower() in STABLE)
    fv, fl = (int(fng[0]["value"]), fng[0]["value_classification"]) if fng else (None, "")

    kpis = [("Total crypto market", big(total) if total else "n/a", badge(cap_chg) if total else ""),
            ("24h trading volume", big(vol) if vol else "n/a", '<span class="ks">all coins</span>'),
            ("Bitcoin dominance", f"{dom.get('btc', 0):.1f}%", '<span class="ks">share of all crypto</span>'),
            ("Ethereum dominance", f"{dom.get('eth', 0):.1f}%", '<span class="ks">share of all crypto</span>'),
            ("Stablecoins", big(stables) if stables else "n/a", '<span class="ks">dollars parked in crypto</span>'),
            ("Fear and greed", f"{fv}" if fv is not None else "n/a", f'<span class="ks">{esc(fl)}</span>')]
    kpi_html = "".join(f'<div class="k"><div class="kl">{esc(a)}</div><div class="kv">{b}</div>{c}</div>' for a, b, c in kpis)

    tiles_html = ""
    for c in coins[:16]:
        ch = pct(c, "24h")
        spark = (c.get("sparkline_in_7d") or {}).get("price") or []
        tiles_html += (f'<a class="tile" href="{esc(coin_url(c["name"]))}"><div class="trow"><div class="tname">{esc(c["name"])}</div>{badge(ch)}</div>'
                       f'<div class="tprice">${coin_price(c["current_price"])}</div>'
                       f'{sparkline(spark[::4], ch >= 0)}</a>')

    bubble_views = [("Top 50 · 24h", coin_bubbles(top, "24h")), ("Top 50 · 7d", coin_bubbles(top, "7d")),
                    ("Altcoins", coin_bubbles([c for c in top if c.get("symbol") != "btc"], "24h", 45)),
                    ("Top 100 · 30d", coin_bubbles(top, "30d", 100))]
    bubble_views += [(n, coin_bubbles(v, "24h", 35)) for n, v in views.items() if v]

    sec = [(cid, name, cats[cid].get("market_cap_change_24h")) for cid, name in CG_SECTORS if cid in cats]

    grid = '<tr><th></th>' + "".join(f"<th>{h}</th>" for h in ("1h", "24h", "7d", "30d")) + "</tr>"
    for c in coins[:15]:
        cells = ""
        for k in ("1h", "24h", "7d", "30d"):
            v = pct(c, k)
            kk = min(abs(v) / (2 if k == "1h" else 6 if k == "24h" else 15), 1)
            col = f"rgba(74,222,128,{.12 + kk * .7:.2f})" if v >= 0 else f"rgba(248,113,113,{.12 + kk * .7:.2f})"
            cells += f'<td style="background:{col}">{v:+.1f}</td>'
        pop = (f'<div class="ph"><i class="dot {"up" if pct(c, "24h") >= 0 else "down"}"></i>{esc(c["name"])}</div>'
               f'<div class="pm">${coin_price(c["current_price"])} · 1h {pct(c, "1h"):+.1f}% · 24h {pct(c, "24h"):+.1f}% · '
               f'7d {pct(c, "7d"):+.1f}% · 30d {pct(c, "30d"):+.1f}%</div>' + chart_link(coin_url(c["name"])))
        grid += f'<tr class="pin" data-pop="{esc(pop)}"><th>{esc(c["symbol"].upper())}</th>{cells}</tr>'

    movers = sorted(coins, key=lambda c: pct(c, "24h"))
    def mv(c):
        v = pct(c, "24h")
        return (f'<a class="mv" href="{esc(coin_url(c["name"]))}"><span>{esc(c["symbol"].upper())}<i>{esc(c["name"])}</i></span>'
                f'<b class="{"up" if v >= 0 else "down"}">{v:+.2f}%</b></a>')
    movers_html = (f'<div class="movers"><div><h2>Biggest gains</h2>{"".join(mv(c) for c in movers[::-1][:6])}</div>'
                   f'<div><h2>Biggest drops</h2>{"".join(mv(c) for c in movers[:6])}</div></div>')

    shares = [("Bitcoin", dom.get("btc", 0), "#f9b862"), ("Ethereum", dom.get("eth", 0), "#8ab4f8"),
              ("Stablecoins", stables / total * 100 if total else 0, "#9ca3af")]
    shares.append(("Everything else", max(0, 100 - sum(s for _, s, _ in shares)), "#4ade80"))
    off, segs, c0 = 0.0, "", 2 * math.pi * 42
    for name, s, col in shares:
        segs += (f'<circle cx="55" cy="55" r="42" fill="none" stroke="{col}" stroke-width="13" '
                 f'stroke-dasharray="{s / 100 * c0:.1f} {c0:.1f}" stroke-dashoffset="{-off / 100 * c0:.1f}" '
                 f'transform="rotate(-90 55 55)"/>')
        off += s
    dom_html = (f'<div class="donut"><svg viewBox="0 0 110 110">{segs}<text x="55" y="59" text-anchor="middle" '
                f'font-size="13" font-weight="700" fill="#fff">{big(total) if total else ""}</text></svg><div class="dleg">'
                + "".join(f'<div><i class="dot" style="background:{col}"></i>{esc(n)} {s:.1f}%</div>' for n, s, col in shares)
                + "</div></div>")

    btc_bars, btc20 = bars_svg("BTC-USD")
    eb = []
    e, b = q_or_none("ETH-USD"), q_or_none("BTC-USD")
    if e and b:
        n = min(len(e["closes"]), len(b["closes"]))
        eb = [x / y for x, y in zip(e["closes"][-n:], b["closes"][-n:])]
    fng_hist = [int(d["value"]) for d in reversed(fng)]

    chips = "".join(f'<a href="#{a}" target="_self">{t}</a>' for a, t in
                    (("c-overview", "Overview"), ("c-bubbles", "Bubbles"), ("c-mood", "Mood"), ("c-sectors", "Sectors"),
                     ("c-movers", "Movers"), ("c-coins", "Coins"), ("c-hl", "Hyperliquid"), ("c-whale", "Whales")))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}{EXTRA_CSS}{LOOK_CSS}{CRYPTO_NEW_CSS}</style></head><body>
<header><div><div class="kicker">CRYPTO</div><h1>Crypto market</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<nav class="chips">{chips}</nav>
<div class="dash">
{card("Overview", f'<div class="kgrid">{kpi_html}</div>',
      "Total value of all coins and its 24h change; how much traded in 24h; Bitcoin's and Ethereum's share of the "
      "whole market (rising Bitcoin dominance usually means money is hiding in Bitcoin and altcoins lag); stablecoins "
      "are dollar coins waiting on the sidelines (more = more buying power ready).", "wide", "c-overview")}
{card("Bubble map", switcher(bubble_views, "bub"),
      "Each bubble is a coin. Bigger bubble = bigger coin (market value). Green = up, red = down; stronger colour = "
      "bigger move. Switch between 24h, 7 days, 30 days, altcoins only, and sectors like memes and AI. Stablecoins and "
      "wrapped copies are left out.", "wide", "c-bubbles")}
{card("Fear and greed", (fng_gauge(fv, fl) if fv is not None else "") + line_svg(fng_hist, "#f87171" if (fv or 50) < 45 else "#4ade80"),
      "A 0-100 mood score for crypto (alternative.me), from price swings, momentum, volume, social media and "
      "Bitcoin dominance. Under 25 = extreme fear (people panic-selling), over 75 = extreme greed (people FOMO-buying). "
      "The line is the last 30 days.", cid="c-mood")}
{card("Who owns the market", dom_html,
      "How the total crypto market value splits between Bitcoin, Ethereum, stablecoins and every other coin.")}
{card("Sectors (24h)", sector_svg(sec),
      "How each part of crypto moved in 24h (CoinGecko categories): Layer 1 = base blockchains (Bitcoin, Ethereum, "
      "Solana), DeFi = lending and trading apps, memes = joke coins, AI = AI-linked tokens, perps = futures exchanges "
      "like Hyperliquid.", cid="c-sectors")}
{card("Performance grid", f'<table class="heat">{grid}</table>',
      "The 15 biggest coins over the last hour, day, week and month. Greener = bigger gain, redder = bigger drop. "
      "A coin that is red on every column is in a downtrend.")}
{card("Top movers (top 100)", movers_html,
      "The biggest gains and drops in the last 24 hours among the 100 largest coins. Big moves on small coins are "
      "common; they can reverse just as fast.", "wide", "c-movers")}
{card("Bitcoin: last 20 days", btc_bars + f'<div class="fine">20 days: <b class="{"up" if btc20 >= 0 else "down"}">'
      f'{btc20:+.2f}%</b> · each bar is one day</div>', "Each bar is one day's Bitcoin move. A run of red bars is a downtrend.")}
{card("ETH vs BTC", line_svg(eb, "#8ab4f8", fmt="{:.4f}"),
      "How many bitcoin one ether buys, over the last 2 months. Going up = Ethereum beating Bitcoin (often the start "
      "of an 'altcoin season'); going down = Bitcoin leading.")}
{card("Coins", f'<div class="grid">{tiles_html}</div>',
      "The 16 biggest coins (no stablecoins): price, 24h change and their last 7 days.", "wide", "c-coins")}
{card("Hyperliquid board", hyperliquid_card(),
      "Live perpetual-futures data from Hyperliquid (free public API). Funding/yr = what traders holding longs pay "
      "shorts per year (positive and high = crowded longs, which can snap back down; negative = crowded shorts). "
      "Open bets = the dollar value of all open positions. Most crowded = the coins with the most extreme funding.",
      "wide", "c-hl")}
{card("Whale moves · last 48h", whale_card(now),
      "Big transfers spotted by Whale Alert (their free public posts). Coins moving ONTO an exchange are often about "
      "to be sold; moving OFF an exchange often means holding. Dollar coins (USDT, USDC) are listed but left out of "
      "the balance. Big moves are a hint, not a signal.", "wide", "c-whale")}
</div>
<footer>Data: CoinGecko (free API), alternative.me Fear and Greed, Yahoo Finance. Prices can be a few minutes old. Nothing here is investment advice.</footer>
{SWITCH_JS}{POP_JS}
</body></html>"""
    (OUT / "crypto.html").write_text(page)
    save_state("snap-crypto", {"fng": fv, "cap": total})


# ====================================================================== METALS PAGE
METALS = [  # (Yahoo future, name, unit, colour) - silver, gold and copper first
    ("SI=F", "Silver", "oz", "#d7dde4"), ("GC=F", "Gold", "oz", "#f9b862"), ("HG=F", "Copper", "lb", "#e0875a"),
    ("PL=F", "Platinum", "oz", "#a9c4d8"), ("PA=F", "Palladium", "oz", "#c8b7e6")]
METAL_FUNDS = [("SLV", "Silver fund"), ("GLD", "Gold fund"), ("CPER", "Copper fund"),
               ("SIL", "Silver miners"), ("GDX", "Gold miners"), ("COPX", "Copper miners")]

# Key points: well-known, slow-changing facts (no prices, so they don't go stale). One per metal is
# picked each day for "Today's key points"; the full lists sit under "Know the basics".
METAL_FACTS = {
    "Silver": [
        "Silver conducts electricity and heat better than any other metal, which is why it is in almost every electronic device.",
        "More than half of all silver is used by industry (electronics, solar panels, cars, medicine), not jewelry or coins. That makes it part precious metal, part industrial metal.",
        "Solar panels are one of the fastest-growing uses of silver: nearly every panel uses a silver paste to carry the electricity out of the cells.",
        "Most silver is mined as a by-product of lead, zinc, copper and gold mines. So a higher silver price does not quickly bring more silver out of the ground.",
        "The Silver Institute has reported a market deficit (more silver used than mined and recycled) every year since 2021, covered by drawing down stockpiles.",
        "Mexico mines the most silver in the world, followed by China and Peru.",
        "The US added silver to its official list of critical minerals in 2025, alongside copper.",
        "Silver moves more than gold: on big days it often rises or falls about twice as much in percent.",
        "The gold/silver ratio (how many ounces of silver one ounce of gold buys) has mostly moved between about 40 and 100 over recent decades. A high ratio means silver is cheap next to gold.",
        "Precious metals are priced per troy ounce, which is 31.1 grams (a bit heavier than a normal ounce of 28.3 grams).",
    ],
    "Gold": [
        "Central banks bought more than 1,000 tonnes of gold a year in 2022, 2023 and 2024 (World Gold Council), about twice their usual pace, led by China, Poland, Turkey and India.",
        "All the gold ever mined is roughly 216,000 tonnes. Melted into one cube, it would be only about 22 metres on each side.",
        "Jewelry is the biggest single use of gold; investment (bars, coins, funds) and central banks make up most of the rest.",
        "Gold pays no interest, so it tends to do better when real interest rates (rates minus inflation) fall and worse when they rise.",
        "Gold is priced in US dollars, so a weaker dollar usually helps the gold price and a stronger dollar usually hurts it.",
        "The United States holds the most gold of any country, about 8,100 tonnes, mostly at Fort Knox and the New York Fed.",
        "China mines the most gold in the world; Russia and Australia are next.",
        "People buy gold as a 'safe haven' in wars, crises and market crashes, so it can rise when stocks fall.",
        "Gold does not rust or tarnish, which is why it is used for electrical contacts in phones and computers.",
        "A gold futures contract (GC) is 100 ounces; the micro (MGC) is 10 ounces, which is what the MAMBA gold script trades.",
    ],
    "Copper": [
        "Copper is nicknamed 'Dr. Copper' because its price is watched as a sign of how healthy the world economy is: it goes into buildings, power lines, cars and factories.",
        "China uses about half of the world's copper, so news about China's economy moves the copper price.",
        "Chile mines the most copper; Congo (DRC) and Peru are next.",
        "An electric car uses several times as much copper as a gasoline car, and wind and solar farms need far more copper per unit of power than gas or coal plants.",
        "Power grids and data centers for AI need huge amounts of copper wire, one reason many analysts expect demand to grow for years.",
        "New copper mines usually take well over a decade to go from discovery to production, so supply is slow to catch up with demand.",
        "In the US, copper futures (HG) are priced in dollars per pound; in London (LME) they are priced per tonne.",
        "The US added copper to its critical minerals list in 2025 and put a 50% tariff on many imported semi-finished copper products from August 2025.",
        "Copper is one of the few metals that can be recycled again and again without losing quality; a large share of supply comes from scrap.",
    ],
    "Platinum": [
        "About 70% of the world's platinum is mined in South Africa; Russia is second.",
        "Platinum's biggest use is catalytic converters, mainly in diesel cars and trucks, which clean exhaust gases.",
        "Platinum is also used in jewelry, glass and chemical plants, and in hydrogen fuel cells and electrolysers.",
        "The World Platinum Investment Council has reported a market deficit every year since 2023.",
        "Platinum is rarer than gold; far less of it is mined each year.",
    ],
    "Palladium": [
        "Russia (mainly the company Nornickel) mines about 40% of the world's palladium; South Africa is next.",
        "Roughly 80% of palladium goes into catalytic converters for gasoline cars, so the switch to electric cars is a long-term risk for its demand.",
        "Palladium is very sensitive to car sales and to any news about sanctions on Russian metals.",
    ],
}


def metal_hist(sym, rng="1y", interval="1d"):
    """(timestamps, closes) for one Yahoo symbol; empty lists if it fails."""
    try:
        url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}"
               f"?range={rng}&interval={interval}")
        res = json.loads(get(url))["chart"]["result"][0]
        pairs = [(t, c) for t, c in zip(res.get("timestamp") or [], res["indicators"]["quote"][0]["close"]) if c]
        return [t for t, _ in pairs], [c for _, c in pairs]
    except Exception:
        return [], []


def metal_price(p, unit):
    return f"${p:,.2f}" if p < 100 or unit == "lb" else f"${p:,.0f}" if p >= 1000 else f"${p:,.2f}"


def chg_from(closes, n):
    return (closes[-1] - closes[-1 - n]) / closes[-1 - n] * 100 if len(closes) > n else None


def heat_td(v):
    if v is None:
        return '<td class="dim">—</td>'
    a = min(abs(v) / 12, 1) * .55 + .08
    col = f"rgba(74,222,128,{a:.2f})" if v >= 0 else f"rgba(248,113,113,{a:.2f})"
    return f'<td style="background:{col}">{v:+.1f}%</td>'


def build_metals():
    from concurrent.futures import ThreadPoolExecutor
    now = datetime.now(NY)
    jobs = [(m[0], "1y", "1d") for m in METALS] + [(m[0], "5y", "1wk") for m in METALS] + [(f[0], "1y", "1d") for f in METAL_FUNDS]
    with ThreadPoolExecutor(max_workers=10) as ex:
        got = dict(zip(jobs, ex.map(lambda j: metal_hist(*j), jobs)))
    d1 = {m[0]: got[(m[0], "1y", "1d")][1] for m in METALS}
    w5 = {m[0]: got[(m[0], "5y", "1wk")][1] for m in METALS}

    # ---- price tiles: silver, gold, copper big; platinum and palladium after
    tiles_html = ""
    for sym, name, unit, col in METALS:
        c = d1[sym]
        if len(c) < 2:
            tiles_html += f'<div class="tile"><div class="tname">{esc(name)}</div><div class="tprice dim">n/a</div></div>'
            continue
        day = chg_from(c, 1)
        yr = (c[-1] - c[0]) / c[0] * 100
        tiles_html += (f'<a class="tile mt" href="{esc(chart_url(sym, name))}"><div class="trow"><div class="tname">{esc(name)}</div>'
                       f'{badge(day)}</div><div class="tprice">{metal_price(c[-1], unit)}<span class="unit"> /{unit}</span></div>'
                       f'{sparkline(c[-66:], (c[-1] >= c[-66]) if len(c) > 66 else day >= 0)}'
                       f'<div class="ks">1 year: <b class="{"up" if yr >= 0 else "down"}">{yr:+.1f}%</b></div></a>')

    # ---- a chart card per metal, switch 1M / 3M / 1Y / 5Y
    def chart_card(sym, name, unit, col):
        c, w = d1[sym], w5[sym]
        fmt = "${:,.2f}" if unit == "lb" or (c and c[-1] < 100) else "${:,.0f}"
        views = [("1 month", line_svg(c[-22:], col, fmt=fmt)), ("3 months", line_svg(c[-66:], col, fmt=fmt)),
                 ("1 year", line_svg(c, col, fmt=fmt)), ("5 years", line_svg(w, col, fmt=fmt))]
        return card(f"{name} chart", switcher(views, "ch-" + name.lower()) + chart_link(chart_url(sym, name)),
                    f"{name} futures price (COMEX/NYMEX front month, US dollars per {'pound' if unit == 'lb' else 'troy ounce'}). "
                    "Tap the switches for 1 month to 5 years.", cid="mt-" + name.lower())
    charts = "".join(chart_card(*m) for m in METALS)

    # ---- gold/silver ratio
    g, si = d1["GC=F"], d1["SI=F"]
    n = min(len(g), len(si))
    ratio = [a / b for a, b in zip(g[-n:], si[-n:]) if b]
    gw, sw = w5["GC=F"], w5["SI=F"]
    n5 = min(len(gw), len(sw))
    ratio5 = [a / b for a, b in zip(gw[-n5:], sw[-n5:]) if b]
    rnow = ratio[-1] if ratio else None
    rnote = ("" if rnow is None else
             f'<div class="fine">Now <b>{rnow:.1f}</b>: one ounce of gold buys {rnow:.0f} ounces of silver. '
             + ("That is high by history, so silver is cheap next to gold." if rnow > 80 else
                "That is low by history, so silver is expensive next to gold." if rnow < 50 else
                "That is in the middle of its usual range.") + "</div>")
    ratio_html = switcher([("1 year", line_svg(ratio, "#e8e2d6", fmt="{:.1f}")),
                           ("5 years", line_svg(ratio5, "#e8e2d6", fmt="{:.1f}"))], "gsr") + rnote

    # ---- performance grid
    rows = ""
    for sym, name, unit, col in METALS:
        c = d1[sym]
        if len(c) < 2:
            continue
        ytd = [x for t, x in zip(*got[(sym, "1y", "1d")]) if datetime.fromtimestamp(t, NY).year == now.year]
        ytd_v = (c[-1] - ytd[0]) / ytd[0] * 100 if ytd else None
        rows += (f'<tr><td><b>{esc(name)}</b></td>{heat_td(chg_from(c, 1))}{heat_td(chg_from(c, 5))}'
                 f'{heat_td(chg_from(c, 21))}{heat_td(chg_from(c, 63))}{heat_td(ytd_v)}'
                 f'{heat_td((c[-1] - c[0]) / c[0] * 100)}</tr>')
    grid = (f'<div class="hscroll"><table class="tbl mheat"><tr><th></th><th>Day</th><th>Week</th><th>Month</th>'
            f'<th>3 mo</th><th>This year</th><th>1 yr</th></tr>{rows}</table></div>')

    # ---- funds and miners
    funds = ""
    for sym, name in METAL_FUNDS:
        t, c = got[(sym, "1y", "1d")]
        if len(c) < 2:
            continue
        day = chg_from(c, 1)
        funds += (f'<a class="tile" href="{esc(chart_url(sym, name))}"><div class="trow"><div class="tname"><b>{esc(sym)}</b></div>'
                  f'{badge(day)}</div><div class="ks">{esc(name)}</div><div class="tprice">${c[-1]:,.2f}</div>'
                  f'{sparkline(c[-66:], c[-1] >= c[-66] if len(c) > 66 else day >= 0)}</a>')

    # ---- daily log: one dated row per day (kept between builds), newest first
    log = load_state("metals", {}) or {}
    today = now.strftime("%Y-%m-%d")
    if now.weekday() < 5 or today not in log:
        log[today] = {m[1]: [round(d1[m[0]][-1], 4), round(chg_from(d1[m[0]], 1) or 0, 2)] for m in METALS if len(d1[m[0]]) > 1}
    log = dict(sorted(log.items())[-60:])
    save_state("metals", log)
    lrows = ""
    for day in sorted(log, reverse=True)[:30]:
        cells = ""
        for sym, name, unit, col in METALS[:3]:
            v = log[day].get(name)
            cells += (f'<td>{metal_price(v[0], unit)}<br><span class="{"up" if v[1] >= 0 else "down"}">{v[1]:+.1f}%</span></td>'
                      if v else '<td class="dim">—</td>')
        lrows += f'<tr><td>{datetime.strptime(day, "%Y-%m-%d"):%a %b %-d}</td>{cells}</tr>'
    log_html = (f'<div class="hscroll"><table class="tbl mlog"><tr><th>Day</th><th>Silver</th><th>Gold</th><th>Copper</th></tr>'
                f'{lrows}</table></div>')

    # ---- today's key points (rotate daily) + all the basics
    doy = now.timetuple().tm_yday
    today_pts = "".join(f'<div class="fact"><span class="fdot" style="background:{col}"></span><div><b>{esc(name)}</b> · '
                        f'{esc(METAL_FACTS[name][(doy + i) % len(METAL_FACTS[name])])}</div></div>'
                        for i, (sym, name, unit, col) in enumerate(METALS[:3]))
    moves = []
    for sym, name, unit, col in METALS[:3]:
        v = chg_from(d1[sym], 1)
        if v is not None:
            moves.append(f"{name} {'rose' if v >= 0 else 'fell'} {abs(v):.1f}%")
    today_pts = (f'<p class="lead">{esc(", ".join(moves))} on the last trading day.</p>' if moves else "") + today_pts
    basics = "".join(f'<details class="hot"><summary><span class="fdot" style="background:{col}"></span>{esc(name)}'
                     f'<span class="n">{len(METAL_FACTS[name])} key points</span></summary><ul class="facts">'
                     + "".join(f"<li>{esc(f)}</li>" for f in METAL_FACTS[name]) + "</ul></details>"
                     for sym, name, unit, col in METALS)

    # ---- news: shortages, laws, each metal (free Google News search, last 7 days)
    queries = [("Shortages", '(silver OR gold OR copper OR platinum) (shortage OR deficit OR "supply squeeze" OR "tight supply" OR stockpile OR inventories)'),
               ("Laws & policy", '(silver OR gold OR copper) (law OR bill OR tariff OR "critical mineral" OR "legal tender" OR sanctions OR "export ban" OR "central bank")'),
               ("Silver", "silver price"), ("Gold", "gold price"), ("Copper", "copper price"),
               ("Platinum & palladium", "platinum OR palladium price")]
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(lambda q: dedupe(gnews(q[1], days=7, count=30)), queries))
    noise = re.compile(r"medal|olympic|golden|gold star|gold card|gold standard of|silver screen|silver lining|award", re.I)
    res = [[i for i in items if not noise.search(i["title"])] for items in res]
    news_views = []
    for (name, _), items in zip(queries, res):
        items = sorted(items, key=lambda i: i["when"] or now - timedelta(days=30), reverse=True)
        news_views.append((name, news_rows(items, now, n=8) or '<div class="dim">No stories in the last 7 days.</div>'))
    alert_words = re.compile(r"shortage|deficit|squeeze|tariff|\bban\b|\blaw\b|\bbill\b|critical mineral|sanction", re.I)
    flagged = [i for i in dedupe(res[0] + res[1]) if alert_words.search(i["title"])]
    flagged = sorted(flagged, key=lambda i: i["when"] or now - timedelta(days=30), reverse=True)[:4]

    chips = "".join(f'<a href="#{a}" target="_self">{t}</a>' for a, t in
                    (("mt-prices", "Prices"), ("mt-today", "Today"), ("mt-news", "News"), ("mt-silver", "Silver"),
                     ("mt-gold", "Gold"), ("mt-copper", "Copper"), ("mt-ratio", "Ratio"), ("mt-grid", "Grid"),
                     ("mt-log", "Daily log"), ("mt-basics", "Basics")))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}{EXTRA_CSS}{LOOK_CSS}{CRYPTO_NEW_CSS}{METALS_CSS}</style></head><body>
<header><div><div class="kicker">PRECIOUS METALS</div><h1>Silver, gold and copper</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<nav class="chips">{chips}</nav>
<div class="dash">
{card("Prices", f'<div class="grid mgrid">{tiles_html}</div>',
      "Futures prices: silver, gold, platinum and palladium per troy ounce, copper per pound. The line is the last 3 "
      "months. Tap a metal to open its chart on TradingView.", "wide", "mt-prices")}
{card("Today's key points", today_pts + (('<h3 class="sub">Watch: shortages and laws</h3>' + news_rows(flagged, now, n=4)) if flagged else ""),
      "Yesterday's moves, plus one key point each for silver, gold and copper. They change every day; the full list is "
      "under Know the basics.", "wide", "mt-today")}
{card("Metals news · last 7 days", switcher(news_views, "mnews"),
      "Free Google News searches. Shortages = supply deficits, low stockpiles and squeezes. Laws & policy = tariffs, "
      "bills, critical-mineral lists, sanctions, export bans and central-bank buying.", "wide", "mt-news")}
{charts}
{card("Gold/silver ratio", ratio_html,
      "How many ounces of silver one ounce of gold buys. Rising = gold beating silver; falling = silver catching up. "
      "Over recent decades it has mostly stayed between about 40 and 100.", cid="mt-ratio")}
{card("Performance grid", grid,
      "Each metal over the last day, week, month, 3 months, this calendar year and 1 year. Greener = bigger gain, "
      "redder = bigger drop.", "wide", "mt-grid")}
{card("Metal funds and miners", f'<div class="grid">{funds}</div>',
      "Funds that hold the metal (SLV, GLD, CPER) and funds of mining companies (SIL, GDX, COPX). Miners usually move "
      "more than the metal itself, both up and down.", "wide", "mt-funds")}
{card("Daily log", log_html,
      "One dated row for each day the app built this page: the closing price and that day's move for silver, gold "
      "and copper. It keeps the last 60 days.", "wide", "mt-log")}
{card("Know the basics", basics,
      "The main facts about each market: who mines it, what it is used for and what moves the price.", "wide", "mt-basics")}
</div>
<footer>Data: Yahoo Finance futures and funds, Google News. Prices can be 10-20 minutes late. Nothing here is investment advice.</footer>
{SWITCH_JS}{POP_JS}
</body></html>"""
    (OUT / "metals.html").write_text(page)


METALS_CSS = """
.dash > .card { min-width: 0; } .hscroll { max-width: 100%; }
.mgrid { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
.tile .unit { font-size: 11px; font-weight: 500; color: rgba(255,255,255,.5); }
.tile .ks { margin: 2px 0 4px; }
.fact { display: flex; gap: 9px; padding: 8px 0; border-top: 1px solid rgba(255,255,255,.07); font-size: 13px; line-height: 1.45; }
.fact:first-of-type { border-top: 0; }
.fdot { flex: none; width: 10px; height: 10px; border-radius: 50%; margin-top: 4px; display: inline-block; }
.hot summary .fdot { margin-top: 0; }
.lead { margin: 0 0 4px; font-size: 13px; color: rgba(255,255,255,.8); }
h3.sub { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: #f9b862; margin: 12px 0 2px; }
ul.facts { margin: 6px 0 2px; padding-left: 20px; font-size: 12.5px; line-height: 1.45; color: rgba(255,255,255,.85); }
ul.facts li { margin: 4px 0; }
table.mheat td { border-radius: 4px; }
.card > .pchart, .swp + .pchart { display: block; color: #f9b862; text-decoration: none; font-weight: 600; font-size: 12.5px; margin-top: 6px; }
.mlog td { vertical-align: top; line-height: 1.3; } .mlog td span { font-size: 11px; }
"""


# ====================================================================== WORLD PAGE

COUNTRIES = {  # name: (lat, lon, words that point to it in a headline)
    "Ukraine": (49.0, 31.4, ["ukraine", "ukrainian", "kyiv", "kharkiv", "odesa", "zaporizhzhia", "donbas", "donetsk", "kherson", "zelensky"]),
    "Russia": (56.0, 38.0, ["russia", "russian", "moscow", "kremlin", "putin"]),
    "Israel": (31.4, 35.0, ["israel", "israeli", "netanyahu", "idf", "tel aviv", "jerusalem"]),
    "Gaza / Palestine": (31.4, 34.4, ["gaza", "palestinian", "hamas", "west bank", "rafah"]),
    "Lebanon": (33.9, 35.8, ["lebanon", "lebanese", "hezbollah", "beirut"]),
    "Syria": (35.0, 38.5, ["syria", "syrian", "damascus", "aleppo"]),
    "Iran": (32.4, 53.7, ["iran", "iranian", "tehran", "khamenei"]),
    "Iraq": (33.2, 43.7, ["iraq", "iraqi", "baghdad"]),
    "Yemen": (15.6, 48.5, ["yemen", "houthi", "houthis", "sanaa", "red sea"]),
    "Saudi Arabia": (24.0, 45.0, ["saudi", "riyadh"]),
    "Turkey": (39.0, 35.2, ["turkey", "turkish", "erdogan", "ankara", "türkiye"]),
    "Sudan": (15.5, 30.2, ["sudan", "sudanese", "khartoum", "darfur", "rsf", "el fasher"]),
    "South Sudan": (7.0, 30.0, ["south sudan", "juba"]),
    "Ethiopia": (9.1, 40.5, ["ethiopia", "ethiopian", "tigray", "amhara", "addis ababa"]),
    "Somalia": (5.2, 46.2, ["somalia", "somali", "al-shabaab", "mogadishu"]),
    "DR Congo": (-2.9, 23.6, ["congo", "drc", "kinshasa", "goma", "m23"]),
    "Nigeria": (9.1, 8.7, ["nigeria", "nigerian", "boko haram", "abuja"]),
    "Sahel (Mali, Burkina, Niger)": (15.0, 0.0, ["mali", "malian", "burkina", "niger ", "sahel", "bamako", "jnim"]),
    "Libya": (27.0, 17.0, ["libya", "libyan", "tripoli"]),
    "Egypt": (26.8, 30.8, ["egypt", "egyptian", "cairo"]),
    "Afghanistan": (33.9, 67.7, ["afghanistan", "afghan", "taliban", "kabul"]),
    "Pakistan": (30.4, 69.3, ["pakistan", "pakistani", "islamabad", "karachi", "balochistan"]),
    "India": (21.0, 78.9, ["india", "indian", "new delhi", "kashmir", "modi"]),
    "China": (35.9, 104.2, ["china", "chinese", "beijing", "xi jinping"]),
    "Taiwan": (23.7, 121.0, ["taiwan", "taiwanese", "taipei"]),
    "North Korea": (40.3, 127.5, ["north korea", "pyongyang", "kim jong"]),
    "South Korea": (36.5, 127.8, ["south korea", "seoul"]),
    "Japan": (36.2, 138.3, ["japan", "japanese", "tokyo"]),
    "Philippines": (12.9, 121.8, ["philippines", "philippine", "manila", "south china sea"]),
    "Myanmar": (21.9, 95.9, ["myanmar", "burma", "junta"]),
    "Thailand / Cambodia": (14.0, 103.0, ["thailand", "thai", "cambodia", "cambodian"]),
    "Venezuela": (6.4, -66.6, ["venezuela", "venezuelan", "maduro", "caracas"]),
    "Colombia": (4.6, -74.3, ["colombia", "colombian", "bogota", "petro"]),
    "Mexico": (23.6, -102.5, ["mexico", "mexican", "cartel", "sheinbaum"]),
    "Haiti": (19.0, -72.3, ["haiti", "haitian", "port-au-prince"]),
    "Cuba": (21.5, -79.0, ["cuba", "cuban", "havana"]),
    "Brazil": (-14.2, -51.9, ["brazil", "brazilian", "lula"]),
    "Argentina": (-38.4, -63.6, ["argentina", "milei", "buenos aires"]),
    "United Kingdom": (54.0, -2.0, ["britain", "british", "uk ", "london", "starmer"]),
    "France": (46.6, 2.2, ["france", "french", "paris", "macron"]),
    "Germany": (51.2, 10.4, ["germany", "german", "berlin", "merz"]),
    "Poland": (51.9, 19.1, ["poland", "polish", "warsaw"]),
    "Serbia / Kosovo": (43.5, 20.9, ["serbia", "kosovo", "belgrade"]),
    "Armenia / Azerbaijan": (40.1, 46.0, ["armenia", "azerbaijan", "baku", "yerevan"]),
    "Greenland / Denmark": (64.0, -42.0, ["greenland", "denmark", "danish"]),
    "Canada": (56.1, -106.3, ["canada", "canadian", "ottawa", "carney"]),
    "Mozambique": (-18.7, 35.5, ["mozambique"]),
    "Cameroon": (7.4, 12.4, ["cameroon"]),
    "European Union": (50.8, 4.4, ["european union", " eu ", "brussels", "nato"]),
    "United States": (39.5, -98.4, ["u.s.", "united states", "washington", "white house", "trump", "pentagon", "congress"]),
}
FIGHT = ("strike", "airstrike", "shelling", "killed", "attack", "offensive", "bomb", "drone", "fighting", "clashes",
         "missile", "dead", "wounded", "raid", "assault", "shot down", "explosion", "gunmen", "ambush")
TENSION = ("sanction", "warn", "threat", "troops", "drill", "ceasefire", "talks", "tension", "deploy", "border",
           "truce", "peace", "negotiat", "nuclear")


def gnews(query, region="US", lang="en", days=None, count=40):
    q = query + (f" when:{days}d" if days else "")
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": f"{lang}-{region}", "gl": region, "ceid": f"{region}:{lang}"})
    return rss_items(url, count)


def rss_items(url, count=40):
    try:
        root = ET.fromstring(get(url))
    except Exception:
        return []
    out = []
    for it in list(root.iter("item"))[:count]:
        title = it.findtext("title") or ""
        source = it.findtext("source") or ""
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        try:
            when = parsedate_to_datetime(it.findtext("pubDate")).astimezone(NY)
        except Exception:
            when = None
        out.append({"title": title, "source": source, "link": it.findtext("link") or "#", "when": when})
    return out


def dedupe(items):
    seen, out = set(), []
    for i in items:
        k = re.sub(r"[^a-z0-9 ]", "", i["title"].lower())[:60]
        if k not in seen:
            seen.add(k)
            out.append(i)
    return out


_CPAT = {}


def by_country(items, skip=()):
    hits = {}
    for i in items:
        t = i["title"].lower()
        for name, (_, _, words) in COUNTRIES.items():
            if name in skip:
                continue
            if name not in _CPAT:
                _CPAT[name] = re.compile(r"(?<![a-z])(" + "|".join(re.escape(w.strip()) for w in words) + r")(?![a-z])")
            if _CPAT[name].search(t):
                hits.setdefault(name, []).append(i)
    return hits


def news_rows(items, now, n=6, tag=None):
    return "".join(
        f'<a class="news" href="{esc(web(i["link"]))}"><div class="ntitle">'
        f'{f"<span class=tag>{esc(tag(i))}</span>" if tag else ""}{esc(i["title"])}</div>'
        f'<div class="nmeta">{esc(i["source"])} · {ago(i["when"], now)}</div></a>' for i in items[:n])


def hid(prefix, name):
    return prefix + "-" + re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def hotspot_list(hits, now, color_of, n=12, prefix="h"):
    out = ""
    for name, items in sorted(hits.items(), key=lambda kv: -len(kv[1]))[:n]:
        out += (f'<details class="hot" id="{hid(prefix, name)}"><summary><i class="dot" style="background:{color_of(items)}"></i>{esc(name)}'
                f'<span class="n">{len(items)} stories</span><button class="fol" data-f="{hid(prefix, name)}" '
                f'data-n="{esc(name)}">☆</button></summary>{news_rows(items, now, 6)}</details>')
    return out or '<div class="dim">Nothing found right now.</div>'


US_STATES = {  # code: (name, lat, lon)
    "AL": ("Alabama", 32.8, -86.8), "AK": ("Alaska", 0, 0), "AZ": ("Arizona", 34.2, -111.7), "AR": ("Arkansas", 34.9, -92.4),
    "CA": ("California", 37.2, -119.5), "CO": ("Colorado", 39.0, -105.5), "CT": ("Connecticut", 41.6, -72.7),
    "DE": ("Delaware", 39.0, -75.5), "FL": ("Florida", 28.6, -82.0), "GA": ("Georgia", 32.7, -83.4), "HI": ("Hawaii", 0, 0),
    "ID": ("Idaho", 44.4, -114.6), "IL": ("Illinois", 40.0, -89.2), "IN": ("Indiana", 39.9, -86.3), "IA": ("Iowa", 42.1, -93.5),
    "KS": ("Kansas", 38.5, -98.4), "KY": ("Kentucky", 37.5, -85.3), "LA": ("Louisiana", 31.0, -92.0), "ME": ("Maine", 45.4, -69.2),
    "MD": ("Maryland", 39.0, -76.8), "MA": ("Massachusetts", 42.3, -71.8), "MI": ("Michigan", 43.7, -84.7),
    "MN": ("Minnesota", 46.3, -94.3), "MS": ("Mississippi", 32.7, -89.7), "MO": ("Missouri", 38.4, -92.5),
    "MT": ("Montana", 47.0, -109.6), "NE": ("Nebraska", 41.5, -99.8), "NV": ("Nevada", 39.3, -116.6),
    "NH": ("New Hampshire", 43.7, -71.6), "NJ": ("New Jersey", 40.2, -74.7), "NM": ("New Mexico", 34.4, -106.1),
    "NY": ("New York", 42.9, -75.5), "NC": ("North Carolina", 35.6, -79.4), "ND": ("North Dakota", 47.5, -100.5),
    "OH": ("Ohio", 40.3, -82.8), "OK": ("Oklahoma", 35.6, -97.5), "OR": ("Oregon", 43.9, -120.6), "PA": ("Pennsylvania", 40.9, -77.8),
    "RI": ("Rhode Island", 41.7, -71.5), "SC": ("South Carolina", 33.9, -80.9), "SD": ("South Dakota", 44.4, -100.2),
    "TN": ("Tennessee", 35.9, -86.4), "TX": ("Texas", 31.5, -99.3), "UT": ("Utah", 39.3, -111.7), "VT": ("Vermont", 44.1, -72.7),
    "VA": ("Virginia", 37.5, -78.8), "WA": ("Washington state", 47.4, -120.5), "WV": ("West Virginia", 38.6, -80.6),
    "WI": ("Wisconsin", 44.6, -89.9), "WY": ("Wyoming", 43.0, -107.5), "DC": ("Washington, D.C.", 38.9, -77.0),
}
US_LAND = [[(-124.7, 48.4), (-122.8, 49.0), (-95.2, 49.0), (-94.8, 49.4), (-89.6, 48.0), (-84.8, 46.5), (-83.5, 46.1),
            (-82.4, 43.0), (-79.0, 43.3), (-76.8, 43.6), (-74.7, 45.0), (-71.5, 45.0), (-69.2, 47.4), (-67.8, 47.1),
            (-67.0, 44.8), (-70.0, 43.7), (-70.6, 42.0), (-73.7, 40.6), (-74.0, 39.2), (-75.5, 38.4), (-76.0, 37.0),
            (-75.5, 35.2), (-77.0, 34.5), (-79.0, 33.2), (-81.0, 31.5), (-81.2, 29.5), (-80.0, 26.8), (-80.4, 25.2),
            (-81.8, 25.9), (-82.7, 28.0), (-82.8, 29.8), (-84.5, 30.0), (-86.5, 30.4), (-89.6, 30.2), (-89.2, 29.2),
            (-91.5, 29.4), (-93.8, 29.7), (-95.0, 29.2), (-97.3, 27.0), (-97.2, 25.9), (-99.2, 26.6), (-100.5, 28.5),
            (-101.5, 29.8), (-103.0, 29.0), (-104.5, 29.6), (-106.5, 31.8), (-108.2, 31.3), (-111.1, 31.3),
            (-114.8, 32.5), (-117.1, 32.5), (-118.5, 34.0), (-120.6, 34.6), (-122.0, 36.9), (-122.5, 37.8),
            (-123.8, 39.8), (-124.2, 41.9), (-124.0, 46.2)]]
STATE_QUERIES = [('"signed into law" OR "signs bill" governor', "Law"), ("state legislature passes bill", "Bill"),
                 ("governor executive order OR veto", "Governor"), ("state attorney general sues OR lawsuit", "Lawsuit"),
                 ("state supreme court ruling", "Court")]


def state_of(title):
    t = title
    found = []
    for code, (name, _, _) in sorted(US_STATES.items(), key=lambda kv: -len(kv[1][0])):
        words = [name] if code not in ("WA", "DC") else (["Washington state", "Washington State"] if code == "WA"
                                                         else ["D.C.", "District of Columbia"])
        for w in words:
            if re.search(rf"\b{re.escape(w)}\b", t):
                found.append(code)
                t = re.sub(rf"\b{re.escape(w)}\b", " ", t)
                break
    return found


def sig_words(title):
    stop = {"the", "and", "for", "with", "from", "that", "this", "after", "over", "into", "says", "said", "will",
            "have", "has", "what", "when", "were", "been", "more", "than", "about", "amid", "they", "their", "news"}
    return {w for w in re.findall(r"[a-z]{4,}", title.lower()) if w not in stop}


# ---------------------------------------------------------------- World: speeches that move markets
SPEECH_WORDS = re.compile(r"remarks|speech|address|rally|deliver|press conference|news conference|signs?|signing|"
                          r"roundtable|bilateral|meets? with|meeting with|visit with|prime minister|president of|interview|announce|summit|"
                          r"press briefing|press gaggle|executive order", re.I)
WATCH_LINKS = [("White House live (YouTube)", "https://www.youtube.com/@WhiteHouse/streams", "Trump speeches, signings and briefings, live and replays"),
               ("C-SPAN live", "https://www.c-span.org/networks/", "Every speech, hearing and rally, live"),
               ("Trump's full schedule (Factba.se)", "https://rollcall.com/factbase/trump/calendar/", "Every event, with times and press access"),
               ("Trump's speech videos and transcripts (Factba.se)", "https://rollcall.com/factbase/trump/search/", "Search anything he said"),
               ("SEC speeches and statements", "https://www.sec.gov/newsroom/speeches-statements", "The SEC chair and commissioners"),
               ("SEC on YouTube", "https://www.youtube.com/@SECViews/videos", "Open meetings and speeches"),
               ("Federal Reserve on YouTube", "https://www.youtube.com/@federalreserve/streams", "Fed chair press conferences, live"),
               ("Fed speeches and testimony", "https://www.federalreserve.gov/newsevents/speeches.htm", "Every Fed official's speech")]


def trump_schedule(now):
    """Trump's public schedule from Factba.se (free JSON, newest first): (upcoming, recent with video)."""
    try:
        rows = json.loads(get("https://media-cdn.factba.se/rss/json/trump/calendar-full.json", timeout=20))
    except Exception:
        return [], []
    up, past = [], []
    for r in rows:
        try:
            when = datetime.strptime(f'{r["date"]} {r.get("time") or "00:00:00"}', "%Y-%m-%d %H:%M:%S").replace(tzinfo=NY)
        except Exception:
            continue
        det = (r.get("details") or "").strip()
        if (not det or "Executive Time" in det or "no public events" in det.lower()
                or re.search(r"call time|gather|\blid\b|pool report", det, re.I)):
            continue
        item = {"when": when, "time": r.get("time_formatted") or "", "what": det, "where": r.get("location") or "",
                "press": r.get("coverage") or "", "video": r.get("video_url") or r.get("url"),
                "rally": bool((r.get("day_summary") or {}).get("political_rally")) or "rally" in det.lower(),
                "key": bool(SPEECH_WORDS.search(det))}
        if when >= now - timedelta(hours=2):
            up.append(item)
        elif when >= now - timedelta(days=4) and item["key"] and item["press"] != "Closed Press":
            past.append(item)
    return sorted(up, key=lambda i: i["when"])[:14], past[:8]


def youtube_feed(channel_id, n=6):
    try:
        root = ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"))
    except Exception:
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in root.findall("a:entry", ns)[:n]:
        try:
            when = datetime.fromisoformat(e.findtext("a:published", "", ns)).astimezone(NY)
        except Exception:
            when = None
        link = e.find("a:link", ns)
        out.append({"title": e.findtext("a:title", "", ns), "link": link.get("href") if link is not None else "#",
                    "source": "White House · YouTube", "when": when})
    return out


def speeches_card(now):
    from concurrent.futures import ThreadPoolExecutor
    jobs = {
        "sched": lambda: trump_schedule(now),
        "wh": lambda: youtube_feed("UCYxRlFDqcWM4y7FfpiAN3KQ", 8),
        "ahead": lambda: dedupe(gnews('Trump ("will speak" OR "to speak" OR "will deliver" OR "to deliver" OR "will address" OR '
                                      '"to address" OR rally OR "prime-time address" OR "set to sign")', days=4, count=30)),
        "talks": lambda: dedupe(gnews('Trump (talks OR call OR summit OR meets OR negotiations) (Russia OR Ukraine OR China OR Xi OR '
                                      'Putin OR Iran OR Israel OR Gaza OR Venezuela OR "trade deal" OR tariffs OR ceasefire OR war)',
                                      days=3, count=40)),
        "sec": lambda: rss_items("https://www.sec.gov/news/speeches-statements.rss", 10),
        "secnews": lambda: dedupe(gnews('SEC (Atkins OR chairman OR commissioner) (speech OR remarks OR says OR testimony OR rule OR crypto)',
                                        days=7, count=20)),
        "fed": lambda: rss_items("https://www.federalreserve.gov/feeds/speeches.xml", 8),
    }
    with ThreadPoolExecutor(max_workers=7) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        got = {}
        for k, f in futs.items():
            try:
                got[k] = f.result()
            except Exception:
                got[k] = [] if k != "sched" else ([], [])
    up, past = got["sched"]
    for i in got["sec"] + got["fed"]:
        if not i.get("source"):
            i["source"] = "SEC" if "sec.gov" in i["link"] else "Federal Reserve"
    by_recent = lambda items: sorted(items, key=lambda i: i["when"] or now - timedelta(days=60), reverse=True)

    # the calendar's speech events this week (Fed chair, Treasury, Trump when listed): times are New York
    ff = [e for e in ff_events(now) if re.search(r"speak|testif|press conference|remarks|president", e["title"], re.I)
          and e["dt"] >= now - timedelta(hours=1)]

    def sched_row(i):
        badges = ("<span class=\"tag hot\">RALLY</span>" if i["rally"] else "") + \
                 ("<span class=\"tag key\">SPEECH / PUBLIC</span>" if i["key"] and i["press"] not in ("Closed Press",) else "")
        watch = (f' · <a href="{esc(web(i["video"]))}">watch ↗</a>' if i.get("video") and str(i["video"]).startswith("http") else "")
        day = "Today" if i["when"].date() == now.date() else "Tomorrow" if i["when"].date() == (now + timedelta(days=1)).date() \
            else f'{i["when"]:%a %b %-d}'
        return (f'<div class="sp{" spk" if i["key"] else ""}"><div class="spt">{day}<b>{esc(i["time"])}</b></div><div>'
                f'{badges}{esc(i["what"])}<div class="nmeta">{esc(i["where"])}{" · " + esc(i["press"]) if i["press"] else ""}{watch}</div></div></div>')

    nxt = next((i for i in up if i["key"] and i["press"] != "Closed Press" and i["when"] >= now - timedelta(minutes=30)), None)
    nff = ff[0] if ff else None
    top = ""
    if nxt:
        top += (f'<div class="spnext"><span>NEXT TRUMP PUBLIC EVENT</span><b>{nxt["when"]:%a %-I:%M %p} NY</b> {esc(nxt["what"])}'
                f' <i>({esc(nxt["where"])})</i></div>')
    if nff:
        top += (f'<div class="spnext"><span>NEXT MARKET SPEECH ON THE CALENDAR</span><b>{nff["dt"]:%a} {esc(nff["time"])} NY</b> '
                f'{esc(nff["title"])} <i>({esc(nff["impact"])} impact)</i></div>')

    sched_html = ("".join(sched_row(i) for i in up) or '<div class="dim">The next schedule is usually posted the evening before.</div>')
    if past:
        sched_html += '<h3 class="sub">Last few days</h3>' + "".join(sched_row(i) for i in past)
    sched_html += ('<p class="fine">Official schedule from the White House press office via Factba.se. "Closed Press" = no cameras; '
                   'Open Press, pool or pre-credentialed = it will be on video.</p>')
    ff_html = "".join(f'<div class="sp spk"><div class="spt">{e["dt"]:%a}<b>{esc(e["time"])}</b></div><div>{esc(e["title"])}'
                      f'<div class="nmeta">{esc(e["impact"])} impact · Forex Factory</div></div></div>' for e in ff)
    views = [
        ("Trump schedule", sched_html),
        ("Speeches & rallies ahead", news_rows(by_recent(got["ahead"]), now, 10) or '<div class="dim">Nothing announced in the news right now.</div>'),
        ("Talks & wars", news_rows(by_recent(got["talks"]), now, 10) or '<div class="dim">Nothing in the last 3 days.</div>'),
        ("Watch: White House", news_rows(got["wh"], now, 8) or '<div class="dim">Unavailable right now.</div>'),
        ("SEC", (news_rows(by_recent(got["sec"]), now, 6) or "") + '<h3 class="sub">SEC in the news · 7 days</h3>'
         + (news_rows(by_recent(got["secnews"]), now, 6) or '<div class="dim">Nothing this week.</div>')),
        ("Fed", ('<h3 class="sub" style="margin-top:0">Coming up this week</h3>' + ff_html if ff_html else "")
         + '<h3 class="sub">Latest Fed speeches</h3>' + (news_rows(by_recent(got["fed"]), now, 6) or '<div class="dim">Unavailable right now.</div>')),
        ("Watch live", "".join(f'<a class="news" href="{esc(u)}"><div class="ntitle">{esc(n)} ↗</div><div class="nmeta">{esc(d)}</div></a>'
                               for n, u, d in WATCH_LINKS)),
    ]
    return card("Speeches that move markets", top + switcher(views, "spk"),
                "Trump's official schedule (speeches, signings, rallies, meetings), upcoming speeches and rallies in the "
                "news, his talks with other countries and on wars, the SEC chair and commissioners, and Fed speeches. "
                "Big words from any of them can move the Nasdaq, gold and crypto in minutes. 'Watch live' has the streams.",
                "wide", "w-speech")


SPEECH_CSS = """
.spnext { background: rgba(249,184,98,.12); border: 1px solid rgba(249,184,98,.35); border-radius: 12px; padding: 8px 11px;
          margin: 0 0 8px; font-size: 13px; line-height: 1.4; }
.spnext span { display: block; font-size: 10px; font-weight: 800; letter-spacing: .1em; color: #f9b862; }
.spnext b { margin-right: 4px; } .spnext i { color: rgba(255,255,255,.55); font-style: normal; }
.sp { display: grid; grid-template-columns: 74px 1fr; gap: 8px; padding: 7px 0; border-top: 1px solid rgba(255,255,255,.07);
      font-size: 12.5px; line-height: 1.35; color: rgba(255,255,255,.62); }
.sp.spk { color: #fff; }
.spt { font-size: 11px; color: rgba(255,255,255,.5); } .spt b { display: block; color: #f3efe7; font-size: 12.5px; }
.sp a { color: #f9b862; text-decoration: none; font-weight: 600; }
.tag.hot { background: #dc2626; color: #fff; } .tag.key { background: rgba(249,184,98,.2); color: #f9b862; }
h3.sub { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: #f9b862; margin: 12px 0 2px; }
"""


def build_world():
    now = datetime.now(NY)
    # ---- war and conflict
    war = dedupe(gnews('airstrike OR shelling OR "drone strike" OR offensive OR frontline', days=1, count=60)
                 + gnews("war OR ceasefire OR troops OR missile OR militants", days=1, count=60)
                 + gnews("clashes OR rebels OR insurgents OR killed attack", days=1, count=40))
    war_hits = by_country(war, skip=("United States", "European Union"))
    def war_color(items):
        f = sum(1 for i in items if any(w in i["title"].lower() for w in FIGHT))
        return "#f87171" if f >= max(1, len(items) * .4) else "#f9b862"
    top_n = max([len(v) for v in war_hits.values()] or [1])
    war_marks = [{"lat": COUNTRIES[n][0], "lon": COUNTRIES[n][1], "size": len(v) / top_n, "color": war_color(v),
                  "title": f"{n}: {len(v)} stories", "label": n.split(" (")[0] if len(v) >= top_n * .3 else "",
                  "pop": pop_news(n, v, now, war_color(v), "fighting reported" if war_color(v) == "#f87171"
                                  else "tension, troops or talks", hid("war", n))}
                 for n, v in war_hits.items()]
    hist = war_history(now, war_hits, war_color)
    hdays = sorted(hist)[-7:][::-1]
    gmax = max([c for d in hdays for c, _ in hist[d].values()] or [1])
    tpop = {mk["title"].split(":")[0]: mk["pop"] for mk in war_marks}
    layers = []
    for i, d in enumerate(hdays):
        dl = datetime.strptime(d, "%Y-%m-%d").strftime("%a %b %-d")
        layers.append([{"lat": COUNTRIES[n][0], "lon": COUNTRIES[n][1], "size": c / gmax, "color": col,
                        "title": f"{n}: {c} stories", "label": n.split(" (")[0] if c >= gmax * .3 else "",
                        "pop": tpop.get(n) if i == 0 else (f'<div class="ph"><i class="dot" style="background:{col}"></i>'
                               f'{esc(n)}</div><div class="pm">{dl}: {c} {"story" if c == 1 else "stories"} · '
                               f'{"fighting reported" if col == "#f87171" else "tension, troops or talks"}</div>')}
                       for n, (c, col) in hist[d].items() if n in COUNTRIES])
    war_map = dot_map(LAND, -180, 180, -58, 80, 3, [], W=360, dot_r=1.05, layers=layers)
    labels = " ".join(f'data-l{i}="{"Today" if i == 0 else datetime.strptime(d, "%Y-%m-%d").strftime("%a %b %-d")}"'
                      for i, d in enumerate(hdays))
    hist_row = (f'<div class="histrow"><span>Slide back</span><input type="range" class="hist" min="0" '
                f'max="{len(hdays) - 1}" value="{len(hdays) - 1}" {labels}><span class="histl">Today</span></div>')
    red = [n for n, v in sorted(war_hits.items(), key=lambda kv: -len(kv[1])) if war_color(v) == "#f87171"][:5]
    STATE["war_top"] = [[n, len(war_hits[n])] for n in red]
    save_state("snap-world", {"hot": red})

    # ---- politics
    pol = dedupe(gnews('election OR parliament OR "prime minister" OR president OR sanctions OR protest', days=1, count=80)
                 + rss_items("https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en", 60))
    pol_hits = by_country(pol, skip=("European Union",))
    top_p = max([len(v) for v in pol_hits.values()] or [1])
    pol_marks = [{"lat": COUNTRIES[n][0], "lon": COUNTRIES[n][1], "size": len(v) / top_p, "color": "#8ab4f8",
                  "title": f"{n}: {len(v)} stories", "label": n.split(" (")[0] if len(v) >= top_p * .35 else "",
                  "pop": pop_news(n, v, now, "#8ab4f8", "in political news", hid("pol", n))}
                 for n, v in pol_hits.items()]
    pol_map = dot_map(LAND, -180, 180, -58, 80, 3, pol_marks, W=360, dot_r=1.05)

    # ---- US states
    st_items = []
    for q, kind in STATE_QUERIES:
        for i in gnews(q, days=3, count=50):
            i["kind"] = kind
            st_items.append(i)
    st_items = dedupe(st_items)
    st_hits = {}
    for i in st_items:
        for code in state_of(i["title"]):
            st_hits.setdefault(code, []).append(i)
    top_s = max([len(v) for v in st_hits.values()] or [1])
    st_marks = []
    insets = ""
    for code, v in st_hits.items():
        name, la, lo = US_STATES[code]
        if code in ("AK", "HI"):
            continue
        st_marks.append({"lat": la, "lon": lo, "size": len(v) / top_s, "color": "#f9b862",
                         "title": f"{name}: {len(v)} stories", "label": code if len(v) >= top_s * .25 else "",
                         "pop": pop_news(name, v, now, "#f9b862", ", ".join(sorted({i["kind"] for i in v})), hid("us", code))})
    for k, code in enumerate(("AK", "HI")):
        if code in st_hits:
            r = 2.2 + len(st_hits[code]) / top_s * 6
            pp = pop_news(US_STATES[code][0], st_hits[code], now, "#f9b862", "laws, governors, courts", hid("us", code))
            insets += (f'<g class="pin" data-pop="{esc(pp)}"><circle cx="{18 + k * 40}" cy="205" r="10" fill="transparent"/><circle cx="{18 + k * 40}" '
                       f'cy="205" r="{r:.1f}" fill="#f9b862"/><text x="{26 + k * 40 + r}" y="208" font-size="7.5" fill="#fff">{code}</text></g>')
    us_map = dot_map(US_LAND, -125.5, -66.5, 24.0, 49.8, 1.1, st_marks, W=360, dot_r=1.2, insets=insets)
    st_list = ""
    for code, v in sorted(st_hits.items(), key=lambda kv: -len(kv[1])):
        st_list += (f'<details class="hot" id="{hid("us", code)}"><summary><i class="dot" style="background:#f9b862"></i>{esc(US_STATES[code][0])}'
                    f'<span class="n">{len(v)} stories</span><button class="fol" data-f="{hid("us", code)}" '
                    f'data-n="{esc(US_STATES[code][0])}">☆</button></summary>{news_rows(v, now, 6, tag=lambda i: i["kind"])}</details>')

    # ---- less covered: leading abroad, not on the US front page
    us_top = rss_items("https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en", 80) + \
             rss_items("https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en", 60)
    us_words = [sig_words(i["title"]) for i in us_top]
    less = ""
    for code, label in (("GB", "UK"), ("IN", "India"), ("AU", "Australia"), ("CA", "Canada"), ("ZA", "South Africa"),
                        ("NG", "Nigeria"), ("SG", "Singapore"), ("IE", "Ireland")):
        picks = []
        for i in rss_items(f"https://news.google.com/rss?hl=en-{code}&gl={code}&ceid={code}:en", 30):
            w = sig_words(i["title"])
            if len(w) < 3 or any(len(w & u) >= max(2, min(len(w), len(u)) * .5) for u in us_words):
                continue
            picks.append(i)
            if len(picks) >= 4:
                break
        if picks:
            less += (f'<details class="hot"{" open" if not less else ""}><summary><i class="dot" style="background:#c4b5fd">'
                     f'</i>{esc(label)}<span class="n">{len(picks)} stories</span></summary>{news_rows(picks, now, 4)}</details>')

    odds = odds_card(now)
    try:
        speech = speeches_card(now)
    except Exception:
        speech = card("Speeches that move markets", '<div class="dim">Unavailable right now.</div>', cid="w-speech")
    dis_html, dis_n = disasters(now)
    cong = congress(now)
    chips = "".join(f'<a href="#{a}" target="_self">{t}</a>' for a, t in
                    (("w-speech", "Speeches"), ("w-follow", "Following"), ("w-odds", "Odds"), ("w-elect", "Elections"), ("w-choke", "Chokepoints"), ("w-dis", "Disasters"), ("w-cong", "Congress"), ("w-war", "War"), ("w-pol", "Politics"), ("w-us", "US states"), ("w-less", "Less covered")))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}{EXTRA_CSS}{LOOK_CSS}{FOLLOW_CSS}{WORLD_MORE_CSS}{WORLD_NEW_CSS}{SPEECH_CSS}</style></head><body>
<header><div><div class="kicker">WORLD</div><h1>What's happening</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<nav class="chips">{chips}</nav>
<div class="dash">
{speech}
<section class="card wide" id="w-follow"><div class="chead"><h2>Places you follow</h2></div><div id="folbox"></div></section>
{card("War and conflict · last 24h", hist_row + f'<div class="mapwrap">{war_map}<div>{hotspot_list(war_hits, now, war_color, 60, "war")}</div></div>'
      '<div class="legend"><span><i class="dot down"></i>fighting reported</span><span><i class="dot" style="background:#f9b862">'
      '</i>tension, troops, talks</span><span>bigger dot = more stories</span></div>',
      f"Built from {len(war)} conflict headlines in the last 24 hours (Google News, many outlets). Each country named in "
      "them gets a dot; bigger = more stories. Red = most headlines mention attacks, strikes or deaths; amber = mostly "
      "threats, troop moves or ceasefire talks. The US is left out (it is named in most stories). This is a picture "
      "of the news, not official battlefield data. Tap a country for its headlines. Drag the slider to see the "
      "last 7 days (past days count that calendar day's headlines, so they compare roughly, not exactly).", "wide", "w-war")}
{card("What the betting markets expect", odds,
      "Odds from Polymarket, a prediction market where people bet on real events. 70% means bettors think it has "
      "about a 70% chance. 'wk' is how much the odds moved in a week. Odds often move before the news does, but "
      "they can be wrong. Sports and celebrity markets are left out. Tap one to see it on Polymarket.", "wide", "w-odds")}
{card("Natural disasters · last 7-14 days", dis_html,
      f"{dis_n} events: earthquakes of magnitude 4.5 or more in the last 7 days (US Geological Survey) and open "
      "wildfires, storms and volcanoes from NASA's EONET tracker. Tap a dot for details; bigger quake = bigger dot.",
      "wide", "w-dis")}
{card("Politics around the world · last 24h", f'<div class="mapwrap">{pol_map}<div>{hotspot_list(pol_hits, now, lambda _: "#8ab4f8", 60, "pol")}</div></div>',
      f"Built from {len(pol)} headlines about elections, governments, leaders, sanctions and protests. Bigger dot = "
      "that country is in more of today's political news. Tap a country for its headlines.", "wide", "w-pol")}
{card("US states · laws, governors, courts · last 3 days", f'<div class="mapwrap">{us_map}<div>{st_list or "<div class=dim>Nothing found right now.</div>"}</div></div>',
      f"Built from {len(st_items)} headlines about bills signed into law, bills passing, governors' orders and vetoes, "
      "state lawsuits and state court rulings. Each state named gets a dot (Alaska and Hawaii bottom-left); bigger = "
      "more stories. Tags show which kind each story is. Tap a state for its stories.", "wide", "w-us")}
{card("Congress", cong,
      "Bills that passed both the House and Senate and went to the President to sign (Congress.gov), and bills "
      "and votes coming up or moving this week (GovTrack). Tap one for the bill's page.", "wide", "w-cong")}
{card("Elections coming up", elections_card(now),
      "Upcoming national elections and leadership races with the betting odds from Polymarket (people bet real money "
      "on the outcome). Dates are when the market settles, usually election day. Tap a dot or a race for the odds.",
      "wide", "w-elect")}
{card("Shipping and oil chokepoints · 48h", chokepoints_card(now),
      "The narrow sea lanes most of the world's oil and trade squeeze through. Red = several stories about attacks, "
      "seizures or closures in the last 48 hours; amber = in the news; green = quiet. Trouble here usually pushes oil "
      "up, and often gold too. Prices from Yahoo (Brent and US oil per barrel, gold per ounce).", "wide", "w-choke")}
{card("Less covered in the US", less or '<div class="dim">Nothing found right now.</div>',
      "Top stories on Google News in the UK, India, Australia, Canada, South Africa, Nigeria, Singapore and Ireland "
      "that do not match anything on the US front page right now. Each one shows its outlet, so you can judge it. "
      "It means 'leading abroad, not leading here', not that anyone is hiding it.", "wide", "w-less")}
</div>
<footer>Headlines: Google News (US and international editions). Maps: dots are placed by the countries and states named in headlines.</footer>
{POP_JS}{FOLLOW_JS}{SWITCH_JS}
</body></html>"""
    (OUT / "world.html").write_text(page)


# ====================================================================== SAFETY, CLOCKS, WATCHLIST, FOLLOW, HISTORY

STATE = {}                                        # small facts the phone-alert step reads after a build
SITE_URL = os.environ.get("MYOS_SITE_URL", "")    # the live phone site, to carry history between GitHub runs
UTC = ZoneInfo("UTC")


def save_state(name, data):
    d = OUT / "state"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps(data, default=str))


def load_state(name, default=None):
    p = OUT / "state" / f"{name}.json"
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            pass
    if SITE_URL:
        try:
            return json.loads(get(f"{SITE_URL}/state/{name}.json?t={int(datetime.now().timestamp())}", timeout=10))
        except Exception:
            pass
    return default


_FF = None


def ff_events(now):
    """US high/medium events this week from Forex Factory's feed. Its times are UTC, so convert to New York."""
    global _FF
    if _FF is None:
        try:
            _FF = ET.fromstring(get("https://nfs.faireconomy.media/ff_calendar_thisweek.xml"))
        except Exception:
            _FF = False
    if _FF is False:
        return []
    out = []
    for ev in _FF.iter("event"):
        if ev.findtext("country") != "USD" or ev.findtext("impact") not in ("High", "Medium"):
            continue
        date, t = ev.findtext("date") or "", (ev.findtext("time") or "").strip()
        try:
            dt = datetime.strptime(f"{date} {t}", "%m-%d-%Y %I:%M%p").replace(tzinfo=UTC).astimezone(NY)
            when, allday = dt.strftime("%-I:%M %p"), False
        except Exception:
            try:
                dt = datetime.strptime(date, "%m-%d-%Y").replace(tzinfo=NY)
            except Exception:
                continue
            when, allday = t or "All day", True
        out.append({"dt": dt, "time": when, "allday": allday, "title": ev.findtext("title") or "",
                    "impact": ev.findtext("impact"), "forecast": ev.findtext("forecast") or "",
                    "previous": ev.findtext("previous") or ""})
    return sorted(out, key=lambda e: e["dt"])


WINDOWS = {"nasdaq": {"days": (0, 1, 2, 3), "start": (9, 30), "end": (11, 0), "label": "Mon-Thu, entries 9:30-11:00 AM NY"},
           "gold": {"days": (6, 0, 1, 2, 3), "start": (20, 0), "end": (22, 0), "label": "Sun-Thu, entries 8-10 PM NY"}}
WINDOWS["nq8"] = dict(WINDOWS["nasdaq"])
WINDOWS["nqbe"] = dict(WINDOWS["nasdaq"])
WINDOWS["nqnew"] = dict(WINDOWS["nasdaq"])
CLOSED_NIGHTS = ("12-24", "12-31")      # futures do not open on the evenings before Christmas and New Year's Day
CLOSED_DAYS = ("12-25", "01-01")


def no_session(key, day):
    """True when this script's market is shut for the holidays."""
    return f"{day:%m-%d}" in (CLOSED_NIGHTS if key == "gold" else CLOSED_DAYS)


def next_windows(key, now, n=3):
    w, out = WINDOWS[key], []
    for i in range(10):
        day = (now + timedelta(days=i)).date()
        if day.weekday() not in w["days"] or no_session(key, day):
            continue
        s = datetime(day.year, day.month, day.day, *w["start"], tzinfo=NY)
        e = datetime(day.year, day.month, day.day, *w["end"], tzinfo=NY)
        if e > now:
            out.append((s, e))
        if len(out) >= n:
            break
    return out


def window_news(s, e, now):
    """Big US releases from 2 hours before a trade window to its end."""
    return [ev for ev in ff_events(now) if not ev["allday"] and s - timedelta(hours=2) <= ev["dt"] <= e]


def floor_of(peak):
    """Select 50K EVALUATION: the floor trails $2,000 under the best end-of-day balance and never locks
    (the $50,100 lock is a funded-account rule; the live scripts use this since Dec 15, 2026)."""
    return peak - DRAWDOWN


def signal_check(m, ts):
    """Did every script signal become a matching paper trade? (script log vs paper records and fills)"""
    key = m["key"]
    if m.get("tracker"):          # TradingView-only: it sends no orders, so there are no paper fills to compare
        return "grey", [], None
    paper = {t["day"]: t for t in ts if t["kind"] == "Paper"}
    if m.get("tradingview"):      # the page shows TradingView's numbers, but this check needs the real paper fills
        paper = {r["day"]: {"net": float(r["net"]), "side": (parse_note(r["note"]) or {}).get("side")} for r in read_csv(m["files"][0][0])}
    if not paper:
        return "grey", [], None
    since = min(paper)
    # mamba.csv replays the MAMBA rules on every weekday (tracking), so keep only the days this script trades
    log = [r for r in read_csv("paper-trading/mamba.csv") if r["market"] == key and r["day"] >= since
           and datetime.strptime(r["day"], "%Y-%m-%d").weekday() in WINDOWS[key]["days"]]
    fills = read_csv(f"paper-trading/{'select50k' if key == 'nasdaq' else 'gold'}-fills.csv")
    dup = {r["day"] for r in fills if "same second" in (r.get("note") or "") and r["day"] >= since}
    logd = {}  # two trades in one night: compare the one on the paper trade's side, with the night's total
    for r in log:
        same = [x for x in log if x["day"] == r["day"]]
        pt = paper.get(r["day"])
        pick = next((x for x in same if pt and x["direction"] == pt["side"]), same[-1])
        logd[r["day"]] = dict(pick, net=sum(float(x["net"]) for x in same))
    rows = []
    for day in sorted(set(logd) | set(paper))[-6:][::-1]:
        lg, pt = logd.get(day), paper.get(day)
        if day in dup:
            rows.append((day, "red", "several exit alerts in the same second: check TradersPost for an extra position"))
        elif lg and pt and pt["side"] and lg["direction"] != pt["side"]:
            rows.append((day, "red", f"script went {lg['direction']} but the paper trade was {pt['side']}"))
        elif lg and pt:
            rows.append((day, "green", f"matched ({lg['direction']}) · script log {money(float(lg['net']))} · "
                                       f"paper {money(pt['net'])}"))
        elif lg and (sr := next((t for t in ts if t["day"] == day and t["kind"].startswith("TV ")), None)):
            rows.append((day, "amber", f"no paper trade: TradersPost was off. {'TradingView' if sr['kind'] == 'TV result' else sr['kind']} result "
                                       f"({sr['side']}) {money(sr['net'])}, {'not counted' if sr['kind'] in SCRIPT_KINDS else 'counted in the balance'}"))
        elif lg:
            rows.append((day, "amber", f"script traded ({lg['direction']} at {lg['entry_time']}, estimate "
                                       f"{money(float(lg['net']))}); real paper fills not copied yet (the Mac fill "
                                       f"check does this, or ask Claude to 'check {m['name'].lower()}')."))
        else:
            rows.append((day, "amber", "paper trade with no script log for that day"))
    lights = [r[1] for r in rows]
    overall = "red" if "red" in lights else "amber" if "amber" in lights else "green"
    return overall, rows, (log[-1] if log else None)


LIGHT = {"green": "#1a7f37", "amber": "#d97706", "red": "#cf222e", "grey": "#9ca3af"}


def safety_html(m, ts, bal, peak, floor, now):
    key = m["key"]
    room = bal - floor
    col = LIGHT["green"] if room >= 1000 else LIGHT["amber"] if room >= 500 else LIGHT["red"]
    fill = max(0, min(1, room / DRAWDOWN)) * 100
    lock = ("The floor sits $2,000 under the best end-of-day balance and rises with every new high. During the "
            "evaluation it never locks (the $50,100 lock only applies once funded).")
    gauge = (f'<div class="gtop"><b style="color:{col}">{money(room, False)}</b> above the floor of '
             f'{money(floor, False)}</div><div class="gbar"><b style="width:{fill:.0f}%;background:{col}"></b></div>'
             f'<div class="gfine"><span>floor</span><span>{money(DRAWDOWN, False)} = full room</span></div>'
             f'<p class="fine">{lock} Green = over $1,000 of room, amber = $500-1,000, red = under $500 (one bad '
             f'trade could end the account).</p>')

    wins = next_windows(key, now)
    cd = ""
    if wins:
        s, e = wins[0]
        news = window_news(s, e, now)
        warn = "".join(f'<li class="{"hi" if ev["impact"] == "High" else ""}"><b>{esc(ev["time"])}</b> {esc(ev["title"])}'
                       f'{" (before the open)" if ev["dt"] < s else " (inside the window)"}</li>' for ev in news)
        cd = (f'<div class="cd" data-s="{s.isoformat()}" data-e="{e.isoformat()}"><div class="cdt">…</div>'
              f'<div class="cdw">Next window: {s:%a %b %-d, %-I:%M %p} · {esc(WINDOWS[key]["label"])}</div></div>'
              + (f'<div class="nwarn"><div>⚠️ News near this window</div><ul>{warn}</ul></div>' if news else
                 '<div class="fine">No big US news releases near the next window.</div>'
                 if s.date() <= now.date() + timedelta(days=(5 - now.weekday()) % 7) else
                 '<div class="fine">Next week\'s news calendar comes out over the weekend; this updates when it does.</div>'))
        STATE.setdefault("trading", {}).setdefault(key, {})["window_news"] = [
            [s.strftime("%Y-%m-%d"), s.strftime("%-I:%M %p"), ev["time"], ev["title"], ev["impact"]] for ev in news]

    overall, rows, last = signal_check(m, ts)
    srows = "".join(f'<div class="sr"><i class="lt" style="background:{LIGHT[c]}"></i><span class="sd">{d[5:]}</span>'
                    f'<span>{esc(msg)}</span></div>' for d, c, msg in rows)
    last_txt = f"Last expected signal: {last['day']} {last['entry_time']} NY ({last['direction']})." if last else ""
    word = {"green": "All signals matched", "amber": "Something to check", "red": "Problem found",
            "grey": "No paper trades yet"}[overall]
    STATE.setdefault("trading", {}).setdefault(key, {}).update(
        paper=[[t["day"], t["net"]] for t in ts if t["kind"] in ACCOUNT_KINDS], room=room,
        amber=[d for d, c, _ in rows if c == "amber"], red=[d for d, c, _ in rows if c == "red"])

    alerts = "" if m.get("tracker") else f"""<h3 class="sh"><i class="lt big" style="background:{LIGHT[overall]}"></i>Alert health · {word}</h3>
{srows or '<div class="fine">No signals yet.</div>'}
<p class="fine">{last_txt} Compares the MAMBA replay log (mamba.csv, rebuilt from Yahoo prices) with the TradersPost
paper records and fills, on the script's trading days only ({esc(WINDOWS[key]["label"])}).
Green = the paper account took the same trade. Amber = the script traded but the paper fills aren't recorded yet
(the log and paper results can differ a little; the paper fills are the real ones). Red = something went wrong, like
the Dec 16 duplicate exit alerts.</p>"""
    return f"""<section class="card safety"><h2>Safety check</h2>
<div class="sgrid">
<div><h3>Drawdown room left</h3>{gauge}</div>
<div><h3>Trade window</h3>{cd or '<div class="fine">No window scheduled.</div>'}</div>
</div>
{alerts}</section>"""


SAFETY_CSS = """
.went td { border-bottom: 1px solid #eceae6; padding-top: 0; font-size: 11.5px; color: #55534f; }
.safety h3 { margin: 0 0 8px; font-size: 13px; font-weight: 700; display: flex; align-items: center; gap: 7px; }
.safety .sh { margin-top: 14px; }
.sgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 16px; }
.gtop { font-size: 13px; margin-bottom: 6px; } .gtop b { font-size: 22px; font-variant-numeric: tabular-nums; }
.gbar { height: 12px; background: #eeebe5; border-radius: 999px; overflow: hidden; }
.gbar b { display: block; height: 100%; border-radius: 999px; }
.gfine { display: flex; justify-content: space-between; font-size: 10.5px; color: #8a8782; margin-top: 3px; }
.cd { background: #f7f6f3; border-radius: 12px; padding: 10px 12px; }
.cd.live { background: #ecf8ef; }
.cdt { font-size: 20px; font-weight: 700; font-variant-numeric: tabular-nums; }
.cd.live .cdt { color: #1a7f37; }
.cdw { font-size: 11.5px; color: #8a8782; margin-top: 2px; }
.nwarn { background: #fff4e5; border-radius: 12px; padding: 8px 12px; margin-top: 8px; font-size: 12.5px; }
.nwarn > div { font-weight: 700; }
.nwarn ul { margin: 4px 0 0; padding-left: 18px; } .nwarn li.hi b { color: #cf222e; }
.sr { display: flex; gap: 8px; align-items: flex-start; padding: 6px 0; border-top: 1px solid #f1efea; font-size: 12.5px; }
.sr:first-of-type { border-top: 0; }
.sd { font-weight: 700; min-width: 40px; font-variant-numeric: tabular-nums; }
.lt { width: 10px; height: 10px; border-radius: 50%; flex: none; margin-top: 4px; display: inline-block; }
.lt.big { width: 12px; height: 12px; margin-top: 0; }
"""

COUNTDOWN_JS = """<script>
(() => {
  const fmt = ms => { const m = Math.floor(ms / 60000), d = Math.floor(m / 1440), h = Math.floor(m % 1440 / 60);
    if (d) return d + 'd ' + h + 'h ' + (m % 60) + 'm';
    if (h) return h + 'h ' + (m % 60) + 'm';
    return (m % 60) + 'm ' + String(Math.floor(ms / 1000) % 60).padStart(2, '0') + 's'; };
  const tick = () => document.querySelectorAll('.cd').forEach(el => {
    const s = new Date(el.dataset.s), e = new Date(el.dataset.e), n = new Date();
    const live = n >= s && n < e;
    el.classList.toggle('live', live);
    el.querySelector('.cdt').textContent = n < s ? 'Opens in ' + fmt(s - n) : live ? 'OPEN · ' + fmt(e - n) + ' left' : 'Closed';
  });
  tick(); setInterval(tick, 1000);
})();
</script>"""


# ---- Brief: since you last looked, watchlist, market hours, reading view

def watch_universe():
    """Everything the watchlist can show: markets, sectors, big US stocks, and the top 100 coins."""
    u = {}
    for s, n in MARKETS + CRYPTO + SECTORS + [(b, b.replace("-B", "")) for b in BIG_STOCKS]:
        q = q_or_none(s)
        if q:
            u["s:" + s] = {"n": n, "s": s.replace("^", "").replace("=F", "").replace("-USD", ""), "u": chart_url(s, n),
                           "p": round(q["price"], 4), "c": round(q["change"], 2), "k": [round(x, 4) for x in q["closes"][-22:]]}
    try:
        coins = cg("coins/markets?vs_currency=usd&order=market_cap_desc&per_page=100&page=1&sparkline=true"
                   "&price_change_percentage=1h,24h,7d,30d")
    except Exception:
        coins = []
    for c in real_coins(coins):
        sp = (c.get("sparkline_in_7d") or {}).get("price") or []
        u["c:" + c["symbol"].upper()] = {"n": c["name"], "s": c["symbol"].upper(), "p": c["current_price"], "u": coin_url(c["name"]),
                                         "c": round(pct(c, "24h"), 2), "k": [round(x, 6) for x in sp[::8]]}
    return u


def brief_snapshot():
    snap = {"t": datetime.now(NY).isoformat(), "prices": {}}
    for s, n in MARKETS + CRYPTO:
        q = q_or_none(s)
        if q and s not in ("^VIX", "^TNX"):
            snap["prices"][n] = q["price"]
            snap.setdefault("urls", {})[n] = chart_url(s, n)
    snap.update(load_state("snap-trading", {}) or {})
    snap.update(load_state("snap-crypto", {}) or {})
    snap.update(load_state("snap-world", {}) or {})
    return snap


EXCHANGES = [  # name, time zone, open, close, lunch break (or None)
    ("New York", "America/New_York", "09:30", "16:00", None), ("Toronto", "America/Toronto", "09:30", "16:00", None),
    ("London", "Europe/London", "08:00", "16:30", None), ("Frankfurt", "Europe/Berlin", "09:00", "17:30", None),
    ("Paris", "Europe/Paris", "09:00", "17:30", None), ("Mumbai", "Asia/Kolkata", "09:15", "15:30", None),
    ("Shanghai", "Asia/Shanghai", "09:30", "15:00", ("11:30", "13:00")),
    ("Hong Kong", "Asia/Hong_Kong", "09:30", "16:00", ("12:00", "13:00")),
    ("Tokyo", "Asia/Tokyo", "09:00", "15:30", ("11:30", "12:30")), ("Sydney", "Australia/Sydney", "10:00", "16:00", None),
]


def brief_extras():
    """Cards and scripts for the Brief: since-you-looked strip, watchlist, market hours, reading view."""
    snap = brief_snapshot()
    uni = watch_universe()
    since = card("Since you last looked", '<div id="sincebox"><div class="dim">…</div></div>',
                 "What changed since the last time you opened the Brief on this device: big price moves, new paper "
                 "trades, new places in the war news and the crypto mood. It remembers on this device only.",
                 "wide", "since")
    watch = card("Watchlist", '<div class="grid" id="wl"></div><div class="wled"><button class="sw" id="wlbtn">Edit '
                 'watchlist</button><div id="wlpanel" hidden><input id="wlq" placeholder="Search: HYPE, NVDA, Gold…" '
                 'autocomplete="off"><div id="wlres"></div></div></div>',
                 "Your own list of stocks, coins and markets, saved on this device. Tap Edit, search, and tap ☆ to add "
                 "or ★ to remove. Coins show the last 7 days, stocks and markets the last month.", "wide", "watch")
    clock = card("Market hours", '<div id="clockbox"></div>',
                 "Which stock markets are open right now, in their own local hours, with a countdown to the next open "
                 "or close. Nasdaq and gold futures (CME) trade Sunday 6 PM to Friday 5 PM New York time with a 1-hour "
                 "break each day. Crypto never closes. Holidays are not included.", "", "clock")
    ex = [{"n": n, "tz": tz, "o": o, "c": c, "l": l} for n, tz, o, c, l in EXCHANGES]
    js = """<script>
const SNAP = __SNAP__, UNI = __UNI__, EX = __EX__;
const fmtP = p => p >= 1000 ? p.toLocaleString(undefined, {maximumFractionDigits: 0}) : p >= 1 ? p.toFixed(2) : p >= 0.01 ? p.toFixed(4) : p.toPrecision(3);
const spark = (k, up) => { if (!k || k.length < 2) return ''; const lo = Math.min(...k), hi = Math.max(...k), sp = (hi - lo) || 1;
  const pts = k.map((v, i) => (i * 110 / (k.length - 1)).toFixed(1) + ',' + (30 - (v - lo) / sp * 28).toFixed(1)).join(' ');
  return '<svg class="spark" viewBox="0 0 110 32"><polyline points="' + pts + '" fill="none" stroke="' + (up ? '#4ade80' : '#f87171') + '" stroke-width="1.6"/></svg>'; };
const badgeH = c => '<span class="badge ' + (c >= 0 ? 'up' : 'down') + '">' + (c >= 0 ? '▲' : '▼') + ' ' + Math.abs(c).toFixed(2) + '%</span>';
// ---- since you last looked (every item opens where its news is)
const goTo = (p, id) => { if (window.parent !== window && parent.myosGo) parent.myosGo(p, id); else location.href = p + '.html#' + id; };
(() => {
  const box = document.getElementById('sincebox');
  let seen = null; try { seen = JSON.parse(localStorage.getItem('myos-seen') || 'null'); } catch (e) {}
  const base = seen ? (seen.cur && seen.cur.t === SNAP.t ? seen.before : seen.cur) : null;
  if (!base) { box.innerHTML = '<div class="dim">First look on this device. From next time, this shows what changed since you last looked.</div>'; }
  else {
    const out = [];
    const when = new Date(base.t);
    Object.keys(SNAP.prices).map(k => [k, base.prices && base.prices[k] ? (SNAP.prices[k] / base.prices[k] - 1) * 100 : null])
      .filter(([, c]) => c !== null && Math.abs(c) >= 0.3).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 6)
      .forEach(([k, c]) => out.push('<a class="sc" href="' + ((SNAP.urls || {})[k] || '#') + '">' + k + ' ' + badgeH(c) + ' ›</a>'));
    ['nasdaq', 'gold'].forEach(m => { const a = (SNAP.trades || {})[m], b = (base.trades || {})[m];
      if (a && (!b || a.n > b.n)) out.push('<button class="sc" data-go="trading|m-' + m + '">New ' + (m === 'nasdaq' ? 'Nasdaq' : 'gold') + ' paper trade: <b class="' + (a.last[1] >= 0 ? 'up' : 'down') + '">' + (a.last[1] >= 0 ? '+' : '−') + '$' + Math.abs(a.last[1]).toLocaleString() + '</b> ›</button>'); });
    (SNAP.hot || []).filter(h => !(base.hot || []).includes(h)).forEach(h => out.push('<button class="sc" data-go="world|war-' + h.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') + '">🔴 New in war news: ' + h + ' ›</button>'));
    if (SNAP.fng != null && base.fng != null && SNAP.fng !== base.fng) out.push('<button class="sc" data-go="crypto|c-mood">Crypto mood ' + base.fng + ' → <b>' + SNAP.fng + '</b> ›</button>');
    box.innerHTML = '<div class="fine">Since ' + when.toLocaleString(undefined, {weekday: 'short', hour: 'numeric', minute: '2-digit'}) + '</div>' +
      (out.length ? '<div class="scs">' + out.join('') + '</div>' : '<div class="dim">Nothing big changed.</div>');
    box.onclick = e => { const b = e.target.closest('[data-go]'); if (!b) return; const [p, id] = b.dataset.go.split('|'); goTo(p, id); };
  }
  setTimeout(() => { try { localStorage.setItem('myos-seen', JSON.stringify({cur: SNAP, before: base})); } catch (e) {} }, 8000);
})();
// ---- watchlist
(() => {
  const KEY = 'myos-watch', DEF = ['c:HYPE', 's:NVDA', 'c:BTC', 's:NQ=F', 's:GC=F'];
  let list; try { list = JSON.parse(localStorage.getItem(KEY) || 'null') || DEF; } catch (e) { list = DEF; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) {} };
  const wl = document.getElementById('wl'), res = document.getElementById('wlres'), q = document.getElementById('wlq');
  const draw = () => {
    wl.innerHTML = list.filter(k => UNI[k]).map(k => { const u = UNI[k];
      return '<a class="tile" href="' + (u.u || '#') + '"><div class="trow"><div class="tname">' + u.n + (u.s !== u.n ? ' <i class="dim">' + u.s + '</i>' : '') + '</div>' + badgeH(u.c) + '</div><div class="tprice">' + fmtP(u.p) + '</div>' + spark(u.k, u.c >= 0) + '</a>'; }).join('')
      || '<div class="dim">Your watchlist is empty. Tap Edit to add something.</div>';
  };
  const search = () => {
    const t = q.value.trim().toLowerCase();
    const keys = Object.keys(UNI).filter(k => !t || UNI[k].n.toLowerCase().includes(t) || UNI[k].s.toLowerCase().includes(t)).slice(0, 30);
    res.innerHTML = keys.map(k => '<button class="wr" data-k="' + k + '">' + (list.includes(k) ? '★' : '☆') + ' ' + UNI[k].n + ' <i>' + UNI[k].s + (k[0] === 'c' ? ' · coin' : '') + '</i></button>').join('');
  };
  document.getElementById('wlbtn').onclick = () => { const p = document.getElementById('wlpanel'); p.hidden = !p.hidden; if (!p.hidden) { search(); q.focus(); } };
  q.oninput = search;
  res.onclick = e => { const b = e.target.closest('.wr'); if (!b) return; const k = b.dataset.k;
    list = list.includes(k) ? list.filter(x => x !== k) : list.concat([k]); save(); draw(); search(); };
  draw();
})();
// ---- market hours
(() => {
  const box = document.getElementById('clockbox');
  const mins = s => { const [h, m] = s.split(':').map(Number); return h * 60 + m; };
  const local = (tz, d) => { const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', {timeZone: tz, weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}).formatToParts(d).map(x => [x.type, x.value]));
    return {wd: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), m: +p.hour * 60 + +p.minute, hm: p.hour + ':' + p.minute}; };
  const openStock = (x, wd, m) => wd >= 1 && wd <= 5 && m >= mins(x.o) && m < mins(x.c) && !(x.l && m >= mins(x.l[0]) && m < mins(x.l[1]));
  const openCME = (wd, m) => !(wd === 6 || (wd === 0 && m < 1080) || (wd === 5 && m >= 1020) || (wd >= 1 && wd <= 4 && m >= 1020 && m < 1080));
  const left = (isOpen, tz) => { const now = Date.now(), st = isOpen(local(tz, new Date(now)));
    for (let i = 1; i <= 6000; i++) { const l = local(tz, new Date(now + i * 60000)); if (isOpen(l) !== st) { const h = Math.floor(i / 60), mm = i % 60;
      return (h >= 24 ? Math.floor(h / 24) + 'd ' + (h % 24) + 'h' : h ? h + 'h ' + mm + 'm' : mm + 'm'); } } return ''; };
  const draw = () => {
    const rows = EX.map(x => ({n: x.n, tz: x.tz, f: l => openStock(x, l.wd, l.m)}));
    rows.unshift({n: 'Nasdaq + gold futures', tz: 'America/New_York', f: l => openCME(l.wd, l.m)});
    box.innerHTML = rows.map(r => { const l = local(r.tz, new Date()), o = r.f(l);
      return '<div class="mh"><i class="dot ' + (o ? 'up' : '') + '"' + (o ? '' : ' style="background:rgba(255,255,255,.2)"') + '></i><span class="mhn">' + r.n + '</span><span class="mht">' + l.hm + '</span><span class="mhs ' + (o ? 'up' : 'dim') + '">' + (o ? 'Open · closes in ' : 'Opens in ') + left(r.f, r.tz) + '</span></div>'; }).join('')
      + '<div class="mh"><i class="dot up"></i><span class="mhn">Crypto</span><span class="mht">24/7</span><span class="mhs up">Always open</span></div>';
  };
  draw(); setInterval(draw, 30000);
})();
// ---- reading view
(() => {
  const b = document.getElementById('readbtn');
  const set = on => { document.body.classList.toggle('reading', on); b.textContent = on ? 'Back to dashboard' : 'Aa Reading view';
    try { localStorage.setItem('myos-reading', on ? '1' : ''); } catch (e) {} };
  b.onclick = () => { const on = !document.body.classList.contains('reading'); set(on); if (on) document.getElementById('news').scrollIntoView(); else scrollTo(0, 0); };
  try { if (localStorage.getItem('myos-reading')) set(true); } catch (e) {}
})();
</script>"""
    safe = lambda o: json.dumps(o).replace("</", "<\\/")
    js = js.replace("__SNAP__", safe(snap)).replace("__UNI__", safe(uni)).replace("__EX__", safe(ex))
    return since, watch, clock, js


BRIEF_MORE_CSS = """
.scs { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.sc { background: rgba(0,0,0,.25); border: 1px solid rgba(255,255,255,.08); border-radius: 999px; padding: 4px 10px; font-size: 12.5px;
  color: inherit; font-family: inherit; text-decoration: none; cursor: pointer; display: inline-block; }
.sc:hover, .sc:active { background: rgba(249,184,98,.18); border-color: rgba(249,184,98,.45); }
.sc .badge { margin-left: 4px; }
.wled { margin-top: 10px; }
#wlq { width: 100%; margin: 8px 0 6px; padding: 9px 12px; border-radius: 10px; border: 1px solid rgba(255,255,255,.18);
       background: rgba(0,0,0,.3); color: #fff; font: 14px -apple-system, sans-serif; }
#wlres { display: flex; flex-wrap: wrap; gap: 5px; max-height: 220px; overflow: auto; }
.wr { border: 1px solid rgba(255,255,255,.14); background: rgba(255,255,255,.05); color: #fff; border-radius: 999px;
      padding: 5px 10px; font: 12.5px -apple-system, sans-serif; cursor: pointer; }
.wr i { font-style: normal; color: rgba(255,255,255,.45); }
.tname i.dim { font-style: normal; font-size: 11px; }
.mh { display: flex; align-items: center; gap: 8px; padding: 5px 0; border-top: 1px solid rgba(255,255,255,.07); font-size: 12.5px; }
.mh:first-child { border-top: 0; }
.mhn { flex: 1; } .mht { color: rgba(255,255,255,.5); font-variant-numeric: tabular-nums; width: 42px; }
.mhs { width: 150px; text-align: right; font-size: 12px; }
#readbtn { margin-left: auto; }
body.reading .dash, body.reading .chips { display: none; }
body.reading .cols { display: block; max-width: 680px; margin: 0 auto; }
body.reading .cols .card { background: rgba(10,8,6,.72); margin-bottom: 14px; }
body.reading .cols * { font-family: Georgia, 'Times New Roman', serif; }
body.reading .cols p, body.reading .cols .ntitle, body.reading .cols li { font-size: 16.5px; line-height: 1.6; }
"""


# ---- World: follow places, war history slider

FOLLOW_JS = """<script>
(() => {
  const KEY = 'myos-follow';
  let fol; try { fol = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { fol = {}; }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(fol)); } catch (e) {} };
  const box = document.getElementById('folbox'), card = document.getElementById('w-follow');
  window.folMark = () => document.querySelectorAll('.fol').forEach(b => { const on = !!fol[b.dataset.f];
    b.textContent = b.closest('#pop') ? (on ? '★ Following' : '☆ Follow') : (on ? '★' : '☆'); b.classList.toggle('on', on); });
  const draw = () => {
    window.folMark();
    const ids = Object.keys(fol);
    box.innerHTML = ids.length ? '' : '<div class="dim">Tap ☆ next to any country or state below (or in its popup) to keep it here.</div>';
    ids.forEach(id => { const d = document.getElementById(id);
      if (d) { const c = d.cloneNode(true); c.removeAttribute('id'); c.open = false; box.appendChild(c);
        d.parentNode.insertBefore(d, d.parentNode.firstChild); }
      else box.insertAdjacentHTML('beforeend', '<div class="hot dimrow"><i class="dot" style="background:rgba(255,255,255,.25)"></i> ' + fol[id] + ' <span class="dim">· no stories right now</span></div>'); });
    draw.done = true;
  };
  document.addEventListener('click', e => { const b = e.target.closest('.fol'); if (!b) return;
    e.preventDefault(); e.stopPropagation();
    if (fol[b.dataset.f]) delete fol[b.dataset.f]; else fol[b.dataset.f] = b.dataset.n;
    save(); draw(); }, true);
  draw();
})();
document.querySelectorAll('.hist').forEach(r => r.oninput = () => {
  const i = +r.max - +r.value, map = r.closest('.card').querySelector('svg.map');
  map.querySelectorAll('.lyr').forEach(g => g.setAttribute('display', +g.dataset.i === i ? 'inline' : 'none'));
  r.closest('.card').querySelector('.histl').textContent = r.dataset['l' + i];
});
</script>"""

FOLLOW_CSS = """
.fol { all: unset; cursor: pointer; color: rgba(255,255,255,.45); font-size: 15px; padding: 0 4px; }
.fol.on { color: #f9b862; }
#pop .fol { display: inline-block; margin-top: 6px; font: 600 12px -apple-system, sans-serif; color: #f9b862; }
.dimrow { font-size: 13px; padding: 7px 0; }
.histrow { display: flex; align-items: center; gap: 10px; margin: 2px 0 8px; font-size: 12px; color: rgba(255,255,255,.7); }
.hist { flex: 1; accent-color: #f9b862; }
.histl { min-width: 74px; text-align: right; font-weight: 600; color: #fff; }
"""


def war_history(now, today_hits, color_of):
    """Country story counts for the last 7 days. Past days come from saved history or, the first time,
    from Google News searches limited to that day."""
    hist = load_state("war-history", {}) or {}
    hist[now.strftime("%Y-%m-%d")] = {n: [len(v), color_of(v)] for n, v in today_hits.items()}
    for i in range(1, 7):
        d = (now - timedelta(days=i)).date()
        if d.isoformat() in hist:
            continue
        a, b = d.isoformat(), (d + timedelta(days=1)).isoformat()
        items = dedupe(gnews(f'airstrike OR shelling OR "drone strike" OR offensive OR frontline after:{a} before:{b}', count=60)
                       + gnews(f"war OR ceasefire OR troops OR missile OR militants after:{a} before:{b}", count=60))
        hits = by_country(items, skip=("United States", "European Union"))
        hist[d.isoformat()] = {n: [len(v), color_of(v)] for n, v in hits.items()}
    keep = sorted(hist)[-14:]
    hist = {k: hist[k] for k in keep}
    save_state("war-history", hist)
    return hist


# ====================================================================== WEEK REVIEW, OPTIONS, VOLATILITY, ODDS, DISASTERS, CONGRESS

def week_bounds(now):
    """Monday..Sunday of the current New York week."""
    mon = (now - timedelta(days=now.weekday())).date()
    return mon, mon + timedelta(days=6)


def backtest_per_session():
    """Average result per trading session in each script's backtest."""
    out = {}
    d0, d1 = datetime(2026, 10, 19).date(), datetime(2026, 12, 11).date()
    n, d = 0, d0
    while d <= d1:
        if d.weekday() < 4 and d != datetime(2026, 11, 26).date():   # Mon-Thu, no Thanksgiving
            n += 1
        d += timedelta(days=1)
    out["nasdaq"] = (8497.50 / n, "TradingView backtest Oct 19-Dec 11")
    p = REPO / "paper-trading" / "gold-backtest-days.json"
    if p.exists():
        g = json.loads(p.read_text())
        vals = list(g.get("days", {}).values())
        if vals:
            out["gold"] = (sum(vals) / len(vals), "Python backtest Oct 18-Dec 15")
    return out


def pair_curve_svg(series, w=900, h=260):
    """Both paper balances on one chart: series = [(name, colour, [(day, balance)])]."""
    days = sorted({d for _, _, pts in series for d, _ in pts})
    if not days:
        return '<p class="note">No paper trades yet.</p>'
    days = ["start"] + days
    vals = [START_BALANCE] + [b for _, _, pts in series for _, b in pts]
    lo, hi = min(vals) - 200, max(vals) + 200
    x = lambda i: 100 + i * (w - 130) / max(len(days) - 1, 1)
    y = lambda v: 40 + (h - 80) * (1 - (v - lo) / (hi - lo))
    grid = "".join(f'<line x1="100" x2="{w - 30}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#eeebe5"/>'
                   f'<text x="92" y="{y(v) + 7:.1f}" font-size="20" fill="#8a8782" text-anchor="end">${v / 1000:,.1f}K</text>'
                   for v in [lo + (hi - lo) * k / 4 for k in range(5)])
    labels = "".join(f'<text x="{x(i):.1f}" y="{h - 14}" font-size="22" fill="#8a8782" text-anchor="middle">'
                     f'{d if d == "start" else d[5:]}</text>' for i, d in enumerate(days))
    lines = ""
    for name, col, pts in series:
        bal = {d: b for d, b in pts}
        run, coords = START_BALANCE, []
        for i, d in enumerate(days):
            run = bal.get(d, run)
            coords.append(f"{x(i):.1f},{y(run):.1f}")
        lines += (f'<polyline points="{" ".join(coords)}" fill="none" stroke="{col}" stroke-width="3"/>'
                  + "".join(f'<circle cx="{c.split(",")[0]}" cy="{c.split(",")[1]}" r="4" fill="{col}"/>' for c in coords))
    legend = "".join(f'<rect x="{70 + k * 260}" y="0" width="20" height="20" rx="4" fill="{col}"/>'
                     f'<text x="{98 + k * 260}" y="17" font-size="22" fill="#1b1a18">{esc(n)}</text>'
                     for k, (n, col, _) in enumerate(series))
    return f'<svg viewBox="0 0 {w} {h}">{grid}{labels}{lines}{legend}</svg>'


def week_html(now):
    """Third trading view: both scripts side by side + this week's review."""
    mon, sun = week_bounds(now)
    cols, series, stats = [], [], {}
    for key, m in TRADE_MARKETS.items():
        ts = trades(m)
        paper = [t for t in ts if t["kind"] in ACCOUNT_KINDS]
        run, pts = START_BALANCE, []
        for t in paper:
            run += t["net"]
            pts.append((t["day"], run))
        series.append((m["name"] + " paper", "#2563eb" if key == "nasdaq" else "#d97706", pts))
        wins, losses = [t["net"] for t in paper if t["net"] > 0], [t["net"] for t in paper if t["net"] < 0]
        stats[key] = [len(paper), money(sum(t["net"] for t in paper)),
                      f"{len(wins) / len(paper) * 100:.0f}%" if paper else "—",
                      money(sum(wins) / len(wins)) if wins else "—", money(sum(losses) / len(losses)) if losses else "—",
                      money(max(t["net"] for t in paper)) if paper else "—", money(min(t["net"] for t in paper)) if paper else "—",
                      money(STATE.get("trading", {}).get(key, {}).get("room", 0), False)]
        cols.append(m["name"])
    names = ["Paper trades", "Net result", "Win rate", "Average win", "Average loss", "Best day", "Worst day",
             "Room to floor"]
    table = ('<table><tr><th></th>' + "".join(f"<th>{esc(c)}</th>" for c in cols) + "</tr>"
             + "".join(f"<tr><td>{n}</td>" + "".join(f"<td>{esc(stats[k][i])}</td>" for k in TRADE_MARKETS) + "</tr>"
                       for i, n in enumerate(names)) + "</table>")

    # ---- this week's review
    rows = ""
    for key, m in TRADE_MARKETS.items():
        for t in trades(m):
            if t["kind"] in ACCOUNT_KINDS + ("Estimate",) + SCRIPT_KINDS and mon.isoformat() <= t["day"] <= sun.isoformat():
                rows += (f'<tr><td>{t["day"][5:]}</td><td>{esc(m["name"])}</td><td>{esc(t["side"] or "")}</td>'
                         f'<td class="{"good" if t["net"] >= 0 else "bad"}">{money(t["net"])}'
                         f'{" (estimate)" if t["kind"] == "Estimate" else " (TradingView estimate)" if t["kind"] == "TV estimate" else " (TV replay, not counted)" if t["kind"] in SCRIPT_KINDS else ""}</td></tr>')
    trades_tbl = (f'<table><tr><th>Day</th><th>Script</th><th>Side</th><th>Paper result</th></tr>{rows}</table>'
                  if rows else '<p class="note">No paper trades yet this week.</p>')
    bt = backtest_per_session()
    log = read_csv("paper-trading/mamba.csv")
    vs = ""
    for key, m in TRADE_MARKETS.items():
        days = [r for r in log if r["market"] == key and mon.isoformat() <= r["day"] <= sun.isoformat()
                and datetime.strptime(r["day"], "%Y-%m-%d").weekday() in WINDOWS[key]["days"]]
        if key in bt:
            n = sum(1 for i in range(7) if (mon + timedelta(days=i)).weekday() in WINDOWS[key]["days"]
                    and mon + timedelta(days=i) <= now.date())
            got = sum(float(r["net"]) for r in days)
            exp = bt[key][0] * n
            vs += (f'<tr><td>{esc(m["name"])}</td><td>{len(days)} of {n}</td><td class="{"good" if got >= 0 else "bad"}">'
                   f'{money(got)}</td><td>{money(exp)}</td><td class="{"good" if got >= exp else "bad"}">{money(got - exp)}</td></tr>')
    vs_tbl = (f'<table><tr><th>Script</th><th>Trades / sessions</th><th>Replay result</th><th>Backtest pace</th>'
              f'<th>Difference</th></tr>{vs}</table>')
    prefetch([s for s, _ in MARKETS + CRYPTO])
    moves = []
    for s, n in MARKETS + CRYPTO:
        q = q_or_none(s)
        if q and len(q["closes"]) > 6 and s not in ("^VIX", "^TNX"):
            moves.append((n, (q["closes"][-1] / q["closes"][-6] - 1) * 100))
    moves.sort(key=lambda kv: -abs(kv[1]))
    mv = "".join(f'<span class="mvp {"good" if c >= 0 else "bad"}">{esc(n)} {c:+.1f}%</span>' for n, c in moves[:8])
    hist = load_state("war-history", {}) or {}
    tot = {}
    for d, v in hist.items():
        if mon.isoformat() <= d <= sun.isoformat():
            for n, (c, _) in v.items():
                tot[n] = tot.get(n, 0) + c
    war = ", ".join(f"{n} ({c})" for n, c in sorted(tot.items(), key=lambda kv: -kv[1])[:6]) or "no data yet"
    fng = (load_state("snap-crypto", {}) or {}).get("fng")
    review = f"""<section class="card"><h2>Week of {mon:%b %-d} - {sun:%b %-d}</h2>
<h3 class="wh">Paper trades</h3>{trades_tbl}
<h3 class="wh">Scripts vs their backtest</h3>{vs_tbl}
<p class="fine">Replay = the MAMBA rules re-run on Yahoo prices (mamba.csv), on each script's own days. Backtest pace =
the backtest's average per session ({esc(bt.get("nasdaq", (0, ""))[1])}; gold: {esc(bt.get("gold", (0, ""))[1])}) times the
sessions so far this week. Behind pace for a week is normal; behind for several weeks means the edge may be fading.</p>
<h3 class="wh">Biggest moves (last 5 sessions)</h3><div class="mvs">{mv}</div>
<h3 class="wh">World this week</h3><p class="note">Most war coverage: {esc(war)}.
{f"Crypto mood now: {fng} of 100." if fng is not None else ""}</p></section>"""
    return f"""<div class="mkt" id="m-week">
<header><div><div class="kicker">BOTH SCRIPTS · WEEKLY REVIEW</div><h1>Nasdaq vs Gold</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<section class="card"><h2>Paper balances</h2><div class="chart">{pair_curve_svg(series)}</div>{table}
<p class="fine">Both TradersPost paper accounts started at $50,000 on Dec 17. Each has its own drawdown floor.</p></section>
{review}
</div>"""


OPTION_ACCOUNTS = [("wheel", "Wheel"), ("wheel-ryan", "Ryan-style wheel"), ("condor", "Iron condor")]


def options_html(now):
    parts = ""
    for folder, short in OPTION_ACCOUNTS:
        p = REPO / "paper-trading" / folder / "summary.md"
        if not p.exists():
            continue
        txt = p.read_text()
        title = (re.search(r"^# (.+)$", txt, re.M) or [None, short])[1]
        upd = (re.search(r"Updated ([0-9-]+ [0-9:]+)", txt) or [None, ""])[1]
        def row(label):
            mm = re.search(rf"^\| {re.escape(label)}[^|]*\| (.+?) \|$", txt, re.M)
            return re.sub(r"\*\*", "", mm.group(1)) if mm else ""
        val, up, closed = row("Account value"), row("Up / down"), row("Closed")
        good = "bad" if up.strip().startswith("-") else "good"
        chart = inline_svg(f"paper-trading/{folder}/value.svg")
        parts += (f'<section class="card"><h2>{esc(title)}</h2><div class="kpis">'
                  f'<div class="kpi"><div class="klabel">Account value</div><div class="kval">{esc(val)}</div></div>'
                  f'<div class="kpi"><div class="klabel">Up / down</div><div class="kval {good}">{esc(up)}</div></div>'
                  f'<div class="kpi"><div class="klabel">Closed trades</div><div class="kval" style="font-size:15px">'
                  f'{esc(closed)}</div></div></div>'
                  f'{f"<div class=chart>{chart}</div>" if chart else ""}'
                  f'<p class="fine">Updated {esc(upd)} NY · <a href="{REPO_URL}/blob/main/paper-trading/{folder}/journal.md">'
                  f'journal ↗</a></p></section>')
    return f"""<div class="mkt" id="m-options">
<header><div><div class="kicker">OPTIONS · PAPER ACCOUNTS</div><h1>Wheel and condors</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
{attention_html(now)}
{parts or '<section class="card"><p class="note">No options accounts found.</p></section>'}
</div>"""


WEEK_CSS = """
.wh { margin: 14px 0 6px; font-size: 13px; }
.mvs { display: flex; flex-wrap: wrap; gap: 6px; }
.mvp { background: #f4f2ee; border-radius: 999px; padding: 4px 10px; font-size: 12px; font-weight: 600; }
.seg { flex-wrap: wrap; width: auto; max-width: max-content; }
.seg button { padding: 6px 12px; }
"""


# ---- Trading > Options: what needs attention

CLOSE_CALL = 0.3    # "close" = less room to the strike than this share of a normal swing by expiry


def swing_pct(q, dte):
    """A normal swing (one standard deviation, in %) between now and expiry, from the last 2 months of closes."""
    c = (q or {}).get("closes") or []
    r = [math.log(b / a) for a, b in zip(c, c[1:]) if a and b]
    if len(r) < 10:
        return None
    m = sum(r) / len(r)
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))
    return sd * math.sqrt(max(dte, 1) * 252 / 365) * 100


def attention_rows(now):
    """Every open option position in the three paper accounts, checked against that account's own exit rules
    (agents/wheel_rules.py and agents/condor_trader.py). Level 2 = act or watch now, 1 = getting close, 0 = fine."""
    # (share of the credit to keep before closing, days left when the bot closes, stop as a multiple of the credit)
    rules = {"wheel": (0.50, 21, None), "wheel-ryan": (0.80, None, None), "condor": (0.50, 14, 2.0)}
    states = {}
    for folder, _ in OPTION_ACCOUNTS:
        try:
            states[folder] = json.loads((REPO / "paper-trading" / folder / "state.json").read_text())
        except Exception:
            pass
    prefetch({s for st in states.values() for s in st.get("positions", {})})
    rows = []
    for folder, short in OPTION_ACCOUNTS:
        st = states.get(folder) or {}
        tp, exit_dte, stop = rules[folder]
        asof = (st.get("history") or [{}])[-1].get("date", "")
        for sym, p in st.get("positions", {}).items():
            q = q_or_none(sym)
            price = q["price"] if q else None
            flags, strikes = [], []          # flags: (level, text)
            opt = p if folder == "condor" else p.get("opt")
            shares = 0 if folder == "condor" else p.get("shares", 0)
            if folder == "condor":
                what = f'${p["long_put"]:g}/{p["short_put"]:g} puts + ${p["short_call"]:g}/{p["long_call"]:g} calls'
                strikes = [("put", p["short_put"]), ("call", p["short_call"])]
            elif opt:
                what = f'{opt.get("qty", 1)} {opt["kind"]} ${opt["K"]:g}' + (f' + {shares} shares' if shares else "")
                strikes = [(opt["kind"], opt["K"])]
            else:
                what = f"{shares} shares, no call sold"
                flags.append((1, "No call sold on these shares, so they earn nothing extra right now."))
            dte = kept = room = swing = None
            if opt:
                dte = (datetime.strptime(opt["exp"], "%Y-%m-%d").date() - now.date()).days
                if opt.get("credit") and opt.get("mark") is not None:
                    kept = (opt["credit"] - opt["mark"]) / opt["credit"]
                swing = swing_pct(q, dte)
                if price:
                    side, K = min(strikes, key=lambda x: (price - x[1]) if x[0] == "put" else (x[1] - price))
                    room = ((price - K) if side == "put" else (K - price)) / price * 100
                    if room < 0 and folder == "condor":
                        flags.append((2, f"Price is past the ${K:g} {side}, outside the profit zone."))
                    elif room < 0 and side == "put":
                        flags.append((2, f"Price is below ${K:g}. If it stays there, you buy 100 shares per contract at ${K:g}."))
                    elif room < 0:
                        flags.append((1, f"Price is above ${K:g}. If it stays there, the shares get sold at ${K:g}."))
                    elif swing and room < swing * CLOSE_CALL:
                        flags.append((1, f"Only {room:.1f}% from the ${K:g} {side}. A normal swing by expiry is about {swing:.0f}%."))
                if dte < 0:
                    flags.append((2, "Expired. The next paper run will settle it."))
                elif exit_dte is not None:
                    left = dte - exit_dte
                    if left <= 0:
                        flags.append((1, f"{dte} days left: at the {exit_dte}-day exit rule, so expect the bot to act."))
                    elif left <= 5:
                        flags.append((1, f"{exit_dte}-day exit rule starts in {left} day{'s' if left != 1 else ''}."))
                elif dte <= 7:
                    flags.append((1, f"Expires in {dte} day{'s' if dte != 1 else ''}."))
                if stop and opt.get("mark") is not None and opt["mark"] >= opt["credit"] * stop:
                    flags.append((2, f"At the stop: closing costs {opt['mark'] / opt['credit']:.1f}x what was collected."))
                elif stop and opt.get("mark") is not None and opt["mark"] >= opt["credit"] * stop * 0.75:
                    flags.append((1, f"Near the stop: closing costs {opt['mark'] / opt['credit']:.1f}x what was collected (stop is {stop:g}x)."))
                if kept is not None and kept >= tp:
                    flags.append((1, f"Profit goal reached ({tp:.0%}), so expect the bot to close it."))
                elif kept is not None and kept >= tp * 0.8:
                    flags.append((1, f"Almost at the {tp:.0%} profit goal."))
            if shares and price and p.get("basis"):
                if price < p["basis"]:
                    flags.append((1, f'Shares are {(1 - price / p["basis"]) * 100:.1f}% below break-even (${p["basis"]:.2f} after premiums).'))
            if not q:
                flags.append((1, "No live price right now, so the distance can't be checked."))
            rows.append({"sym": sym, "acct": short, "what": what, "dte": dte, "exp": opt["exp"] if opt else "", "price": price,
                         "room": room, "swing": swing, "kept": kept, "tp": tp, "flags": sorted(flags, key=lambda f: -f[0]),
                         "level": max([f[0] for f in flags] or [0]), "asof": asof})
    return sorted(rows, key=lambda r: (-r["level"], r["dte"] if r["dte"] is not None else 999))


def attention_html(now):
    rows = attention_rows(now)
    if not rows:
        return '<section class="card" id="opt-attn"><h2>What needs attention</h2><p class="note">No open option positions.</p></section>'
    color, word = {2: "#dc2626", 1: "#f59e0b", 0: "#16a34a"}, {2: "Needs attention", 1: "Keep an eye on", 0: "Fine"}
    n = {k: sum(r["level"] == k for r in rows) for k in (2, 1, 0)}
    out = ""
    for r in rows:
        facts = []
        if r["dte"] is not None:
            facts.append(("Days left", str(max(r["dte"], 0)), f'{datetime.strptime(r["exp"], "%Y-%m-%d"):%b %-d}'))
        if r["price"]:
            facts.append(("Price now", f'${r["price"]:,.2f}', ""))
        if r["room"] is not None:
            facts.append(("Room to strike", f'{r["room"]:.1f}%', f'normal swing {r["swing"]:.0f}%' if r["swing"] else ""))
        if r["kept"] is not None:
            facts.append(("Profit so far", f'{r["kept"]:.0%}', f'goal {r["tp"]:.0%} of premium'))
        why = "".join(f"<li>{esc(t)}</li>" for _, t in r["flags"]) or "<li>Nothing to do.</li>"
        out += (f'<div class="oa" style="border-left-color:{color[r["level"]]}"><div class="oah"><b>'
                f'<a href="{esc(chart_url(r["sym"]))}">{esc(r["sym"])}</a></b><span>{esc(r["what"])}</span>'
                f'<i style="color:{color[r["level"]]}">{word[r["level"]]}</i></div><div class="oaa">{esc(r["acct"])}</div>'
                f'<div class="oaf">' + "".join(f'<div><small>{esc(a)}</small><strong>{esc(b)}</strong><small>{esc(c)}</small></div>'
                                              for a, b, c in facts) + f'</div><ul>{why}</ul></div>')
    asof = min((r["asof"] for r in rows if r["asof"]), default="")
    when = f'{datetime.strptime(asof, "%Y-%m-%d"):%b %-d}' if asof else "the last paper run"
    return (f'<section class="card" id="opt-attn"><h2>What needs attention</h2><div class="oas">'
            + "".join(f'<span><i style="background:{color[k]}"></i>{n[k]} {word[k].lower()}</span>' for k in (2, 1, 0))
            + f'</div>{out}<p class="fine">Paper accounts only. Stock prices are the newest from Yahoo; profit so far uses option '
              f'prices from {esc(when)}. Checked against each account\'s own exit rules. "Normal swing" is an estimate from the '
              f'last 2 months of price moves, not a prediction.</p></section>')


ATTN_CSS = """
.oas { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 12.5px; font-weight: 600; margin-bottom: 10px; }
.oas i { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 6px; }
.oa { border-left: 4px solid; border-radius: 10px; background: rgba(255,255,255,.55); padding: 10px 12px; margin-bottom: 8px; }
.oah { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 8px; } .oah b a { color: inherit; text-decoration: none; font-size: 15px; }
.oah span { font-size: 12.5px; } .oah i { margin-left: auto; font-style: normal; font-weight: 700; font-size: 11.5px; }
.oaa { font-size: 11px; color: #6b6862; }
.oaf { display: grid; grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); gap: 8px; margin: 8px 0 6px; }
.oaf small { display: block; font-size: 10.5px; color: #6b6862; } .oaf strong { font-size: 15px; font-variant-numeric: tabular-nums; }
.oa ul { margin: 0; padding-left: 17px; font-size: 12.5px; }
"""


# ---- Daily: evening check-in (answers stay on the device, never in the page or the repo)

def checkin_html():
    days = {}
    for key, m in TRADE_MARKETS.items():
        for t in trades(m):
            if t["kind"] in ACCOUNT_KINDS:
                days.setdefault(t["day"], {})[key] = round(days.get(t["day"], {}).get(key, 0) + t["net"], 2)
    return ('<section class="card wide" id="checkin"><div class="chead"><h2>Evening check-in</h2></div><div id="cibox"></div></section>'
            + CHECKIN_JS.replace("__DAYS__", json.dumps(days)))


CHECKIN_JS = r"""<script>
(() => {
  const KEY = 'myos-checkin', PL = __DAYS__, box = document.getElementById('cibox');
  const MOOD = ['Rough', 'Okay', 'Good', 'Great'], PLAN = ['Yes', 'Partly', 'No'];
  let all = {}; try { all = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) {}
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const nyDay = back => { // before 4 AM New York still counts as the evening before
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23'})
      .formatToParts(new Date()).map(x => [x.type, x.value]));
    const d = new Date(Date.UTC(+p.year, +p.month - 1, +p.day)); d.setUTCDate(d.getUTCDate() - (+p.hour < 4 ? 1 : 0) - back);
    return d.toISOString().slice(0, 10); };
  const nice = d => new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', {timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric'});
  const usd = v => (v < 0 ? '−$' : '+$') + Math.abs(v).toLocaleString('en-US', {maximumFractionDigits: 0});
  const net = d => PL[d] ? Object.values(PL[d]).reduce((a, b) => a + b, 0) : null;
  const full = e => e && e.mood != null && e.plan != null;
  let back = 0, ok = true;
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(all)); ok = true; } catch (e) { ok = false; } };
  const btns = (name, opts, v) => '<div class="cib">' + opts.map((o, i) => '<button data-q="' + name + '" data-v="' + i + '" aria-pressed="' + (v === i) + '" class="' + (v === i ? 'on' : '') + '">' + o + '</button>').join('') + '</div>';
  const pl = d => { const p = PL[d]; return p ? Object.keys(p).map(k => (k === 'gold' ? 'Gold ' : 'Nasdaq ') + '<b class="' + (p[k] >= 0 ? 'up' : 'down') + '">' + usd(p[k]) + '</b>').join(' · ') : ''; };
  function state() {
    const d = nyDay(back), e = all[d], el = document.getElementById('cist'); if (!el) return;
    el.textContent = !ok ? 'Could not save on this device.' : full(e) ? '✓ Saved on this device' : e ? 'Saved so far. Answer both questions to count this day.' : '';
  }
  function insight() {
    const ds = Object.keys(all).filter(d => full(all[d])).sort();
    let n = 0, d = back === 0 && !full(all[nyDay(0)]) ? 1 : 0; while (full(all[nyDay(d)])) { n++; d++; }
    const g = PLAN.map((_, i) => ds.filter(x => all[x].plan === i && net(x) !== null).map(net));
    const avg = a => a.reduce((x, y) => x + y, 0) / a.length;
    const off = g[1].concat(g[2]);
    const cmp = g[0].length >= 5 && off.length >= 5
      ? 'Average paper result: <b>' + usd(avg(g[0])) + '</b> on days you followed the plan (' + g[0].length + ') and <b>' + usd(avg(off)) + '</b> on days you didn\'t fully (' + off.length + '). A pattern to think about, not proof.'
      : 'Plan vs results shows up after 5 trading days of each kind (now ' + g[0].length + ' followed, ' + off.length + ' not fully).';
    return '<div class="cii"><div><b>' + n + '</b> day' + (n === 1 ? '' : 's') + ' in a row · <b>' + ds.length + '</b> check-in' + (ds.length === 1 ? '' : 's') + '</div><div class="dim">' + cmp + '</div></div>';
  }
  const past = () => { const ds = Object.keys(all).sort().reverse().filter(d => d !== nyDay(back)).slice(0, 60);
    return ds.length ? '<details class="cip"><summary>Past check-ins (' + ds.length + ')</summary>' + ds.map(d => { const e = all[d];
      return '<div class="cir"><b>' + nice(d) + '</b><span>' + (e.mood != null ? MOOD[e.mood] : '–') + ' · plan: ' + (e.plan != null ? PLAN[e.plan] : '–') + (pl(d) ? ' · ' + pl(d) : '') + '</span>' + (e.note ? '<p>' + esc(e.note) + '</p>' : '') + '</div>'; }).join('')
      + '</details>' : ''; };
  function extra() { document.getElementById('ciextra').innerHTML = insight() + past(); state(); }
  function draw() {
    const d = nyDay(back), e = all[d] || {};
    box.innerHTML = '<div class="cid"><button data-back="0" class="' + (back ? '' : 'on') + '">Today</button><button data-back="1" class="' + (back ? 'on' : '') + '">Yesterday</button><span>' + nice(d) + '</span></div>'
      + (pl(d) ? '<div class="cipl">Paper trades: ' + pl(d) + '</div>' : '')
      + '<div class="ciq">How did the day go?</div>' + btns('mood', MOOD, e.mood)
      + '<div class="ciq">Did you follow your plan?</div>' + btns('plan', PLAN, e.plan)
      + '<label class="ciq" for="cinote">One lesson from today</label><textarea id="cinote" rows="2" maxlength="500" placeholder="Optional">' + esc(e.note || '') + '</textarea>'
      + '<div class="cist" id="cist" role="status"></div><div id="ciextra"></div>'
      + '<div class="cif"><button id="cicopy">Copy all check-ins</button><span>Private: saved only on this device, so your phone and Mac each keep their own.</span></div>';
    document.getElementById('cinote').oninput = ev => { const x = all[d] || (all[d] = {}); x.note = ev.target.value; if (!x.note && x.mood == null && x.plan == null) delete all[d]; save(); state(); };
    extra();
  }
  box.onclick = ev => { const b = ev.target.closest('button'); if (!b) return;
    if (b.dataset.back != null) { back = +b.dataset.back; draw(); return; }
    if (b.id === 'cicopy') { const t = Object.keys(all).sort().map(d => { const e = all[d]; return d + ' | ' + (MOOD[e.mood] || '-') + ' | plan: ' + (PLAN[e.plan] || '-') + ' | ' + (e.note || ''); }).join('\n');
      const done = m => { b.textContent = m; setTimeout(() => { b.textContent = 'Copy all check-ins'; }, 2000); };
      const old = () => { const a = document.createElement('textarea'); a.value = t; document.body.appendChild(a); a.select(); let r = false; try { r = document.execCommand('copy'); } catch (e) {} a.remove(); done(r ? 'Copied' : 'Copy failed'); };
      if (!t) done('Nothing to copy yet'); else if (navigator.clipboard) navigator.clipboard.writeText(t).then(() => done('Copied'), old); else old(); return; }
    if (b.dataset.q) { const d = nyDay(back), x = all[d] || (all[d] = {}); x[b.dataset.q] = +b.dataset.v; save();
      box.querySelectorAll('[data-q="' + b.dataset.q + '"]').forEach(y => { y.classList.toggle('on', y === b); y.setAttribute('aria-pressed', y === b); }); extra(); }
  };
  let shown = nyDay(0); draw();
  document.addEventListener('visibilitychange', () => { if (!document.hidden && nyDay(0) !== shown) { shown = nyDay(0); back = 0; draw(); } });
})();
</script>"""

CHECKIN_CSS = """
#checkin { grid-column: 1 / -1; }
.cid, .cib { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; } .cid span { margin-left: auto; font-size: 12.5px; color: rgba(255,255,255,.7); }
#checkin button { border: 1px solid rgba(255,255,255,.18); background: rgba(255,255,255,.07); color: #fff; border-radius: 999px; cursor: pointer;
  font: 600 13px -apple-system, sans-serif; padding: 9px 14px; }
#checkin button.on { background: #f9b862; border-color: #f9b862; color: #1b130b; }
#checkin .cid button { padding: 5px 12px; font-size: 12px; } .cib button { flex: 1; }
.ciq { display: block; font-size: 14px; font-weight: 650; margin: 14px 0 6px; } .cipl { font-size: 13px; margin-top: 10px; }
#cinote { width: 100%; padding: 10px 12px; border-radius: 12px; border: 1px solid rgba(255,255,255,.18); background: rgba(0,0,0,.3); color: #fff;
  font: 16px/1.4 -apple-system, sans-serif; resize: vertical; }
.cist { min-height: 18px; margin-top: 4px; font-size: 12px; color: #f9b862; }
.cii { margin-top: 8px; padding: 10px 12px; border-radius: 12px; background: rgba(0,0,0,.22); font-size: 13px; } .cii .dim { margin-top: 3px; font-size: 12px; }
.cip { margin-top: 10px; font-size: 13px; } .cip summary { cursor: pointer; color: #f9b862; font-weight: 600; }
.cir { padding: 7px 0; border-bottom: 1px solid rgba(255,255,255,.08); } .cir span { margin-left: 8px; } .cir p { margin: 3px 0 0; color: rgba(255,255,255,.75); }
.cif { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: 12px; font-size: 11.5px; color: rgba(255,255,255,.6); }
#checkin .cif button { font-size: 11.5px; padding: 5px 11px; }
"""


# ---- Business: path to income (automatic steps come from the paper records; ticks and own steps stay on the device)

def income_paths(now):
    def auto(i, t, have, goal, sub):
        return {"id": i, "t": t, "auto": True, "f": max(0, min(have / goal, 1)) if goal else 0, "sub": sub}

    def manual(i, t):
        return {"id": i, "t": t}
    by_day = {}
    for t in trades(TRADE_MARKETS["nasdaq"]):
        if t["kind"] in ACCOUNT_KINDS:
            by_day[t["day"]] = by_day.get(t["day"], 0) + t["net"]
    net, best = sum(by_day.values()), max(by_day.values(), default=0)
    share = best / net if net > 0 else None
    script = [auto("days", "15 paper trading days on Nasdaq", len(by_day), 15, f"{len(by_day)} of 15"),
              auto("target", f"Paper profit reaches {money(PROFIT_TARGET, False)}", net, PROFIT_TARGET, f"{money(net)} so far"),
              {"id": "even", "t": f"Best day is {CONSISTENCY:.0%} of the profit or less", "auto": True,
               "f": 1 if share is not None and share <= CONSISTENCY else 0,
               "sub": f"{share:.0%} now" if share is not None else "no profit yet"},
              manual("buy", "New evaluation account bought"), manual("pass", "Evaluation passed"), manual("pay", "First payout received")]
    try:
        st = json.loads((REPO / "paper-trading" / "wheel" / "state.json").read_text())
        days = (now.date() - datetime.strptime(st["started"], "%Y-%m-%d").date()).days
        up = (st["history"][-1]["equity_usd"] / st["start_usd"] - 1) * 100
        wheel = [auto("days", "3 months of wheel paper trading", days, 90, f"day {days} of 90"),
                 {"id": "ahead", "t": "Wheel paper account is ahead", "auto": True, "f": 1 if up > 0 else 0, "sub": f"{up:+.1f}% now"}]
    except Exception:
        wheel = []
    views = ""
    try:
        last = {}
        with open(BIZ / "data" / "youtube-views.csv", newline="") as f:
            for r in csv.DictReader(f):
                k = (r["channel"], r["video_id"])
                if k not in last or r["checked"] > last[k]["checked"]:
                    last[k] = r
        views = f'{sum(int(r["views"] or 0) for r in last.values()):,} views across {len({k[0] for k in last})} channels'
    except Exception:
        pass
    return [
        {"id": "script", "n": "Trading script", "steps": script},
        {"id": "book", "n": "Book", "steps": [
            manual("proof", "Printed proof in hand"), manual("read", "Proofread on paper"), manual("cpa", "Tax chapters checked by a CPA"),
            manual("isbn", "ISBN received"), manual("sale", "Book on sale"), manual("sold", "First copy sold")]},
        {"id": "yt", "n": "YouTube", "note": views, "subs": True, "steps": [
            {"id": "s500", "t": "500 subscribers on one channel", "auto": True, "subs": 500},
            {"id": "s1000", "t": "1,000 subscribers on one channel", "auto": True, "subs": 1000},
            manual("ypp", "Accepted into YouTube's Partner Program"), manual("paid", "First YouTube payment")]},
        {"id": "options", "n": "Real-money options", "steps": wheel + [
            manual("broker", "Broker approved you for options"), manual("first", "First real trade placed"),
            manual("month", "First full month finished ahead")]},
    ]


def income_html(now):
    return f"""<div class="mkt" id="m-income">
<header><div><div class="kicker">PATH TO INCOME</div><h1>What gets you paid</h1></div><div class="updated">{now:%b %-d, %-I:%M %p} NY</div></header>
<div id="incbox"></div>
<p class="fine" style="margin:0 4px">Steps marked "auto" fill in from the paper trading records. Your ticks, subscriber count and added
steps are saved only on this device, so your phone and Mac each keep their own. Bars show steps finished, not a promise of income.</p>
</div>{INCOME_JS.replace("__PATHS__", json.dumps(income_paths(now)).replace("</", "<" + chr(92) + "/"))}"""


INCOME_JS = r"""<script>
(() => {
  const KEY = 'myos-income', PATHS = __PATHS__, box = document.getElementById('incbox');
  const open = {};
  let s = {}; try { s = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) {}
  s.done = s.done || {}; s.own = s.own || {};
  const esc = t => String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  let bad = false; const save = () => { try { localStorage.setItem(KEY, JSON.stringify(s)); bad = false; } catch (e) { bad = true; } };
  const frac = (p, x) => x.subs ? Math.min((s.subs || 0) / x.subs, 1) : x.auto ? x.f : s.done[p.id + ':' + x.id] ? 1 : 0;
  function draw() {
    box.innerHTML = (bad ? '<p class="fine" style="color:#fff">Could not save on this device.</p>' : '') + PATHS.map(p => {
      const steps = p.steps.concat((s.own[p.id] || []).map(o => ({id: o.id, t: o.t, own: true})));
      const fr = steps.map(x => frac(p, x)), done = fr.filter(f => f >= 1).length, next = steps.find((x, i) => fr[i] < 1);
      const pct = steps.length ? Math.floor(fr.reduce((a, b) => a + b, 0) / steps.length * 100) : 0;
      return '<section class="card inc" id="inc-' + p.id + '"><div class="inh"><h3>' + esc(p.n) + '</h3><span>' + done + ' of ' + steps.length + ' steps</span></div>'
        + '<div class="inb" role="progressbar" aria-label="' + esc(p.n) + '" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '"><i style="width:' + pct + '%"></i></div>'
        + '<div class="inn">' + (next ? '<b>Next:</b> ' + esc(next.t) : '<b>All steps done</b>') + '</div>'
        + (p.subs ? '<label class="ins">Subscribers on your biggest channel <input type="number" min="0" inputmode="numeric" data-subs value="' + (s.subs || '') + '" placeholder="0"></label>' : '')
        + (p.note ? '<div class="fine">' + esc(p.note) + '</div>' : '')
        + '<details data-d="' + p.id + '"' + (open[p.id] ? ' open' : '') + '><summary>All steps</summary>' + steps.map((x, i) => { const on = fr[i] >= 1, sub = x.subs ? (s.subs || 0).toLocaleString('en-US') + ' of ' + x.subs.toLocaleString('en-US') : x.sub;
          return x.auto ? '<div class="inr' + (on ? ' on' : '') + '"><span class="ina">' + (on ? '✓' : 'auto') + '</span><span>' + esc(x.t) + '<small>' + esc(sub || '') + '</small></span></div>'
            : '<div class="inr' + (on ? ' on' : '') + '"><label><input type="checkbox" data-s="' + p.id + ':' + esc(x.id) + '"' + (on ? ' checked' : '') + '><span>' + esc(x.t) + '</span></label>' + (x.own ? '<button data-rm="' + p.id + ':' + esc(x.id) + '" aria-label="Remove step">×</button>' : '') + '</div>'; }).join('')
        + '<form data-p="' + p.id + '"><input maxlength="120" placeholder="Add your own step" aria-label="Add your own step"><button>Add</button></form></details></section>'; }).join('');
    box.querySelectorAll('details').forEach(d => d.ontoggle = () => { open[d.dataset.d] = d.open; });
  }

  box.onchange = e => { const t = e.target;
    if (t.dataset.s) { if (t.checked) s.done[t.dataset.s] = 1; else delete s.done[t.dataset.s]; save(); draw(); }
    else if (t.dataset.subs != null) { s.subs = Math.max(0, Math.floor(+t.value || 0)); save(); draw(); } };
  box.onclick = e => { const b = e.target.closest('[data-rm]'); if (!b) return; const [p, id] = b.dataset.rm.split(':');
    s.own[p] = (s.own[p] || []).filter(o => o.id !== id); delete s.done[b.dataset.rm]; save(); draw(); };
  box.onsubmit = e => { e.preventDefault(); const f = e.target, v = f.querySelector('input').value.trim(); if (!v) return;
    (s.own[f.dataset.p] = s.own[f.dataset.p] || []).push({id: 'u' + Date.now(), t: v}); save(); draw(); };
  draw();
})();
</script>"""

INCOME_CSS = """
.inh { display: flex; justify-content: space-between; align-items: baseline; } .inh h3 { margin: 0; font-size: 16px; } .inh span { font-size: 12px; color: #6b6862; }
.inb { height: 10px; border-radius: 999px; background: rgba(0,0,0,.10); overflow: hidden; margin: 8px 0; } .inb i { display: block; height: 100%; border-radius: 999px; background: #16a34a; }
.inn { font-size: 13.5px; } .ins { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 8px; font-size: 12.5px; }
.inc input[type=number], .inc form input { border: 1px solid rgba(0,0,0,.18); border-radius: 9px; background: rgba(255,255,255,.8); color: #1b1a18; padding: 7px 10px; font: 16px -apple-system, sans-serif; }
.inc input[type=number] { width: 110px; } .inc form { display: flex; gap: 6px; margin-top: 8px; } .inc form input { flex: 1; min-width: 0; }
.inc form button { border: 0; border-radius: 9px; background: #1b1a18; color: #fff; font: 600 13px -apple-system, sans-serif; padding: 0 14px; cursor: pointer; }
.inc details { margin-top: 8px; } .inc summary { cursor: pointer; font-size: 12.5px; font-weight: 600; color: #6b6862; }
.inr { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px solid rgba(0,0,0,.07); font-size: 13.5px; }
.inr label { display: flex; align-items: center; gap: 10px; flex: 1; cursor: pointer; } .inr input[type=checkbox] { width: 18px; height: 18px; margin: 0 9px; accent-color: #16a34a; flex: none; }
.inr small { display: block; font-size: 11.5px; color: #6b6862; } .inr.on > span:last-child, .inr.on label span { color: #6b6862; }
.ina { width: 36px; flex: none; text-align: center; font-size: 10.5px; font-weight: 700; color: #6b6862; } .inr.on .ina { color: #15803d; font-size: 15px; }
.inr button { border: 0; background: none; color: #6b6862; font-size: 20px; cursor: pointer; padding: 0 8px; }
"""


# ---- Brief: volatility gauge

def vol_gauge():
    vix, nq = q_or_none("^VIX"), q_or_none("NQ=F")
    rng = []
    if nq and nq.get("highs"):
        rng = [h - l for h, l in zip(nq["highs"], nq["lows"]) if h and l]
    if not vix or len(rng) < 10:
        return '<div class="dim">Unavailable right now.</div>'
    today, avg = rng[-1], sum(rng[-21:-1]) / len(rng[-21:-1])
    ratio = today / avg if avg else 1
    v = vix["price"]
    word, col = (("Wild", "#f87171") if v >= 25 or ratio >= 1.4 else ("Calm", "#4ade80") if v < 16 and ratio < 0.8
                 else ("Normal", "#f9b862"))
    bar = min(ratio / 2, 1) * 100
    return (f'<div class="vg"><div class="vgw" style="color:{col}">{word}</div>'
            f'<div class="kgrid"><div class="k"><div class="kl">VIX (fear gauge)</div><div class="kv">{v:.1f}</div>'
            f'<span class="ks">{"under 15 calm · 15-20 normal · 20-30 nervous · 30+ fearful"}</span></div>'
            f'<div class="k"><div class="kl">Nasdaq futures range, last session</div><div class="kv">{today:,.0f} pts</div>'
            f'<span class="ks">{ratio:.1f}× the 20-day average ({avg:,.0f} pts)</span></div></div>'
            f'<div class="vbar"><b style="width:{bar:.0f}%;background:{col}"></b><i style="left:50%"></i></div>'
            f'<div class="legend"><span>quiet</span><span style="margin-left:auto">average</span>'
            f'<span style="margin-left:auto">2× wild</span></div></div>')


VOL_CSS = """
.vgw { font: 700 26px Georgia, serif; margin-bottom: 8px; }
.vbar { position: relative; height: 10px; border-radius: 999px; background: rgba(255,255,255,.1); margin-top: 10px; overflow: hidden; }
.vbar b { display: block; height: 100%; border-radius: 999px; }
.vbar i { position: absolute; top: 0; bottom: 0; width: 2px; background: rgba(255,255,255,.6); }
"""


# ---- World: prediction-market odds, disasters, Congress

ODDS_KEEP = {"politics", "geopolitics", "world", "economy", "fed", "fed-rates", "fomc", "elections", "military",
             "middle-east", "ukraine", "russia", "china", "iran", "israel", "tariffs", "trade-war", "inflation",
             "recession", "us-presidential-election", "world-elections", "military-strikes", "trump", "interest-rates"}
ODDS_SKIP = {"sports", "games", "esports", "pop-culture", "movies", "hide-from-new", "tweets-markets",
             "music", "awards", "box-office", "aliens", "nfl", "nba", "soccer", "crypto-prices"}


def odds_card(now):
    evs = []
    for off in (0, 50, 100):   # the API serves at most 50 events per request
        try:
            evs += json.loads(get("https://gamma-api.polymarket.com/events?closed=false&order=volume24hr"
                                  f"&ascending=false&limit=50&offset={off}", timeout=20))
        except Exception:
            break
    if not evs:
        return '<div class="dim">Unavailable right now.</div>'
    groups = {"Economy and the Fed": [], "War and world": [], "Politics and elections": []}
    for e in evs:
        tags = {t.get("slug", "").lower() for t in e.get("tags") or []}
        if tags & ODDS_SKIP or not tags & ODDS_KEEP:
            continue
        g = ("Economy and the Fed" if tags & {"economy", "fed", "fed-rates", "fomc", "inflation", "recession", "interest-rates",
                                               "tariffs", "trade-war"}
             else "War and world" if tags & {"geopolitics", "military", "middle-east", "ukraine", "russia", "iran",
                                             "israel", "china", "military-strikes", "world"}
             else "Politics and elections")
        ms = []
        for mk in e.get("markets") or []:
            try:
                p = float(json.loads(mk.get("outcomePrices") or "[]")[0])
            except Exception:
                continue
            if mk.get("closed") or not mk.get("active", True):
                continue
            ms.append((p, mk.get("groupItemTitle") or ("Yes" if len(e.get("markets")) == 1 else mk.get("question", "")),
                       mk.get("oneWeekPriceChange")))
        if not ms:
            continue
        ms.sort(key=lambda t: -t[0])
        if len(ms) == 1 and not 0.02 <= ms[0][0] <= 0.98:   # a near-certain yes/no says little
            continue
        if len(groups[g]) < 5:
            groups[g].append((e.get("title", ""), e.get("slug", ""), ms[:3], len(ms) > 1))
    out = ""
    for g, items in groups.items():
        rows = ""
        for title, slug, ms, multi in items:
            opts = "".join(
                f'<div class="oo"><span>{esc(lbl)}</span><span class="ob"><b style="width:{p * 100:.0f}%"></b></span>'
                f'<span class="op">{p * 100:.0f}%</span><span class="ow {"up" if (w or 0) >= 0 else "down"}">'
                f'{"" if w is None or abs(w) < 0.01 else f"{w * 100:+.0f} wk"}</span></div>' for p, lbl, w in ms)
            rows += (f'<a class="odd" href="https://polymarket.com/event/{esc(slug)}"><div class="ot">{esc(title)}</div>'
                     f'{opts}</a>')
        if rows:
            out += f'<h3 class="oh">{g}</h3>{rows}'
    return out or '<div class="dim">Nothing found right now.</div>'


def disasters(now):
    marks, rows = [], []
    try:
        q = json.loads(get("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson", timeout=20))
        for f in q["features"]:
            pr, (lon, lat, _) = f["properties"], f["geometry"]["coordinates"]
            mag = pr.get("mag") or 4.5
            when = datetime.fromtimestamp(pr["time"] / 1000, NY)
            rows.append((100 + mag if mag >= 6 else mag * 10, "Earthquake", f"M{mag:.1f} · {pr.get('place') or ''}", when, pr.get("url") or "#",
                         lat, lon, "#f9b862", min(max((mag - 4.5) / 2.5, .1), 1)))
    except Exception:
        pass
    kinds = {"Wildfires": ("Wildfire", "#fb923c"), "Severe Storms": ("Storm", "#8ab4f8"), "Volcanoes": ("Volcano", "#f87171")}
    try:
        eo = json.loads(get("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=14", timeout=20))
        for e in eo["events"]:
            cat = e["categories"][0]["title"]
            if cat not in kinds or not e.get("geometry"):
                continue
            gm = e["geometry"][-1]
            if gm.get("type") != "Point":
                continue
            lon, lat = gm["coordinates"]
            when = datetime.fromisoformat(gm["date"].replace("Z", "+00:00")).astimezone(NY)
            kind, col = kinds[cat]
            if "prescribed" in e["title"].lower() or " rx" in e["title"].lower():
                continue   # planned burns, not disasters
            rows.append(({"Storm": 90, "Volcano": 85}.get(kind, 70), kind, e["title"], when, (e.get("sources") or [{}])[0].get("url") or e.get("link"),
                         lat, lon, col, .45))
    except Exception:
        pass
    for score, kind, title, when, link, lat, lon, col, size in rows:
        pop = (f'<div class="ph"><i class="dot" style="background:{col}"></i>{esc(kind)}</div>'
               f'<div class="pm">{esc(title)} · {when:%a %b %-d, %-I:%M %p}</div>'
               f'<a class="pall" href="{esc(web(link))}">Details ›</a>')
        marks.append({"lat": lat, "lon": lon, "size": size, "color": col, "title": title, "pop": pop})
    mp = dot_map(LAND, -180, 180, -58, 80, 3, marks, W=360, dot_r=1.05)
    top = sorted(rows, key=lambda r: (-r[0], r[3]))[:10]
    lst = "".join(f'<a class="news" href="{esc(web(r[4]))}"><div class="ntitle"><span class="tag">{esc(r[1])}</span>'
                  f'{esc(r[2])}</div><div class="nmeta">{ago(r[3], now)}</div></a>' for r in top)
    legend = "".join(f'<span><i class="dot" style="background:{c}"></i>{k}</span>' for k, c in
                     (("earthquake (M4.5+)", "#f9b862"), ("wildfire", "#fb923c"), ("storm", "#8ab4f8"), ("volcano", "#f87171")))
    return f'<div class="mapwrap">{mp}<div>{lst or "<div class=dim>Nothing right now.</div>"}</div></div><div class="legend">{legend}</div>', len(rows)


def congress(now):
    sent, week = "", ""
    try:
        root = ET.fromstring(get("https://www.congress.gov/rss/presented-to-president.xml", timeout=20))
        for it in list(root.iter("item"))[:8]:
            sent += (f'<a class="news" href="{esc(web(it.findtext("link") or "#"))}"><div class="ntitle"><span class="tag">'
                     f'{esc(it.findtext("title") or "")}</span>{esc(_clean(it.findtext("description")))}</div></a>')
    except Exception:
        pass
    try:
        root = ET.fromstring(get("https://www.govtrack.us/events/events.rss?feeds=misc%3Aactivebills", timeout=20))
        for it in list(root.iter("item"))[:12]:
            desc = _clean(it.findtext("description"))
            status = desc.split(":")[0][:40] if ":" in desc[:60] else "Update"
            try:
                when = parsedate_to_datetime(it.findtext("pubDate")).astimezone(NY)
            except Exception:
                when = None
            week += (f'<a class="news" href="{esc(web(it.findtext("link") or "#"))}"><div class="ntitle"><span class="tag">'
                     f'{esc(status)}</span>{esc(_clean(it.findtext("title")))}</div>'
                     f'<div class="nmeta">GovTrack · {ago(when, now)}</div></a>')
    except Exception:
        pass
    return (f'<h3 class="oh">Sent to the President (passed both House and Senate)</h3>'
            f'{sent or "<div class=dim>Nothing right now.</div>"}'
            f'<h3 class="oh">Moving this week</h3>{week or "<div class=dim>Nothing right now.</div>"}')


WORLD_MORE_CSS = """
.oh { margin: 12px 0 4px; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: rgba(255,255,255,.55); }
.oh:first-child { margin-top: 0; }
.odd { display: block; text-decoration: none; color: #fff; padding: 8px 0; border-top: 1px solid rgba(255,255,255,.07); }
.ot { font-size: 13px; font-weight: 600; margin-bottom: 4px; }
.oo { display: grid; grid-template-columns: minmax(0, 1fr) 70px 36px 50px; gap: 6px; align-items: center; font-size: 12px;
      color: rgba(255,255,255,.8); padding: 1px 0; }
.oo span:first-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ob { height: 6px; border-radius: 999px; background: rgba(255,255,255,.1); overflow: hidden; }
.ob b { display: block; height: 100%; background: #8ab4f8; border-radius: 999px; }
.op { font-weight: 700; text-align: right; font-variant-numeric: tabular-nums; }
.ow { font-size: 11px; text-align: right; }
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
    ("Crypto", [
        ("🪙", "CoinGecko", "prices + categories", "https://www.coingecko.com/"),
        ("💧", "Hyperliquid", "HYPE + perps", "https://app.hyperliquid.xyz/"),
        ("🫧", "Crypto heatmap", "TradingView", "https://www.tradingview.com/heatmap/crypto/"),
        ("💥", "CoinGlass", "liquidations + funding", "https://www.coinglass.com/"),
        ("😱", "Fear and greed", "crypto mood", "https://alternative.me/crypto/fear-and-greed-index/"),
    ]),
    ("Markets", [
        ("🗺️", "Stock map", "Finviz S&P heatmap", "https://finviz.com/map.ashx"),
        ("🏛️", "Treasury yields", "daily rates", "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve"),
        ("📉", "FRED", "economic charts", "https://fred.stlouisfed.org/"),
        ("🎯", "Polymarket", "odds on events", "https://polymarket.com/"),
    ]),
    ("World + politics", [
        ("🌍", "Reuters World", "straight news", "https://www.reuters.com/world/"),
        ("📰", "AP News", "straight news", "https://apnews.com/"),
        ("⚖️", "Ground News", "left vs right coverage", "https://ground.news/"),
        ("🛰️", "Liveuamap", "live conflict map", "https://liveuamap.com/"),
        ("🏛️", "Congress.gov", "federal bills", "https://www.congress.gov/"),
    ]),
    ("X (Twitter) searches", [  # opens in the X app on the phone; latest posts, busy ones only
        ("𝕏", "Nasdaq", "latest posts", "https://x.com/search?q=%24NQ_F%20OR%20%24QQQ%20OR%20nasdaq%20min_faves%3A20&f=live"),
        ("𝕏", "Gold", "latest posts", "https://x.com/search?q=%24GC_F%20OR%20%22gold%20price%22%20min_faves%3A20&f=live"),
        ("𝕏", "HYPE", "Hyperliquid", "https://x.com/search?q=%24HYPE%20OR%20hyperliquid%20min_faves%3A20&f=live"),
        ("𝕏", "Bitcoin", "latest posts", "https://x.com/search?q=%24BTC%20OR%20bitcoin%20min_faves%3A50&f=live"),
        ("𝕏", "The Fed", "Powell, FOMC, rates", "https://x.com/search?q=FOMC%20OR%20Powell%20OR%20%22rate%20cut%22%20min_faves%3A50&f=live"),
        ("𝕏", "Breaking news", "busy posts", "https://x.com/search?q=breaking%20min_faves%3A200&f=live"),
        ("𝕏", "War news", "Ukraine, Middle East", "https://x.com/search?q=(ukraine%20OR%20gaza%20OR%20israel%20OR%20iran)%20min_faves%3A200&f=live"),
    ]),
    ("Personal", [
        ("📅", "Google Calendar", "your day", "https://calendar.google.com/"),
        ("✉️", "Gmail", "inbox", "https://mail.google.com/"),
        ("💬", "Discord", "servers + messages", "https://discord.com/app"),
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
        ("🧾", "Seller Central", "subscription cancelled", "https://sellercentral.amazon.com/"),
        ("🛍️", "Etsy shop", "shop manager", "https://www.etsy.com/your/shops/me/dashboard"),
    ]),
]

LINKS_CSS = """
* { box-sizing: border-box; }
body { margin: 0; padding: 14px 14px 20px; color: #f3efe7;
       font: 13px/1.35 -apple-system, BlinkMacSystemFont, sans-serif; background: transparent; }
h1 { margin: 2px 4px 2px; font: 400 32px/1.1 Georgia, serif; letter-spacing: -.02em; color: #fff; }
.kicker { margin: 0 4px; font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h2 { margin: 24px 4px 12px; font: 650 16px/1.2 -apple-system, sans-serif; letter-spacing: -.01em; color: #fff; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }
a { display: flex; gap: 10px; align-items: center; padding: 14px; border-radius: 16px; text-decoration: none;
    color: #fff; background: rgba(16,13,10,.62) !important; border: 1px solid rgba(255,255,255,.14); transition: transform .15s ease-in-out; }
@media (hover: hover) { a:hover { transform: scale(1.02); } } @media (prefers-reduced-motion: reduce) { a { transition: none; } }
a:active { background: rgba(249,184,98,.3); }
.i { font-size: 22px; width: 28px; text-align: center; }
.t { font-weight: 650; font-size: 13.5px; }
.s { font-size: 12px; color: rgba(255,255,255,.7); }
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
             "kicker": "GOLD NEW RULES · 3 CONTRACTS · SKIP 8 PM + CONFIRM · 8:05-11 PM", "title": "MAMBA GOLD runnings",
             "files": (("paper-trading/gold-paper.csv", "Paper"),), "tradingview": "paper-trading/gold-tradingview.csv",
             "net_sub": "same as TradingView", "since": "Jan 3", "reset": "2027-01-03",
             "charts": ("reports/charts/gold-days.svg", "reports/charts/gold-r-multiples.svg",
                        "reports/charts/gold-mfe.svg")},
}

# TradingView-only trackers: shown as their own Trading tab, kept out of the totals, alerts and other views.
TRACKERS = {
    "nq8": {"key": "nq8", "name": "NQ 8× new rules", "label": "Nasdaq (MNQ) · new rules · 8 contracts", "point": None, "contracts": 8,
            "kicker": "NASDAQ · NEW RULES · 8 CONTRACTS · TRADINGVIEW ONLY", "title": "MAMBA NQ new rules · 8 contracts",
            "files": (("paper-trading/nq8-tracker.csv", "Paper"),),
            "net_sub": "TradingView tracker", "since": "Dec 31", "start": "2026-12-31", "reset": "2026-12-31", "bal_label": "Tracker balance", "tracker": True,
            "board": "newrules", "charts": ()},
    "nqbe": {"key": "nqbe", "name": "NQ stop to entry", "label": "Nasdaq (MNQ) · stop to entry after Target 1", "point": None, "contracts": 6,
             "kicker": "NASDAQ · STOP TO ENTRY AFTER TARGET 1 · TRADINGVIEW ONLY", "title": "MAMBA NQ stop to entry",
             "files": (("paper-trading/nq-stop-to-entry-tracker.csv", "Paper"),),
             "net_sub": "TradingView tracker", "since": "Dec 30", "start": "2026-12-30", "bal_label": "Tracker balance", "tracker": True,
             "board": "entry", "charts": ()},
    "nqnew": {"key": "nqnew", "name": "NQ 6× new rules", "label": "Nasdaq (MNQ) · new rules · 6 contracts", "point": None, "contracts": 6,
              "kicker": "NASDAQ · NEW RULES · 6 CONTRACTS · TRADINGVIEW ONLY", "title": "MAMBA NQ new rules · 6 contracts",
              "files": (("paper-trading/nq-new-rules-tracker.csv", "Paper"),),
              "net_sub": "TradingView tracker", "since": "Dec 31", "start": "2026-12-31", "bal_label": "Tracker balance", "tracker": True,
              "board": "newrules", "charts": ()},
}


# While TradersPost is off (from Dec 23, 2026) the paper accounts carry on with the TradingView script results, less
# estimated slippage (script-results.csv). A replay made after a rule change is shown but never counted.
ACCOUNT_KINDS = ("Paper", "TV estimate", "TV result")
SCRIPT_KINDS = ("TV replay",)
# "TV result" (user, Dec 29): gold shows exactly what the MGC script shows on TradingView, before slippage. The real paper
# fills stay in gold-paper.csv. Nights after the last one in the TradingView file come from the morning check.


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
    mamba, logs = {}, {}  # a gold night can have two trades: keep every log row, the last one by default
    for r in read_csv("paper-trading/mamba.csv"):
        mamba[(r["day"], r["market"])] = r
        logs.setdefault((r["day"], r["market"]), []).append(r)

    records = [(r["day"], float(r["net"]), r["note"], kind) for src, kind in m["files"] for r in read_csv(src)]
    tv = read_csv(m["tradingview"]) if m.get("tradingview") and (REPO / m["tradingview"]).exists() else []
    upto = max((r["day"] for r in tv), default="")
    records = [(r["day"], float(r["net"]), r["note"], "TV result") for r in tv] + [x for x in records if x[0] > upto]
    # Until the real TradersPost fills are copied in, show the MAMBA replay's result as an estimate
    # (only on the script's own days, from the first paper day on).
    paper_days = [d for d, _, _, k in records if k in ("Paper", "TV result")]
    have = {d for d, _, _, _ in records}
    if paper_days:
        for (day, mk), lg in sorted(mamba.items()):
            if (mk == key and day >= min(paper_days) and day > upto and day not in have
                    and datetime.strptime(day, "%Y-%m-%d").weekday() in WINDOWS[key]["days"]):
                records.append((day, sum(float(r["net"]) for r in logs[(day, mk)]), "Estimate from the MAMBA replay (Yahoo prices). The real "
                                "TradersPost paper fills replace it after the next fill check.", "Estimate"))

    # What the TradingView script did on days without paper fills. Real fills always win; these replace the
    # Yahoo estimate (less slippage). "TV estimate" counts in the balance, "TV replay" does not.
    if not m.get("tracker"):
        shown = {r["day"]: r for r in read_csv("paper-trading/script-results.csv")
                 if r["market"] == key and r["day"] > upto and r["day"] not in have}
        records = [x for x in records if x[0] not in shown]
        records += [(d, float(r["script_net"]), r["note"], "TV result") if tv else (d, float(r["net"]), r["note"], r["kind"]) for d, r in shown.items()]

    rows = []
    for day, net, note, kind in records:
        t = {"day": day, "net": net, "note": note, "kind": kind, "lessons": [], "legs": [],
             "side": None, "entry": None, "stop": None, "contracts": m.get("contracts", 6), "time": None}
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
            if lg and lg["direction"] != parsed["side"]:  # use the stop of the log trade on the same side
                same = next((r for r in logs[(day, key)] if r["direction"] == parsed["side"]), None)
                t["stop"] = float(same["stop"]) if same else None
        if t["chart"] and t["stop"] is None and not (parsed and lg):
            t["stop"] = chart_levels((REPO / t["chart"]).read_text()).get("stop")
        if kind == "TV result":
            t["chart"] = None
            first = re.search(r"\(\d+:\d+ PM\); stop \d+ @ ([\d,.]+) \(", note)      # stopped before a target: that was the first stop
            t["stop"] = float(first.group(1).replace(",", "")) if first else t["stop"]
        if kind in SCRIPT_KINDS:
            t["chart"] = None  # the log's chart shows the older Yahoo estimate
        if key == "nasdaq" and t["entry"] and t["stop"] and abs(t["entry"] - t["stop"]) > 60:
            t["stop"] = t["entry"] + (60 if t["stop"] > t["entry"] else -60)      # the Select script never risks more than 60 points
        if t["entry"] and t["stop"]:
            t["risk_pts"] = abs(t["entry"] - t["stop"])
            t["risk"] = t["risk_pts"] * point * t["contracts"]
        else:
            t["risk_pts"] = t["risk"] = None
        rows.append(t)
    # Fresh start (gold, Dec 30, 2026 at the user's request): days before "reset" are kept in the files and the
    # archive (paper-trading/archive/gold-2026-12-17_to_2026-12-30/) but no longer shown or counted.
    return sorted([t for t in rows if t["day"] >= m.get("reset", "")], key=lambda t: t["day"])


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
        key = Path.home() / ".ssh" / "myos_read"      # read-only key for the private project; without it, the plain way
        if key.exists():
            env = dict(os.environ, GIT_SSH_COMMAND=f'ssh -i "{key}" -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=15')
            subprocess.run(["git", "-C", str(REPO), "fetch", "--quiet", "git@github.com:jayryd7-gif/ai-trading-agent.git",
                            "+refs/heads/main:refs/remotes/origin/main"], timeout=60, capture_output=True, env=env, check=True)
            subprocess.run(["git", "-C", str(REPO), "merge", "--ff-only", "--quiet", "origin/main"], timeout=60, capture_output=True)
        else:
            subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only", "--quiet"], timeout=60, capture_output=True,
                           env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    except Exception:
        pass


# ====================================================================== LAB: WHAT-IF, REPLAY, CALENDAR, NEWS IMPACT

LAB_CONTRACTS = [2, 3, 4, 6, 8, 10, 12]
LAB_STOPS = {
    "nasdaq": [("Cap 20 pts", dict(max_stop=20)), ("Cap 30 pts", dict(max_stop=30)), ("Cap 45 pts", dict(max_stop=45)),
               ("Cap 60 pts · Select script", dict(max_stop=60)), ("No cap", {}),
               ("No cap + 10 pts room", dict(room=10))],
    "gold": [("Cap 3 pts", dict(max_stop=3)), ("Cap 5 pts", dict(max_stop=5)), ("Cap 8 pts", dict(max_stop=8)),
             ("No cap · Select script", {}), ("No cap + 1 pt room", dict(room=1)), ("No cap + 2 pts room", dict(room=2)),
             ("Skip the 8 PM candle (planned Dec 30)", dict(open_at=(20, 5), after=175))],
}
LAB_BASE = {"nasdaq": "Cap 60 pts · Select script", "gold": "No cap · Select script"}   # what each live script uses
DAY_STOP = 1250     # the scripts' own safety: close everything when the day's loss reaches this
DD_BUFFER = 250     # the scripts stop opening trades when the balance is this close to the drawdown floor
LAB_COLORS = ["#2563eb", "#16a34a", "#d97706", "#9333ea", "#0891b2", "#db2777", "#65a30d"]
POINT_VALUE = {"nasdaq": 2.0, "gold": 10.0}


def _engine():
    for p in (REPO / "experiments", REPO / "agents", REPO):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import mamba_test as M
    import mamba_log as L
    from data import SYMBOLS, load_from_yahoo
    return M, L, SYMBOLS, load_from_yahoo


def replay_item(t):
    et, xt = t["entry_time"], t["exit_time"]
    lo, hi = et - timedelta(minutes=45), xt + timedelta(minutes=30)
    bars, prev = [], None
    for tt, c in t["candles"]:
        if lo <= tt <= hi:
            o = c.open if c.open is not None else (prev if prev is not None else c.close)
            bars.append([tt.strftime("%H:%M"), round(o, 2), round(c.high, 2), round(c.low, 2), round(c.close, 2)])
        prev = c.close
    return {"day": t["day"].isoformat(), "side": t["direction"], "entry": t["entry"], "stop": t["stop"],
            "et": et.strftime("%H:%M"), "xt": xt.strftime("%H:%M"), "net": round(t["net"], 2),
            "targets": [round(x, 2) for x in t["targets"]],
            "fills": [[f["time"].strftime("%H:%M"), f["what"], f["contracts"], f["price"], f["profit"]] for f in t["fills"]],
            "bars": bars[:170]}


# The micro contracts the scripts actually trade (checked Dec 21: full-size gold made a 0.2-pt fake break on Dec 17).
LAB_YAHOO = {"nasdaq": "MNQ=F", "gold": "MGC=F"}


# Risk to reward: (target, stop), both in multiples of the script's own stop distance. 2:2 and 3:3 are a wider stop AND target.
RATIOS = [(1, 1), (2, 1), (3, 1), (4, 1), (2, 2), (3, 3)]
SMALL = "3:3 with 2"      # 3:3 with a third of the contracts (2 instead of 6), so a trade risks about what the script risks now


def ratio_runs(M, mine, pv):
    """The script's own entries, replayed with one target and one stop for all 6 contracts: {name: [[day, net, risked]]}."""
    out = {"script": [[t["day"].isoformat(), round(t["net"], 2), round(abs(t["entry"] - t["stop"]) * pv * M.CONTRACTS, 2)] for t in mine]}
    for up, down in RATIOS:
        rows = []
        for t in mine:
            i = next(i for i, (tt, _) in enumerate(t["candles"]) if tt == t["entry_time"])
            d, gap = (1 if t["direction"] == "long" else -1), abs(t["entry"] - t["stop"]) * down
            net, _ = M.trade(t["candles"], i, d, t["entry"] - d * gap, up / down, pv)
            rows.append([t["day"].isoformat(), round(net, 2), round(gap * pv * M.CONTRACTS, 2)])
        out[f"{up}:{down}"] = rows
    out[SMALL] = [[d, round(net / 3, 2), round(risk / 3, 2)] for d, net, risk in out["3:3"]]
    return out


def trade_facts(M, mine, cfg, pv):
    """What each replayed trade looked like when it was taken, for the journal's evidence on script changes."""
    out, tries = [], {}
    for t in mine:
        cs, d = t["candles"], 1 if t["direction"] == "long" else -1
        i = next(i for i, (tt, _) in enumerate(cs) if tt == t["entry_time"])
        b = i - 1 if cfg.get("confirm") in (True, d) else i        # the breakout candle (the entry is one later when it waits)
        size = lambda c: abs(c.close - (c.open if c.open is not None else c.close))
        prior = [c for _, c in cs[max(b - cfg["lookback"], 0):b]]
        avg = sum(size(c) for c in prior) / max(len(prior), 1)
        best = max([d * ((c.high if d == 1 else c.low) - t["entry"]) for tt, c in cs[i + 1:] if tt <= t["exit_time"]] + [0])
        tries[t["day"]] = tries.get(t["day"], 0) + 1
        out.append({"day": t["day"].isoformat(), "net": round(t["net"], 2), "side": t["direction"], "time": t["entry_time"].strftime("%H:%M"), "try": tries[t["day"]],
                    "risk": round(abs(t["entry"] - t["stop"]) * pv * M.CONTRACTS, 2), "push": round(size(cs[b][1]) / avg, 2) if avg else None,
                    "chase": round(d * (t["entry"] - (t["top"] if d == 1 else t["bottom"])), 2), "best": round(best * pv * M.CONTRACTS, 2),
                    "line": round(t["top"] if d == 1 else t["bottom"], 2), "entry": t["entry"], "stop": t["stop"]})
    return out


def taken_runs(M, data, old):
    """The trades the paper accounts really took, replayed with every ratio from the same entry. Results are kept for good,
    because Yahoo only has 60 days of 5-minute prices: {"day|market|number": {"net", "risk", "stop", "r": {ratio: dollars}}}."""
    import main as R
    import tradejournal as J
    J.P, out = sys.modules[__name__], dict(old or {})
    candles = {k: R.timeline(v) for k, v in data.items()}
    for t in J.load():
        mk, key = t["mk"], f"{t['day']}|{t['mk']}|{t['no']}"
        if t["kind"] == "Live eval" or not t["counted"] or not t["entry"] or not t["time"] or mk not in candles:
            continue
        h, mi = (int(x) for x in str(t["time"]).split(":"))
        day = datetime.strptime(t["day"], "%Y-%m-%d")
        at = day + timedelta(hours=h + (12 if mk == "gold" and h < 12 else 0), minutes=mi)
        close = [i for i, (tt, _) in enumerate(candles[mk]) if tt in (at - timedelta(minutes=5), at)]      # fills are stamped at the candle's end, TradingView at its start
        if not close:
            continue
        cs = candles[mk]
        i = min(close, key=lambda j: abs(cs[j][1].close - t["entry"]))
        c, d = cs[i][1], 1 if t["side"] == "long" else -1
        gap = abs(c.close - (c.low if d == 1 else c.high))
        gap = min(gap, 60) if mk == "nasdaq" else gap
        if abs(c.close - t["entry"]) > (10 if mk == "nasdaq" else 2) or not gap:
            continue
        end = day.replace(hour=9, minute=30) if mk == "nasdaq" else day.replace(hour=20)
        path, pv, size = [x for x in cs[i:] if x[0] <= end + timedelta(hours=8)], POINT_VALUE[mk], t["contracts"]
        if len(path) < 2:
            continue
        out[key] = {"net": t["net"], "risk": round(gap * pv * size, 2), "stop": round(t["entry"] - d * gap, 2),
                    "r": {f"{a}:{b}": round(M.trade(path, 0, d, c.close - d * gap * b, a / b, pv)[0] * size / M.CONTRACTS, 2) for a, b in RATIOS}}
        if mk == "nasdaq" and i >= 7:      # why it entered, from the candles: used when the trade log has no reasons
            size_of = lambda x: abs(x.close - (x.open if x.open is not None else x.close))
            (bt, bc), prior, hi = cs[i - 1], [x for _, x in cs[i - 7:i - 1]], "high" if d == 1 else "low"
            line = max(x.high for x in prior) if d == 1 else min(x.low for x in prior)
            avg = sum(size_of(x) for x in prior) / 6
            pre = [x for tt, x in cs if end - timedelta(hours=2) <= tt < end]
            why = [f"{t['side'].title()}: price broke the last 30 minutes' {hi} ({line:.2f}) after the 09:30 open."]
            if avg:
                why.append(f"The {bt:%H:%M} breakout candle closed at {bc.close:.2f} with a body {size_of(bc) / avg:.1f}x the average of the 6 candles before it.")
            why.append(f"The next candle ({cs[i][0]:%H:%M}) also closed past the line, confirming it was not a fakeout, so it entered there.")
            if len(pre) >= 12:
                key_px = max(x.high for x in pre) if d == 1 else min(x.low for x in pre)
                why.append(f"It closed {d * (c.close - key_px):+.2f} points past the 7:30-9:30 {hi} ({key_px:.2f}); closes under 10 points past it are skipped.")
            why.append(f"Stop at the entry candle's far end ({out[key]['stop']:.2f}, {gap:.2f} points of risk).")
            out[key]["why"] = why if d * (bc.close - line) > 0 and d * (c.close - line) > 0 else []
        few = max(round(size / 3), 1)
        out[key]["r"][SMALL] = round(out[key]["r"]["3:3"] * few / size, 2)
        out[key]["small"] = round(out[key]["risk"] * 3 * few / size, 2)
    return out


def taken_rows(taken, mk):
    """The kept results in the shape ratio_block wants."""
    mine = sorted((k, v) for k, v in (taken or {}).items() if k.split("|")[1] == mk)
    if not mine:
        return None
    runs = {"script": [[k[:10], v["net"], v["risk"]] for k, v in mine]}
    for a, b in RATIOS:
        runs[f"{a}:{b}"] = [[k[:10], v["r"][f"{a}:{b}"], v["risk"] * b] for k, v in mine]
    runs[SMALL] = [[k[:10], v["r"][SMALL], v["small"]] for k, v in mine if SMALL in v["r"]]
    return runs


def ratio_block(runs, since, days):
    """One market's table: every ratio on the same trades, next to what the script does now."""
    rows, half = [], {}
    for name, all_rows in runs.items():
        ts = [t for t in all_rows if t[0] >= since]
        if not ts:
            return '<p class="note">No trades in this window.</p>'
        per, run, top, dip = {}, 0.0, 0.0, 0.0
        for day, net, _ in ts:
            per[day] = per.get(day, 0) + net
            run += net
            top = max(top, run)
            dip = max(dip, top - run)
        sim = eval_sim(sorted(per.items()))
        end = sim["path"][-1]      # too close to the floor to trade again is as good as blown
        fails = sim["blows"] + (1 if not end[3] and end[1] - end[2] <= ACCT50["buffer"] else 0)
        won, lost = [t[1] for t in ts if t[1] > 0], [t[1] for t in ts if t[1] <= 0]
        up, down = (int(x) for x in name.split()[0].split(":")) if ":" in name else (0, 0)
        half[name] = (sum(t[1] for t in ts[: len(ts) // 2]), sum(t[1] for t in ts[len(ts) // 2:]))
        rows.append({"name": name, "net": run, "win": len(won) / len(ts) * 100, "need": down / (up + down) * 100 if up else None, "dip": dip,
                     "aw": sum(won) / len(won) if won else 0, "al": sum(lost) / len(lost) if lost else 0, "risk": sum(t[2] for t in ts) / len(ts), "p": sim["passes"], "b": fails, "n": len(ts)})
    base, rest = rows[0], sorted(rows[1:], key=lambda r: -r["net"])
    best = rest[0]
    few = base["n"] < 15
    tr = lambda r: (f'<tr{" class=now" if r is base else ""}><td><b>{"Script now" if r is base else r["name"]}</b></td><td class="{"good" if r["net"] >= 0 else "bad"}">{money(r["net"])}</td>'
                    f'<td>{r["win"]:.0f}%{f"<small>needs {r['need']:.0f}%</small>" if r["need"] else ""}</td><td>{money(r["aw"])}<small>{money(r["al"])}</small></td>'
                    f'<td>{money(r["risk"], False)}</td><td>{money(-r["dip"])}</td><td>{r["p"]} / {r["b"]}</td></tr>')
    if few:
        ahead = [r["name"] for r in rest if r["net"] > base["net"]]
        word = (f"{base['n']} {'replayed trades' if since else 'real trades so far'}, too few to change anything (wait for 15). "
                + (f"Ahead of the script for now: {', '.join(ahead)}." if ahead else "No ratio is ahead of the script for now."))
        big = [r["name"] for r in rest if r["net"] > base["net"] and r["risk"] > DAY_STOP]
        if big:
            word += f" But {' and '.join(big)} would risk more on one trade than the script's own ${DAY_STOP:,} daily stop allows, so {'it' if len(big) == 1 else 'they'} could only run with fewer contracts."
    elif best["net"] <= base["net"]:
        word = f"The script's own plan (sell in parts, keep a runner) beat every simple ratio over {days}. The closest was {best['name']}, {money(base['net'] - best['net'], False)} behind."
    else:
        both = all(half[best["name"]][i] > half["script"][i] for i in (0, 1))
        word = (f"{best['name']} made {money(best['net'] - base['net'], False)} more than the script over {days}, "
                + (f"but it lost {best['b']} practice account{'s' if best['b'] != 1 else ''} along the way and the script lost {base['b'] or 'none'}." if best["b"] > base["b"] else
                   "in both halves of the window and without losing more accounts, so it is worth a closer look." if both else "but only in one half of the window, so it may be luck."))
        if best["dip"] > base["dip"] * 1.2:
            word += f" Its deepest dip was bigger too ({money(best['dip'], False)} against {money(base['dip'], False)})."
    return (f'<p><b>{word}</b></p><div class="rtw"><table class="rt"><tr><th>Reward : risk</th><th>Total</th><th>Won</th><th>Avg win / loss</th><th>Avg risk</th><th>Deepest dip</th><th>Accounts passed / lost</th></tr>'
            + "".join(tr(r) for r in [base] + rest) + f'</table></div><p class="fine">{base["n"]} trades, {"the size we traded" if not since else "6 contracts"}. "Needs" is the win rate that breaks even before fees. Lost = a practice Select 50K account that hit its floor or got too close to keep trading.</p>')


def ratio_card(lab, now):
    views = []
    for key, m in TRADE_MARKETS.items():
        real = taken_rows((lab or {}).get("taken"), key)
        if real:
            views.append((f"{m['name']} · trades we took", ratio_block(real, "", "the trades we took")))
        runs = ((lab or {}).get(key) or {}).get("ratios")
        if runs:
            views += [(f"{m['name']} · {n} days", ratio_block(runs, (now - timedelta(days=n)).strftime("%Y-%m-%d"), f"{n} days")) for n in (60, 30)]
    if not views:
        return ""
    return ("""<style>.rtw{overflow-x:auto}.rt{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}.rt th{font-size:11px;font-weight:600;opacity:.7}
.rt th,.rt td{text-align:right;padding:8px 7px;border-bottom:1px solid rgba(128,128,128,.25);white-space:nowrap}.rt th:first-child,.rt td:first-child{text-align:left}.rt small{display:block;font-size:11px;opacity:.7}.rt tr.now td{background:rgba(249,184,98,.16)}</style>
<section class="card" id="m-ratio"><h2>Risk to reward: what if we used one target?</h2>""" + switcher(views, "ratio")
            + """<p class="fine"><b>Trades we took</b> uses the paper record since Dec 17 and grows with every new trade (the Dec 16 live day is left out: an order error decided it). Each trade counts on its own, even where a longer one would still have been open.
The 60 and 30 day views replay the script.</p><p class="fine">The same entries the script took, but all 6 contracts leave at one target or one stop. 3:1 means the target is 3 times as far as the stop.
2:2 and 3:3 pay the same as 1:1, but with the stop and the target both 2 or 3 times as wide, so each trade risks more.
"3:3 with 2" is 3:3 with 2 contracts instead of 6, so each trade risks about what the script risks now. If a candle touches both, it counts as a loss.
Yahoo 5-minute prices, no slippage. A short window can flatter a ratio by luck.</p></section>""")


def lab_data(now):
    """Re-runs the MAMBA rules on the last 60 days of 5-minute prices with several stop rules (cached 3 hours)."""
    lab = load_state("lab11", None)
    try:
        if lab and (now - datetime.fromisoformat(lab["built"])).total_seconds() < 3 * 3600:
            save_state("lab11", lab)  # keep it on the live site so the next run can reuse it
            return lab
    except Exception:
        pass
    try:
        M, L, SYMBOLS, load = _engine()
    except Exception as e:
        return lab or {"error": str(e)}
    out, prices = {"built": now.isoformat()}, {}
    for market in ("nasdaq", "gold"):
        try:
            data = {market: load(LAB_YAHOO.get(market, SYMBOLS[market]), "5m", "60d")}
            prices.update(data)
            cfg = L.configs(market)[-1][2]
        except Exception:
            continue
        ok = WINDOWS[market]["days"]
        stops, replays, skips, ratios, facts = {}, [], [], {}, []
        for label, extra in LAB_STOPS[market]:
            try:
                M.mamba(market, data, 60, **dict(cfg, **extra))
            except Exception:
                continue
            mine = [t for t in M.mamba.details if t["day"].weekday() in ok]
            per = {}
            for t in mine:
                per[t["day"].isoformat()] = round(per.get(t["day"].isoformat(), 0) + t["net"], 2)
            stops[label] = sorted(per.items())
            if label == LAB_BASE[market]:
                replays = [replay_item(t) for t in mine[-14:]]
                ratios = ratio_runs(M, mine, POINT_VALUE[market])
                facts = trade_facts(M, mine, cfg, POINT_VALUE[market])
                skips = [{"day": x["day"].isoformat(), "side": x["direction"], "time": x["time"].strftime("%H:%M"),
                          "why": x["why"], "net": x["net"]}
                         for x in getattr(M.mamba, "skips", []) if x["day"].weekday() in ok]
        out[market] = {"stops": stops, "replays": replays, "skips": skips, "ratios": ratios, "facts": facts}
    if (lab or {}).get("nasdaq") and "nasdaq" not in out:
        out["nasdaq"] = lab["nasdaq"]
    if (lab or {}).get("gold") and "gold" not in out:
        out["gold"] = lab["gold"]
    if "nasdaq" not in out and "gold" not in out:      # prices did not load: try again next time instead of remembering nothing
        return lab or {"error": "prices did not load"}
    out["taken"] = (lab or {}).get("taken", {})
    try:
        out["taken"] = taken_runs(M, prices, out["taken"])
    except Exception as e:
        print("ratios on real trades", type(e).__name__, str(e)[:120])
    save_state("lab11", out)
    return out


def eval_sim(days_net, acct=None):
    """Runs the days through a Tradeify Select 50K evaluation the way the live scripts trade it:
    $2,000 end-of-day trailing drawdown (no lock during the evaluation), $3,000 target,
    best day at most 40% of the profit, 3+ trading days (days with no trade don't count), the scripts' own
    $1,250 daily stop, and no new trades within $250 of the floor. After a pass or a blown account a fresh
    $50K evaluation starts (like the scripts' backtest cycle mode)."""
    A = acct or ACCT50
    r = {"passes": 0, "blows": 0, "path": [], "evals": [], "real": [], "skipped": 0}
    bal = peak = A["start"]
    days, start = [], None
    for d, n in days_net:
        floor = peak - A["dd"]
        if bal - floor <= A["buffer"]:      # too close to the floor: the script sits out
            r["skipped"] += 1
            r.setdefault("sat_out", []).append((d, n))
            r["real"].append((d, 0.0))
            r["path"].append((d, bal, floor, ""))
            continue
        if n < -A["day_stop"]:
            r.setdefault("capped", []).append((d, n))
        n = max(n, -A["day_stop"])
        start = start or d
        bal += n
        r["real"].append((d, n))
        if n:
            days.append(n)
        peak = max(peak, bal)
        floor = peak - A["dd"]
        prof = bal - A["start"]
        ev = ""
        if bal <= floor:
            ev = "blown"
        elif prof >= A["target"] and len(days) >= 3 and max(days) <= A["cons"] * prof:
            ev = "passed"
        r["path"].append((d, bal, floor, ev))
        if ev:
            r["passes" if ev == "passed" else "blows"] += 1
            r["evals"].append((ev, start, d, len(days)))
            bal = peak = A["start"]
            days, start = [], None
    if start:
        r["evals"].append(("going", start, days_net[-1][0] if days_net else "", len(days)))
    r["open_bal"] = bal
    return r


def lab_combos(stops, since, acct=None):
    A = acct or ACCT50
    out = []
    for si, (label, days) in enumerate(stops.items()):
        base = [(d, n) for d, n in days if d >= since]
        for c in A["contracts"]:
            sim = eval_sim([(d, n * c / 6) for d, n in base], A)
            daily = [n for _, n in sim["real"]]
            run = top = dd = 0.0
            for n in daily:
                run += n
                top = max(top, run)
                dd = max(dd, top - run)
            out.append({"stop": label, "si": si, "c": c, "net": sum(daily), "dd": dd, "passes": sim["passes"],
                        "blows": sim["blows"], "wins": sum(1 for n in daily if n > 0),
                        "days": sum(1 for n in daily if n), "worst": min(daily) if daily else 0,
                        "curve": daily, "sim": sim})
    return out


def account_svg(x, color, acct=None):
    """The evaluation balance day by day with its trailing floor; resets after a pass or a blown account."""
    A = acct or ACCT50
    START, TGT = A["start"], A["start"] + A["target"]
    path = x["sim"]["path"]
    if not path:
        return ""
    W, H = 900, 320
    vals = [b for _, b, _, _ in path] + [f for _, _, f, _ in path] + [TGT]
    lo, hi = min(vals) - 100, max(vals) + 100
    fx = lambda i: 80 + i * (W - 110) / max(len(path) - 1, 1)
    fy = lambda v: 25 + (H - 65) * (1 - (v - lo) / (hi - lo))
    out = ""
    for v, lab, col in ((TGT, f"target ${TGT:,}", "#16a34a"), (START, f"${START:,}", "#8a8782")):
        out += (f'<line x1="80" x2="{W - 30}" y1="{fy(v):.1f}" y2="{fy(v):.1f}" stroke="{col}" stroke-dasharray="6 6"/>'
                f'<text x="74" y="{fy(v) + 6:.1f}" font-size="17" fill="{col}" text-anchor="end">{lab.split()[-1]}</text>')
    segs, cur = [], []
    for i, (d, b, f, ev) in enumerate(path):
        cur.append((i, b, f))
        if ev:
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)
    for sg in segs:
        out += (f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(f):.1f}" for i, _, f in sg)}" fill="none" stroke="#dc2626" '
                f'stroke-width="2.5" stroke-dasharray="4 4"/><polyline points="{" ".join(f"{fx(i):.1f},{fy(b):.1f}" for i, b, _ in sg)}" '
                f'fill="none" stroke="{color}" stroke-width="3.5"/>')
    for i, (d, b, f, ev) in enumerate(path):
        if ev:
            c2 = "#16a34a" if ev == "passed" else "#dc2626"
            out += (f'<circle cx="{fx(i):.1f}" cy="{fy(b):.1f}" r="9" fill="{c2}" stroke="#fff" stroke-width="2"/>'
                    f'<text x="{fx(i):.1f}" y="{fy(b) - 14:.1f}" font-size="17" font-weight="700" fill="{c2}" '
                    f'text-anchor="middle">{"PASS" if ev == "passed" else "BLOWN"}</text>')
    out += (f'<text x="80" y="{H - 8}" font-size="17" fill="#8a8782">{path[0][0][5:]}</text><text x="{W - 30}" y="{H - 8}" '
            f'font-size="17" fill="#8a8782" text-anchor="end">{path[-1][0][5:]}</text>')
    return f'<svg viewBox="0 0 {W} {H}">{out}</svg>'


def evals_text(x):
    bits = []
    for ev, a, b, n in x["sim"]["evals"]:
        if ev == "going":
            bits.append(f"still going since {a[5:]} ({n} trading days, balance {money(x['sim']['open_bal'], False)})")
        else:
            bits.append(f"{'✅ passed' if ev == 'passed' else '❌ blown'} {a[5:]} → {b[5:]} ({n} trading days)")
    sk = x["sim"]["skipped"]
    return "; ".join(bits) + (f"; sat out {sk} day{'s' if sk != 1 else ''} too close to the floor" if sk else "")


def _k(v):
    return (("+" if v > 0 else "−" if v < 0 else "") + (f"${abs(v) / 1000:.1f}K" if abs(v) >= 1000 else f"${abs(v):,.0f}"))


def lab_block(market, stops, since, label_days, acct=None):
    A = acct or ACCT50
    DD, NAME = A["dd"], A["name"]
    combos = lab_combos(stops, since, A)
    if not combos:
        return '<p class="note">No data yet.</p>'
    names = list(stops)
    cur = next((x for x in combos if x["stop"] == LAB_BASE[market] and x["c"] == A["cur_c"]), combos[0])
    safe = [x for x in combos if x["blows"] == 0 and x["dd"] < DD * 0.8]
    best = max(safe, key=lambda x: x["net"]) if safe else None
    wild = max(combos, key=lambda x: x["net"])
    top_abs = max(abs(x["net"]) for x in combos) or 1

    def cell(x, kind):
        if kind == "net":
            k = min(abs(x["net"]) / top_abs, 1)
            bg = f"rgba(22,163,74,{.1 + k * .55:.2f})" if x["net"] >= 0 else f"rgba(220,38,38,{.1 + k * .55:.2f})"
            txt = _k(x["net"]) + (f'<i class="bl">✕{x["blows"]}</i>' if x["blows"] else "")
        else:
            bg = ("rgba(220,38,38,.55)" if x["dd"] >= DD else "rgba(217,119,6,.4)" if x["dd"] >= DD * .75
                  else "rgba(22,163,74,.3)")
            txt = f"${x['dd']:,.0f}"
        mark = " cur" if x is cur else " best" if x is best else ""
        return f'<td class="hc{mark}" style="background:{bg}">{txt}</td>'

    def grid(kind):
        head = "<tr><th>Stop rule ↓ · contracts →</th>" + "".join(f"<th>{c}</th>" for c in A["contracts"]) + "</tr>"
        rows = ""
        for s in names:
            rows += f"<tr><th>{esc(s)}</th>" + "".join(cell(x, kind) for x in combos if x["stop"] == s) + "</tr>"
        return f'<div class="hscroll"><table class="hm">{head}{rows}</table></div>'

    # scatter: worst drawdown vs result
    W, H = 900, 380
    mx = max(max(x["dd"] for x in combos), DD * 1.2)
    lo, hi = min(min(x["net"] for x in combos), 0), max(max(x["net"] for x in combos), 1)
    sx = lambda v: 70 + v / mx * (W - 100)
    sy = lambda v: 20 + (H - 70) * (1 - (v - lo) / (hi - lo))
    dots = "".join(f'<circle cx="{sx(x["dd"]):.1f}" cy="{sy(x["net"]):.1f}" r="{4 + x["c"] * .9:.1f}" '
                   f'fill="{LAB_COLORS[x["si"] % len(LAB_COLORS)]}" fill-opacity=".55" stroke="{LAB_COLORS[x["si"] % len(LAB_COLORS)]}">'
                   f'<title>{x["c"]} contracts · {esc(x["stop"])}: {_k(x["net"])}, worst drawdown ${x["dd"]:,.0f}, '
                   f'{x["passes"]} passed / {x["blows"]} blown</title></circle>' for x in combos)
    ring = "".join(f'<circle cx="{sx(x["dd"]):.1f}" cy="{sy(x["net"]):.1f}" r="{9 + x["c"] * .9:.1f}" fill="none" '
                   f'stroke="#111" stroke-width="2.5"/><text x="{sx(x["dd"]) + 14 + x["c"]:.1f}" y="{sy(x["net"]) - 8:.1f}" '
                   f'font-size="20" font-weight="700" fill="#111">{t}</text>'
                   for x, t in ((cur, "now"), (best, "best safe")) if x)
    scatter = (f'<svg viewBox="0 0 {W} {H}"><line x1="{sx(DD):.1f}" x2="{sx(DD):.1f}" y1="15" y2="{H - 45}" '
               f'stroke="#dc2626" stroke-dasharray="8 6" stroke-width="2"/><text x="{sx(DD) + 6:.1f}" y="34" '
               f'font-size="19" fill="#dc2626">${DD:,} = account blown</text>'
               f'<line x1="70" x2="{W - 30}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" stroke="#d6d3cd"/>'
               f'<text x="{W / 2:.0f}" y="{H - 10}" font-size="19" fill="#8a8782" text-anchor="middle">worst drawdown '
               f'from a high →</text><text x="62" y="{sy(hi):.1f}" font-size="18" fill="#8a8782" text-anchor="end">'
               f'{_k(hi)}</text><text x="62" y="{sy(lo) + 6:.1f}" font-size="18" fill="#8a8782" text-anchor="end">{_k(lo)}</text>'
               f'{dots}{ring}</svg>')
    legend = "".join(f'<span><i class="lt" style="background:{LAB_COLORS[i % len(LAB_COLORS)]}"></i>{esc(s)}</span>'
                     for i, s in enumerate(names))

    # top combos bar chart
    top = sorted(combos, key=lambda x: -x["net"])[:10]
    bw = max(abs(x["net"]) for x in top) or 1
    bars = "".join(f'<div class="tb"><span class="tbl">{x["c"]}× · {esc(x["stop"])}</span><span class="tbb">'
                   f'<b style="width:{max(abs(x["net"]) / bw * 100, 2):.0f}%;background:'
                   f'{"#16a34a" if x["blows"] == 0 else "#dc2626"}"></b></span><span class="tbv">{_k(x["net"])}'
                   f'{" · blew " + str(x["blows"]) if x["blows"] else ""}</span></div>' for x in top)

    # equity curves
    def curve_svg(sel):
        W2, H2 = 900, 300
        allv = [0.0]
        lines = []
        for x, col, name in sel:
            run, pts = 0.0, [0.0]
            for n in x["curve"]:
                run += n
                pts.append(run)
            allv += pts
            lines.append((pts, col, name))
        lo2, hi2 = min(allv), max(allv) or 1
        n = max(len(p) for p, _, _ in lines)
        fx = lambda i: 70 + i * (W2 - 100) / max(n - 1, 1)
        fy = lambda v: 30 + (H2 - 70) * (1 - (v - lo2) / ((hi2 - lo2) or 1))
        out = (f'<line x1="70" x2="{W2 - 30}" y1="{fy(0):.1f}" y2="{fy(0):.1f}" stroke="#d6d3cd"/>'
               f'<text x="62" y="{fy(hi2) + 6:.1f}" font-size="18" fill="#8a8782" text-anchor="end">{_k(hi2)}</text>'
               f'<text x="62" y="{fy(lo2) + 6:.1f}" font-size="18" fill="#8a8782" text-anchor="end">{_k(lo2)}</text>')
        for k, (pts, col, name) in enumerate(lines):
            out += (f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in enumerate(pts))}" fill="none" '
                    f'stroke="{col}" stroke-width="3.5"/><rect x="{80 + k * 290}" y="2" width="18" height="18" rx="4" '
                    f'fill="{col}"/><text x="{104 + k * 290}" y="17" font-size="18" fill="#1b1a18">{esc(name)}</text>')
        return f'<svg viewBox="0 0 {W2} {H2}">{out}<text x="{W2 / 2:.0f}" y="{H2 - 8}" font-size="18" fill="#8a8782" text-anchor="middle">trading days →</text></svg>'

    sel = [(cur, "#2563eb", A["cur_label"])]
    if best and best is not cur:
        sel.append((best, "#16a34a", f"Best safe: {best['c']}× {best['stop'][:14]}"))
    if wild not in (cur, best):
        sel.append((wild, "#dc2626", f"Most profit: {wild['c']}× {wild['stop'][:14]}"))

    def line(x):
        return (f"<b>{x['c']} contracts, {esc(x['stop'])}</b>: {_k(x['net'])}, {x['wins']} of {x['days']} days won, "
                f"worst day {_k(x['worst'])}, worst drawdown ${x['dd']:,.0f}, evals {x['passes']} passed / {x['blows']} blown"
                f"<div class=\"ks2\">{esc(evals_text(x))}</div>")
    pick = f'<li class="good"><span>✅</span><div>Best safe pick: {line(best)}</div></li>' if best else \
        f'<li class="warn"><span>⚠️</span><div>No combination stayed safely inside the ${DD:,} drawdown.</div></li>'
    return f"""<ul class="lessons"><li><span>📍</span><div>{A['cur_word']}: {line(cur)}</div></li>{pick}
<li class="{"warn" if wild["blows"] else "good"}"><span>{"⚠️" if wild["blows"] else "💰"}</span><div>Most profit: {line(wild)}</div></li></ul>
<h3 class="wh">{NAME} account, {A['cur_desc']}</h3><div class="chart">{account_svg(cur, "#2563eb", A)}</div>
<p class="fine">Blue = the evaluation balance at the end of each day; red dashed = the trailing drawdown floor (it rises with
new highs and never locks during the evaluation). A fresh {NAME} evaluation starts after each PASS or BLOWN.</p>
{f'<h3 class="wh">{NAME} account with the best safe pick ({best["c"]}×, {esc(best["stop"])})</h3><div class="chart">{account_svg(best, "#16a34a", A)}</div>' if best and best is not cur else ""}
<h3 class="wh">Result by stop rule and contracts ({label_days})</h3>{grid("net")}
<p class="fine">Green = made money, red = lost; ✕ = how many {NAME} evals that setting would have blown. Outlined blue = {A['cur_note']}. Outlined green = best safe pick (no blown evals, drawdown under ${DD * .8:,.0f}).</p>
<h3 class="wh">Worst drawdown from a high</h3>{grid("dd")}
<p class="fine">Red = ${DD:,} or more (the {NAME} limit), amber = ${DD * .75:,.0f}-{DD:,}, green = under ${DD * .75:,.0f}.</p>
<h3 class="wh">Risk vs reward</h3><div class="chart">{scatter}</div><div class="legend2">{legend}</div>
<p class="fine">Each dot is one setting: further right = deeper drawdown, higher = more profit, bigger dot = more contracts.
The best settings sit high and left of the red line.</p>
<h3 class="wh">Top 10 settings by profit</h3>{bars}
<h3 class="wh">Running profit: now vs the alternatives</h3><div class="chart">{curve_svg(sel)}</div>"""


def whatif_html(now):
    lab = lab_data(now)
    views = []
    for key, m in TRADE_MARKETS.items():
        st = (lab or {}).get(key, {}).get("stops")
        if not st:
            continue
        for n in (60, 30):
            since = (now - timedelta(days=n)).strftime("%Y-%m-%d")
            views.append((f"{m['name']} · {n} days", lab_block(key, st, since, f"last {n} days")))
    body = switcher(views, "lab") if views else f'<p class="note">The what-if lab could not run: {esc((lab or {}).get("error", "no data"))}</p>'
    built = (lab or {}).get("built", "")[:16].replace("T", " ")
    return f"""<div class="mkt" id="m-lab">
<header><div><div class="kicker">WHAT-IF LAB</div><h1>Contracts × stop loss</h1></div>
<div class="updated">Re-run {esc(built)} NY</div></header>
<section class="card">{body}
<p class="fine">How it works: the Select script's own entry and exit rules are re-run on the last 60 days of 5-minute
Yahoo prices with each stop rule, then every day goes through a Tradeify Select 50K evaluation the way the script trades it:
$2,000 end-of-day trailing drawdown (no lock during the evaluation; the $50,100 lock is funded-only), $3,000 target, best day at most 40% of the profit, 3+ trading days,
the script's own $1,250 daily stop, and no new trades within $250 of the floor. A fresh evaluation starts after each pass
or blown account. The Nasdaq script caps its stop at 60 points; the gold script has no cap. "Cap" = the stop is never further than that from the entry; "room" = extra distance past the breakout
candle. Results for other contract counts are scaled from 6 contracts (2/2/1/1 split kept in proportion). Only the script's
own days count (Nasdaq Mon-Thu, gold Sun-Thu nights). Past results
on a short window can flatter a setting by luck; this is a research tool, not advice.</p></section>
{ratio_card(lab, now)}
{funded_html(now)}
</div>"""


REPLAY_JS = """<script>
(() => {
  const R = __REPLAY__;
  const box = document.getElementById('rp'), sel = document.getElementById('rpsel'), btn = document.getElementById('rpplay'),
        rng = document.getElementById('rprange'), spd = document.getElementById('rpspeed'), info = document.getElementById('rpinfo');
  if (!R.length) { box.innerHTML = '<p class="note">No replays yet.</p>'; return; }
  sel.innerHTML = R.map((t, i) => '<option value="' + i + '">' + t.m + ' ' + t.day + ' · ' + t.side + ' · ' + (t.net >= 0 ? '+' : '−') + '$' + Math.abs(t.net).toFixed(0) + '</option>').join('');
  let tr, k = 0, timer = null;
  const W = 900, H = 420, L = 70, Rm = 20, T = 20, B = 40;
  const draw = () => {
    const bars = tr.bars, n = bars.length, d = tr.side === 'long' ? 1 : -1, pv = tr.m === 'Nasdaq' ? 2 : 10;
    let lo = Math.min(...bars.map(b => b[3]), tr.stop), hi = Math.max(...bars.map(b => b[2]), tr.stop);
    tr.targets.forEach(t => { if (t >= lo - (hi - lo) * .4 && t <= hi + (hi - lo) * .4) { lo = Math.min(lo, t); hi = Math.max(hi, t); } });
    const pad = (hi - lo) * .05; lo -= pad; hi += pad;
    const x = i => L + (i + .5) * (W - L - Rm) / n, y = v => T + (H - T - B) * (1 - (v - lo) / (hi - lo)), bw = Math.max((W - L - Rm) / n * .7, 1.5);
    let s = '';
    for (let v of [lo, (lo + hi) / 2, hi]) s += '<text x="' + (L - 6) + '" y="' + (y(v) + 6) + '" font-size="17" fill="#8a8782" text-anchor="end">' + v.toFixed(v > 1000 ? 0 : 1) + '</text>';
    const ei = bars.findIndex(b => b[0] === tr.et);
    const line = (v, col, lab, dash) => { if (v < lo || v > hi) return; s += '<line x1="' + L + '" x2="' + (W - Rm) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="' + col + '" stroke-width="2" ' + (dash ? 'stroke-dasharray="7 5"' : '') + '/><text x="' + (W - Rm - 4) + '" y="' + (y(v) - 5) + '" font-size="16" fill="' + col + '" text-anchor="end">' + lab + '</text>'; };
    if (k >= ei && ei >= 0) { line(tr.entry, '#2563eb', 'entry ' + tr.entry); line(tr.stop, '#dc2626', 'stop ' + tr.stop, true);
      tr.targets.forEach((t, j) => line(t, '#16a34a', (j < 3 ? 'T' + (j + 1) : 'runner') + ' ' + t, true)); }
    for (let i = 0; i <= Math.min(k, n - 1); i++) { const b = bars[i], up = b[4] >= b[1], col = up ? '#16a34a' : '#dc2626';
      s += '<line x1="' + x(i) + '" x2="' + x(i) + '" y1="' + y(b[2]) + '" y2="' + y(b[3]) + '" stroke="' + col + '"/>' +
           '<rect x="' + (x(i) - bw / 2) + '" y="' + y(Math.max(b[1], b[4])) + '" width="' + bw + '" height="' + Math.max(Math.abs(y(b[1]) - y(b[4])), 1) + '" fill="' + col + '"/>'; }
    let banked = 0, left = 6, shown = [];
    tr.fills.forEach(f => { const fi = bars.findIndex(b => b[0] === f[0]); if (fi >= 0 && fi <= k) { banked += f[4]; left -= f[2]; shown.push(f);
      s += '<circle cx="' + x(fi) + '" cy="' + y(f[3]) + '" r="8" fill="' + (f[4] >= 0 ? '#16a34a' : '#dc2626') + '" stroke="#fff" stroke-width="2"/><text x="' + x(fi) + '" y="' + (y(f[3]) - 12) + '" font-size="15" font-weight="700" text-anchor="middle" fill="#111">' + f[1] + '</text>'; } });
    if (ei >= 0 && k >= ei) s += '<circle cx="' + x(ei) + '" cy="' + y(tr.entry) + '" r="8" fill="#2563eb" stroke="#fff" stroke-width="2"/>';
    const cur = bars[Math.min(k, n - 1)];
    const open = (ei >= 0 && k >= ei && left > 0) ? d * (cur[4] - tr.entry) * pv * left : 0;
    s += '<text x="' + L + '" y="' + (H - 10) + '" font-size="17" fill="#8a8782">' + bars[0][0] + '</text><text x="' + (W - Rm) + '" y="' + (H - 10) + '" font-size="17" fill="#8a8782" text-anchor="end">' + bars[n - 1][0] + '</text>';
    box.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '">' + s + '</svg>';
    const pl = banked + open;
    info.innerHTML = '<b>' + cur[0] + '</b> · ' + (k < ei ? 'waiting for the setup' : left > 0 ? left + ' contracts open' : 'trade closed') +
      ' · P&L <b class="' + (pl >= 0 ? 'good' : 'bad') + '">' + (pl >= 0 ? '+' : '−') + '$' + Math.abs(pl).toFixed(0) + '</b>' +
      (shown.length ? ' · ' + shown.map(f => f[1] + ' ' + (f[4] >= 0 ? '+' : '−') + '$' + Math.abs(f[4]).toFixed(0)).join(', ') : '');
    rng.value = k;
  };
  const load = i => { tr = R[i]; k = 0; rng.max = tr.bars.length - 1; stop(); draw(); };
  const stop = () => { clearInterval(timer); timer = null; btn.textContent = '▶ Play'; };
  btn.onclick = () => { if (timer) return stop(); if (k >= tr.bars.length - 1) k = 0;
    btn.textContent = '❚❚ Pause'; timer = setInterval(() => { if (k >= tr.bars.length - 1) return stop(); k++; draw(); }, 420 / +spd.value); };
  rng.oninput = () => { k = +rng.value; draw(); };
  sel.onchange = () => load(+sel.value);
  load(0);
})();
</script>"""


def replay_html(now):
    lab = lab_data(now)
    items = []
    for key, m in TRADE_MARKETS.items():
        for t in (lab or {}).get(key, {}).get("replays", []):
            items.append(dict(t, m=m["name"]))
    items.sort(key=lambda t: t["day"], reverse=True)
    js = REPLAY_JS.replace("__REPLAY__", json.dumps(items).replace("</", "<\\/"))
    return f"""<div class="mkt" id="m-replay">
<header><div><div class="kicker">TRADE REPLAY</div><h1>Watch a trade play out</h1></div></header>
<section class="card"><div class="rpc"><select id="rpsel"></select><button id="rpplay" class="sw on">▶ Play</button>
<select id="rpspeed"><option value="1">1×</option><option value="3" selected>3×</option><option value="8">8×</option></select></div>
<div class="chart" id="rp"></div><input type="range" id="rprange" min="0" value="0" class="rpr"><div id="rpinfo" class="note"></div>
<p class="fine">The last 14 trades of each script from the MAMBA replay (5-minute Yahoo candles, which can differ a little from
TradingView). Blue = entry, red dashed = stop, green dashed = targets; dots = each exit as it happens. Press Play or drag the bar.</p>
</section></div>""", js


def calendar_html(now):
    cards = ""
    log = read_csv("paper-trading/mamba.csv")
    for key, m in TRADE_MARKETS.items():
        days = {r["day"]: float(r["net"]) for r in log if r["market"] == key
                and datetime.strptime(r["day"], "%Y-%m-%d").weekday() in WINDOWS[key]["days"]}
        real = {t["day"]: t["net"] for t in trades(m) if t["kind"] in ACCOUNT_KINDS + ("Live eval",)}
        days.update(real)
        if not days:
            continue
        top = max(abs(v) for v in days.values()) or 1
        first = datetime.strptime(min(days), "%Y-%m-%d").date().replace(day=1)
        months, d = [], first
        while d <= now.date():
            months.append(d)
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
        html_m = ""
        for mo in reversed(months):
            nxt = (mo.replace(day=28) + timedelta(days=4)).replace(day=1)
            cells = '<div class="cw">M</div><div class="cw">T</div><div class="cw">W</div><div class="cw">T</div>' \
                    '<div class="cw">F</div><div class="cw">S</div><div class="cw">S</div>' + '<div></div>' * mo.weekday()
            tot, won, n = 0.0, 0, 0
            d = mo
            while d < nxt:
                k = d.isoformat()
                if k in days:
                    v = days[k]
                    tot += v
                    n += 1
                    won += v > 0
                    a = .18 + min(abs(v) / top, 1) * .7
                    bg = f"rgba(22,163,74,{a:.2f})" if v >= 0 else f"rgba(220,38,38,{a:.2f})"
                    cells += (f'<div class="cd2{" real" if k in real else ""}" style="background:{bg}" title="{k}: '
                              f'{money(v)}{" (real)" if k in real else " (replay)"}"><b>{d.day}</b><span>{_k(v)}</span></div>')
                elif d.weekday() in WINDOWS[key]["days"] and d <= now.date():
                    cells += f'<div class="cd2 none"><b>{d.day}</b><span>—</span></div>'
                else:
                    cells += f'<div class="cd2 off"><b>{d.day}</b></div>'
                d += timedelta(days=1)
            html_m += (f'<div class="mo"><div class="moh"><b>{mo:%B %Y}</b><span class="{"good" if tot >= 0 else "bad"}">'
                       f'{money(tot)}</span><span class="ks2">{won}/{n} days won</span></div><div class="cg">{cells}</div></div>')
        cards += f'<section class="card"><h2>{esc(m["label"])}</h2>{html_m}</section>'
    return f"""<div class="mkt" id="m-cal">
<header><div><div class="kicker">CALENDAR</div><h1>Every trading day</h1></div></header>
{cards}
<p class="fine" style="color:rgba(255,255,255,.55)">Green = a winning day, red = a losing day (stronger = bigger). Gold outline = the
real paper or live result; the rest are the MAMBA replay. "—" = a script day with no trade. Hover or long-press a day for the number.</p>
</div>"""


NEWS_GROUPS = [("CPI", "CPI"), ("PPI", "PPI"), ("Jobs report", "Non-Farm|Unemployment Rate|Average Hourly"),
               ("Jobless claims", "Claims"), ("Retail sales", "Retail Sales"), ("Fed", "FOMC|Federal Funds|Fed Chair|Powell"),
               ("GDP", "GDP"), ("PCE", "PCE"), ("ISM / PMI", "ISM|PMI"), ("Consumer mood", "Sentiment|Confidence")]


def intraday(symbol):
    r = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=5d&interval=5m",
                       timeout=20))["chart"]["result"][0]
    return {datetime.fromtimestamp(t, NY).strftime("%Y-%m-%d %H:%M"): c
            for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c is not None}


def news_impact_html(now):
    st = load_state("news-impact", {}) or {}
    events = [e for e in ff_events(now) if e["impact"] == "High" and not e["allday"] and e["dt"] <= now - timedelta(minutes=65)]
    need = [e for e in events if f'{e["dt"]:%Y-%m-%d %H:%M}|{e["title"]}' not in st]
    if need:
        bars = {}
        for s in ("NQ=F", "GC=F"):
            try:
                bars[s] = intraday(s)
            except Exception:
                bars[s] = {}
        for e in need:
            def px(sym, mins):
                return bars[sym].get((e["dt"] + timedelta(minutes=mins)).strftime("%Y-%m-%d %H:%M"))
            row = {"title": e["title"], "dt": e["dt"].isoformat(), "forecast": e["forecast"], "previous": e["previous"]}
            for sym, k in (("NQ=F", "nq"), ("GC=F", "g")):
                b0, b5, b60 = px(sym, -5), px(sym, 0), px(sym, 55)
                row[k + "5"] = round(b5 - b0, 2) if b0 and b5 else None
                row[k + "60"] = round(b60 - b0, 2) if b0 and b60 else None
            if row["nq60"] is not None or row["g60"] is not None:
                st[f'{e["dt"]:%Y-%m-%d %H:%M}|{e["title"]}'] = row
        save_state("news-impact", st)
    rows = sorted(st.values(), key=lambda r: r["dt"], reverse=True)

    def mv(v, unit):
        return "—" if v is None else f'<span class="{"good" if v >= 0 else "bad"}">{v:+,.0f}{unit}</span>'
    table = "".join(f'<tr><td>{datetime.fromisoformat(r["dt"]):%b %-d %-I:%M %p}</td><td>{esc(r["title"])}<div class="ks2">'
                    f'f {esc(r["forecast"] or "—")} · p {esc(r["previous"] or "—")}</div></td><td>{mv(r["nq5"], "")}</td>'
                    f'<td>{mv(r["nq60"], "")}</td><td>{mv(r["g60"], "")}</td></tr>' for r in rows[:40])
    agg = []
    for name, pat in NEWS_GROUPS:
        xs = [r for r in rows if re.search(pat, r["title"])]
        nq = [abs(r["nq60"]) for r in xs if r["nq60"] is not None]
        g = [abs(r["g60"]) for r in xs if r["g60"] is not None]
        if nq or g:
            agg.append((name, sum(nq) / len(nq) if nq else 0, sum(g) / len(g) if g else 0, len(xs)))
    agg.sort(key=lambda a: -a[1])
    top = max([a[1] for a in agg] or [1]) or 1
    topg = max([a[2] for a in agg] or [1]) or 1
    bars_html = "".join(f'<div class="tb"><span class="tbl">{esc(n)} <i class="ks2">({c})</i></span><span class="tbb">'
                        f'<b style="width:{a / top * 100:.0f}%;background:#2563eb"></b></span><span class="tbv">{a:,.0f} pts</span></div>'
                        f'<div class="tb"><span class="tbl"></span><span class="tbb"><b style="width:{gg / topg * 100:.0f}%;'
                        f'background:#d97706"></b></span><span class="tbv">${gg:,.1f}</span></div>' for n, a, gg, c in agg)
    return f"""<div class="mkt" id="m-news">
<header><div><div class="kicker">NEWS IMPACT</div><h1>What big news does to the market</h1></div></header>
<section class="card"><h2>Average move in the hour after (bigger = more dangerous for the scripts)</h2>
{bars_html or '<p class="note">Builds up as releases happen.</p>'}
<div class="legend2"><span><i class="lt" style="background:#2563eb"></i>Nasdaq futures (points)</span>
<span><i class="lt" style="background:#d97706"></i>Gold futures ($ per ounce)</span></div></section>
<section class="card"><h2>Every high-impact US release</h2><div class="hscroll"><table><tr><th>When (NY)</th><th>Release</th>
<th>NQ 5 min</th><th>NQ 1 hour</th><th>Gold 1 hour</th></tr>{table}</table></div>
<p class="fine">From the Forex Factory calendar (forecast f, previous p) and 5-minute Yahoo prices: the move from just before the
release to 5 minutes and 1 hour after. The free calendar does not include the actual number, so this shows the market's reaction
instead. It starts with this week and grows every week (kept in My OS's saved history).</p></section>
</div>"""


LAB_CSS = """
.hscroll { overflow-x: auto; }
table.hm { border-collapse: separate; border-spacing: 3px; font-size: 12px; }
table.hm th { font-size: 10.5px; text-transform: none; letter-spacing: 0; padding: 4px; border: 0; white-space: nowrap; }
table.hm td.hc { text-align: center; padding: 7px 5px; border-radius: 7px; font-weight: 700; border: 0; min-width: 52px;
                 font-variant-numeric: tabular-nums; }
table.hm td.cur { outline: 3px solid #2563eb; } table.hm td.best { outline: 3px solid #16a34a; }
.bl { font-style: normal; display: block; font-size: 10px; color: #7f1d1d; }
.legend2 { display: flex; flex-wrap: wrap; gap: 10px; font-size: 11.5px; color: #55534f; margin-top: 6px; }
.legend2 span { display: flex; align-items: center; gap: 5px; } .legend2 .lt { margin-top: 0; }
.tb { display: grid; grid-template-columns: minmax(0, 1.3fr) 1fr 110px; gap: 8px; align-items: center; font-size: 12px; padding: 3px 0; }
.tbl { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tbb { height: 10px; background: #f1efea; border-radius: 999px; overflow: hidden; } .tbb b { display: block; height: 100%; border-radius: 999px; }
.tbv { font-weight: 700; font-variant-numeric: tabular-nums; text-align: right; }
.ks2 { font-size: 11px; color: #8a8782; font-style: normal; }
.swrow { display: flex; gap: 5px; flex-wrap: wrap; margin: 0 0 10px; }
.sw { border: 1px solid #e2ded6; background: #f7f6f3; color: #1b1a18; font: 600 12px -apple-system, sans-serif;
      padding: 5px 11px; border-radius: 999px; cursor: pointer; }
.sw.on { background: #1b1a18; color: #fff; border-color: #1b1a18; }
.rpc { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; }
.rpc select { font: 13px -apple-system, sans-serif; padding: 5px 8px; border-radius: 8px; border: 1px solid #e2ded6; max-width: 100%; }
.rpr { width: 100%; accent-color: #2563eb; }
.mo { margin-bottom: 14px; }
.moh { display: flex; gap: 10px; align-items: baseline; margin-bottom: 6px; font-size: 13px; }
.cg { display: grid; grid-template-columns: repeat(7, 1fr); gap: 3px; }
.cw { font-size: 10px; color: #8a8782; text-align: center; }
.cd2 { border-radius: 7px; min-height: 40px; padding: 3px 4px; font-size: 10px; display: flex; flex-direction: column; }
.cd2 b { font-size: 10px; color: #55534f; } .cd2 span { font-weight: 700; font-size: 9.5px; margin-top: auto; color: #1b1a18; white-space: nowrap; letter-spacing: -.02em; }
.cd2.real { box-shadow: inset 0 0 0 2.5px #d4a017; } .cd2.none { background: #f4f2ee; } .cd2.off { background: transparent; opacity: .4; }
"""




# ====================================================================== CRYPTO: HYPERLIQUID + WHALES

HL_COINS = ["BTC", "ETH", "SOL", "HYPE", "XRP", "DOGE", "SUI", "BNB"]


def hyperliquid_card():
    try:
        req = urllib.request.Request("https://api.hyperliquid.xyz/info", data=b'{"type":"metaAndAssetCtxs"}',
                                     headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20, context=SSL) as r:
            meta, ctx = json.loads(r.read())
    except Exception:
        return '<div class="dim">Hyperliquid is unavailable right now.</div>'
    rows = []
    for u, c in zip(meta["universe"], ctx):
        try:
            px, prev = float(c["markPx"]), float(c["prevDayPx"])
            rows.append({"name": u["name"], "px": px, "chg": (px - prev) / prev * 100 if prev else 0,
                         "fund": float(c["funding"]) * 24 * 365 * 100, "oi": float(c["openInterest"]) * px,
                         "vol": float(c["dayNtlVlm"])})
        except Exception:
            continue
    by = {r["name"]: r for r in rows}

    def fmt_usd(v):
        return f"${v / 1e9:.2f}B" if v >= 1e9 else f"${v / 1e6:.0f}M"

    def row(r):
        fc = "down" if r["fund"] > 30 else "up" if r["fund"] < 0 else ""
        return (f'<tr><td><b>{esc(r["name"])}</b></td><td>{r["px"]:,.{2 if r["px"] >= 1 else 4}f}</td>'
                f'<td class="{"up" if r["chg"] >= 0 else "down"}">{r["chg"]:+.1f}%</td>'
                f'<td class="{fc}">{r["fund"]:+.0f}%</td><td>{fmt_usd(r["oi"])}</td><td>{fmt_usd(r["vol"])}</td></tr>')
    head = "<tr><th>Coin</th><th>Price</th><th>24h</th><th>Funding/yr</th><th>Open bets</th><th>24h volume</th></tr>"
    main = "".join(row(by[n]) for n in HL_COINS if n in by)
    liquid = [r for r in rows if r["vol"] > 5e6]
    movers = sorted(liquid, key=lambda r: -abs(r["chg"]))[:8]
    hot = sorted(liquid, key=lambda r: -abs(r["fund"]))[:8]
    tot_oi = sum(r["oi"] for r in rows)
    tot_vol = sum(r["vol"] for r in rows)
    longs = sum(1 for r in liquid if r["fund"] > 0)
    return (f'<div class="kgrid"><div class="kpi"><div class="klabel">Open bets (all coins)</div><div class="kval">'
            f'{fmt_usd(tot_oi)}</div></div><div class="kpi"><div class="klabel">24h volume</div><div class="kval">'
            f'{fmt_usd(tot_vol)}</div></div><div class="kpi"><div class="klabel">Traders leaning long</div><div class="kval">'
            f'{longs} of {len(liquid)}</div><div class="ksub">big coins with positive funding</div></div></div>'
            + switcher([("Main coins", f'<div class="hscroll"><table class="tbl">{head}{main}</table></div>'),
                        ("Biggest moves", f'<div class="hscroll"><table class="tbl">{head}{"".join(row(r) for r in movers)}</table></div>'),
                        ("Most crowded", f'<div class="hscroll"><table class="tbl">{head}{"".join(row(r) for r in hot)}</table></div>')],
                       "hl"))


def whale_card(now):
    try:
        feed = json.loads(get("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor=whale-alert.io"
                              "&limit=60&filter=posts_no_replies", timeout=20))["feed"]
    except Exception:
        return '<div class="dim">Whale Alert is unavailable right now.</div>'
    rows, flow = [], {"in": 0.0, "out": 0.0}
    pat = re.compile(r"([\d,]+(?:\.\d+)?)\s+\$?#?([A-Z]{2,6})\s+\(([\d,]+(?:\.\d+)?)\s+USD\)\s+(.+?)(?:https?://|$)", re.S)
    for f in feed:
        rec = f["post"]["record"]
        txt = rec.get("text", "").replace("\n", " ")
        m = pat.search(txt)
        if not m:
            continue
        when = datetime.fromisoformat(rec["createdAt"].replace("Z", "+00:00")).astimezone(NY)
        if (now - when).total_seconds() > 48 * 3600:
            continue
        coin, usd, what = m.group(2), float(m.group(3).replace(",", "")), m.group(4).strip()
        what = re.sub(r"#(\w+)", r"\1", what)
        lw = what.lower()
        to_ex = re.search(r"\bto (coinbase|binance|kraken|okx|bitfinex|bybit|bitstamp|gemini|htx|kucoin)", lw)
        from_ex = re.search(r"\bfrom (coinbase|binance|kraken|okx|bitfinex|bybit|bitstamp|gemini|htx|kucoin)", lw)
        kind = ("mint" if "minted" in lw else "burn" if "burned" in lw else
                "in" if to_ex and not from_ex else "out" if from_ex and not to_ex else "move")
        if coin not in ("USDT", "USDC", "DAI") and kind in ("in", "out"):
            flow[kind] += usd
        rows.append((when, coin, usd, what, kind))
    if not rows:
        return '<div class="dim">No big transfers in the last 48 hours.</div>'
    rows.sort(key=lambda r: -r[2])
    label = {"in": ("onto exchange", "down"), "out": ("off exchange", "up"), "mint": ("new coins made", ""),
             "burn": ("coins destroyed", ""), "move": ("wallet to wallet", "")}
    lst = "".join(f'<div class="wh2"><span class="whv">${u / 1e6:,.0f}M</span><span class="whc">{esc(c)}</span>'
                  f'<span class="{label[k][1]}">{label[k][0]}</span><span class="dim">{esc(w[:70])} · {ago(t, now)}</span></div>'
                  for t, c, u, w, k in rows[:12])
    net = flow["in"] - flow["out"]
    tone = "More onto exchanges" if net > 50e6 else "More off exchanges" if net < -50e6 else "About even"
    return (f'<div class="kgrid"><div class="kpi"><div class="klabel">Onto exchanges, 48h</div><div class="kval down">'
            f'${flow["in"] / 1e6:,.0f}M</div></div><div class="kpi"><div class="klabel">Off exchanges, 48h</div>'
            f'<div class="kval up">${flow["out"] / 1e6:,.0f}M</div></div><div class="kpi"><div class="klabel">Balance</div>'
            f'<div class="kval" style="font-size:17px">{tone}</div><div class="ksub">not counting dollar coins</div></div></div>{lst}')


# ====================================================================== WORLD: ELECTIONS + CHOKEPOINTS

def elections_card(now):
    try:
        evs = []
        for off in (0, 50):
            evs += json.loads(get("https://gamma-api.polymarket.com/events?closed=false&tag_slug=elections"
                                  f"&order=volume&ascending=false&limit=50&offset={off}", timeout=20))
    except Exception:
        evs = []
    seen, items = set(), []
    for e in evs:
        t = e.get("title", "")
        if not re.search(r"election|prime minister|president|chancellor", t, re.I) or re.search(
                r"odds|nominee|by \.\.\.|called|majority leader|speaker|before 20|annul|how many|by-election|"
                r"mayor|gubernatorial|governor|place|outright|turnout|margin|seats|who will|ballot|advance|announce", t, re.I) or float(e.get("volume") or 0) < 50000:
            continue
        try:
            end = datetime.fromisoformat((e.get("endDate") or "").replace("Z", "+00:00")).astimezone(NY)
        except Exception:
            continue
        if end < now or end > now + timedelta(days=550) or e.get("slug") in seen:
            continue
        seen.add(e.get("slug"))
        low = t.lower()
        place = next((n for n, (_, _, words) in COUNTRIES.items() if any(w in low for w in words)), None)
        if not place and re.search(r"\bu\.?s\.?\b|presidential election winner 2028|senate|house", low):
            place = "United States"
        ms = []
        for mk in e.get("markets") or []:
            try:
                p = float(json.loads(mk.get("outcomePrices") or "[]")[0])
            except Exception:
                continue
            name = mk.get("groupItemTitle") or "Yes"
            if mk.get("closed") or re.match(r"^(Candidate|Person|Party|Other|No election)\b", name) or p < 0.02:
                continue
            ms.append((p, name))
        ms.sort(key=lambda x: -x[0])
        if not ms:
            continue
        items.append({"title": t, "slug": e.get("slug", ""), "end": end, "place": place, "ms": ms[:3],
                      "vol": float(e.get("volume") or 0)})
    best = {}
    for i in items:   # one race per country: the one most people bet on
        k = i["place"] or i["title"]
        if (i["place"] or i["vol"] > 1e6) and (k not in best or i["vol"] > best[k]["vol"]):
            best[k] = i
    items = sorted(best.values(), key=lambda i: i["end"])[:14]
    if not items:
        return '<div class="dim">No upcoming elections found.</div>'
    marks = []
    for i in items:
        if i["place"] in COUNTRIES:
            lat, lon = COUNTRIES[i["place"]][:2]
        elif i["place"] == "United States":
            lat, lon = 39.5, -98.0
        else:
            continue
        days = (i["end"] - now).days
        col = "#f87171" if days <= 30 else "#f9b862" if days <= 120 else "#8ab4f8"
        pop = (f'<div class="ph"><i class="dot" style="background:{col}"></i>{esc(i["title"])}</div>'
               f'<div class="pm">{i["end"]:%b %-d, %Y} · in {days} days<br>' +
               "<br>".join(f"{esc(n)}: {p * 100:.0f}%" for p, n in i["ms"]) +
               f'</div><a class="pall" href="https://polymarket.com/event/{esc(i["slug"])}">Odds ›</a>')
        marks.append({"lat": lat, "lon": lon, "size": .55, "color": col, "title": i["title"], "pop": pop})
    mp = dot_map(LAND, -180, 180, -58, 80, 3, marks, W=360, dot_r=1.05)
    lst = "".join(f'<a class="news" href="https://polymarket.com/event/{esc(i["slug"])}"><div class="ntitle">'
                  f'<span class="tag">{i["end"]:%b %-d}</span>{esc(i["title"])}</div><div class="nmeta">'
                  + " · ".join(f"{esc(n)} {p * 100:.0f}%" for p, n in i["ms"]) +
                  f' · in {(i["end"] - now).days} days</div></a>' for i in items)
    legend = ('<span><i class="dot" style="background:#f87171"></i>within 30 days</span><span><i class="dot" '
              'style="background:#f9b862"></i>within 4 months</span><span><i class="dot" style="background:#8ab4f8">'
              '</i>later</span>')
    return f'<div class="mapwrap">{mp}<div>{lst}</div></div><div class="legend">{legend}</div>'


CHOKEPOINTS = [  # name, lat, lon, news search, why it matters
    ("Strait of Hormuz", 26.6, 56.3, '"Strait of Hormuz"', "about 1 in 5 barrels of the world's oil"),
    ("Red Sea / Bab el-Mandeb", 12.6, 43.3, '"Red Sea" shipping OR "Bab el-Mandeb" OR Houthi ships', "Europe-Asia shipping and oil"),
    ("Suez Canal", 30.5, 32.3, '"Suez Canal"', "about 12% of world trade"),
    ("Panama Canal", 9.1, -79.7, '"Panama Canal"', "US-Asia shipping, grain and gas"),
    ("Strait of Malacca", 2.5, 101.5, '"Strait of Malacca" OR "South China Sea" shipping', "China's and Japan's oil imports"),
    ("Taiwan Strait", 24.5, 119.5, '"Taiwan Strait"', "chips and Asian shipping"),
    ("Black Sea / Bosporus", 41.1, 29.1, '"Black Sea" shipping OR Bosporus tanker', "grain and Russian oil"),
]
CHOKE_BAD = ("attack", "strike", "seize", "seized", "missile", "drone", "closed", "closure", "block", "threat",
             "mine", "explosion", "hijack", "disrupt", "halt", "sank", "fire")


def chokepoints_card(now):
    from concurrent.futures import ThreadPoolExecutor
    def one(c):
        import time
        for i in range(3):   # Google News sometimes answers empty when asked too fast
            items = gnews(c[3], days=2, count=30)
            if items:
                return items
            time.sleep(1.5 * (i + 1))
        return []
    with ThreadPoolExecutor(max_workers=2) as ex:
        news = list(ex.map(one, CHOKEPOINTS))
    prices = []
    for sym, name in (("BZ=F", "Brent oil"), ("CL=F", "US oil"), ("NG=F", "Natural gas"), ("GC=F", "Gold")):
        q = q_or_none(sym)
        if q:
            wk = (q["price"] / q["closes"][-6] - 1) * 100 if len(q["closes"]) > 6 else 0
            prices.append(f'<div class="kpi"><div class="klabel">{name}</div><div class="kval">{q["price"]:,.2f}</div>'
                          f'<div class="ksub"><span class="{"up" if q["change"] >= 0 else "down"}">{q["change"]:+.1f}% today'
                          f'</span> · {wk:+.1f}% week</div></div>')
    marks, rows = [], []
    for (name, lat, lon, _, why), items in zip(CHOKEPOINTS, news):
        bad = sum(1 for i in items if any(w in i["title"].lower() for w in CHOKE_BAD))
        level = "red" if bad >= 5 else "amber" if bad >= 2 or len(items) >= 15 else "green"
        col = {"red": "#f87171", "amber": "#f9b862", "green": "#4ade80"}[level]
        pop = pop_news(name, items, now, col, f"{len(items)} stories in 48h, {bad} about attacks or closures", "w-choke")
        marks.append({"lat": lat, "lon": lon, "size": .35 + min(len(items), 30) / 50, "color": col, "title": name, "pop": pop})
        top = items[0] if items else None
        rows.append(f'<div class="ck"><i class="dot" style="background:{col}"></i><div><b>{esc(name)}</b> '
                    f'<span class="dim">· {esc(why)}</span><div class="nmeta">{len(items)} stories in 48h, {bad} about '
                    f'attacks or closures</div>' + (f'<a class="pn" href="{esc(web(top["link"]))}">{esc(top["title"])}</a>' if top else "")
                    + '</div></div>')
    mp = dot_map(LAND, -100, 135, -15, 55, 2.5, marks, W=360, dot_r=1.0)
    return (f'<div class="kgrid">{"".join(prices)}</div><div class="mapwrap">{mp}<div>{"".join(rows)}</div></div>'
            '<div class="legend"><span><i class="dot down"></i>trouble reported</span><span><i class="dot" '
            'style="background:#f9b862"></i>in the news</span><span><i class="dot up"></i>quiet</span></div>')


# ====================================================================== BUSINESS PAGE

BIZ = Path(os.environ.get("MYOS_BIZ", REPO.parent / "ai-business-agents"))
CHANNEL_NAMES = {"money": "Cash Flow Brief (money)", "cases": "Case Files", "sports": "Sports", "streams": "Stream clips",
                 "reels": "Reels"}


def ai_spend():
    month = datetime.now(NY).strftime("%Y-%m")
    by, days = {}, {}
    for p in sorted((REPO / "reports" / "costs").glob("*.csv")):
        for r in read_csv(os.path.relpath(p, REPO)):
            try:
                c = float(r["cost_usd"])
            except Exception:
                continue
            m = r["time_utc"][:7]
            by.setdefault(m, {}).setdefault(r["agent"], 0.0)
            by[m][r["agent"]] += c
            days[r["time_utc"][:10]] = days.get(r["time_utc"][:10], 0) + c
    return month, by, days


def business_html(now):
    month, by, _ = ai_spend()
    cur = by.get(month, {})
    spent = sum(cur.values())
    months = sorted(by)[-6:]
    mx = max([sum(by[m].values()) for m in months] + [25])
    mbars = "".join(f'<div class="tb"><span class="tbl">{datetime.strptime(m, "%Y-%m"):%b %Y}</span><span class="tbb">'
                    f'<b style="width:{sum(by[m].values()) / mx * 100:.0f}%;background:{"#dc2626" if sum(by[m].values()) > 21 else "#2563eb"}">'
                    f'</b></span><span class="tbv">${sum(by[m].values()):.2f}</span></div>' for m in months)
    agents = "".join(f'<tr><td>{esc(a)}</td><td>${c:.2f}</td></tr>' for a, c in sorted(cur.items(), key=lambda x: -x[1]))
    pct = min(spent / 25 * 100, 100)
    spend = (f'<div class="kgrid"><div class="kpi"><div class="klabel">AI spend this month</div><div class="kval '
             f'{"bad" if spent > 21 else "good"}">${spent:.2f}</div><div class="ksub">cap ~$21, hard stop $25</div></div></div>'
             f'<div class="gbar"><b style="width:{pct:.0f}%;background:{"#dc2626" if spent > 21 else "#16a34a"}"></b>'
             f'<i style="left:{21 / 25 * 100:.0f}%"></i></div>'
             f'<h3 class="wh">By month</h3>{mbars}' + (f'<h3 class="wh">This month by agent</h3><table>{agents}</table>' if agents
                                                     else '<p class="note">Nothing spent on AI this month.</p>'))
    yt = ""
    if (BIZ / "data" / "youtube-views.csv").exists():
        with open(BIZ / "data" / "youtube-views.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        last = {}
        for r in rows:
            k = (r["channel"], r["video_id"])
            if k not in last or r["checked"] > last[k]["checked"]:
                last[k] = r
        chans = {}
        for r in last.values():
            chans.setdefault(r["channel"], []).append(r)
        cards = ""
        for ch, vids in sorted(chans.items(), key=lambda kv: -sum(int(v["views"] or 0) for v in kv[1])):
            tot = sum(int(v["views"] or 0) for v in vids)
            best = sorted(vids, key=lambda v: -int(v["views"] or 0))[:3]
            newest = max(v["published"] for v in vids)[:10]
            cards += (f'<div class="bz"><div class="bzh"><b>{esc(CHANNEL_NAMES.get(ch, ch.title()))}</b><span>{tot:,} views · '
                      f'{len(vids)} videos · newest {newest}</span></div>' +
                      "".join(f'<a class="pn" href="https://youtube.com/watch?v={esc(v["video_id"])}">{esc(v["title"][:80])}'
                              f'<span>{int(v["views"] or 0):,} views</span></a>' for v in best) + '</div>')
        checked = max(r["checked"] for r in rows)[:10]
        yt = f'{cards}<p class="fine">From the free YouTube view tracker (last check {checked}).</p>'
    else:
        yt = '<p class="note">The YouTube numbers live in the private business repo, so they show on the Mac app only.</p>'
    books = ""
    kdp = BIZ / "kdp-books"
    if kdp.exists():
        for b in sorted(p for p in kdp.iterdir() if p.is_dir()):
            files = [f.name for f in b.iterdir()]
            has = lambda ext: any(f.lower().endswith(ext) for f in files)
            books += (f'<tr><td>{esc(b.name.replace("-", " ").title())}</td><td>{"✅" if has(".pdf") else "—"}</td>'
                      f'<td>{"✅" if any("cover" in f.lower() for f in files) else "—"}</td></tr>')
        books = (f'<table><tr><th>Book</th><th>Interior PDF</th><th>Cover</th></tr>{books}</table>'
                 '<p class="fine">Sales are not tracked automatically (KDP has no free API); this shows which files are ready.</p>')
    else:
        books = '<p class="note">Book files are in the private business repo (Mac app only).</p>'
    shop = ""
    if (BIZ / "data" / "products.csv").exists():
        with open(BIZ / "data" / "products.csv", newline="") as f:
            ps = list(csv.DictReader(f))
        for p in ps:
            try:
                p["margin"] = float(p["selling_price"]) - float(p["product_cost"]) - float(p["shipping_cost"])
            except Exception:
                p["margin"] = 0
        top = sorted(ps, key=lambda p: -(p["margin"] * int(p.get("demand") or 1)))[:6]
        shop = ("<table><tr><th>Idea</th><th>Price</th><th>Profit each</th><th>Demand</th></tr>" +
                "".join(f'<tr><td>{esc(p["product"])}</td><td>${float(p["selling_price"]):.2f}</td><td>${p["margin"]:.2f}</td>'
                        f'<td>{"●" * int(p.get("demand") or 0)}</td></tr>' for p in top) +
                '</table><p class="fine">Shop ideas from the product agent (estimates; the holiday shop is paused).</p>')
    trading = ""
    for key, m in TRADE_MARKETS.items():
        paper = [t for t in trades(m) if t["kind"] in ACCOUNT_KINDS]
        if paper:
            pr = sum(t["net"] for t in paper)
            trading += (f'<div class="kpi"><div class="klabel">{esc(m["name"])} paper</div><div class="kval '
                        f'{"good" if pr >= 0 else "bad"}">{money(pr)}</div><div class="ksub">{len(paper)} trades since '
                        f'{esc(m["since"])}</div></div>')
    return f"""<div class="mkt" id="m-biz">
<header><div><div class="kicker">BUSINESS</div><h1>All the side projects</h1></div></header>
<section class="card"><h2>Trading (paper)</h2><div class="kgrid">{trading}</div></section>
<section class="card"><h2>AI spend vs the $25 cap</h2>{spend}</section>
<section class="card"><h2>YouTube channels</h2>{yt}</section>
<section class="card"><h2>KDP books</h2>{books}</section>
{f'<section class="card"><h2>Shop ideas</h2>{shop}</section>' if shop else ""}
</div>"""


# ====================================================================== DAILY (dated morning briefs)

def daily_entry(now):
    """One morning's summary, built from the same free data as the other pages (no AI)."""
    e = {"date": now.strftime("%Y-%m-%d"), "made": now.strftime("%-I:%M %p")}
    mk = []
    for sym, name in (("^GSPC", "S&P 500"), ("NQ=F", "Nasdaq futures"), ("GC=F", "Gold"), ("CL=F", "Oil"),
                      ("BTC-USD", "Bitcoin"), ("^VIX", "VIX"), ("^TNX", "10-yr yield"), ("DX-Y.NYB", "Dollar")):
        q = q_or_none(sym)
        if q:
            mk.append([name, round(q["price"], 2), round(q["change"], 2)])
    e["markets"] = mk
    tr = []
    for key, m in TRADE_MARKETS.items():
        ts = [t for t in trades(m) if t["kind"] in ACCOUNT_KINDS + ("Estimate", "Live eval") + SCRIPT_KINDS]
        last = ts[-1] if ts else None
        if last:
            tr.append([m["name"], last["day"], last["kind"], round(last["net"], 2), last["side"] or ""])
    e["trades"] = tr
    nxt = []
    for key, m in TRADE_MARKETS.items():
        w = next_windows(key, now, 1)
        if w:
            nxt.append(f"{m['name']}: {w[0][0]:%a %-I:%M %p}-{w[0][1]:%-I:%M %p}")
    e["windows"] = nxt
    try:
        ev = [x for x in ff_events(now) if x["impact"] == "High" and x["dt"].date() == now.date()]
        e["news_today"] = [f'{x["dt"]:%-I:%M %p} {x["title"]}' + (f' (forecast {x["forecast"]})' if x["forecast"] else "")
                           for x in ev if not x["allday"]][:8]
    except Exception:
        e["news_today"] = []
    heads = []
    try:
        for sec, items in publisher_news(now, per_section=2):
            for i in items[:2]:
                heads.append([sec, i["title"], i["desc"][:260], i["source"], i["link"]])
    except Exception:
        pass
    e["headlines"] = heads[:10]
    e["war"] = STATE.get("war_top") or (load_state("snap-world", {}) or {}).get("war_top") or []
    try:
        fng = json.loads(get("https://api.alternative.me/fng/?limit=1"))["data"][0]
        e["crypto_mood"] = [int(fng["value"]), fng["value_classification"]]
    except Exception:
        pass
    return e


def daily_html(now):
    hist = load_state("daily", []) or []
    today = now.strftime("%Y-%m-%d")
    if now.hour >= 6 and not any(h["date"] == today for h in hist):
        hist.append(daily_entry(now))
        hist = sorted(hist, key=lambda h: h["date"])[-60:]
        save_state("daily", hist)
    if not hist:
        return '<section class="card"><p class="note">The first Daily brief is made after 6 AM New York.</p></section>'
    out = ""
    for i, h in enumerate(reversed(hist)):
        d = datetime.strptime(h["date"], "%Y-%m-%d")
        mk = "".join(f'<div class="dm"><span>{esc(n)}</span><b>{p:,.2f}</b><i class="{"up" if c >= 0 else "down"}">{c:+.2f}%</i></div>'
                     for n, p, c in h.get("markets", []))
        tr = "".join(f'<li><b>{esc(n)}</b> {esc(dy[5:])} · {esc(s)} · <span class="{"up" if v >= 0 else "down"}">{money(v)}</span>'
                     f' <span class="dim">({esc(k.lower())})</span></li>' for n, dy, k, v, s in h.get("trades", []))
        nt = "".join(f"<li>{esc(x)}</li>" for x in h.get("news_today", [])) or "<li class='dim'>No high-impact US news.</li>"
        war = ", ".join(f"{esc(n)} ({c})" for n, c in h.get("war", [])[:6]) or "no red hotspots"
        heads = "".join(f'<article class="story"><div class="shead"><h3><span class="tag">{esc(s)}</span>{esc(t)}</h3></div>'
                        f'<p>{esc(dsc)}</p><a class="src" href="{esc(web(l))}">{esc(src)} · read ↗</a></article>'
                        for s, t, dsc, src, l in h.get("headlines", []))
        mood = h.get("crypto_mood")
        out += (f'<details class="card day"{" open" if i == 0 else ""}><summary><span class="dd">{d:%A, %B %-d, %Y}</span>'
                f'<span class="dim">made {esc(h.get("made", ""))} NY</span></summary>'
                f'<h3 class="wh">Markets this morning</h3><div class="dmg">{mk}</div>'
                f'<h3 class="wh">Trading</h3><ul class="dl">{tr or "<li class=dim>No trades yet.</li>"}'
                + "".join(f"<li>Next window · {esc(x)}</li>" for x in h.get("windows", [])) + '</ul>'
                f'<h3 class="wh">High-impact news today</h3><ul class="dl">{nt}</ul>'
                f'<h3 class="wh">World</h3><ul class="dl"><li>Conflict hotspots: {war}</li>'
                + (f'<li>Crypto mood: {mood[0]} ({esc(mood[1])})</li>' if mood else "") +
                f'</ul><h3 class="wh">Top stories</h3>{heads or "<p class=dim>None saved.</p>"}</details>')
    return out


def build_daily():
    now = datetime.now(NY)
    body = daily_html(now)
    import earnings
    earn = safe_card(lambda: earnings.daily_card(sys.modules[__name__], now), "Today's earnings")
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}{EXTRA_CSS}{LOOK_CSS}{DAILY_CSS}{CHECKIN_CSS}{earnings.DAILY_CARD_CSS}</style></head><body>
<header><div><div class="kicker">DAILY</div><h1>Check-in and morning briefs</h1></div>
<div class="updated">A new brief each morning after 6 AM NY</div></header>
<div class="dash">{earn}{checkin_html()}{body}</div>
<footer>Each morning's snapshot is saved and kept for 60 days, newest first. Tap a day to open it.</footer>
</body></html>"""
    (OUT / "daily.html").write_text(page)



# ---------------------------------------------------------------- weather (all live in the page, free, no keys)
WEATHER_CSS = """
.wx-top { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.wx-big { font: 300 54px/1 -apple-system, BlinkMacSystemFont, sans-serif; letter-spacing: -.02em; }
.wx-ico { font-size: 46px; line-height: 1; }
.wx-cond { font-size: 16px; font-weight: 650; } .wx-sub { font-size: 12.5px; color: rgba(255,255,255,.7); }
.wx-wear { margin-top: 10px; padding: 9px 12px; border-radius: 12px; background: rgba(249,184,98,.14); border: 1px solid rgba(249,184,98,.3); font-size: 13px; }
.wx-stats { display: grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 6px; margin-top: 10px; }
.wx-stats div { background: rgba(0,0,0,.22); border-radius: 10px; padding: 7px 9px; font-size: 11px; color: rgba(255,255,255,.65); }
.wx-stats b { display: block; font-size: 15px; color: #fff; margin-top: 1px; }
.wx-hours { display: flex; gap: 6px; overflow-x: auto; padding-bottom: 4px; scrollbar-width: none; }
.wx-hours::-webkit-scrollbar { display: none; }
.wx-h { flex: none; width: 52px; text-align: center; padding: 7px 0; border-radius: 12px; background: rgba(0,0,0,.2); font-size: 11.5px; }
.wx-h .i { font-size: 20px; margin: 3px 0; } .wx-h b { font-size: 14px; } .wx-h .r { color: #7cc4ff; font-size: 10.5px; min-height: 13px; }
.wx-days .d { display: grid; grid-template-columns: 52px 26px 38px 1fr 38px 42px; align-items: center; gap: 6px; padding: 7px 0;
  border-bottom: 1px solid rgba(255,255,255,.07); font-size: 13px; }
.wx-days .bar { height: 6px; border-radius: 3px; background: rgba(255,255,255,.12); position: relative; }
.wx-days .bar i { position: absolute; top: 0; bottom: 0; border-radius: 3px; background: linear-gradient(90deg, #7cc4ff, #f9b862); }
.wx-days .r { color: #7cc4ff; font-size: 11.5px; text-align: right; }
#wxmap { height: 380px; border-radius: 14px; overflow: hidden; margin-top: 8px; background: rgba(0,0,0,.3); }
.wx-pin { background: rgba(16,12,9,.78); color: #fff; border: 1px solid rgba(255,255,255,.35); border-radius: 999px; padding: 2px 7px;
  font: 600 11px -apple-system, BlinkMacSystemFont, sans-serif; white-space: nowrap; box-shadow: 0 2px 8px rgba(0,0,0,.4); transform: translate(-50%, -50%); display: inline-block; }
.wx-pin.me { background: #f9b862; color: #1b130b; border-color: #fff; }
.wx-near .n { display: grid; grid-template-columns: 1fr auto auto auto; gap: 10px; align-items: center; padding: 7px 0; border-bottom: 1px solid rgba(255,255,255,.07); font-size: 13px; }
.wx-near .n small { display: block; color: rgba(255,255,255,.55); font-size: 11px; }
.wx-set { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 10px; }
.wx-set input { flex: 1; min-width: 150px; padding: 8px 11px; border-radius: 10px; border: 1px solid rgba(255,255,255,.2); background: rgba(0,0,0,.3); color: #fff; font: 13px -apple-system, sans-serif; }
#wxres button { display: block; width: 100%; text-align: left; margin-top: 4px; }
.leaflet-container { background: #1b1a18; font: 12px -apple-system, sans-serif; }
.leaflet-tile-pane { filter: invert(1) hue-rotate(180deg) brightness(.9) contrast(.85) saturate(.6); }
.dash > .card { min-width: 0; } .wx-wear, .wx-sub { overflow-wrap: anywhere; }
"""

WEATHER_JS = r"""<script>
(() => {
const KEY = 'myos-weather', ICON = (c, night) => night && c <= 1 ? '🌙' : night && c === 2 ? '☁️' : c === 0 ? '☀️' : c <= 2 ? '🌤️' : c === 3 ? '☁️' : c <= 48 ? '🌫️' : c <= 57 ? '🌦️' : c <= 67 ? '🌧️' : c <= 77 ? '🌨️' : c <= 82 ? '🌧️' : c <= 86 ? '🌨️' : '⛈️';
const WORD = c => ({0: 'Clear', 1: 'Mostly clear', 2: 'Partly cloudy', 3: 'Cloudy', 45: 'Fog', 48: 'Freezing fog', 51: 'Light drizzle', 53: 'Drizzle', 55: 'Heavy drizzle',
  56: 'Freezing drizzle', 57: 'Freezing drizzle', 61: 'Light rain', 63: 'Rain', 65: 'Heavy rain', 66: 'Freezing rain', 67: 'Freezing rain', 71: 'Light snow',
  73: 'Snow', 75: 'Heavy snow', 77: 'Snow grains', 80: 'Rain showers', 81: 'Rain showers', 82: 'Heavy showers', 85: 'Snow showers', 86: 'Heavy snow showers',
  95: 'Thunderstorm', 96: 'Thunderstorm, hail', 99: 'Thunderstorm, hail'})[c] || 'Weather';
let st = {}; try { st = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} };
const unit = () => st.unit || 'C', T = v => Math.round(v) + '°';
const $ = id => document.getElementById(id);
const hm = s => new Date(s).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'});
const hr = s => new Date(s).toLocaleTimeString([], {hour: 'numeric'});
function wear(d, i) {
  const lo = d.daily.apparent_temperature_min[i], hi = d.daily.apparent_temperature_max[i], rain = d.daily.precipitation_probability_max[i] || 0,
    snow = d.daily.snowfall_sum[i] || 0, rain2 = i === 0 ? laterRain(d) : rain, wind = d.daily.wind_speed_10m_max[i], c = unit() === 'C' ? lo : (lo - 32) * 5 / 9, ch = unit() === 'C' ? hi : (hi - 32) * 5 / 9;
  const w = c < -10 ? 'Heavy winter coat, hat, gloves and a scarf' : c < 0 ? 'Winter coat, hat and gloves' : c < 8 ? 'A warm jacket' : c < 15 ? 'A light jacket or hoodie' : ch > 25 ? 'Shorts and a T-shirt weather' : 'A T-shirt with a layer for later';
  const extra = [];
  if (snow > 0.5) extra.push('boots for the snow'); else if (rain2 >= 50) extra.push('an umbrella'); else if (rain2 >= 25) extra.push('maybe an umbrella');
  if (wind > (unit() === 'C' ? 35 : 22)) extra.push('it will be windy');
  if (d.daily.uv_index_max[i] >= 6) extra.push('sunscreen');
  return '👕 ' + w + (extra.length ? ', ' + extra.join(', ') : '') + '.';
}
const isNight = (d, t) => { const day = t.slice(0, 10), i = d.daily.time.indexOf(day); if (i < 0) return false;
  return t < d.daily.sunrise[i] || t > d.daily.sunset[i]; };
const laterRain = d => { const now = Date.now(), end = new Date(); end.setHours(23, 59); let m = 0;
  d.hourly.time.forEach((t, i) => { const ms = new Date(t).getTime(); if (ms >= now - 3600e3 && ms <= end.getTime()) m = Math.max(m, d.hourly.precipitation_probability[i] || 0); }); return m; };
function rainTime(d) {
  const now = Date.now(), t = d.hourly.time, p = d.hourly.precipitation_probability;
  for (let i = 0; i < t.length; i++) { const ms = new Date(t[i]).getTime(); if (ms < now - 3600e3) continue; if (ms > now + 18 * 3600e3) break;
    if (p[i] >= 50) return 'Rain or snow likely from about ' + hr(t[i]) + '.'; }
  return 'No rain or snow expected in the next 18 hours.';
}
async function forecast(lat, lon) {
  const u = 'https://api.open-meteo.com/v1/forecast?latitude=' + lat + '&longitude=' + lon + '&timezone=auto&forecast_days=7' +
    '&temperature_unit=' + (unit() === 'C' ? 'celsius' : 'fahrenheit') + '&wind_speed_unit=' + (unit() === 'C' ? 'kmh' : 'mph') +
    '&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m,is_day' +
    '&hourly=temperature_2m,precipitation_probability,weather_code' +
    '&daily=weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,precipitation_probability_max,snowfall_sum,wind_speed_10m_max,uv_index_max,sunrise,sunset';
  return (await fetch(u)).json();
}
function draw(d) {
  const c = d.current, dy = d.daily;
  $('wxnow').innerHTML = '<div class="wx-top"><div class="wx-ico">' + ICON(c.weather_code, !c.is_day) + '</div><div class="wx-big">' + T(c.temperature_2m) + '</div>' +
    '<div><div class="wx-cond">' + WORD(c.weather_code) + '</div><div class="wx-sub">Feels like ' + T(c.apparent_temperature) + ' · High ' + T(dy.temperature_2m_max[0]) +
    ' · Low ' + T(dy.temperature_2m_min[0]) + '</div><div class="wx-sub">📍 ' + (st.name || 'Your location') + '</div></div></div>' +
    '<div class="wx-wear">' + wear(d, 0) + ' ' + rainTime(d) + '</div>' +
    '<div class="wx-stats"><div>Rain chance<b>' + (dy.precipitation_probability_max[0] || 0) + '%</b></div><div>Wind<b>' + Math.round(c.wind_speed_10m) + ' ' + (unit() === 'C' ? 'km/h' : 'mph') +
    '</b></div><div>Humidity<b>' + c.relative_humidity_2m + '%</b></div><div>UV max<b>' + Math.round(dy.uv_index_max[0]) + '</b></div><div>Sunrise<b>' + hm(dy.sunrise[0]) +
    '</b></div><div>Sunset<b>' + hm(dy.sunset[0]) + '</b></div></div>';
  const now = Date.now(); let hs = '';
  d.hourly.time.forEach((t, i) => { const ms = new Date(t).getTime(); if (ms < now - 3600e3 || ms > now + 24 * 3600e3) return;
    const p = d.hourly.precipitation_probability[i]; hs += '<div class="wx-h">' + hr(t) + '<div class="i">' + ICON(d.hourly.weather_code[i], isNight(d, t)) + '</div><b>' + T(d.hourly.temperature_2m[i]) +
      '</b><div class="r">' + (p >= 20 ? p + '%' : '') + '</div></div>'; });
  $('wxhours').innerHTML = '<div class="wx-hours">' + hs + '</div>';
  const lo = Math.min(...dy.temperature_2m_min), hi = Math.max(...dy.temperature_2m_max), sp = (hi - lo) || 1;
  $('wxdays').innerHTML = dy.time.map((t, i) => '<div class="d"><b>' + (i ? new Date(t + 'T12:00').toLocaleDateString([], {weekday: 'short'}) : 'Today') + '</b><span>' + ICON(dy.weather_code[i]) +
    '</span><span style="opacity:.7">' + T(dy.temperature_2m_min[i]) + '</span><div class="bar"><i style="left:' + ((dy.temperature_2m_min[i] - lo) / sp * 100) + '%;right:' +
    ((hi - dy.temperature_2m_max[i]) / sp * 100) + '%"></i></div><b>' + T(dy.temperature_2m_max[i]) + '</b><span class="r">' + (dy.precipitation_probability_max[i] >= 20 ? '💧' + dy.precipitation_probability_max[i] + '%' : '') + '</span></div>').join('');
}
// ---- nearby areas: 8 directions × 2 distances around you, named by a free reverse-geocoder, cached on this device
const DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
function ring(lat, lon) { const pts = [];
  [[25, 'near'], [55, 'far']].forEach(([km]) => DIRS.forEach((d, k) => { const a = k * Math.PI / 4;
    pts.push({lat: +(lat + km / 111 * Math.cos(a)).toFixed(3), lon: +(lon + km / (111 * Math.cos(lat * Math.PI / 180)) * Math.sin(a)).toFixed(3), dir: d, km}); }));
  return pts; }
async function placeName(p) {
  const k = 'wxn2:' + p.lat.toFixed(2) + ',' + p.lon.toFixed(2); const c = localStorage.getItem(k); if (c) return c;
  try { const r = await (await fetch('https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=' + p.lat + '&longitude=' + p.lon + '&localityLanguage=en')).json();
    const water = ((r.localityInfo || {}).informative || []).find(x => /\b(lake|bay|river|ocean|sea|gulf|sound|strait)\b/i.test(x.name || '') && (x.order || 0) >= 7);
    const n = r.city || (water && water.name) || r.locality || r.principalSubdivision || ''; if (n) localStorage.setItem(k, n); return n; } catch (e) { return ''; }
}
let map, radar, markers = [];
async function nearby(lat, lon) {
  const pts = ring(lat, lon);
  const u = 'https://api.open-meteo.com/v1/forecast?latitude=' + pts.map(p => p.lat).join(',') + '&longitude=' + pts.map(p => p.lon).join(',') +
    '&timezone=auto&forecast_days=1&temperature_unit=' + (unit() === 'C' ? 'celsius' : 'fahrenheit') +
    '&current=temperature_2m,weather_code,is_day&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max';
  let r = []; try { r = await (await fetch(u)).json(); if (!Array.isArray(r)) r = [r]; } catch (e) {}
  const names = await Promise.all(pts.map(placeName));
  const rows = pts.map((p, i) => ({...p, name: names[i] || (p.dir + ' ' + p.km + ' km'), d: r[i]})).filter(x => x.d);
  $('wxnear').innerHTML = rows.sort((a, b) => a.km - b.km).map(x => '<div class="n"><div>' + x.name + '<small>' + x.km + ' km ' + x.dir + '</small></div><span>' + ICON(x.d.current.weather_code, !x.d.current.is_day) +
    '</span><b>' + T(x.d.current.temperature_2m) + '</b><span style="font-size:11.5px;opacity:.75">' + T(x.d.daily.temperature_2m_max[0]) + ' / ' + T(x.d.daily.temperature_2m_min[0]) +
    (x.d.daily.precipitation_probability_max[0] >= 20 ? ' · 💧' + x.d.daily.precipitation_probability_max[0] + '%' : '') + '</span></div>').join('') || '<div class="dim">Could not load nearby areas.</div>';
  if (!window.L) return;
  if (!map) { map = L.map('wxmap', {zoomControl: true, attributionControl: true});
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 12, attribution: '© OpenStreetMap contributors · radar © RainViewer'}).addTo(map);
    map.createPane('radar'); map.getPane('radar').style.zIndex = 450; map.getPane('radar').style.pointerEvents = 'none'; }
  markers.forEach(m => m.remove()); markers = [];
  const pin = (la, lo, html, cls, name) => markers.push(L.marker([la, lo], {icon: L.divIcon({className: '', html: '<span class="wx-pin ' + (cls || '') + '">' + html + '</span>', iconSize: [0, 0]})})
    .bindPopup(name).addTo(map));
  rows.forEach(x => pin(x.lat, x.lon, ICON(x.d.current.weather_code, !x.d.current.is_day) + ' ' + T(x.d.current.temperature_2m), '',
    '<b>' + x.name + '</b><br>' + x.km + ' km ' + x.dir + ' · now ' + T(x.d.current.temperature_2m) + '<br>Today ' + T(x.d.daily.temperature_2m_max[0]) + ' / ' + T(x.d.daily.temperature_2m_min[0]) + ' · rain ' + (x.d.daily.precipitation_probability_max[0] || 0) + '%'));
  pin(lat, lon, '📍 ' + (st.cur ? ICON(st.cur.weather_code, !st.cur.is_day) + ' ' + T(st.cur.temperature_2m) : 'You'), 'me', '<b>' + (st.name || 'You') + '</b>');
  map.fitBounds(L.latLngBounds(rows.map(x => [x.lat, x.lon]).concat([[lat, lon]])).pad(0.12));
  try { const rv = await (await fetch('https://api.rainviewer.com/public/weather-maps.json')).json(); const f = rv.radar.past[rv.radar.past.length - 1];
    if (radar) radar.remove(); radar = L.tileLayer(rv.host + f.path + '/256/{z}/{x}/{y}/2/1_1.png', {opacity: .7, maxNativeZoom: 7, maxZoom: 12, pane: 'radar'}).addTo(map);
    $('wxradar').textContent = 'Rain radar as of ' + new Date(f.time * 1000).toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'}) + ' (blue to red = light to heavy).'; } catch (e) {}
}
async function load() {
  if (st.lat == null) { $('wxnow').innerHTML = '<div class="dim">Tap “Use my location” or search for your town below.</div>'; return; }
  $('wxnow').innerHTML = '<div class="dim">Loading the forecast…</div>';
  try { const d = await forecast(st.lat, st.lon); st.cur = d.current; save(); draw(d); } catch (e) { $('wxnow').innerHTML = '<div class="dim">Could not load the forecast. Check the connection.</div>'; }
  nearby(st.lat, st.lon);
}
function locate() {
  if (!navigator.geolocation) return;
  $('wxnow').innerHTML = '<div class="dim">Finding you…</div>';
  navigator.geolocation.getCurrentPosition(async p => { st.lat = +p.coords.latitude.toFixed(3); st.lon = +p.coords.longitude.toFixed(3);
    st.name = await placeName({lat: st.lat, lon: st.lon}) || 'Your location'; save(); load(); },
    () => { $('wxnow').innerHTML = '<div class="dim">Location is off for this app. Search for your town below instead.</div>'; }, {timeout: 12000, maximumAge: 1800e3});
}
$('wxme').onclick = locate;
$('wxunit').textContent = unit() === 'C' ? 'Switch to °F' : 'Switch to °C';
$('wxunit').onclick = () => { st.unit = unit() === 'C' ? 'F' : 'C'; save(); $('wxunit').textContent = unit() === 'C' ? 'Switch to °F' : 'Switch to °C'; load(); };
let tq; $('wxq').oninput = () => { clearTimeout(tq); tq = setTimeout(async () => { const q = $('wxq').value.trim(); if (q.length < 2) { $('wxres').innerHTML = ''; return; }
  try { const r = await (await fetch('https://geocoding-api.open-meteo.com/v1/search?count=6&language=en&name=' + encodeURIComponent(q))).json();
    $('wxres').innerHTML = (r.results || []).map(x => '<button class="sw" data-la="' + x.latitude + '" data-lo="' + x.longitude + '" data-n="' + x.name + '">' + x.name + ', ' + (x.admin1 || '') + ' ' + (x.country_code || '') + '</button>').join(''); } catch (e) {} }, 300); };
$('wxres').onclick = e => { const b = e.target.closest('button'); if (!b) return; st.lat = +b.dataset.la; st.lon = +b.dataset.lo; st.name = b.dataset.n; save(); $('wxres').innerHTML = ''; $('wxq').value = ''; load(); };
if (st.lat == null && navigator.geolocation) locate(); else load();
setInterval(load, 20 * 60e3);
})();
</script>"""


def build_weather():
    now = datetime.now(NY)
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>{BRIEF_CSS}{EXTRA_CSS}{LOOK_CSS}{WEATHER_CSS}</style></head><body>
<header><div><div class="kicker">WEATHER</div><h1>Today's weather</h1></div><div class="updated">Live · refreshes every 20 minutes</div></header>
<div class="dash">
{card("Right now", '<div id="wxnow"><div class="dim">Loading…</div></div><div class="wx-set"><button class="sw" id="wxme">📍 Use my location</button>'
      '<button class="sw" id="wxunit">Switch to °F</button><input id="wxq" placeholder="Or search a town…" autocomplete="off"></div><div id="wxres"></div>',
      "Live from Open-Meteo (free, many national weather services). Your place is kept on this device only. What to wear "
      "goes by the 'feels like' temperatures, rain chance, wind and UV for today.", "wide", "wx-now")}
{card("Today, hour by hour", '<div id="wxhours"></div>', "The next 24 hours: temperature and, when 20% or more, the chance of rain or snow.", "wide", "wx-hours")}
{card("Map · you and the areas around you", '<div id="wxmap"></div><p class="fine" id="wxradar">Rain radar loads with the map.</p>',
      "Pins show the weather and temperature right now in towns about 25 km and 55 km around you in every direction (tap a pin for the town and today's high / low), with the live rain and "
      "snow radar on top (RainViewer). Pinch or scroll to zoom.", "wide", "wx-map")}
{card("Nearby areas today", '<div class="wx-near" id="wxnear"><div class="dim">Loading…</div></div>',
      "Each town's temperature now, today's high / low, and rain chance when 20% or more.", "", "wx-near")}
{card("Next 7 days", '<div class="wx-days" id="wxdays"></div>', "Low, high and rain chance for each day. The bar shows where each day sits in the week's range.", "", "wx-week")}
</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
{WEATHER_JS}
</body></html>"""
    (OUT / "weather.html").write_text(page)


# ---------------------------------------------------------------- learn: a word, history and a money tip, every day, kept
MONEY_TIPS = [
    ("Pay yourself first", "Move a set amount to savings the day you get paid, before spending anything. What's left is your spending money."),
    ("The 50/30/20 rule", "A simple budget: about 50% of take-home pay for needs, 30% for wants, 20% for savings and paying down debt."),
    ("Emergency fund", "Aim for 3 to 6 months of basic living costs in a separate savings account, so a surprise bill doesn't go on a credit card."),
    ("Credit card interest", "Paying only the minimum on a card at ~20% interest can take years. Paying the full balance each month means paying no interest at all."),
    ("Compound interest", "Money that earns a return earns a return on that return too. $100 a month at 7% a year grows to about $52,000 in 20 years."),
    ("The rule of 72", "Divide 72 by a yearly return to see roughly how many years money takes to double. At 8% a year: about 9 years."),
    ("Subscriptions add up", "Check your subscriptions every few months. Five $12 subscriptions are $720 a year."),
    ("The 24-hour rule", "For anything you didn't plan to buy, wait a day. Many impulse buys stop feeling necessary by tomorrow."),
    ("Price per use", "A $120 pair of shoes worn 300 times costs 40¢ a wear; a $40 pair worn 10 times costs $4 a wear."),
    ("Know your net worth", "Everything you own minus everything you owe. Tracking it once a month shows if you're moving forward."),
    ("Automate it", "Automatic transfers to savings and automatic bill payments mean fewer late fees and less willpower needed."),
    ("Avalanche vs snowball", "Paying the highest-interest debt first (avalanche) saves the most; paying the smallest first (snowball) builds momentum."),
    ("Your credit score", "Paying on time and using a small share of your credit limits (under ~30%) are the two biggest parts of most credit scores."),
    ("Lifestyle creep", "When income goes up, spending tends to follow. Saving half of every raise keeps your progress growing."),
    ("Fees matter", "A 1% yearly fee sounds small, but over 30 years it can eat about a quarter of what an investment would have grown to."),
    ("Diversification", "Spreading money across many investments means one bad one can't sink everything. It lowers risk without needing to guess winners."),
    ("Inflation", "At 3% inflation, prices double in about 24 years. Cash under the mattress quietly loses buying power."),
    ("Tax-advantaged accounts", "Accounts like a TFSA/RRSP (Canada) or Roth IRA/401(k) (US) let savings grow with less tax. Learn the yearly limits."),
    ("Employer match", "If an employer matches retirement savings, contributing enough to get the full match is like an instant raise."),
    ("Spend on purpose", "Look at last month's spending and mark each item 'worth it' or 'not'. Cut the 'nots' first; keep what you love."),
    ("Insurance basics", "Insurance is for losses you couldn't handle yourself. A higher deductible usually means a lower monthly price."),
    ("Cash flow first", "Income minus spending is the engine of every financial goal. Growing the gap matters more than any single investment."),
    ("Write the goal down", "A goal with a number and a date ('$5,000 by June') is far easier to hit than 'save more'."),
    ("Avoid fees on small loans", "Buy-now-pay-later and payday loans can carry huge fees if a payment is missed. Read the late-fee terms first."),
    ("Bulk isn't always cheaper", "Check the price per unit on the shelf tag. Bigger packs are sometimes the worse deal, and food can go to waste."),
    ("Track for 30 days", "Writing down every purchase for one month shows where money really goes; most people are surprised."),
    ("Sinking funds", "Save a little each month for known big costs (car repairs, gifts, holidays) so they don't become emergencies."),
    ("Negotiate bills", "Phone, internet and insurance prices can often be lowered by asking or by comparing offers once a year."),
    ("Risk and reward", "Higher possible returns come with bigger possible losses. Only take risks with money you won't need soon."),
    ("Time in the market", "Long-term investors usually do better staying invested than trying to jump in and out at the right moment."),
    ("Keep good records", "Save receipts, pay stubs and tax slips in one folder. It makes tax time, returns and warranty claims easy."),
    ("The latte factor, honestly", "Small daily spending adds up ($6 a day is ~$2,200 a year), but cutting big costs (rent, car) usually matters more."),
    ("Second-hand first", "For tools, furniture and gear, check used listings first. Quality items often sell for a fraction of new."),
    ("Know your hourly rate", "Divide a purchase by what you earn per hour. A $300 item at $25/hour costs 12 hours of work."),
    ("Protect your identity", "Use different passwords, turn on two-step login for banks and email, and check statements each month."),
    ("Scams look urgent", "Pressure to act right now, pay with gift cards or crypto, or keep it secret are classic scam signs."),
    ("Rent vs buy", "A home's true cost includes taxes, insurance, repairs and fees, not just the mortgage. Renting isn't 'throwing money away' by default."),
    ("Cars lose value fast", "A new car can lose ~20% of its value in the first year. A reliable 2-3 year old car skips most of that drop."),
    ("Learn before you invest", "Never put money into something you can't explain in one sentence. If you don't understand it, skip it."),
    ("Review once a year", "Once a year: check your budget, savings rate, debts, insurance and goals. Small course corrections add up."),
]


def learn_today(now):
    day = now.strftime("%Y-%m-%d")
    out = {"date": day}
    try:
        t = get("https://www.merriam-webster.com/wotd/feed/rss2", timeout=15).decode("utf-8", "replace")
        it = t.split("<item>")[1]
        g = lambda tag: (re.search(r"<" + tag + r">\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</" + tag + ">", it, re.S) or [None, ""])[1]
        desc = g("description")
        say = re.search(r"\\([^\\<]+)\\", desc)
        kind = re.search(r"<em>(\w+)</em>", desc)
        paras = [_plain(x) for x in re.findall(r"<p>(.*?)</p>", desc, re.S)]
        mean = next((x for x in paras if len(x) > 60 and not x.startswith("//") and "Word of the Day" not in x), "")
        ex = next((x[2:].strip() for x in paras if x.startswith("//")), "")
        if "•" in mean:
            mean = mean.rsplit("•", 1)[1].strip().split(" ", 1)[-1]   # drop "word • \say\ • verb"
        out["word"] = {"w": _plain(g("title")), "short": _plain(g("merriam:shortdef")), "say": (say.group(1).strip() if say else ""),
                       "kind": kind.group(1) if kind else "", "mean": mean[:420], "ex": ex[:260], "url": _plain(g("link"))}
    except Exception:
        pass
    try:
        d = json.loads(get(f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{now:%m}/{now:%d}", timeout=15))
        ev = []
        for e in d.get("selected", [])[:30]:
            pg = (e.get("pages") or [{}])[0]
            ev.append({"y": e.get("year"), "t": re.sub(r"\s*\((?:pictured|depicted)[^)]*\)", "", e.get("text", "")), "url": ((pg.get("content_urls") or {}).get("desktop") or {}).get("page", "")})
        ev.sort(key=lambda e: e["y"] or 0)
        out["history"] = ev[:: max(1, len(ev) // 4)][:4] if len(ev) > 4 else ev
    except Exception:
        pass
    k = (now - datetime(2026, 1, 1, tzinfo=NY)).days % len(MONEY_TIPS)
    out["tip"] = MONEY_TIPS[k]
    return out


def learn_block(e, first):
    d = datetime.strptime(e["date"], "%Y-%m-%d")
    w, h, tip = e.get("word"), e.get("history") or [], e.get("tip")
    body = ""
    if w:
        body += (f'<div class="lw"><div class="lwk">📖 Word of the day</div><div class="lww">{esc(w["w"])} '
                 f'<i>{esc(w.get("say", ""))} · {esc(w.get("kind", ""))}</i></div><div class="lws">{esc(w.get("short", ""))}</div>'
                 f'<p>{esc(w.get("mean", ""))}</p>' + (f'<p class="lex">“{esc(w["ex"])}”</p>' if w.get("ex") else "")
                 + (f'<a class="lmore" href="{esc(web(w["url"]))}">Merriam-Webster ↗</a>' if w.get("url") else "") + '</div>')
    if h:
        body += '<div class="lw"><div class="lwk">🏛️ On this day in history</div>' + "".join(
            f'<div class="lh"><b>{x["y"]}</b><span>{esc(re.sub(r"\s*\((?:pictured|depicted)[^)]*\)", "", x["t"]))}' + (f' <a class="lmore" href="{esc(web(x["url"]))}">Read ↗</a>' if x.get("url") else "")
            + '</span></div>' for x in h) + '</div>'
    if tip:
        body += f'<div class="lw"><div class="lwk">💵 Money tip</div><div class="lww" style="font-size:17px">{esc(tip[0])}</div><p>{esc(tip[1])}</p></div>'
    return (f'<details class="card day" {"open" if first else ""}><summary><span class="dd">{d:%A, %B %-d}</span>'
            f'<span class="dim">{esc(w["w"]) if w else ""}</span></summary>{body}</details>')


LEARN_CSS = """
.dash > .day { grid-column: 1 / -1; }
details.day summary { cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
details.day summary::-webkit-details-marker { display: none; }
.dd { font-size: 17px; font-weight: 700; color: #f9b862; }
details.day[open] .dd::before { content: "▾ "; } details.day:not([open]) .dd::before { content: "▸ "; }
.lw { margin-top: 12px; padding: 12px 14px; border-radius: 14px; background: rgba(0,0,0,.22); border: 1px solid rgba(255,255,255,.08); }
.lwk { font-size: 10.5px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: rgba(255,255,255,.6); margin-bottom: 4px; }
.lww { font: 400 26px/1.15 Georgia, serif; } .lww i { font: italic 13px -apple-system, sans-serif; color: rgba(255,255,255,.6); }
.lws { color: #f9b862; font-weight: 650; margin-top: 2px; } .lw p { margin: 6px 0 0; font-size: 13.5px; line-height: 1.5; }
.lex { font-style: italic; color: rgba(255,255,255,.75); } .lmore { color: #f9b862; text-decoration: none; font-size: 12px; white-space: nowrap; }
.lh { display: grid; grid-template-columns: 46px 1fr; gap: 8px; padding: 6px 0; border-bottom: 1px solid rgba(255,255,255,.07); font-size: 13.5px; line-height: 1.45; }
.lh b { color: #f9b862; }
"""


def build_learn():
    now = datetime.now(NY)
    hist = load_state("learn", {}) or {}
    today = now.strftime("%Y-%m-%d")
    if today not in hist or not hist[today].get("word") or not hist[today].get("history") or "•" in str(hist[today].get("word", {}).get("mean", "")):
        e = learn_today(now)
        if e.get("word") or e.get("history") or today not in hist:
            hist[today] = e
    hist = dict(sorted(hist.items())[-365:])
    save_state("learn", hist)
    days = sorted(hist, reverse=True)
    blocks = "".join(learn_block(hist[d], i == 0) for i, d in enumerate(days))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BRIEF_CSS}{EXTRA_CSS}{LOOK_CSS}{LEARN_CSS}</style></head><body>
<header><div><div class="kicker">LEARN</div><h1>Something new every day</h1></div>
<div class="updated">A new word, history and money tip each morning</div></header>
<div class="dash">{blocks}</div>
<footer>Word of the day from Merriam-Webster, history from Wikipedia's "On this day". Every day is kept, newest first: tap a day to open it.
The money tips are general learning, not personal financial advice.</footer>
</body></html>"""
    (OUT / "learn.html").write_text(page)


DAILY_CSS = """
.dash > .day { grid-column: 1 / -1; }
details.day summary { cursor: pointer; list-style: none; display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
details.day summary::-webkit-details-marker { display: none; }
.dd { font-size: 17px; font-weight: 700; color: #f9b862; }
details.day[open] .dd::before { content: "▾ "; } details.day:not([open]) .dd::before { content: "▸ "; }
.dmg { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 6px; }
.dm { display: grid; grid-template-columns: 1fr auto auto; gap: 6px; font-size: 12.5px; padding: 6px 8px;
      border-radius: 9px; background: rgba(255,255,255,.05); }
.dm i { font-style: normal; } .dl { margin: 0; padding-left: 18px; font-size: 13.5px; line-height: 1.6; }
.wh { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; opacity: .65; margin: 14px 0 6px; }
.story .tag { margin-right: 6px; }
"""

WORLD_NEW_CSS = """
.ck { display: flex; gap: 8px; padding: 7px 0; border-bottom: 1px solid rgba(255,255,255,.07); font-size: 13px; }
.ck .dot { margin-top: 5px; flex: none; } .ck .pn { display: block; margin-top: 3px; font-size: 12.5px; color: rgba(255,255,255,.85); text-decoration: none; }
"""
CRYPTO_NEW_CSS = """
.hscroll { overflow-x: auto; }
table.tbl { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }
table.tbl th, table.tbl td { padding: 6px 6px; text-align: right; border-bottom: 1px solid rgba(255,255,255,.07); white-space: nowrap; }
table.tbl th:first-child, table.tbl td:first-child { text-align: left; }
.wh2 { display: grid; grid-template-columns: 70px 52px 1fr; gap: 2px 8px; padding: 6px 0; border-bottom: 1px solid rgba(255,255,255,.07); font-size: 12.5px; }
.wh2 .dim { grid-column: 1 / -1; font-size: 11.5px; } .whv { font-weight: 700; } .whc { font-weight: 600; color: #f9b862; }
"""
BIZ_CSS = """
.gbar { position: relative; height: 12px; background: #f1efea; border-radius: 999px; margin: 10px 0 4px; }
.gbar b { display: block; height: 100%; border-radius: 999px; } .gbar i { position: absolute; top: -4px; bottom: -4px; width: 2px; background: #1b1a18; }
.bz { padding: 8px 0; border-bottom: 1px solid #eeebe5; } .bzh { display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; font-size: 13px; }
.bzh span { color: #8a8782; font-size: 12px; }
.bz .pn { display: flex; justify-content: space-between; gap: 10px; font-size: 12.5px; padding: 3px 0; color: #1b1a18; text-decoration: none; }
.bz .pn span { color: #8a8782; white-space: nowrap; }
.kgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; }
.subs td { vertical-align: top; } .subs td:first-child { width: 62%; } .subs tr.off td { opacity: .55; } .nw { white-space: nowrap; }
.sbadge { display: inline-block; font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 999px; background: #f1efea; color: #6b6862; white-space: nowrap; }
.sbadge.good { background: #dcfce7; color: #15803d; } .sbadge.warnb { background: #fef3c7; color: #b45309; }
"""


# ---------------------------------------------------------------- Business > Subscriptions
def subscriptions_html(now):
    """Every subscription and purchase from money/subscriptions.csv, with the monthly total and what renews next."""
    rows = read_csv("money/subscriptions.csv") if (REPO / "money" / "subscriptions.csv").exists() else []
    month, by, _ = ai_spend()
    api = sum(by.get(month, {}).values())
    lines, monthly, unknown, soon, one_off = [], 0.0, [], [], []
    for r in rows:
        cost = r.get("cost_usd", "").strip()
        val = api if cost == "auto" else (float(cost) if cost not in ("", "?") else None)
        bill, status = r.get("billing", ""), r.get("status", "")
        per_month = None
        if val is not None and status in ("active", "trial"):
            per_month = val if bill in ("monthly", "trial") else val / 12 if bill == "yearly" else 0.0
        if per_month:
            monthly += per_month
        if val is None and status in ("active", "trial") and bill != "one-time":
            unknown.append(r["name"])
        if r.get("renews"):
            try:
                d = datetime.strptime(r["renews"], "%Y-%m-%d").date()
                days = (d - now.date()).days
                if -1 <= days <= 30:
                    soon.append((d, days, r))
            except ValueError:
                pass
        if bill == "one-time" and r.get("since", "")[:7] == now.strftime("%Y-%m"):
            one_off.append((r, val))
        lines.append((r, val, per_month))
    order = {"active": 0, "trial": 1, "ended": 2, "cancelled": 3}
    lines.sort(key=lambda x: (order.get(x[0].get("status"), 9), -(x[2] or 0)))
    badge = {"active": ("Active", "good"), "trial": ("Free trial", "warnb"), "ended": ("Ended", ""), "cancelled": ("Cancelled", "")}

    def price(r, val):
        if val is None:
            return '<span class="dim">add price</span>'
        if r.get("cost_usd") == "auto":
            return f'${val:,.2f} <span class="dim">this month</span>'
        tail = {"monthly": "/mo", "yearly": "/yr", "one-time": " once", "trial": " (trial)"}.get(r.get("billing"), "")
        return f'${val:,.2f}{tail}'
    table = "".join(
        f'<tr class="{"off" if r.get("status") in ("cancelled", "ended") else ""}"><td><b>{esc(r["name"])}</b>'
        f'<div class="fine" style="margin:1px 0 0">{esc(r.get("category", ""))} · {esc(r.get("note", ""))}</div></td>'
        f'<td class="nw">{price(r, val)}</td>'
        f'<td><span class="sbadge {badge.get(r.get("status"), ("", ""))[1]}">{badge.get(r.get("status"), (r.get("status", ""), ""))[0]}</span></td></tr>'
        for r, val, _ in lines)
    soon_html = "".join(
        f'<li class="{"warn" if days <= 3 else "info"}"><span>{"⏰" if days <= 3 else "📅"}</span><div><b>{esc(r["name"])}</b> '
        f'{"trial ends" if r.get("billing") == "trial" else "renews"} {d:%a %b %-d} '
        f'({"today" if days == 0 else "tomorrow" if days == 1 else "ended" if days < 0 else f"in {days} days"}). '
        f'{esc(r.get("note", ""))}</div></li>' for d, days, r in sorted(soon, key=lambda x: x[0]))
    by_cat = {}
    for r, val, pm in lines:
        if pm:
            by_cat[r.get("category", "Other")] = by_cat.get(r.get("category", "Other"), 0) + pm
    mx = max(by_cat.values() or [1])
    cats = "".join(f'<div class="tb"><span class="tbl">{esc(c)}</span><span class="tbb"><b style="width:{v / mx * 100:.0f}%;'
                   f'background:#2563eb"></b></span><span class="tbv">${v:,.2f}</span></div>'
                   for c, v in sorted(by_cat.items(), key=lambda x: -x[1]))
    kpis = (f'<div class="kgrid"><div class="kpi"><div class="klabel">Per month now</div><div class="kval">${monthly:,.2f}</div>'
            f'<div class="ksub">{"+ " + str(len(unknown)) + " without a price yet" if unknown else "all priced"}</div></div>'
            f'<div class="kpi"><div class="klabel">Per year at this rate</div><div class="kval">${monthly * 12:,.0f}</div>'
            f'<div class="ksub">monthly × 12</div></div>'
            f'<div class="kpi"><div class="klabel">Active</div><div class="kval">{sum(1 for r, _, _ in lines if r.get("status") in ("active", "trial"))}</div>'
            f'<div class="ksub">{sum(1 for r, _, _ in lines if r.get("status") == "cancelled")} cancelled</div></div>'
            f'<div class="kpi"><div class="klabel">One-time this month</div><div class="kval">'
            f'${sum(v or 0 for _, v in one_off):,.2f}</div><div class="ksub">{len(one_off)} purchase{"s" if len(one_off) != 1 else ""}'
            f'{" (" + str(sum(1 for _, v in one_off if v is None)) + " without a price)" if any(v is None for _, v in one_off) else ""}</div></div></div>')
    unknown += [r["name"] for r, v in one_off if v is None]
    missing = (f'<p class="note">No price yet for: {esc(", ".join(unknown))}. Tell Claude the price (or edit '
               f'money/subscriptions.csv) and the totals update.</p>' if unknown else "")
    return f"""<div class="mkt" id="m-subs">
<header><div><div class="kicker">MONEY OUT</div><h1>Subscriptions</h1></div><div class="updated">{now:%b %-d, %-I:%M %p} NY</div></header>
<section class="card">{kpis}{missing}</section>
{f'<section class="card"><h2>Coming up</h2><ul class="lessons">{soon_html}</ul></section>' if soon_html else ""}
<section class="card"><h2>Every subscription and purchase</h2><table class="subs"><tr><th>What</th><th>Cost</th><th>Status</th></tr>{table}</table></section>
{f'<section class="card"><h2>Per month by type</h2>{cats}</section>' if cats else ""}
<p class="fine" style="margin:0 4px">From money/subscriptions.csv (names and prices only, no card details). The Anthropic API
line uses the real spend logged by the agents this month. Yearly plans count as 1/12 a month.</p>
</div>"""


# ---------------------------------------------------------------- Trading > P&L
def pnl_html(now):
    """Real paper results by day, week and month for each account, plus win rate by weekday."""
    books = [("Nasdaq", [t for t in trades(TRADE_MARKETS["nasdaq"]) if t["kind"] in ACCOUNT_KINDS]),
             ("Gold", [t for t in trades(TRADE_MARKETS["gold"]) if t["kind"] in ACCOUNT_KINDS]),
             ("Tracker 8", [t for t in trades(TRACKERS["nq8"]) if t["kind"] in ACCOUNT_KINDS])]
    days = sorted({t["day"] for _, ts in books for t in ts})
    if not days:
        return '<div class="mkt" id="m-pnl"><section class="card"><p class="note">No paper trades yet.</p></section></div>'

    def table(keyf, labelf, n):
        groups = {}
        for i, (_, ts) in enumerate(books):
            for t in ts:
                g = groups.setdefault(keyf(t["day"]), [0.0, 0.0, 0.0, [0, 0, 0]])
                g[i] += t["net"]
                g[3][i] += 1
        out = ""
        for k in sorted(groups, reverse=True)[:n]:
            g = groups[k]
            real = g[0] + g[1]
            cells = "".join(f'<td class="{"good" if g[i] >= 0 else "bad"}">{money(g[i]) if g[3][i] else "—"}</td>' for i in range(3))
            out += (f'<tr><td class="nw">{labelf(k)}</td>{cells}<td class="{"good" if real >= 0 else "bad"}"><b>{money(real)}</b></td></tr>')
        return (f'<table class="pnl"><tr><th></th><th>Nasdaq</th><th>Gold</th><th>Tracker 8</th><th>Real total</th></tr>{out}</table>')

    # trading weeks start on Sunday (gold's Sunday night is the first session of the week)
    wk = lambda d: (datetime.strptime(d, "%Y-%m-%d") - timedelta(days=(datetime.strptime(d, "%Y-%m-%d").weekday() + 1) % 7)).strftime("%Y-%m-%d")
    views = [("Days", table(lambda d: d, lambda d: f"{datetime.strptime(d, '%Y-%m-%d'):%a %b %-d}", 30)),
             ("Weeks", table(wk, lambda d: f"Week of {datetime.strptime(d, '%Y-%m-%d'):%b %-d}", 26)),
             ("Months", table(lambda d: d[:7], lambda d: f"{datetime.strptime(d, '%Y-%m'):%B %Y}", 12))]

    real = [(t["day"], t["net"]) for name, ts in books[:2] for t in ts]
    today = now.strftime("%Y-%m-%d")
    monday = (now - timedelta(days=(now.weekday() + 1) % 7)).strftime("%Y-%m-%d")   # this trading week's Sunday
    mon = now.strftime("%Y-%m")
    tot = lambda f: sum(n for d, n in real if f(d))
    k = [("Today", tot(lambda d: d == today)), ("This week", tot(lambda d: d >= monday)),
         ("This month", tot(lambda d: d[:7] == mon)), ("All time", tot(lambda d: True))]
    kpis = "".join(f'<div class="kpi"><div class="klabel">{a}</div><div class="kval {"good" if v >= 0 else "bad"}">{money(v)}</div>'
                   f'<div class="ksub">Nasdaq + gold paper</div></div>' for a, v in k)

    per = {}
    for d, n in real:
        per[d] = per.get(d, 0) + n
    W, H, L, B = 900, 260, 60, 34
    vals = [per[d] for d in sorted(per)][-30:]
    labs = sorted(per)[-30:]
    mx = max([abs(v) for v in vals] + [1])
    bw = (W - L - 20) / max(len(vals), 1)
    zero = 20 + (H - 20 - B) / 2
    bars = "".join(f'<rect x="{L + i * bw + bw * .15:.1f}" y="{min(zero, zero - v / mx * (zero - 20)):.1f}" width="{bw * .7:.1f}" '
                   f'height="{max(abs(v) / mx * (zero - 20), 2):.1f}" rx="4" fill="{"#16a34a" if v >= 0 else "#dc2626"}"/>'
                   f'<text x="{L + i * bw + bw / 2:.1f}" y="{H - 10}" font-size="17" fill="#8a8782" text-anchor="middle">{labs[i][5:]}</text>'
                   for i, v in enumerate(vals))
    chart = (f'<svg viewBox="0 0 {W} {H}"><line x1="{L}" x2="{W - 20}" y1="{zero}" y2="{zero}" stroke="#d6d3cd"/>'
             f'<text x="{L - 8}" y="{26}" font-size="17" fill="#8a8782" text-anchor="end">{money(mx)}</text>'
             f'<text x="{L - 8}" y="{zero + 6}" font-size="17" fill="#8a8782" text-anchor="end">$0</text>{bars}</svg>')

    wd = {}
    for name, ts in books:
        for t in ts:
            k2 = datetime.strptime(t["day"], "%Y-%m-%d").weekday()
            w = wd.setdefault(k2, [0, 0, 0.0])
            w[0] += 1
            w[1] += t["net"] > 0
            w[2] += t["net"]
    wrows = "".join(f'<tr><td>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d]}</td><td>{w[1]}/{w[0]}</td>'
                    f'<td>{w[1] / w[0] * 100:.0f}%</td><td class="{"good" if w[2] >= 0 else "bad"}">{money(w[2])}</td></tr>'
                    for d, w in sorted(wd.items()))
    return f"""<div class="mkt" id="m-pnl">
<header><div><div class="kicker">PROFIT AND LOSS</div><h1>P&amp;L</h1></div><div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<div class="kpis">{kpis}</div>
<section class="card"><h2>Each trading day · Nasdaq + gold paper</h2><div class="chart">{chart}</div></section>
<section class="card"><h2>By day, week and month</h2>{switcher(views, "pnl")}
<p class="fine">TradersPost paper fills, then TradingView estimates less slippage while TradersPost is off (from Dec 23). "Real total" = Nasdaq + gold, the two accounts that send
orders. The 8-contract tracker is TradingView-only, so it is shown but left out of the total. Gold nights count on the
day they start (Sunday night = Sunday), and trading weeks run Sunday to Friday.</p></section>
<section class="card"><h2>Win rate by weekday</h2><table><tr><th>Day</th><th>Won</th><th>Win rate</th><th>Net</th></tr>{wrows}</table>
<p class="fine">All three books together. A handful of trades says very little yet; it gets useful after a few weeks.</p></section>
</div>"""


def build_insights():
    """Days like today, ripple map, attention radar, government money, big money and economy (see insights.py)."""
    import insights
    insights.build(sys.modules[__name__])


def build_journal():
    """Every trade explained, plus the Sunday report (see tradejournal.py)."""
    import tradejournal
    tradejournal.build(sys.modules[__name__])


def build_agents():
    """Which agents are live, what they cost, and Claude plan usage (see agentboard.py)."""
    import agentboard
    agentboard.build(sys.modules[__name__])


def build_earnings():
    """The earnings calendar: who reports each day, expected and past results (see earnings.py)."""
    import earnings
    earnings.build(sys.modules[__name__])


def build_business(now=None):
    now = now or datetime.now(NY)
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{TRADING_CSS}{LAB_CSS}{BIZ_CSS}{INCOME_CSS}{LOOK_CSS}{BIZ_DARK_CSS}</style></head><body>
<nav class="seg"><button data-m="subs">Subscriptions</button><button data-m="biz">Projects</button><button data-m="income">Path to income</button></nav>
{subscriptions_html(now)}
{income_html(now)}
{business_html(now)}
<footer>Business numbers from the free trackers and cost logs (no AI used to build this page).</footer>
<script>
function pick(k) {{
  document.querySelectorAll('.mkt').forEach(e => e.hidden = e.id !== 'm-' + k);
  document.querySelectorAll('.seg button').forEach(b => b.classList.toggle('on', b.dataset.m === k));
  try {{ localStorage.setItem('myos-biz', k); }} catch (e) {{}}
}}
document.querySelectorAll('.seg button').forEach(b => b.onclick = () => pick(b.dataset.m));
let k0 = 'subs'; try {{ k0 = localStorage.getItem('myos-biz') || k0; }} catch (e) {{}}
pick(document.getElementById('m-' + k0) ? k0 : 'subs');
</script>{SWITCH_JS}</body></html>"""
    (OUT / "business.html").write_text(page)


def build_trading():
    import labpages
    import propplan
    import researchpage
    import sizemap
    sync_repo()
    now = datetime.now(NY)
    parts = "".join(market_html(m, now) for m in list(TRADE_MARKETS.values()) + [t for k, t in TRACKERS.items() if k != "nqbe"])   # stop-to-entry tab taken out Dec 30
    parts += pnl_html(now) + week_html(now) + options_html(now) + whatif_html(now) + sizemap.build(sys.modules[__name__], lab_data(now), now) + researchpage.build(sys.modules[__name__], now) + labpages.truth(sys.modules[__name__]) + labpages.crash(sys.modules[__name__]) + propplan.build(sys.modules[__name__], lab_data(now), now) + whatif100_html(now)
    rp_html, rp_js = replay_html(now)
    parts += rp_html + calendar_html(now) + news_impact_html(now)
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{TRADING_CSS}{SAFETY_CSS}{WEEK_CSS}{LAB_CSS}{ATTN_CSS}</style></head><body>
<nav class="seg">{"".join(f'<button data-m="{k}">{esc(n)}</button>' for k, n in
                           trade_tabs() + [("pnl", "P&L"), ("week", "Both + week"), ("lab", "What-if"), ("size", "Size map"), ("research", "Researcher"), ("truth", "Truth check"), ("crash", "Crash lab"), ("plan", "Prop plan"), ("lab100", "100K what-if"), ("replay", "Replay"), ("cal", "Calendar"),
                            ("news", "News impact"), ("options", "Options")])}</nav>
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
{COUNTDOWN_JS}{SWITCH_JS}{rp_js}
</body></html>"""
    (OUT / "trading.html").write_text(page)
    build_business(now)
    save_state("snap-trading", {"trades": {k: {"n": len(v.get("paper", [])), "last": (v.get("paper") or [[None, 0]])[-1]}
                                           for k, v in STATE.get("trading", {}).items()}})


def trade_tabs():
    """The script tabs in order: the stop-to-entry tracker sits right next to the original Nasdaq script."""
    # Dec 30, 2026 (user): the new rules at 6 and at 8 contracts sit next to the original; the 8-contract tab now
    # follows the new 8-contract script; the stop-to-entry tab was taken out (its records stay in
    # paper-trading/nq-stop-to-entry-tracker.csv).
    tabs = [(k, m["name"]) for k, m in {**TRADE_MARKETS, **TRACKERS}.items() if k not in ("nqbe", "nqnew", "nq8")]
    return tabs[:1] + [("nqnew", TRACKERS["nqnew"]["name"]), ("nq8", TRACKERS["nq8"]["name"])] + tabs[1:]


def tracker_empty_html(m, now):
    """A tracker's tab before its first trade: the same layout, everything at the starting values."""
    s, e = next_windows(m["key"], now, 1)[0]
    kpis = [(m.get("bal_label", "Paper balance"), money(START_BALANCE, False), f"starts {m['since']}", ""),
            ("Last trade", "—", "none yet", ""), ("Room to floor", money(DRAWDOWN, False), f"floor {money(START_BALANCE - DRAWDOWN, False)}", ""),
            ("To pass", money(PROFIT_TARGET, False), "incl. 40% rule", ""), ("Win rate", "—", "0W · 0L", ""),
            ("Profit factor", "—", "", ""), ("Total risked", "$0", "sum of stop sizes", ""), ("Net result", "$0", m["net_sub"], "")]
    kpi_html = "".join(f'<div class="kpi"><div class="klabel">{esc(a)}</div><div class="kval {c}">{esc(b)}</div>'
                       f'<div class="ksub">{esc(x)}</div></div>' for a, b, x, c in kpis)
    return f"""<div class="mkt" id="m-{m["key"]}"><header><div><div class="kicker">{esc(m["kicker"])}</div>
<h1>{esc(m["title"])}</h1></div><div class="updated">Tracking starts {s:%a %b %-d, %-I:%M %p} NY</div></header>
<div class="kpis">{kpi_html}</div>
{scoreboard_html(now)}
<section class="card"><h2>Equity vs drawdown floor</h2><div class="chart">{equity_svg([])}</div></section>
<section class="card"><h2>What this tracks</h2><ul class="lessons">
<li class="good"><span>🔁</span><div><b>Switched Dec 30, 2026 to the NEW RULES</b> (from Thu Dec 31): the next candle must close past the
breakout candle's own low / high, and the stop moves to the entry after Target 1. Why: 60-day backtest at 8 contracts
+$13,364 vs +$7,696 for the old 8-contract script, worst day −$936 vs −$1,948, biggest dip $936 vs $2,132.
Dec 21-30 stay as they happened (old rules).</div></li>
<li><span>📍</span><div>Sized, sized <b>8 contracts</b> (3 at Target 1, 3 at Target 2,
1 at Target 3, 1 runner) instead of 6, with the 60-point stop cap, $1,250 daily stop and Select 50K rules.</div></li>
<li class="good"><span>✅</span><div>Tracking only: a TradingView script with no alert, so it never sends orders to TradersPost or Tradeify.
Its trades are copied here from its TradingView Strategy Report after each Nasdaq session (Mon-Thu, 9:30-11:00 AM NY).</div></li>
<li><span>💡</span><div>Why: the What-if lab's 60-day best safe pick (+$9,929, 18 of 28 days won, worst day −$964,
2 evaluations passed / 0 blown, vs +$7,446 at 6 contracts). After ~15-20 sessions it gets compared with the live script.</div></li>
</ul></section>
<section class="card"><h2>Trade log</h2><p class="note">No trades yet. The first window is {s:%A %b %-d}, 9:30-11:00 AM NY.</p></section>
</div>"""


# ---------------------------------------------------------------- stop-to-entry tracker (Trading > NQ stop to entry)
def entry_stop_board(now):
    """The live Nasdaq script next to the same script with the stop moved to the entry after Target 1, day by day from Dec 30."""
    start = TRACKERS["nqbe"]["start"]
    live = {r["day"]: float(r["script_net"]) for r in read_csv("paper-trading/script-results.csv")
            if r["market"] == "nasdaq" and r["day"] >= start}
    for t in trades(TRADE_MARKETS["nasdaq"]):
        if t["day"] >= start and t["kind"] in ACCOUNT_KINDS:
            live.setdefault(t["day"], t["net"])
    new = {t["day"]: t["net"] for t in trades(TRACKERS["nqbe"]) if t["day"] >= start}
    both = sorted(set(live) & set(new))
    a, b = sum(live[d] for d in both), sum(new[d] for d in both)
    cell = lambda v: f'<td class="{"good" if v >= 0 else "bad"}">{money(v)}</td>'
    won = lambda x: f"{sum(1 for d in both if x[d] > 0)}/{len(both)}"
    differ = sum(1 for d in both if abs(live[d] - new[d]) >= 1)
    lead = b - a
    if not both:
        verdict = "Nothing to compare yet. The first shared day shows here after its session."
    elif not differ:
        verdict = ("<b>Level so far.</b> Both scripts had the same result every day. They can only differ on days when Target 1 is hit.")
    else:
        verdict = (f'The new version is <b class="{"good" if lead >= 0 else "bad"}">{"ahead" if lead >= 0 else "behind"} by '
                   f'{money(abs(lead), False)}</b>. The two had a different result on {differ} of {len(both)} days.')
    days = WINDOWS["nqbe"]["days"]
    review = nth_session(start, days, 20)
    done = len(script_sessions(start, now, days))
    rows = "".join(f'<tr><td>{datetime.strptime(d, "%Y-%m-%d"):%a %b %-d}</td>{cell(live[d])}{cell(new[d])}'
                   f'<td class="{"good" if new[d] - live[d] > 0 else "bad" if new[d] - live[d] < 0 else ""}">'
                   f'{money(new[d] - live[d]) if abs(new[d] - live[d]) >= 1 else "same"}</td></tr>' for d in reversed(both)) \
        or '<tr><td colspan="4">No shared days yet.</td></tr>'
    return f"""<section class="card"><h2>Which stop is better? · from Dec 30</h2>
<table><tr><th>Script</th><th>Total</th><th>Won</th></tr>
<tr><td><b>Nasdaq original</b><div class="fine">stop 5 points past the candle</div></td>{cell(a)}<td>{won(live)}</td></tr>
<tr><td><b>Stop to entry</b><div class="fine">stop to the entry after Target 1</div></td>{cell(b)}<td>{won(new)}</td></tr></table>
<p class="note">{verdict}</p>
<div class="sbbar"><i style="width:{min(100, done / 20 * 100):.0f}%"></i></div>
<p class="fine">Session {done} of 20 before the review ({review:%a %b %-d}). The live script only changes if you say so.</p>
<h2 style="margin-top:14px">Day by day</h2>
<table><tr><th>Day</th><th>Original</th><th>Stop to entry</th><th>Difference</th></tr>{rows}</table>
<p class="fine">Both columns are TradingView's own numbers before slippage, so the original can read a little higher here than on its own tab.</p></section>
<section class="card"><h2>What changed, and the first test</h2><ul class="lessons">
<li><span>📍</span><div>Same script, same entries, same 6 micros. The only change: when Target 1 is hit, the stop moves to the <b>entry price</b>
instead of 5 points past that candle.</div></li>
<li class="good"><span>✅</span><div>TradingView test, Nov 2 to Dec 29, 29 trades: <b>+$9,229</b> with the new stop, +$8,516 with the original. 23 winning days
against 18, and the biggest dip was $726 against $901.</div></li>
<li class="warn"><span>⚠️</span><div>It can also cost money: on Dec 24 it left early with $114 while the original made $640. The whole lead is $713, so it has
to prove itself here first.</div></li>
<li><span>💡</span><div>TradingView only: no alert, so it never sends an order.</div></li></ul></section>"""


# ---------------------------------------------------------------- new-rules tracker (Trading > NQ new rules)
def new_rules_board(now, key="nqnew"):
    """The live Nasdaq script next to a new-rules tracker (stronger confirm + stop to entry; 6 or 8 contracts), day by day from Dec 31."""
    tk = TRACKERS[key]
    n = tk["contracts"]
    start = tk["start"]
    live = {r["day"]: float(r["script_net"]) for r in read_csv("paper-trading/script-results.csv")
            if r["market"] == "nasdaq" and r["day"] >= start}
    for t in trades(TRADE_MARKETS["nasdaq"]):
        if t["day"] >= start and t["kind"] in ACCOUNT_KINDS:
            live.setdefault(t["day"], t["net"])
    new = {t["day"]: t["net"] for t in trades(tk) if t["day"] >= start}
    both = sorted(set(live) & set(new))
    a, b = sum(live[d] for d in both), sum(new[d] for d in both)
    cell = lambda v: f'<td class="{"good" if v >= 0 else "bad"}">{money(v)}</td>'
    won = lambda x: f"{sum(1 for d in both if x[d] > 0)}/{len(both)}"
    differ = sum(1 for d in both if abs(live[d] - new[d]) >= 1)
    lead = b - a
    if not both:
        verdict = "Nothing to compare yet. The first shared day shows here after its session."
    elif not differ:
        verdict = ("<b>Level so far.</b> Both scripts had the same result every day. They differ when the stronger confirm skips or delays an entry, or Target 1 is hit.")
    else:
        verdict = (f'The new version is <b class="{"good" if lead >= 0 else "bad"}">{"ahead" if lead >= 0 else "behind"} by '
                   f'{money(abs(lead), False)}</b>. The two had a different result on {differ} of {len(both)} days.')
    days = WINDOWS[key]["days"]
    review = nth_session(start, days, 20)
    done = len(script_sessions(start, now, days))
    rows = "".join(f'<tr><td>{datetime.strptime(d, "%Y-%m-%d"):%a %b %-d}</td>{cell(live[d])}{cell(new[d])}'
                   f'<td class="{"good" if new[d] - live[d] > 0 else "bad" if new[d] - live[d] < 0 else ""}">'
                   f'{money(new[d] - live[d]) if abs(new[d] - live[d]) >= 1 else "same"}</td></tr>' for d in reversed(both)) \
        or '<tr><td colspan="4">No shared days yet.</td></tr>'
    return f"""<section class="card"><h2>Original vs new rules · from Dec 31</h2>
<table><tr><th>Script</th><th>Total</th><th>Won</th></tr>
<tr><td><b>Nasdaq original</b><div class="fine">stop 5 points past the candle</div></td>{cell(a)}<td>{won(live)}</td></tr>
<tr><td><b>New rules · {n}</b><div class="fine">stronger confirm + stop to entry, {n} micros</div></td>{cell(b)}<td>{won(new)}</td></tr></table>
<p class="note">{verdict}</p>
<div class="sbbar"><i style="width:{min(100, done / 20 * 100):.0f}%"></i></div>
<p class="fine">Session {done} of 20 before the review ({review:%a %b %-d}). The live script only changes if you say so.</p>
<h2 style="margin-top:14px">Day by day</h2>
<table><tr><th>Day</th><th>Original</th><th>New rules</th><th>Difference</th></tr>{rows}</table>
<p class="fine">Both columns are TradingView's own numbers before slippage, so the original can read a little higher here than on its own tab.</p></section>
<section class="card"><h2>What changed, and the backtest</h2><ul class="lessons">
<li><span>📍</span><div>Same script at {n} micros ({"3 / 3 / 1 + 1 runner" if n == 8 else "2 / 2 / 1 + 1 runner"}), with two changes: <b>stronger confirm</b> (the next candle must close past the breakout candle's own
low for sells / high for buys, after the Dec 30 9:35 fake-out) and <b>stop to the entry</b> after Target 1.</div></li>
<li class="good"><span>✅</span><div>{"60-day backtest at 8 contracts: <b>+$13,364</b> against +$7,696 for the original at 8, worst day −$936 against −$1,948, biggest dip $936 against $2,132. Starts fresh on Dec 31 (the old 8-contract days, Dec 21-30, are kept in the records, not shown here). The original column is 6 micros, so the gap includes the bigger size." if n == 8 else "60-day backtest: <b>+$10,734</b> against +$6,116 for the original, 22 of 25 days won, biggest dip $702 against $1,619."}</div></li>
<li class="warn"><span>⚠️</span><div>It skips some winners too: on Dec 21 the stronger confirm would have missed a +$629 day. It has to prove itself here first.</div></li>
<li><span>💡</span><div>TradingView only: no alert, so it never sends an order. The live script only changes if you say so.</div></li></ul></section>"""


# ---------------------------------------------------------------- tracker scoreboard (Trading > NQ 8× tracker)
TRACK_START = "2026-12-21"      # first session of the 8-contract tracker


def script_sessions(start, now, days, end_hour=11):
    """The script's own trading days from start to now (today counts once its window is over)."""
    d, out = datetime.strptime(start, "%Y-%m-%d").date(), []
    while d <= now.date():
        if d.weekday() in days and (d < now.date() or now.hour >= end_hour):
            out.append(d)
        d += timedelta(days=1)
    return out


def nth_session(start, days, n):
    d, k = datetime.strptime(start, "%Y-%m-%d").date(), 0
    while True:
        if d.weekday() in days:
            k += 1
            if k == n:
                return d
        d += timedelta(days=1)


def scoreboard_html(now):
    """Live 6-contract script vs the 8-contract tracker (and gold), week by week from Dec 21."""
    groups = [("Live NQ 6", "TradersPost Paper",
               [t for t in trades(TRADE_MARKETS["nasdaq"]) if t["kind"] in ACCOUNT_KINDS and t["day"] >= TRACK_START]),
              ("Tracker 8", "TradingView only",
               [t for t in trades(TRACKERS["nq8"]) if t["day"] >= TRACK_START]),
              ("Gold 6", "TradersPost Paper 2",
               [t for t in trades(TRADE_MARKETS["gold"]) if t["kind"] in ACCOUNT_KINDS and t["day"] >= TRACK_START])]
    monday = (now - timedelta(days=now.weekday())).strftime("%Y-%m-%d")
    rows = ""
    for name, where, ts in groups:
        nets = [t["net"] for t in ts]
        wk = sum(t["net"] for t in ts if t["day"] >= monday)
        tot = sum(nets)
        rows += (f'<tr><td><b>{esc(name)}</b><div class="fine">{esc(where)}</div></td>'
                 f'<td class="{"good" if wk >= 0 else "bad"}">{money(wk) if ts else "—"}</td>'
                 f'<td class="{"good" if tot >= 0 else "bad"}">{money(tot) if ts else "—"}</td>'
                 f'<td>{sum(1 for n in nets if n > 0)}/{len(ts)}</td>'
                 f'<td>{(money(max(nets)) + "<br>" + money(min(nets))) if nets else "—"}</td></tr>')
    live, trk = groups[0][2], groups[1][2]
    days = WINDOWS["nq8"]["days"]
    done = len(script_sessions(TRACK_START, now, days))
    review = nth_session(TRACK_START, days, 15)
    if not trk and not live:
        verdict = (f"Nothing to compare yet: the first session is {nth_session(TRACK_START, days, 1):%a %b %-d}, "
                   f"9:30-11:00 AM NY.")
    else:
        lv, tv = sum(t["net"] for t in live), sum(t["net"] for t in trk)
        expect = lv * 8 / 6
        lead = tv - lv
        verdict = (f"The tracker is <b class=\"{'good' if lead >= 0 else 'bad'}\">{'ahead of' if lead >= 0 else 'behind'} "
                   f"the live script by {money(abs(lead), False)}</b>. At 8/6 of the live result it would be about "
                   f"{money(expect)}; a big gap from that means the two took different trades (check its TradingView "
                   f"Strategy Report).")
    weeks = []
    d = datetime.strptime(TRACK_START, "%Y-%m-%d")
    d -= timedelta(days=d.weekday())
    while d.strftime("%Y-%m-%d") <= monday:
        a, b = d.strftime("%Y-%m-%d"), (d + timedelta(days=7)).strftime("%Y-%m-%d")
        weeks.append((d, [sum(t["net"] for t in ts if a <= t["day"] < b) for _, _, ts in groups],
                      [sum(1 for t in ts if a <= t["day"] < b) for _, _, ts in groups]))
        d += timedelta(days=7)
    wrows = "".join(f'<tr><td>Week of {w:%b %-d}</td>' + "".join(
        f'<td class="{"good" if v >= 0 else "bad"}">{money(v) if n else "—"}</td>' for v, n in zip(vals, ns)) + '</tr>'
        for w, vals, ns in reversed(weeks)) or f'<tr><td colspan="4">Starts the week of Dec 21.</td></tr>'
    pct = min(100, done / 15 * 100)
    return f"""<section class="card"><h2>Scoreboard · from Dec 21</h2>
<table class="sb"><tr><th>Script</th><th>This week</th><th>Since Dec 21</th><th>Won</th><th>Best / worst</th></tr>{rows}</table>
<p class="note">{verdict}</p>
<div class="sbbar"><i style="width:{pct:.0f}%"></i></div>
<p class="fine">Session {done} of 15-20 before the review (15th session: {review:%a %b %-d}). Then the tracker and the live
script go side by side in a table, and the tracker moves to TradersPost paper only if you OK it.</p>
<h2 style="margin-top:14px">Week by week</h2>
<table><tr><th>Week</th><th>Live NQ 6</th><th>Tracker 8</th><th>Gold 6</th></tr>{wrows}</table></section>"""


# ---------------------------------------------------------------- missed trades (setups the rules skipped)
def missed_html(m, now):
    """Setups the script's own filters skipped in the last 60 days (MAMBA replay), and what each would have made."""
    lab = lab_data(now) or {}
    d = lab.get(m["key"]) or {}
    sk = sorted(d.get("skips") or [], key=lambda x: (x["day"], x["time"]))
    base = (d.get("stops") or {}).get(LAB_BASE[m["key"]], [])
    if not sk and not base:
        return ""
    sim = eval_sim(base) if base else {}
    tot = sum(x["net"] for x in sk)
    won = sum(1 for x in sk if x["net"] > 0)
    rows = "".join(
        f'<tr><td>{x["day"][5:]}</td><td>{esc(x["time"])}</td><td>{esc(x["side"])}</td><td>{esc(x["why"])}</td>'
        f'<td class="{"good" if x["net"] >= 0 else "bad"}">{money(x["net"])}</td></tr>' for x in reversed(sk[-30:]))
    acct = "".join(
        f'<tr><td>{dd[5:]}</td><td>—</td><td>—</td><td>Sat out: within $250 of the drawdown floor</td>'
        f'<td class="{"good" if n >= 0 else "bad"}">{money(n)}</td></tr>' for dd, n in sim.get("sat_out", []))
    acct += "".join(
        f'<tr><td>{dd[5:]}</td><td>—</td><td>—</td><td>$1,250 daily stop closed it early</td>'
        f'<td class="bad">{money(n)} → {money(-DAY_STOP)}</td></tr>' for dd, n in sim.get("capped", []))
    if sk:
        verdict = (f"In the last 60 days the rules skipped <b>{len(sk)}</b> setups. {won} would have won and "
                   f"{len(sk) - won} lost; together they would have made <b class=\"{'good' if tot >= 0 else 'bad'}\">"
                   f"{money(tot)}</b> at 6 contracts, so skipping them "
                   f"{'saved you ' + money(-tot, False) if tot < 0 else 'cost you ' + money(tot, False) + ' of profit'}.")
    else:
        verdict = "No setups were skipped by the script's filters in the last 60 days."
    built = (lab.get("built") or "")[:16].replace("T", " ")
    return f"""<section class="card"><h2>Missed trades · last 60 days</h2>
<p class="note">{verdict}</p>
<table class="mtab"><tr><th>Day</th><th>Time</th><th>Side</th><th>Why the rules skipped it</th><th>If taken</th></tr>{acct}{rows}</table>
<p class="fine">From the MAMBA replay of the script's own rules on Yahoo 5-minute prices (re-run {esc(built)} NY), at 6
contracts with the script's exits. "If taken" is what that setup would have made had the rule let it through; a later
setup the same day may still have been taken. The script has no news filter: the Calendar and News impact tabs show
news days. Past results only, not advice.</p></section>"""


# ---------------------------------------------------------------- funded account simulator (What-if)
FUNDED_LOCK = START_BALANCE + 100      # funded floor stops trailing at $50,100
PAYOUT_DAYS, PAYOUT_MIN_DAY, PAYOUT_SHARE, PAYOUT_MAX, TRADER_SPLIT = 5, 150, 0.5, 2500, 0.9


def funded_sim(days_net, acct=None):
    """A Select Flex funded account (rules from paper-trading/select50k-notes.md): $2,000 end-of-day trailing floor
    that locks at $50,100, a payout after every 5 winning days of $150+ (50% of the profit, at most $2,500, you keep
    90%), the scripts' $1,250 daily stop and $250 floor buffer. A blown account starts a fresh one."""
    A = acct or ACCT50
    r = {"payouts": [], "blows": [], "path": [], "sat": 0}
    bal = peak = A["start"]
    wins = 0
    for d, n in days_net:
        floor = min(peak - A["dd"], A["lock"])
        if bal - floor <= A["buffer"]:
            r["sat"] += 1
            r["path"].append((d, bal, floor, ""))
            continue
        n = max(n, -A["day_stop"])
        bal += n
        peak = max(peak, bal)
        floor = min(peak - A["dd"], A["lock"])
        ev = ""
        if bal <= floor:
            ev = "blown"
            r["blows"].append(d)
        else:
            if n >= A["pay_min"]:
                wins += 1
            if wins >= PAYOUT_DAYS and bal > A["start"]:
                amt = round(min(PAYOUT_SHARE * (bal - A["start"]), A["pay_max"]), 2)
                bal -= amt
                r["payouts"].append((d, amt))
                wins, ev = 0, "payout"
        r["path"].append((d, bal, floor, ev))
        if ev == "blown":
            bal = peak = A["start"]
            wins = 0
    r["bal"], r["wins"] = bal, wins
    return r


def funded_svg(r, color, acct=None):
    START = (acct or ACCT50)["start"]
    path = r["path"]
    if not path:
        return ""
    W, H = 900, 360
    vals = [b for _, b, _, _ in path] + [f for _, _, f, _ in path]
    lo, hi = min(vals) - 150, max(vals) + 250
    fx = lambda i: 80 + i * (W - 110) / max(len(path) - 1, 1)
    fy = lambda v: 25 + (H - 65) * (1 - (v - lo) / (hi - lo))
    out = (f'<line x1="80" x2="{W - 30}" y1="{fy(START):.1f}" y2="{fy(START):.1f}" stroke="#8a8782" '
           f'stroke-dasharray="6 6"/><text x="74" y="{fy(START) + 6:.1f}" font-size="22" fill="#8a8782" '
           f'text-anchor="end">${START:,}</text>')
    out += (f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(f):.1f}" for i, (_, _, f, _) in enumerate(path))}" fill="none" '
            f'stroke="#dc2626" stroke-width="2.5" stroke-dasharray="4 4"/>'
            f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(b):.1f}" for i, (_, b, _, _) in enumerate(path))}" fill="none" '
            f'stroke="{color}" stroke-width="3.5"/>')
    paid = dict(r["payouts"])
    for i, (d, b, f, ev) in enumerate(path):
        if ev:
            c2 = "#16a34a" if ev == "payout" else "#dc2626"
            lab = f"PAYOUT ${paid[d]:,.0f}" if ev == "payout" else "BLOWN"
            out += (f'<circle cx="{fx(i):.1f}" cy="{fy(b):.1f}" r="11" fill="{c2}" stroke="#fff" stroke-width="2"/>'
                    f'<text x="{fx(i):.1f}" y="{fy(b) - 14:.1f}" font-size="24" font-weight="800" fill="{c2}" '
                    f'text-anchor="middle">{lab}</text>')
    out += (f'<text x="80" y="{H - 8}" font-size="22" fill="#8a8782">{path[0][0][5:]}</text><text x="{W - 30}" y="{H - 8}" '
            f'font-size="22" fill="#8a8782" text-anchor="end">{path[-1][0][5:]}</text>')
    return f'<svg viewBox="0 0 {W} {H}">{out}</svg>'


def funded_html(now):
    lab = lab_data(now) or {}
    views = []
    for key, cs in (("nasdaq", (6, 8)), ("gold", (6, 8))):
        base = ((lab.get(key) or {}).get("stops") or {}).get(LAB_BASE[key])
        if not base:
            continue
        for ci, c in enumerate(cs):
            r = funded_sim([(d, n * c / 6) for d, n in base])
            paid = sum(a for _, a in r["payouts"])
            pays = ", ".join(f"{d[5:]} {money(a, False)}" for d, a in r["payouts"]) or "none yet"
            pills = (f'<div class="pills"><span class="good">{len(r["payouts"])} payout{"s" if len(r["payouts"]) != 1 else ""}</span>'
                     f'<span>Withdrawn {money(paid, False)}</span><span class="good">You keep {money(paid * TRADER_SPLIT, False)} (90%)</span>'
                     f'<span class="{"bad" if r["blows"] else ""}">{len(r["blows"])} blown</span>'
                     f'<span>Balance now {money(r["bal"], False)} · {r["wins"]}/5 winning days to the next payout</span></div>')
            views.append((f"{TRADE_MARKETS[key]['name']} {c}",
                          pills + account_wrap(funded_svg(r, LAB_COLORS[ci])) +
                          f'<p class="fine">Payouts: {esc(pays)}.'
                          + (f' Blown: {", ".join(d[5:] for d in r["blows"])} (a fresh account starts the next day).' if r["blows"] else "")
                          + (f' Sat out {r["sat"]} day{"s" if r["sat"] != 1 else ""} within $250 of the floor.' if r["sat"] else "")
                          + '</p>'))
    if not views:
        return ""
    return f"""<section class="card"><h2>If it were funded · last 60 days</h2>{switcher(views, "fund")}
<p class="fine">The same replayed days run through a Tradeify Select Flex funded account, using the rules in your notes:
$2,000 end-of-day trailing floor that locks at $50,100, a payout after every 5 winning days of $150 or more (50% of the
profit, at most $2,500, you keep 90%), plus the script's $1,250 daily stop and $250 floor buffer. Solid line = balance,
red dashes = floor. Simplified: Tradeify's exact payout terms (minimums, buffers, review time) can differ, so check their
site before counting on it. Contract counts other than 6 are scaled. Past results, not advice.</p></section>"""



# ---------------------------------------------------------------- account settings for the what-if lab
ACCT50 = dict(name="Select 50K", start=START_BALANCE, dd=DRAWDOWN, target=PROFIT_TARGET, cons=CONSISTENCY,
              day_stop=DAY_STOP, buffer=DD_BUFFER, contracts=LAB_CONTRACTS, cur_c=6,
              cur_word="Right now", cur_label="Now: 6× Select script", cur_desc="as the script trades now",
              cur_note="how the live Select script trades now (6 contracts, its own stop rule)",
              lock=FUNDED_LOCK, pay_min=PAYOUT_MIN_DAY, pay_max=PAYOUT_MAX)
# Tradeify Select 100K (help.tradeify.co, checked Dec 21, 2026): $6,000 target, $3,000 end-of-day trailing drawdown
# (no lock in the evaluation), best day at most 40% of profit, 3+ trading days, up to 80 micros. Funded Select Flex:
# same $3,000 trailing floor that locks at $100,100, payout after 5 winning days of $200+, 50% of profit, at most
# $3,500 per payout (accounts bought after Sep 1, 2026), 90/10 split. The script's own daily stop and floor buffer
# are scaled 1.5x like the drawdown ($1,875 and $375): our assumption for a 100K version of the script.
ACCT100 = dict(name="Select 100K", start=100_000, dd=3_000, target=6_000, cons=0.40,
               day_stop=1_875, buffer=375, contracts=[6, 8, 10, 12, 15, 18, 20], cur_c=9,
               cur_word="Same risk as the 50K, scaled to 100K", cur_label="9× (the 50K script × 1.5)",
               cur_desc="with the 50K script scaled to 9 contracts (1.5× like the drawdown)",
               cur_note="9 contracts, the 50K script scaled 1.5× like the drawdown", lock=100_100, pay_min=200, pay_max=3_500)


def journey_sim(days_net, A):
    """The whole path on one account size: buy an evaluation, pass it, trade the funded account and take payouts;
    if an evaluation or a funded account blows, buy a new evaluation the next day."""
    r = {"evals": 0, "passed": 0, "eval_blown": 0, "funded_blown": 0, "payouts": [], "path": []}
    stage, bal, peak, days, wins = "eval", A["start"], A["start"], [], 0
    r["evals"] = 1
    for d, n in days_net:
        lock = A["lock"] if stage == "funded" else None
        floor = peak - A["dd"] if lock is None else min(peak - A["dd"], lock)
        if bal - floor <= A["buffer"]:
            r["path"].append((d, stage, bal, ""))
            continue
        n = max(n, -A["day_stop"])
        bal += n
        peak = max(peak, bal)
        floor = peak - A["dd"] if lock is None else min(peak - A["dd"], lock)
        ev = ""
        if stage == "eval":
            if n:
                days.append(n)
            prof = bal - A["start"]
            if bal <= floor:
                ev, r["eval_blown"], r["evals"] = "eval blown", r["eval_blown"] + 1, r["evals"] + 1
            elif prof >= A["target"] and len(days) >= 3 and max(days) <= A["cons"] * prof:
                ev, r["passed"], stage = "passed", r["passed"] + 1, "funded"
                r["path"].append((d, "eval", bal, ev))
                bal = peak = A["start"]
                days, wins = [], 0
                continue
        else:
            if bal <= floor:
                ev, r["funded_blown"], r["evals"] = "funded blown", r["funded_blown"] + 1, r["evals"] + 1
            else:
                if n >= A["pay_min"]:
                    wins += 1
                if wins >= PAYOUT_DAYS and bal > A["start"]:
                    amt = round(min(PAYOUT_SHARE * (bal - A["start"]), A["pay_max"]), 2)
                    bal -= amt
                    r["payouts"].append((d, amt))
                    wins, ev = 0, "payout"
        r["path"].append((d, stage, bal, ev))
        if ev in ("eval blown", "funded blown"):
            stage, bal, peak, days, wins = "eval", A["start"], A["start"], [], 0
    r["stage"], r["bal"], r["wins"] = stage, bal, wins
    return r


def lab100_summary(base, since, A):
    """One row per contract count: evaluations passed / blown, then the full journey with payouts."""
    days = [(d, n) for d, n in base if d >= since]
    rows, best = "", None
    for c in A["contracts"]:
        sc = [(d, n * c / 6) for d, n in days]
        ev = eval_sim(sc, A)
        j = journey_sim(sc, A)
        paid = sum(a for _, a in j["payouts"])
        net = sum(n for _, n in ev["real"])
        if best is None or (paid, -ev["blows"]) > (best[1], -best[2]):
            best = (c, paid, ev["blows"])
        rows += (f'<tr><td><b>{c}</b></td><td class="{"good" if net >= 0 else "bad"}">{_k(net)}</td>'
                 f'<td><b class="good">{ev["passes"]}</b> / <b class="{"bad" if ev["blows"] else ""}">{ev["blows"]}</b></td>'
                 f'<td><b>{len(j["payouts"])}</b>{f" · {money(paid, False)}" if paid else ""}'
                 f'{f"<div class=ks2>keep {money(paid * TRADER_SPLIT, False)}</div>" if paid else ""}</td>'
                 f'<td class="{"bad" if j["funded_blown"] else ""}">{j["funded_blown"]}</td></tr>')
    table = (f'<div class="hscroll"><table class="mtab"><tr><th>Micros</th><th>Result</th><th>Evals passed / blown</th>'
             f'<th>Payouts · paid out (you keep 90%)</th><th>Funded blown</th></tr>{rows}</table></div>')
    return table, best


def lab100_journey_html(base, since, A, c, color):
    days = [(d, n * c / 6) for d, n in base if d >= since]
    j = journey_sim(days, A)
    paid = sum(a for _, a in j["payouts"])
    path = j["path"]
    if not path:
        return ""
    W, H = 900, 360
    vals = [b for _, _, b, _ in path] + [A["start"] - A["dd"], A["start"] + A["target"]]
    lo, hi = min(vals) - 200, max(vals) + 300
    fx = lambda i: 80 + i * (W - 110) / max(len(path) - 1, 1)
    fy = lambda v: 25 + (H - 65) * (1 - (v - lo) / (hi - lo))
    out = (f'<line x1="80" x2="{W - 30}" y1="{fy(A["start"]):.1f}" y2="{fy(A["start"]):.1f}" stroke="#8a8782" stroke-dasharray="6 6"/>'
           f'<text x="74" y="{fy(A["start"]) + 6:.1f}" font-size="20" fill="#8a8782" text-anchor="end">${A["start"] / 1000:.0f}K</text>')
    seg, cur = [], []
    for i, (d, st, b, ev) in enumerate(path):
        cur.append((i, st, b))
        if ev in ("passed", "eval blown", "funded blown"):
            seg.append(cur)
            cur = []
    if cur:
        seg.append(cur)
    for sg in seg:
        col = "#9333ea" if sg[0][1] == "funded" else color
        out += f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(b):.1f}" for i, _, b in sg)}" fill="none" stroke="{col}" stroke-width="3.5"/>'
    paid_on = dict(j["payouts"])
    for i, (d, st, b, ev) in enumerate(path):
        if ev:
            c2 = "#dc2626" if "blown" in ev else "#16a34a"
            lab = {"passed": "PASSED", "payout": f"PAYOUT ${paid_on.get(d, 0):,.0f}"}.get(ev, "BLOWN")
            out += (f'<circle cx="{fx(i):.1f}" cy="{fy(b):.1f}" r="10" fill="{c2}" stroke="#fff" stroke-width="2"/>'
                    f'<text x="{fx(i):.1f}" y="{fy(b) - 14:.1f}" font-size="20" font-weight="800" fill="{c2}" '
                    f'text-anchor="{"end" if fx(i) > W - 160 else "start" if fx(i) < 160 else "middle"}">{lab}</text>')
    out += (f'<text x="80" y="{H - 8}" font-size="20" fill="#8a8782">{path[0][0][5:]}</text><text x="{W - 30}" y="{H - 8}" '
            f'font-size="20" fill="#8a8782" text-anchor="end">{path[-1][0][5:]}</text>')
    pills = (f'<div class="pills"><span>{j["evals"]} evaluation{"s" if j["evals"] != 1 else ""} bought</span>'
             f'<span class="good">{j["passed"]} passed</span><span class="{"bad" if j["eval_blown"] else ""}">{j["eval_blown"]} eval blown</span>'
             f'<span class="good">{len(j["payouts"])} payout{"s" if len(j["payouts"]) != 1 else ""} · {money(paid, False)}</span>'
             f'<span class="good">You keep {money(paid * TRADER_SPLIT, False)}</span>'
             f'<span class="{"bad" if j["funded_blown"] else ""}">{j["funded_blown"]} funded blown</span>'
             f'<span>Now: {"funded" if j["stage"] == "funded" else "in evaluation"} at {money(j["bal"], False)}</span></div>')
    pays = ", ".join(f"{d[5:]} {money(a, False)}" for d, a in j["payouts"]) or "none"
    return (pills + f'<div class="chart"><svg viewBox="0 0 {W} {H}">{out}</svg></div>'
            f'<p class="fine">Blue = evaluation, purple = funded account, green dots = passed or payout, red = blown (a new '
            f'evaluation starts the next day). Payouts: {esc(pays)}.</p>')


SHUFFLES = 2000


def first_eval(days, A):
    """One evaluation from the first day until it passes, blows or the days run out (the script sits out near the floor)."""
    bal = peak = A["start"]
    ds = []
    for i, n in enumerate(days):
        if bal - (peak - A["dd"]) <= A["buffer"]:
            continue
        n = max(n, -A["day_stop"])
        bal += n
        peak = max(peak, bal)
        if n:
            ds.append(n)
        prof = bal - A["start"]
        if bal <= peak - A["dd"]:
            return "blown", i + 1
        if prof >= A["target"] and len(ds) >= 3 and max(ds) <= A["cons"] * prof:
            return "passed", i + 1
    return "open", len(days)


def shuffle_test(stops, since, A, market):
    """Every stop rule: the same days in SHUFFLES random orders (fixed seed, so numbers only change with new data)."""
    import random
    rng = random.Random(7)
    out = []
    for si, (label, base) in enumerate(stops.items()):
        raw = [n for d, n in base if d >= since]
        if len(raw) < 5:
            continue
        orders = [rng.sample(raw, len(raw)) for _ in range(SHUFFLES)]
        curve, safe = [], 0
        for c in range(1, 21):
            res = [first_eval([x * c / 6 for x in o], A) for o in orders]
            blow = sum(r[0] == "blown" for r in res)
            passed = sorted(r[1] for r in res if r[0] == "passed")
            curve.append((c, blow / SHUFFLES * 100, len(passed) / SHUFFLES * 100))
            if blow == 0 and safe == c - 1:
                safe = c
        row = {"label": label, "si": si, "days": len(raw), "safe": safe, "curve": curve}
        if safe:
            res = [first_eval([x * safe / 6 for x in o], A) for o in orders]
            passed = sorted(r[1] for r in res if r[0] == "passed")
            fund = [funded_sim([("", x * safe / 6) for x in o], A) for o in orders[:500]]
            row.update(passp=len(passed) / SHUFFLES * 100, med=passed[len(passed) // 2] if passed else None,
                       pays=sum(len(f["payouts"]) for f in fund) / len(fund),
                       paid=sum(sum(a for _, a in f["payouts"]) for f in fund) / len(fund),
                       fblow=sum(1 for f in fund if f["blows"]) / len(fund) * 100,
                       worst=first_eval(sorted(x * safe / 6 for x in raw), A)[0])
        out.append(row)
    return out


def shuffle_html(stops, since, A, market):
    rows = shuffle_test(stops, since, A, market)
    if not rows:
        return '<p class="note">Not enough days yet.</p>'
    live = next((r for r in rows if r["label"] == LAB_BASE[market]), rows[0])
    best = max((r for r in rows if r["safe"]), key=lambda r: (r.get("passp", 0) >= 90, r.get("paid", 0), r["safe"]), default=None)

    def head(r, tag):
        if not r["safe"]:
            return f'<li class="warn"><span>⚠️</span><div><b>{tag}: {esc(r["label"])}</b>: even 1 micro blew an evaluation in some orders.</div></li>'
        return (f'<li class="good"><span>🛡️</span><div><b>{tag}: {esc(r["label"])} → {r["safe"]} micros.</b> Never blew a Select 100K '
                f'evaluation in {SHUFFLES:,} shuffled orders. Passed in {r["passp"]:.1f}% of them'
                + (f', usually after {r["med"]} trading days' if r["med"] else "")
                + f'. Once funded, 60 days at this size paid about <b>{r["pays"]:.1f} payouts · {money(r["paid"], False)}</b> '
                f'(you keep {money(r["paid"] * TRADER_SPLIT, False)}), funded account blown in {r["fblow"]:.1f}% of orders.</div></li>')
    tops = head(live, "The live script's stop")
    if best and best is not live:
        tops += head(best, "Best safe stop rule")
    table = "".join(
        f'<tr><td>{esc(r["label"].replace(" · Select script", " (live)"))}</td><td><b>{r["safe"] or "—"}</b></td>'
        f'<td>{f"{r["passp"]:.0f}%" if r["safe"] else "—"}</td><td>{r.get("med") or "—"}</td>'
        f'<td>{f"{r["pays"]:.1f}<div class=ks2>{_k(r["paid"])}</div>" if r["safe"] else "—"}</td></tr>' for r in rows)
    # chart: blow % and pass % by contracts for the live stop rule
    W, H, L, B = 900, 330, 70, 45
    cv = live["curve"]
    fx = lambda c: L + (c - 1) * (W - L - 30) / 19
    fy = lambda v: 20 + (H - 20 - B) * (1 - v / 100)
    svg = "".join(f'<line x1="{L}" x2="{W - 30}" y1="{fy(v):.1f}" y2="{fy(v):.1f}" stroke="#eeebe5"/>'
                  f'<text x="{L - 8}" y="{fy(v) + 6:.1f}" font-size="17" fill="#8a8782" text-anchor="end">{v}%</text>' for v in (0, 25, 50, 75, 100))
    if live["safe"]:
        svg += (f'<rect x="{fx(1):.1f}" y="20" width="{fx(live["safe"]) - fx(1):.1f}" height="{H - 20 - B}" fill="rgba(22,163,74,.10)"/>'
                f'<text x="{fx(1) + 8:.1f}" y="44" font-size="18" font-weight="700" fill="#16a34a">never blown</text>')
    for k, col, name in ((2, "#16a34a", "passed"), (1, "#dc2626", "blown")):
        svg += (f'<polyline points="{" ".join(f"{fx(row[0]):.1f},{fy(row[k]):.1f}" for row in cv)}" '
                f'fill="none" stroke="{col}" stroke-width="3.5"/>')
    svg += "".join(f'<text x="{fx(c):.1f}" y="{H - 14}" font-size="17" fill="#8a8782" text-anchor="middle">{c}</text>' for c in (1, 4, 8, 12, 16, 20))
    svg += (f'<rect x="{W - 300}" y="2" width="16" height="16" rx="3" fill="#16a34a"/><text x="{W - 278}" y="16" font-size="17" fill="#1b1a18">passed</text>'
            f'<rect x="{W - 190}" y="2" width="16" height="16" rx="3" fill="#dc2626"/><text x="{W - 168}" y="16" font-size="17" fill="#1b1a18">blown</text>')
    return (f'<ul class="lessons">{tops}</ul>'
            f'<h3 class="wh">Chance to pass or blow by contracts · {esc(live["label"])}</h3><div class="chart"><svg viewBox="0 0 {W} {H}">{svg}</svg></div>'
            f'<p class="fine">Across the bottom: micros (1-20). Each point = {SHUFFLES:,} random orders of the same {live["days"]} trading days. '
            f'Green zone = sizes where not a single order blew the evaluation.</p>'
            f'<h3 class="wh">Largest never-blown size for every stop rule</h3><div class="hscroll"><table class="mtab"><tr><th>Stop rule</th>'
            f'<th>Safe</th><th>Pass</th><th>Days</th><th>Payouts</th></tr>'
            f'{table}</table></div>'
            f'<p class="fine">Safe = the most micros that never blew; Pass = how often it passed; Days = usual trading days to pass; Payouts = funded payouts in 60 days and the amount. Safe micros = the biggest size where none of the {SHUFFLES:,} orders blew the evaluation (and no smaller size did '
            f'either). Even the worst possible order (every losing day first) did not blow it: the script stops trading $375 above the floor, '
            f'so the account gets stuck instead. Funded = the same days shuffled again through a funded Select Flex 100K account '
            f'(500 orders). Passing usually takes most of the 60 days, which is why payouts inside the same 60 days are rare.</p>')


PICK_SIZES = [3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 18, 20]
PICK_COLORS = ["#64748b", "#0891b2", "#16a34a", "#2563eb", "#7c3aed", "#9333ea", "#db2777", "#dc2626", "#ea580c",
               "#d97706", "#a16207", "#1b1a18"]
SNAP_SHUFFLES = 500


def pick_snapshot(days, A, seed):
    """What every size would have done over these days: real order + shuffled orders."""
    import random
    rng = random.Random(seed)
    raw = [n for _, n in days]
    orders = [rng.sample(raw, len(raw)) for _ in range(SNAP_SHUFFLES)]
    out, safe = {}, 0
    for c in range(1, 21):
        res = [first_eval([x * c / 6 for x in o], A) for o in orders]
        blow = sum(r[0] == "blown" for r in res) / SNAP_SHUFFLES * 100
        if blow == 0 and safe == c - 1:
            safe = c
        if c in PICK_SIZES:
            sc = [(d, n * c / 6) for d, n in days]
            ev = eval_sim(sc, A)
            real = [n for _, n in ev["real"]]
            run = top = dd = 0.0
            for n in real:
                run += n
                top = max(top, run)
                dd = max(dd, top - run)
            out[c] = [round(sum(real)), round(blow, 1), round(sum(r[0] == "passed" for r in res) / SNAP_SHUFFLES * 100, 1),
                      ev["passes"], ev["blows"], round(dd), round(min(real) if real else 0)]
    return {"n": len(days), "safe": safe, "sizes": out}


def lab100_history(now, lab, A):
    """Keeps every trading day's script result (6-contract base, the live stop rule) forever, and one snapshot per
    trading day of the 60 days before it. Missing snapshots are backfilled from the days we have."""
    hist = load_state("lab100hist2", None)
    for _ in range(3):  # the daily history only lives on the site: try hard before starting over
        if hist is not None or not SITE_URL:
            break
        import time
        time.sleep(5)
        hist = load_state("lab100hist2", None)
    hist = hist or {}
    days, snaps = hist.setdefault("days", {}), hist.setdefault("snaps", {})
    for key in TRADE_MARKETS:
        base = (((lab or {}).get(key) or {}).get("stops") or {}).get(LAB_BASE[key]) or []
        dm = days.setdefault(key, {})
        for d, n in base:
            dm[d] = round(n, 2)
        sm = snaps.setdefault(key, {})
        dates = sorted(dm)
        for D in dates:
            if D in sm and D != dates[-1]:
                continue
            lo = (datetime.strptime(D, "%Y-%m-%d") - timedelta(days=60)).strftime("%Y-%m-%d")
            win = [(d, dm[d]) for d in dates if lo < d <= D]
            if len(win) < 15:
                sm.pop(D, None)
                continue
            sm[D] = pick_snapshot(win, A, int(D.replace("-", "")))
    hist["built"] = now.isoformat()
    save_state("lab100hist2", hist)
    return hist


def pnl_size_svg(dm, c, A, color):
    """Daily P&L bars (bottom) and running profit (top) for one size, every day we have."""
    ds = sorted(dm)[-90:]
    vals = [max(dm[d] * c / 6, -A["day_stop"]) for d in ds]
    if not vals:
        return ""
    W, H, L = 900, 430, 74
    top_h, gap = 210, 30
    run, cum = 0.0, []
    for v in vals:
        run += v
        cum.append(run)
    lo, hi = min(cum + [0]), max(cum + [0]) or 1
    fx = lambda i: L + (i + .5) * (W - L - 20) / len(vals)
    fy = lambda v: 20 + top_h * (1 - (v - lo) / ((hi - lo) or 1))
    bmax = max(abs(v) for v in vals) or 1
    mid = 20 + top_h + gap + (H - 20 - top_h - gap - 34) / 2
    bh = (H - 20 - top_h - gap - 34) / 2
    bw = max((W - L - 20) / len(vals) * .7, 2)
    svg = (f'<line x1="{L}" x2="{W - 20}" y1="{fy(0):.1f}" y2="{fy(0):.1f}" stroke="#d6d3cd"/>'
           f'<text x="{L - 8}" y="{fy(hi) + 6:.1f}" font-size="17" fill="#8a8782" text-anchor="end">{_k(hi)}</text>'
           f'<text x="{L - 8}" y="{fy(0) + 6:.1f}" font-size="17" fill="#8a8782" text-anchor="end">$0</text>'
           + (f'<text x="{L - 8}" y="{fy(lo) + 6:.1f}" font-size="17" fill="#8a8782" text-anchor="end">{_k(lo)}</text>' if lo < 0 else "")
           + f'<polygon points="{fx(0):.1f},{fy(0):.1f} ' + " ".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in enumerate(cum))
           + f' {fx(len(cum) - 1):.1f},{fy(0):.1f}" fill="{color}" opacity=".10"/>'
           f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in enumerate(cum))}" fill="none" stroke="{color}" stroke-width="3.5"/>'
           f'<text x="{L}" y="14" font-size="16" fill="#8a8782">running profit</text>'
           f'<line x1="{L}" x2="{W - 20}" y1="{mid:.1f}" y2="{mid:.1f}" stroke="#d6d3cd"/>'
           f'<text x="{L}" y="{20 + top_h + gap - 6}" font-size="16" fill="#8a8782">each trading day (best {_k(max(vals))}, worst {_k(min(vals))})</text>')
    for i, v in enumerate(vals):
        h = abs(v) / bmax * bh
        svg += (f'<rect x="{fx(i) - bw / 2:.1f}" y="{(mid - h) if v >= 0 else mid:.1f}" width="{bw:.1f}" height="{max(h, 1.5):.1f}" '
                f'rx="2" fill="{"#16a34a" if v >= 0 else "#dc2626"}"><title>{ds[i]}: {_k(v)}</title></rect>')
    step = max(1, len(ds) // 6)
    svg += "".join(f'<text x="{fx(i):.1f}" y="{H - 8}" font-size="16" fill="#8a8782" text-anchor="middle">{ds[i][5:]}</text>'
                   for i in range(0, len(ds), step))
    return f'<svg viewBox="0 0 {W} {H}">{svg}</svg>'


def all_sizes_svg(dm, A):
    ds = sorted(dm)[-90:]
    if not ds:
        return ""
    W, H, L = 900, 380, 74
    lines, allv = [], [0.0]
    for c in PICK_SIZES:
        run, pts = 0.0, []
        for d in ds:
            run += max(dm[d] * c / 6, -A["day_stop"])
            pts.append(run)
        lines.append((c, pts))
        allv += pts
    lo, hi = min(allv), max(allv) or 1
    fx = lambda i: L + i * (W - L - 70) / max(len(ds) - 1, 1)
    fy = lambda v: 20 + (H - 60) * (1 - (v - lo) / ((hi - lo) or 1))
    svg = (f'<line x1="{L}" x2="{W - 70}" y1="{fy(0):.1f}" y2="{fy(0):.1f}" stroke="#d6d3cd"/>'
           f'<text x="{L - 8}" y="{fy(hi) + 6:.1f}" font-size="17" fill="#8a8782" text-anchor="end">{_k(hi)}</text>'
           f'<text x="{L - 8}" y="{fy(0) + 6:.1f}" font-size="17" fill="#8a8782" text-anchor="end">$0</text>')
    used = []
    for k, (c, pts) in enumerate(lines):
        col = PICK_COLORS[k % len(PICK_COLORS)]
        svg += f'<polyline points="{" ".join(f"{fx(i):.1f},{fy(v):.1f}" for i, v in enumerate(pts))}" fill="none" stroke="{col}" stroke-width="2.5"/>'
        y = fy(pts[-1]) + 6
        while any(abs(y - u) < 17 for u in used):
            y += 17
        used.append(y)
        svg += f'<text x="{W - 64}" y="{y:.1f}" font-size="16" font-weight="700" fill="{col}">{c}×</text>'
    svg += (f'<text x="{L}" y="{H - 10}" font-size="16" fill="#8a8782">{ds[0][5:]}</text>'
            f'<text x="{W - 70}" y="{H - 10}" font-size="16" fill="#8a8782" text-anchor="end">{ds[-1][5:]}</text>')
    return f'<svg viewBox="0 0 {W} {H}">{svg}</svg>'


def safe_history_svg(sm):
    ds = sorted(sm)[-90:]
    if len(ds) < 2:
        return ""
    W, H, L = 900, 240, 50
    vals = [sm[d]["safe"] for d in ds]
    mx = max(vals + [6]) + 1
    fx = lambda i: L + i * (W - L - 20) / (len(ds) - 1)
    fy = lambda v: 15 + (H - 50) * (1 - v / mx)
    pts = []
    for i, v in enumerate(vals):
        if i:
            pts.append(f"{fx(i):.1f},{fy(vals[i - 1]):.1f}")
        pts.append(f"{fx(i):.1f},{fy(v):.1f}")
    svg = "".join(f'<line x1="{L}" x2="{W - 20}" y1="{fy(v):.1f}" y2="{fy(v):.1f}" stroke="#eeebe5"/>'
                  f'<text x="{L - 8}" y="{fy(v) + 6:.1f}" font-size="16" fill="#8a8782" text-anchor="end">{v}</text>'
                  for v in range(0, mx + 1, 2))
    svg += f'<polyline points="{" ".join(pts)}" fill="none" stroke="#16a34a" stroke-width="3.5"/>'
    svg += (f'<text x="{L}" y="{H - 8}" font-size="16" fill="#8a8782">{ds[0][5:]}</text>'
            f'<text x="{W - 20}" y="{H - 8}" font-size="16" fill="#8a8782" text-anchor="end">{ds[-1][5:]}</text>')
    return f'<svg viewBox="0 0 {W} {H}">{svg}</svg>'


def picker_html(hist, A):
    views = []
    for key, m in TRADE_MARKETS.items():
        dm = (hist.get("days") or {}).get(key) or {}
        sm = (hist.get("snaps") or {}).get(key) or {}
        if not dm or not sm:
            continue
        last = sm[max(sm)]
        tally = {}
        recent = sorted(sm)[-10:]
        for d in recent:
            tally[sm[d]["safe"]] = tally.get(sm[d]["safe"], 0) + 1
        common = max(tally.items(), key=lambda kv: (kv[1], kv[0])) if tally else (0, 0)
        ok = [(c, v) for c, v in last["sizes"].items() if v[1] <= 1.0]
        prof = max(ok, key=lambda cv: cv[1][0]) if ok else None
        head = (f'<div class="pills"><span class="good">Safe size today: {last["safe"]} micros</span>'
                f'<span>Most often safe (last {len(recent)} days): {common[0]} micros ({common[1]}×)</span>'
                + (f'<span>Most profit with ≤1% blow risk: {prof[0]} micros ({_k(prof[1][0])})</span>' if prof else "")
                + f'<span>{len(dm)} trading days saved</span></div>')
        size_views = [("All sizes", f'<div class="chart">{all_sizes_svg(dm, A)}</div>'
                       f'<p class="fine">Running profit for every size over every saved day (last 90 at most). Tap a size above for its own chart.</p>')]
        for k, c in enumerate(PICK_SIZES):
            v = last["sizes"].get(c) or last["sizes"].get(str(c))
            if not v:
                continue
            net, blow, passp, rp, rb, dd, worst = v
            pills = (f'<div class="pills"><span class="{"good" if net >= 0 else "bad"}">Last 60 days {_k(net)}</span>'
                     f'<span>Worst day {_k(worst)}</span><span>Worst drawdown ${dd:,.0f}</span>'
                     f'<span class="{"bad" if rb else "good"}">Real order: {rp} passed / {rb} blown</span>'
                     f'<span class="{"bad" if blow > 1 else "good"}">Shuffled: blew {blow:.1f}% · passed {passp:.0f}%</span></div>')
            size_views.append((f"{c}×", pills + f'<div class="chart">{pnl_size_svg(dm, c, A, PICK_COLORS[k % len(PICK_COLORS)])}</div>'))
        rows = ""
        for d in sorted(sm, reverse=True)[:30]:
            sn = sm[d]
            sz = {int(c): v for c, v in sn["sizes"].items()}
            sv = sz.get(sn["safe"]) or [0, 0, 0, 0, 0, 0, 0]
            best = max(sz.items(), key=lambda cv: cv[1][0])
            rows += (f'<tr><td>{datetime.strptime(d, "%Y-%m-%d"):%a %b %-d}</td><td><b>{sn["safe"]}</b></td>'
                     f'<td>{_k(sv[0]) if sn["safe"] in sz else "—"}</td>'
                     f'<td>{best[0]}× {_k(best[1][0])}<div class="ks2">blew {best[1][1]:.0f}%</div></td></tr>')
        body = (head + switcher(size_views, "pk-" + key)
                + f'<h3 class="wh">Safe size each day (never blew in {SNAP_SHUFFLES} shuffles of the 60 days before)</h3>'
                f'<div class="chart">{safe_history_svg(sm)}</div>'
                f'<h3 class="wh">Daily log · newest first</h3><div class="hscroll"><table class="mtab"><tr><th>Day</th><th>Safe</th>'
                f'<th>Safe 60d</th><th>Most profit (blow risk)</th></tr>{rows}</table></div>')
        views.append((m["name"], body))
    if not views:
        return ""
    return (f'<section class="card"><h2>Pick a size · updated every day</h2>{switcher(views, "pick100")}'
            f'<p class="fine">Every trading day the app saves the script\'s result (live stop rule) and re-checks every size from 3 to 20 '
            f'micros on the 60 days before it, under the Select 100K rules. Days older than the 60 Yahoo keeps stay saved here, so the '
            f'history grows. Safe = the most micros that never blew an evaluation in {SNAP_SHUFFLES} shuffled orders. When the same safe '
            f'size keeps showing up for a couple of weeks, that is the size to build the 100K TradingView script around. Daily results are '
            f'capped at the assumed $1,875 daily stop. Past results, not advice.</p></section>')


def whatif100_html(now):
    lab = lab_data(now)
    A = ACCT100
    try:
        picker = picker_html(lab100_history(now, lab, A), A)
    except Exception as e:
        picker = f'<section class="card"><p class="note">Size picker failed: {esc(e)}</p></section>'
    views, shuf = [], []
    for key, m in TRADE_MARKETS.items():
        st = (lab or {}).get(key, {}).get("stops")
        if not st:
            continue
        base = st.get(LAB_BASE[key]) or []
        try:
            shuf.append((m["name"], shuffle_html(st, (now - timedelta(days=60)).strftime("%Y-%m-%d"), A, key)))
        except Exception as e:
            shuf.append((m["name"], f'<p class="note">Shuffle test failed: {esc(e)}</p>'))
        for n in (60, 30):
            since = (now - timedelta(days=n)).strftime("%Y-%m-%d")
            table, best = lab100_summary(base, since, A)
            jc = best[0] if best else A["cur_c"]
            body = (f'<h3 class="wh">Every contract size · evaluations and payouts ({esc(LAB_BASE[key])})</h3>{table}'
                    f'<p class="fine">Result = profit in the evaluation(s). Evals passed / blown = how many Select 100K evaluations '
                    f'that size would have passed or blown in a row. Payouts = the full path: pass, then trade the funded '
                    f'Flex account and take every payout; a blown account means buying a new evaluation.</p>'
                    f'<h3 class="wh">The full path at {jc} micros (most paid out)</h3>{lab100_journey_html(base, since, A, jc, "#2563eb")}'
                    + lab_block(key, st, since, f"last {n} days", A))
            views.append((f"{m['name']} · {n} days", body))
    body = switcher(views, "lab100") if views else f'<p class="note">The what-if lab could not run: {esc((lab or {}).get("error", "no data"))}</p>'
    built = (lab or {}).get("built", "")[:16].replace("T", " ")
    rules = ('<div class="pills"><span>Target $6,000</span><span>Drawdown $3,000 trailing (end of day)</span>'
             '<span>Best day ≤ 40% of profit</span><span>3+ days</span><span>Up to 80 micros</span>'
             '<span>Funded: payout every 5 days of $200+</span><span>50% of profit, max $3,500</span><span>You keep 90%</span></div>')
    return f"""<div class="mkt" id="m-lab100">
<header><div><div class="kicker">WHAT-IF · SELECT 100K</div><h1>If we bought a 100K</h1></div>
<div class="updated">Re-run {esc(built)} NY</div></header>
<section class="card"><h2>The Select 100K rules used</h2>{rules}
<p class="fine">From Tradeify's help center (checked Dec 21, 2026): evaluation $6,000 target, $3,000 end-of-day trailing drawdown that
never locks in the evaluation, best day at most 40% of the profit, at least 3 trading days, up to 8 minis / 80 micros. Funded Select
Flex: the same $3,000 trailing floor until it locks at $100,100, a payout after every 5 winning days of $200 or more, up to 50% of the
profit and at most $3,500 per payout (accounts bought after Sep 1, 2026), 90/10 split. Rules change: check Tradeify before buying.</p></section>
{picker}
{f'<section class="card"><h2>Shuffle test · sizes that never blew an evaluation</h2>{switcher(shuf, "shuf100")}</section>' if shuf else ""}
<section class="card"><h2>In the real order the days happened</h2>{body}
<p class="fine">How it works: the same replay as the 50K what-if (the Select script's own entries and exits on the last 60 days of
5-minute Yahoo prices, Nasdaq Mon-Thu and gold Sun-Thu nights), but every day goes through the Select 100K rules above. There is
no 100K script yet, so we assumed one that scales the 50K script's safety 1.5× like the drawdown: its own $1,875 daily stop and no new
trades within $375 of the floor. Other contract counts are scaled from 6 (2/2/1/1 split kept in proportion). Evaluation fees are not
included. A short window can flatter a setting by luck; this is a research tool, not advice.</p></section>
</div>"""


def account_wrap(svg):
    return f'<div class="chart">{svg}</div>' if svg else ""


def all_legs(t):
    """Every sale of a day's trades, stops included: [(trade number or 0, leg)]."""
    import tradejournal as J
    J.P = sys.modules[__name__]
    parts = J.split(t["note"])
    return [(i + 1 if len(parts) > 1 else 0, x) for i, p in enumerate(parts) for x in p["legs"]]


def how_it_went(t):
    """One line under a trade: the targets it reached and the contracts sold at each."""
    legs = all_legs(t)
    if not legs:
        return ""
    out, no = [], None
    for n, l in legs:
        if n != no and n:
            out.append(f"<b>Trade {n}</b>")
        no = n
        out.append(f'{esc(l["leg"])}: sold {l["contracts"]}, <span class="{"good" if l["profit"] >= 0 else "bad"}">{money(l["profit"])}</span>')
    top = max([int(l["leg"][1]) for _, l in legs if re.fullmatch(r"T[123]", l["leg"])] or [0])
    return f'<tr class="went"><td colspan="6">{f"Reached target {top}" if top else "No target reached"} · {" · ".join(out)}</td></tr>'


def market_html(m, now):
    """One market's block of the trading page."""
    ts = trades(m)
    if not ts and m.get("tracker") and m.get("board") not in ("entry", "newrules"):
        return tracker_empty_html(m, now)
    if not ts:
        return (f'<div class="mkt" id="m-{m["key"]}"><header><div><div class="kicker">{esc(m["kicker"])}</div>'
                f'<h1>{esc(m["title"])}</h1></div></header><section class="card"><p class="note">No trades yet.'
                f'</p></section></div>')
    paper = [t for t in ts if t["kind"] in ACCOUNT_KINDS]
    counted = [t for t in ts if t["kind"] not in SCRIPT_KINDS]
    profit = sum(t["net"] for t in paper)
    bal = START_BALANCE + profit
    peak, run = START_BALANCE, START_BALANCE
    for t in paper:
        run += t["net"]
        peak = max(peak, run)
    floor = floor_of(peak)
    best = max([t["net"] for t in paper] or [0])
    need = max(PROFIT_TARGET, best / CONSISTENCY) - profit
    wins = [t for t in counted if t["net"] > 0]
    losses = [t for t in counted if t["net"] < 0]
    risked = sum(t["risk"] or 0 for t in counted)
    total = sum(t["net"] for t in counted)
    gross_win = sum(t["net"] for t in wins)
    gross_loss = -sum(t["net"] for t in losses)
    pf = f"{gross_win / gross_loss:.2f}" if gross_loss else "∞"
    rs = [t["net"] / t["risk"] for t in counted if t["risk"]]
    today = ts[-1] if ts else None
    is_today = today and today["day"] == now.strftime("%Y-%m-%d")

    kpis = [
        (m.get("bal_label", "Paper balance"), money(bal, False), f"{money(profit)} since {m['since']}" + (" · part estimate" if any(t["kind"] == "TV estimate" for t in paper) else ""), "good" if profit >= 0 else "bad"),
        ("Today" if is_today else f"Last trade · {today['day'][5:]}" if today else "Last trade",
         money(today["net"]) if today else "—", today["kind"] if today else "", "good" if today and today["net"] >= 0 else "bad"),
        ("Room to floor", money(bal - floor, False), f"floor {money(floor, False)}", ""),
        ("To pass", money(max(0, need), False), "incl. 40% rule", ""),
        ("Win rate", f"{len(wins) / len(counted) * 100:.0f}%" if counted else "—", f"{len(wins)}W · {len(losses)}L", ""),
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
                       for l in ([x for _, x in all_legs(today)] or today["legs"]))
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
        foot = (esc(today["note"]) + (" Not counted in the balance or the stats." if today["kind"] in SCRIPT_KINDS else
                 "" if today["kind"] == "TV result" else " Counted in the balance as an estimate.") if today["kind"].startswith("TV ") else
                "Chart: 5-minute candles from the script's own log (Yahoo prices), so its markers can differ a little "
                "from the real paper fills in the table.")
        today_html = f"""<section class="card"><h2>{"Today's trade" if is_today else "Latest trade"}</h2>
<div class="chart">{chart}</div>{risk_line}{table}
<p class="fine">{foot}</p></section>"""

    log_rows = "".join(
        f'<tr><td>{t["day"][5:]}</td><td>{esc(t["kind"])}</td><td>{esc(t["side"] or "")}</td>'
        f'<td>{money(t["risk"], False) if t["risk"] else "—"}</td>'
        f'<td class="{"good" if t["net"] >= 0 else "bad"}">{money(t["net"])}</td>'
        f'<td>{f"{t["net"] / t["risk"]:+.2f}R" if t["risk"] else "—"}</td></tr>{how_it_went(t)}' for t in reversed(ts))

    icons = {"warn": "⚠️", "good": "✅", "info": "💡", "past": "📌"}
    lessons = "".join(f'<li class="{k}"><span>{icons[k]}</span><div>{esc(s)}</div></li>' for k, s in lessons_for(counted, paper, m))

    more = "".join(f'<div class="chart">{inline_svg(p)}</div>' for p in m["charts"] if (REPO / p).exists())

    return f"""<div class="mkt" id="m-{m['key']}">
<header><div><div class="kicker">{esc(m['kicker'])}</div><h1>{esc(m['title'])}</h1></div>
<div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<div class="kpis">{kpi_html}</div>
{"" if not m.get("tracker") else entry_stop_board(now) if m.get("board") == "entry" else new_rules_board(now, m["key"]) if m.get("board") == "newrules" else scoreboard_html(now)}
{safety_html(m, ts, bal, peak, floor, now)}
{today_html}
{f'<section class="card"><h2>What we could do better</h2><ul class="lessons">{lessons}</ul></section>' if lessons else ""}
{"" if m.get("tracker") else missed_html(m, now)}
<section class="card"><div class="chart">{equity_svg(paper)}</div></section>
{f'<section class="card"><div class="chart">{risk_bars_svg(counted)}</div></section>' if any(t["risk"] for t in counted) else ""}
<section class="card"><h2>Every trade</h2><table><tr><th>Day</th><th>Account</th><th>Side</th><th>Risked</th>
<th>Result</th><th>R</th></tr>{log_rows}</table></section>
{f'<section class="card"><h2>More charts</h2>{more}</section>' if more else ""}
</div>"""


TRADING_CSS = """
* { box-sizing: border-box; }
.sb td:first-child, .sb td:nth-child(5) { white-space: nowrap; }
.mtab td:first-child, .mtab td:nth-child(2) { white-space: nowrap; }
.pnl td, .pnl th { text-align: right; } .pnl td:first-child, .pnl th:first-child { text-align: left; }
.sbbar { height: 8px; border-radius: 4px; background: #eceae6; overflow: hidden; margin: 8px 0 2px; }
.sbbar i { display: block; height: 100%; background: #f9b862; border-radius: 4px; }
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
    if what == "brief":
        build_brief()
    if what in ("trading", "all"):
        build_trading()
    if what in ("links", "all"):
        build_links()
    if what in ("crypto", "all"):
        build_crypto()
    if what in ("world", "all"):
        build_world()
    if what in ("metals", "all"):
        build_metals()
    if what in ("insights", "all"):
        build_insights()
    if what in ("earnings", "all"):
        build_earnings()
    if what in ("agents", "all"):
        build_agents()
    if what in ("journal", "all"):
        build_journal()
    if what == "business":
        build_business()
    if what in ("daily", "all"):
        build_daily()
    if what == "all":
        build_brief()
    if what in ("search", "brief", "trading", "crypto", "metals", "world", "links", "daily", "business", "insights", "earnings", "agents", "journal", "all"):
        build_search()
    print("ok", what)
