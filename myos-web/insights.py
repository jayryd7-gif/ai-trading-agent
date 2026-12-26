"""
insights.py - the Insights page of My OS (the same file sits next to build_panels.py on the Mac and panels.py for the phone).

Eight cards: Next up (stocks and altcoins), Days like today, Ripple map, Insider buying, Attention radar, Government money, Big money tracker, Economy X-ray.
Free public data, no keys, no AI: Yahoo prices, Wikipedia page views, USAspending.gov, CoinGecko, openinsider.com (SEC Form 4 filings), CFTC, fund filings
(SEC list + 13f.info holdings), BLS, Treasury, New York Fed, Freddie Mac. Every card falls back to its last saved
data if a source is down, and says how old it is.
"""
import html
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from statistics import mean, median, pstdev

P = None   # the panels module (helpers: get, esc, card, state files...), set by build()


def cached(name, hours, fn, now, ver=1):
    """Saved data if it is fresh enough, else new data; if the source fails, the old copy. -> (data, saved at)."""
    old = P.load_state("ins-" + name, None)
    old = old if old and old.get("v") == ver else None
    try:
        if old and (now - datetime.fromisoformat(old["t"])).total_seconds() < hours * 3600:
            P.save_state("ins-" + name, old)   # keep it on the live site for the next build
            return old["d"], old["t"]
    except Exception:
        pass
    try:
        d = fn()
        if d:
            new = {"v": ver, "t": now.isoformat(), "d": d}
            P.save_state("ins-" + name, new)
            return d, new["t"]
    except Exception as e:
        print("insights", name, type(e).__name__, str(e)[:120])
    if old:
        P.save_state("ins-" + name, old)
        return old["d"], old["t"]
    return None, None


def post(url, body, timeout=25):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=dict(P.UA, **{"Content-Type": "application/json"}))
    with urllib.request.urlopen(req, timeout=timeout, context=P.SSL) as r:
        return json.loads(r.read())


def jget(url, timeout=20):
    for i in range(2):
        try:
            return json.loads(P.get(url, timeout))
        except Exception:
            if i:
                raise
            time.sleep(1.5)


def history(sym, start="2000-01-01"):
    """{day: (open, close)} of daily prices from Yahoo, days in New York time."""
    p1 = int(datetime.strptime(start, "%Y-%m-%d").timestamp())
    r = jget(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1={p1}&period2={int(time.time())}&interval=1d")
    r = r["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return {datetime.fromtimestamp(t, P.NY).strftime("%Y-%m-%d"): (o, c)
            for t, o, c in zip(r["timestamp"], q["open"], q["close"]) if o and c and o > 0 and c > 0}   # oil closed below zero once, in April 2020


def histories(syms, start="2000-01-01"):
    def one(s):
        try:
            return s, history(s, start)
        except Exception:
            return s, {}
    with ThreadPoolExecutor(6) as ex:
        return dict(ex.map(one, syms))


def nice(d, year=False):
    return f'{datetime.strptime(d[:10], "%Y-%m-%d"):{"%b %-d, %Y" if year else "%b %-d"}}'


def cls(v):
    return "up" if v >= 0 else "down"


def pc(v, n=1):
    """+1.2% with no "-0.0%"."""
    return f"{round(v, n) + 0.0:+.{n}f}%"


def big(v):
    a = abs(v)
    return f"${a / 1e12:.1f}T" if a >= 1e12 else f"${a / 1e9:.1f}B" if a >= 1e9 else f"${a / 1e6:.0f}M"


def switch(views, key):
    """Buttons that swap between views (same behaviour as the other pages: SWITCH_JS)."""
    b = "".join(f'<button class="sw{" on" if i == 0 else ""}" data-k="{key}" data-i="{i}">{P.esc(n)}</button>' for i, (n, _) in enumerate(views))
    return f'<div class="swrow">{b}</div>' + "".join(
        f'<div class="swp" data-k="{key}" data-i="{i}"{"" if i == 0 else " hidden"}>{h}</div>' for i, (_, h) in enumerate(views))


# ====================================================================== 0. NEXT UP (stocks and altcoins with strength behind them)

STOCKS = ("NVDA AAPL MSFT AMZN GOOGL META AVGO TSLA ORCL NFLX AMD PLTR CRM MU INTC ARM SMCI QCOM TXN AMAT LRCX KLAC MRVL ANET DELL VRT CRWV NBIS CLS CRDO ALAB COHR LITE GLW "
          "NOW SNOW DDOG NET CRWD PANW ZS MDB SHOP APP TTD DUOL HUBS ADBE INTU IBM UBER ABNB DASH BKNG SPOT RDDT PINS RBLX HOOD COIN MSTR SOFI AFRM NU PYPL V MA JPM GS MS BAC C "
          "IONQ RGTI RKLB ASTS LUNR JOBY ACHR AXON KTOS AVAV LMT RTX NOC GD LHX BA GE HON CAT DE ETN PWR GEV CEG VST NRG TLN OKLO SMR CCJ LEU BE FSLR ENPH NEE XOM CVX COP OXY SLB "
          "FCX NEM AEM WPM PAAS MP ALB NUE LLY NVO UNH JNJ ABBV MRK VRTX REGN ISRG HIMS TEM VKTX COST WMT TGT HD LOW NKE LULU CMG SBUX CAVA ELF CELH DIS KO PEP MCD "
          "MELI SE BABA PDD JD TSM ASML F GM RIVN DAL UAL CCL RCL").split()
UP_WEIGHTS = (("rs", .40), ("high", .25), ("vol", .20), ("calm", .15))


def up_history(sym):
    r = jget(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=3y&interval=1d")["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return r["meta"].get("shortName") or sym, {datetime.fromtimestamp(t, P.NY).strftime("%Y-%m-%d"): (c, v or 0) for t, c, v in zip(r["timestamp"], q["close"], q["volume"]) if c}


def ranks(vals):
    """0 (lowest) to 1 (highest)."""
    o = sorted(range(len(vals)), key=lambda i: vals[i])
    out = [0.0] * len(vals)
    for n, i in enumerate(o):
        out[i] = n / max(len(vals) - 1, 1)
    return out


def up_score(items):
    """Adds a 0-100 score: how each one ranks against the others on the four measures."""
    if not items:
        return []
    rk = {k: ranks([x[k] for x in items]) for k, _ in UP_WEIGHTS}
    for i, x in enumerate(items):
        x["score"] = round(sum(rk[k][i] * w for k, w in UP_WEIGHTS) * 100)
    return sorted(items, key=lambda x: -x["score"])


def stock_at(h, spy, i, days):
    """The measures for every stock as known on days[i]; only stocks in an uptrend."""
    out = []
    for s, (name, d) in h.items():
        w = [d.get(x) for x in days[i - 251:i + 1]]
        if w[-1] is None or sum(x is None for x in w) > 3:
            continue
        w = [x for x in w if x]
        c, v = [x[0] for x in w], [x[1] for x in w]
        a20, a50, vol60 = mean(c[-20:]), mean(c[-50:]), mean(v[-60:])
        if not (c[-1] > a50 and a50 > mean(c[-200:])) or not vol60:
            continue
        m63 = (c[-1] / c[-64] - 1) * 100
        out.append({"s": s, "n": name, "p": c[-1], "m1": (c[-1] / c[-22] - 1) * 100, "m3": m63, "d1": (c[-1] / c[-2] - 1) * 100, "w1": (c[-1] / c[-6] - 1) * 100, "v1": v[-1],
                    "v1x": v[-1] / vol60, "v5x": mean(v[-5:]) / vol60, "hi": max(c), "rs": m63 - (spy[days[i]] / spy[days[i - 63]] - 1) * 100,
                    "high": c[-1] / max(c) * 100, "vol": mean(v[-10:]) / vol60, "ext": (c[-1] / a20 - 1) * 100, "calm": -abs((c[-1] / a20 - 1) * 100 - 2)})
    return up_score(out)


HOT_WEIGHTS = (("w1", .40), ("v5x", .30), ("v1x", .15), ("d1", .15))
HOT_COIN_WEIGHTS = (("w1", .45), ("vol", .35), ("d1", .20))


def hot_score(items, weights):
    rk = {k: ranks([x[k] for x in items]) for k, _ in weights}
    for i, x in enumerate(items):
        x["score"] = round(sum(rk[k][i] * w for k, w in weights) * 100)
    return sorted(items, key=lambda x: -x["score"])


def hot_at(h, spy, i, days):
    """Stocks up at least 3% in 5 days on at least 1.2x their normal volume, as known on days[i]. Works for new listings too."""
    out = []
    for s, (name, d) in h.items():
        ds = [x for x in days[max(0, i - 251):i + 1] if x in d]
        if len(ds) < 25 or ds[-1] != days[i]:
            continue
        c, v = [d[x][0] for x in ds], [d[x][1] for x in ds]
        usual = mean(v[-65:-5])      # normal volume, from before this week
        if not usual or c[-1] < 3 or c[-1] * mean(v[-5:]) < 2e7:      # skip penny stocks and thinly traded ones
            continue
        w1, v5x = (c[-1] / c[-6] - 1) * 100, mean(v[-5:]) / usual
        if w1 < 3 or v5x < 1.2:
            continue
        m3 = (c[-1] / c[-64] - 1) * 100 if len(c) > 63 else None
        out.append({"s": s, "n": name, "p": c[-1], "d1": (c[-1] / c[-2] - 1) * 100, "w1": w1, "m1": (c[-1] / c[-22] - 1) * 100, "m3": m3, "v1": v[-1], "v1x": v[-1] / usual,
                    "v5x": v5x, "hi": max(c), "rs": None if m3 is None else m3 - (spy[days[i]] / spy[days[i - 63]] - 1) * 100, "new": len(d) < 252})
    return hot_score(out, HOT_WEIGHTS)


def movers():
    """Today's busiest and fastest-rising US stocks from Yahoo's free screens (real companies worth $300M or more)."""
    def one(scr):
        try:
            r = jget(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={scr}&count=100")
            return [q["symbol"] for q in r["finance"]["result"][0]["quotes"] if q.get("quoteType") == "EQUITY" and (q.get("marketCap") or 0) >= 3e8]
        except Exception:
            return []
    with ThreadPoolExecutor(4) as ex:
        return {s for x in ex.map(one, ("day_gainers", "most_actives", "small_cap_gainers", "growth_technology_stocks")) for s in x}


def hot_check(h, spy, days):
    """Each week: the 10 hottest, held for the next 5 days, against every stock on the fixed list."""
    t = []
    for i in range(251, len(days) - 5, 5):
        nxt = lambda s: (h[s][1][days[i + 5]][0] / h[s][1][days[i]][0] - 1) * 100 if days[i + 5] in h[s][1] and days[i] in h[s][1] else None
        a, b = [x for x in (nxt(x["s"]) for x in hot_at(h, spy, i, days)[:10]) if x is not None], [x for x in map(nxt, h) if x is not None]
        if len(a) >= 5:
            t.append((mean(a), mean(b)))
    return {"n": len(t), "top": mean(x[0] for x in t), "all": mean(x[1] for x in t), "beat": sum(x[0] > x[1] for x in t), "worst": min(x[0] for x in t)} if len(t) >= 20 else None


def stock_data(now):
    def one(s):
        try:
            return s, up_history(s)
        except Exception:
            return s, None
    with ThreadPoolExecutor(10) as ex:
        extra = movers() - set(STOCKS)
        got = {s: x for s, x in ex.map(one, STOCKS + ["SPY"] + sorted(extra)) if x}
    h = {s: got[s] for s in STOCKS + ["SPY"] if s in got and len(got[s][1]) > 260}
    spy = {d: c for d, (c, _) in h.pop("SPY")[1].items()}
    if len(h) < 100:
        raise ValueError(f"only {len(h)} stocks loaded")
    days = sorted(spy)
    top = stock_at(h, spy, len(days) - 1, days)
    # Would the list have helped? Every 21 trading days: the top 10, held 21 days, against the whole list and the S&P 500.
    tests = []
    for i in range(251, len(days) - 21, 21):
        t = stock_at(h, spy, i, days)[:10]
        nxt = lambda s: (h[s][1][days[i + 21]][0] / h[s][1][days[i]][0] - 1) * 100 if days[i + 21] in h[s][1] and days[i] in h[s][1] else None
        a, b = [x for x in (nxt(x["s"]) for x in t) if x is not None], [x for x in (nxt(s) for s in h) if x is not None]
        if len(a) >= 5:
            tests.append((mean(a), mean(b), (spy[days[i + 21]] / spy[days[i]] - 1) * 100))
    chk = {"n": len(tests), "top": mean(t[0] for t in tests), "all": mean(t[1] for t in tests), "spy": mean(t[2] for t in tests),
           "beat": sum(t[0] > t[1] for t in tests), "worst": min(t[0] for t in tests)}
    wide = {s: x for s, x in got.items() if s != "SPY"}
    hot = hot_at(wide, spy, len(days) - 1, days)
    return {"day": days[-1], "n": len(h), "ok": len(top), "top": top[:25], "check": chk, "hot": hot[:25], "hotn": len(hot), "wide": len(wide), "hotcheck": hot_check(h, spy, days)}


def coin_data(now):
    q = "coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page=1&sparkline=false&price_change_percentage=24h,7d,30d"
    rows = P.cg(q, ttl=1500)
    k = lambda c, x: c.get(f"price_change_percentage_{x}_in_currency")
    btc = next(c for c in rows if c["id"] == "bitcoin")
    out, hot = [], []
    for c in P.real_coins(rows):
        if c["id"] in ("bitcoin", "ethereum") or any(k(c, x) is None for x in ("24h", "7d", "30d")) or (c.get("market_cap") or 0) < 1e8 or (c.get("total_volume") or 0) < 1e7:
            continue
        r30, r7 = k(c, "30d") - k(btc, "30d"), k(c, "7d") - k(btc, "7d")
        turn = c["total_volume"] / c["market_cap"] * 100
        row = ({"s": c["symbol"].upper(), "n": c["name"], "p": c["current_price"], "m1": k(c, "30d"), "w1": k(c, "7d"), "d1": k(c, "24h"), "cap": c["market_cap"], "v1": c["total_volume"],
                    "lo24": c.get("low_24h"), "hi24": c.get("high_24h"), "top": c.get("ath"), "rank": c.get("market_cap_rank"),
                    "rs": r30, "high": r7, "vol": turn, "calm": -abs(k(c, "24h")) - max(k(c, "7d") - 30, 0), "ath": c.get("ath_change_percentage") or 0})
        if row["w1"] >= 5 and turn >= 3:          # hot: up 5% or more this week with real trading behind it
            hot.append(dict(row))
        if r30 > 0 and r7 > -5:                   # next up: beating Bitcoin over a month and not falling behind this week
            out.append(row)
    if not rows or len(rows) < 100:
        raise ValueError("coin list incomplete")
    return {"day": now.strftime("%Y-%m-%d"), "n": len(rows), "ok": len(out), "top": up_score(out)[:25], "hot": hot_score(hot, HOT_COIN_WEIGHTS)[:25], "hotn": len(hot), "btc": k(btc, "30d")}


def up_svg(items, xk, yk, xl, yl, W=640, H=330):
    """Bubble chart of the top names: right = stronger, up = busier, bigger = higher score."""
    items = items[:15]
    lx = lambda v: math.copysign(math.log1p(abs(v)), v)
    xs, ys = [lx(x[xk]) for x in items], [math.log(max(x[yk], .01)) for x in items]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    pos = [[60 + (a - x0) / ((x1 - x0) or 1) * (W - 120), H - 52 - (b - y0) / ((y1 - y0) or 1) * (H - 100)] for a, b in zip(xs, ys)]
    for _ in range(60):      # nudge overlapping bubbles apart
        for i in range(len(pos)):
            for j in range(i):
                dx, dy = pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]
                d = math.hypot(dx, dy) or .1
                if d < 46:
                    m = (46 - d) / 2
                    pos[i][0] += dx / d * m; pos[i][1] += dy / d * m; pos[j][0] -= dx / d * m; pos[j][1] -= dy / d * m
        for q in pos:
            q[0], q[1] = min(max(q[0], 28), W - 28), min(max(q[1], 28), H - 50)
    s = (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Next up chart"><line x1="20" x2="{W - 20}" y1="{H - 26}" y2="{H - 26}" stroke="rgba(255,255,255,.25)"/>'
         f'<g fill="rgba(255,255,255,.65)" font-size="12"><text x="{W - 20}" y="{H - 9}" text-anchor="end">{xl} →</text><text x="20" y="{H - 9}">↑ {yl}</text></g>')
    for x, (a, b) in zip(items, pos):
        hue = min(45 + (x["score"] - 50) * 2, 140)
        s += (f'<g class="pin" tabindex="0" role="button" aria-label="{P.esc(x["n"])}, details" data-pop="{P.esc(x["pop"])}"><circle cx="{a:.0f}" cy="{b:.0f}" '
              f'r="{18 + max(x["score"] - 60, 0) / 40 * 8:.0f}" fill="hsla({hue:.0f},60%,48%,.45)" stroke="hsl({hue:.0f},70%,65%)"/>'
              f'<text x="{a:.0f}" y="{b + 4:.0f}" text-anchor="middle" font-size="{12 if len(x["s"]) < 6 else 9.5}" font-weight="700" fill="#fff">{P.esc(x["s"][:9])}</text></g>')
    return s + "</svg>"


def up_price(v, kind):
    if not v:
        return "–"
    if kind == "c":
        return "$" + (f"{v:.10f}".rstrip("0") if v < .001 else P.coin_price(v).lstrip("$"))
    return f"${v:,.2f}"


def up_pop(x, kind):
    """What a bubble shows when you hover or tap it."""
    pc = lambda v: f'<b class="{cls(v)}">{v:+.1f}%</b>'
    amt = lambda v: f"{v / 1e9:.2f}B" if v >= 1e9 else f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:.0f}K"
    if kind == "s":
        moves = [("1 day", x["d1"]), ("5 days", x["w1"]), ("1 month", x["m1"])] + ([("3 months", x["m3"])] if x["m3"] is not None else [])
        facts = [("Volume, latest day", f'{amt(x["v1"])} shares · {x["v1x"]:.1f}x normal'), ("Volume, last 5 days", f'{x["v5x"]:.1f}x normal'),
                 ("Money traded", big(x["v1"] * x["p"])), ("1-year high", up_price(max(x["hi"], x["p"]), kind)), ("Against the S&P 500", f'{x["rs"]:+.0f} pts in 3 months' if x["rs"] is not None else "too new")]
    else:
        moves = [("24 hours", x["d1"]), ("7 days", x["w1"]), ("30 days", x["m1"])]
        facts = [("Volume, 24 hours", f'{big(x["v1"])} · {x["vol"]:.0f}% of its size'), ("24-hour range", f'{up_price(x["lo24"], kind)} to {up_price(x["hi24"], kind)}'),
                 ("Size (market value)", f'{big(x["cap"])}' + (f' · #{x["rank"]}' if x["rank"] else "")), ("All-time high", f'{up_price(x["top"], kind)} ({-x["ath"]:.0f}% below)'),
                 ("Against Bitcoin", f'{x["rs"]:+.0f} pts in 30 days')]
    return (f'<div class="ph">{P.esc(x["s"])} <span class="upn">{P.esc(x["n"])}</span></div><div class="upp">{up_price(x["p"], kind)}</div>'
            f'<div class="upm">' + "".join(f"<span><small>{a}</small>{pc(v)}</span>" for a, v in moves) + "</div>"
            + "".join(f'<div class="upf"><span>{a}</span><b>{b}</b></div>' for a, b in facts + [("Score", f'{x["score"]} of 100')]) + P.chart_link(x["u"]))


def up_row(i, x, why, kind, k="m1", lab="month"):
    return (f'<a class="iu" href="{P.esc(x["u"])}"><b class="iun">{i}</b><span class="iut"><b>{P.esc(x["s"])}</b> {P.esc(x["n"])}<small>{P.esc(why)}</small></span>'
            f'<span class="iup">{up_price(x["p"], kind)}<small class="{cls(x[k])}">{x[k]:+.0f}% {lab}</small></span><span class="ius"><b>{x["score"]}</b><small>score</small></span></a>')


# Hovering a bubble opens the same pop-up a tap does (POP_JS); it stays open while the mouse is on it. Enter works too.
HOVER_JS = """<script>
(() => {
  const pop = document.getElementById('pop'), card = document.getElementById('i-next'); let t, cur = null; if (!card) return;
  const open = (g, x, y) => { cur = g; g.dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: x, clientY: y})); };
  if (matchMedia('(hover: hover)').matches) {
    card.addEventListener('mouseover', e => { const g = e.target.closest('.pin'); if (!g) return; clearTimeout(t); if (g !== cur || pop.hidden) open(g, e.clientX, e.clientY); });
    card.addEventListener('mouseout', e => { const g = e.target.closest('.pin'); if (!g || g.contains(e.relatedTarget)) return; t = setTimeout(() => { pop.hidden = true; cur = null; }, 300); });
    pop.addEventListener('mouseenter', () => clearTimeout(t));
    pop.addEventListener('mouseleave', () => { t = setTimeout(() => { pop.hidden = true; cur = null; }, 200); });
  }
  card.addEventListener('keydown', e => { const g = e.target.closest('.pin'); if (!g || (e.key !== 'Enter' && e.key !== ' ')) return; e.preventDefault();
    const r = g.getBoundingClientRect(); open(g, r.left + r.width / 2, r.bottom); });
})();
</script>"""


def next_card(now):
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.submit(cached, "stocks", 3, lambda: stock_data(now), now, 3), ex.submit(cached, "coins", 0.45, lambda: coin_data(now), now, 3)
        (sd, st), (cd, ct) = a.result(), b.result()
    views = []
    if sd:
        rows = ""
        P.prefetch([x["s"] for x in sd["top"][:15] + sd["hot"][:15]])     # the lists are saved for 3 hours, so refresh the prices shown
        for x in sd["top"] + sd["hot"]:
            x["u"], q = P.chart_url(x["s"]), P._QUOTES.get(x["s"])
            if q:
                x["p"], x["d1"] = q["price"], q["change"]
            x["pop"] = up_pop(x, "s")
        for i, x in enumerate(sd["top"][:15], 1):
            hot = " · stretched, up a lot very fast" if x["ext"] > 12 else ""
            rows += up_row(i, x, f'{x["rs"]:+.0f} pts vs S&P 500 in 3 months · {100 - x["high"]:.0f}% below its 1-year high · volume {x["vol"]:.1f}x normal{hot}', "s")
        c = sd["check"]
        diff = c["top"] - c["all"]
        if c["n"] >= 6:
            word = "beat" if diff > .5 else "trailed" if diff < -.5 else "roughly matched"
            chk = (f'<div class="iwarn"><b>Has this worked?</b> Tested on {c["n"]} past months: the top 10 averaged {c["top"]:+.1f}% over the next month and {word} the average '
                   f'stock on the list ({c["all"]:+.1f}%). It came out ahead in {c["beat"]} of {c["n"]} months; its worst month was {c["worst"]:+.1f}%. The S&P 500 averaged {c["spy"]:+.1f}%. '
                   'The list is made of companies that are well known today, which flatters every one of these numbers.</div>')
        else:
            chk = ""
        views.append(("Stocks", f'<div class="iupc">{up_svg(sd["top"], "rs", "vol", "beating the S&P 500 by more", "busier than normal")}</div>{rows}{chk}'
                      f'<div class="fine">{sd["ok"]} of {sd["n"]} stocks were in an uptrend on {nice(sd["day"])}.</div>'))
    if cd and cd["top"]:
        rows = ""
        for x in cd["top"]:
            x["u"] = P.coin_url(x["n"])
            x["pop"] = up_pop(x, "c")
        for i, x in enumerate(cd["top"][:15], 1):
            hot = " · already up a lot this week" if x["w1"] > 40 else ""
            rows += up_row(i, x, f'{x["rs"]:+.0f} pts vs Bitcoin in 30 days · {x["w1"]:+.0f}% this week · {-x["ath"]:.0f}% below its all-time high · {big(x["cap"])} size{hot}', "c")
        views.append(("Crypto", f'<div class="iupc">{up_svg(cd["top"], "rs", "vol", "beating Bitcoin by more", "more of it traded today")}</div>{rows}'
                      '<div class="iwarn"><b>Not tested.</b> There is no free history to check this list against. Small coins can lose most of their value in days, and a busy, '
                      f'fast-rising coin is often near a top.</div><div class="fine">{cd["ok"]} altcoins passed. They must beat Bitcoin ({cd["btc"]:+.0f}% in 30 days). Bitcoin, Ethereum and stablecoins are left out.</div>'))
    hv = []
    if sd and sd["hot"]:
        rows = "".join(up_row(i, x, f'volume {x["v5x"]:.1f}x normal this week · {x["d1"]:+.1f}% latest day' + (" · new, under a year on the market" if x["new"] else "")
                              + (" · already up a lot, big drops are common" if x["w1"] > 25 else ""), "s", "w1", "5 days") for i, x in enumerate(sd["hot"][:15], 1))
        c, chk = sd["hotcheck"], ""
        if c:
            diff = c["top"] - c["all"]
            word = "more than" if diff > .15 else "less than" if diff < -.15 else "about the same as"
            chk = (f'<div class="iwarn"><b>Has this worked?</b> Tested on {c["n"]} past weeks: the 10 hottest averaged {c["top"]:+.2f}% over the next 5 days, {word} the average stock '
                   f'({c["all"]:+.2f}%). They came out ahead in {c["beat"]} of {c["n"]} weeks; the worst week was {c["worst"]:+.1f}%. Only the {sd["n"]} well-known stocks were tested, not the '
                   'newer, smaller ones, which swing more.</div>')
        hv.append(("Hot stocks", f'<div class="iupc">{up_svg(sd["hot"], "w1", "v5x", "bigger gain in 5 days", "more volume than normal")}</div>{rows}{chk}'
                   f'<div class="fine">{sd["hotn"]} of {sd["wide"]} stocks checked were up 3% or more in 5 days on at least 1.2x normal volume ({nice(sd["day"])}).</div>'))
    if cd and cd["hot"]:
        for x in cd["hot"]:
            x["u"] = P.coin_url(x["n"])
            x["pop"] = up_pop(x, "c")
        rows = "".join(up_row(i, x, f'{x["vol"]:.0f}% of its size traded in 24 hours · {x["d1"]:+.1f}% in 24 hours · {big(x["cap"])} size'
                              + (" · already up a lot, big drops are common" if x["w1"] > 40 else ""), "c", "w1", "7 days") for i, x in enumerate(cd["hot"][:15], 1))
        hv.append(("Hot coins", f'<div class="iupc">{up_svg(cd["hot"], "w1", "vol", "bigger gain in 7 days", "more of it traded today")}</div>{rows}'
                   f'<div class="iwarn"><b>Not tested.</b> Fast-rising small coins can lose most of the gain in a day.</div><div class="fine">{cd["hotn"]} altcoins were up 5% or more in 7 days with real trading behind them.</div>'))
    if hv:
        views.append(("🔥 Hot this week", switch(hv, "hot")))
    body = switch(views, "next") if views else '<div class="dim">Prices are unavailable right now.</div>'
    return P.card("Next up", body, "A screener, not a prediction or advice: it ranks what already has strength behind it. Stocks: must be in an uptrend, then scored on 3-month strength "
                  "against the S&P 500 (40%), closeness to the 1-year high (25%), rising volume (20%) and not being stretched (15%). Crypto: must be beating Bitcoin over 30 days, "
                  "then 30-day (40%) and 7-day (25%) strength against it, share of the coin traded today (20%) and calm (15%). Hot this week: the biggest gains over 5 to 7 days with heavy volume, including newer and smaller companies from Yahoo's lists of busy and rising stocks. Hover over or tap a bubble for its price, gains and volume; tap a row for its chart.", "wide", "i-next")


# ====================================================================== 1. DAYS LIKE TODAY

FEATURES = [("vix", "Fear level (VIX)"), ("vix5", "Fear, 5-day change"), ("gap", "Overnight move"), ("r1", "Day before"),
            ("r5", "5 days before"), ("ext", "Distance from 20-day average"), ("tnx5", "10-yr yield, 5-day change")]


def like_rows(h, live=None):
    """One row per day: what was known at the 9:30 open, and what happened after. `live` = (day, open) before today's bar exists."""
    q, v, t, g = h["QQQ"], h["^VIX"], h["^TNX"], h["GC=F"]
    days = sorted(d for d in q if d in v and d in t)
    # VIX and yields are only used up to the day before, so the newest QQQ day may come from the live open.
    newest = max(q)
    if newest not in days:
        days.append(newest)
    if live and live[0] > days[-1]:
        days.append(live[0])
    gd = sorted(g)
    gprev = dict(zip(gd[1:], gd))
    rows = []
    for i in range(21, len(days)):
        d, c = days[i], [q[x][1] for x in days[i - 21:i]]
        p1, p6 = days[i - 1], days[i - 6]
        if any(x not in v or x not in t for x in (p1, p6)):
            continue
        o = q[d][0] if d in q else live[1]
        rows.append({"d": d, "x": {"vix": math.log(v[p1][1]), "vix5": math.log(v[p1][1] / v[p6][1]), "gap": (o / c[-1] - 1) * 100,
                                   "r1": (c[-1] / c[-2] - 1) * 100, "r5": (c[-1] / c[-6] - 1) * 100,
                                   "ext": (c[-1] / mean(c[-20:]) - 1) * 100, "tnx5": t[p1][1] - t[p6][1]},
                     "nq": (q[d][1] / q[d][0] - 1) * 100 if d in q else None,
                     "au": (g[d][1] / g[gprev[d]][1] - 1) * 100 if d in g and d in gprev else None})
    return rows


def like_match(rows, k=20):
    """The k earlier days closest to the last row, every measure on the same scale (capped at 4 so one extreme can't dominate)."""
    import numpy as np
    X = np.array([[r["x"][f] for f, _ in FEATURES] for r in rows])
    Z = np.clip((X - X[:-1].mean(0)) / X[:-1].std(0), -4, 4)
    dist = np.sqrt(((Z[:-1] - Z[-1]) ** 2).sum(1))
    idx = [int(i) for i in np.argsort(dist) if rows[int(i)]["nq"] is not None]
    return idx[:k], dist


def like_check(rows, n=750, k=20):
    """Would this have helped? For the last n days, use only earlier days and see if the majority direction was right."""
    import numpy as np
    done = [r for r in rows if r["nq"] is not None]
    X = np.array([[r["x"][f] for f, _ in FEATURES] for r in done])
    y = np.array([r["nq"] for r in done])
    hit = tot = up = 0
    for i in range(len(done) - n, len(done)):
        past = X[:i]
        mu, sd = past.mean(0), past.std(0)
        z = np.clip((past - mu) / sd, -4, 4) - np.clip((X[i] - mu) / sd, -4, 4)
        near = np.argpartition((z ** 2).sum(1), k)[:k]
        share = (y[near] > 0).mean()
        up += y[i] > 0
        if share != .5:
            tot += 1
            hit += (share > .5) == (y[i] > 0)
    return {"hit": round(float(hit / tot * 100), 1), "n": int(tot), "up": round(float(up / n * 100), 1)}


def script_days(key):
    """{day: net} of the script's rules on past days (replay log, with real paper results winning)."""
    out = {}
    for r in P.read_csv("paper-trading/mamba.csv"):
        if r["market"] == key and datetime.strptime(r["day"], "%Y-%m-%d").weekday() in P.WINDOWS[key]["days"]:
            out[r["day"]] = out.get(r["day"], 0) + float(r["net"])
    paper = {}
    for t in P.trades(P.TRADE_MARKETS[key]):
        if t["kind"] in P.ACCOUNT_KINDS:
            paper[t["day"]] = paper.get(t["day"], 0) + t["net"]
    return {**out, **paper}


def like_data(now):
    h = histories(["QQQ", "^VIX", "^TNX", "GC=F"])
    if any(len(h[s]) < 3000 for s in h):
        raise ValueError("price history incomplete")
    today, live = now.strftime("%Y-%m-%d"), None
    if now.weekday() < 5 and (now.hour, now.minute) < (9, 30) and today not in h["QQQ"]:
        f = P.q_or_none("NQ=F")   # before the open: use the Nasdaq futures' move as the overnight move
        if f:
            live = (today, h["QQQ"][max(h["QQQ"])][1] * (1 + f["change"] / 100))
    rows = like_rows(h, live)
    idx, dist = like_match(rows)
    cur = rows[-1]
    past = [r for r in rows[:-1] if r["nq"] is not None]
    scripts = {}
    pos = {r["d"]: i for i, r in enumerate(rows[:-1])}
    for key in ("nasdaq", "gold"):
        sd = script_days(key)
        near = sorted((float(dist[pos[d]]), d) for d in sd if d in pos)
        scripts[key] = {"n": len(near), "all": mean([sd[d] for _, d in near]) if near else 0,
                        "days": [(d, round(sd[d], 2)) for _, d in near[:10]]}
    return {"day": cur["d"], "live": bool(live), "done": cur["nq"] is not None and (cur["d"] < today or now.hour >= 16), "x": cur["x"], "nq": cur["nq"], "au": cur["au"],
            "matches": [{"d": rows[i]["d"], "nq": rows[i]["nq"], "au": rows[i]["au"], "x": rows[i]["x"]} for i in idx],
            "base": {"nq": mean(r["nq"] > 0 for r in past) * 100, "au": mean(r["au"] > 0 for r in past if r["au"] is not None) * 100,
                     "nqm": median(r["nq"] for r in past), "aum": median(r["au"] for r in past if r["au"] is not None),
                     "abs": median(abs(r["nq"]) for r in past), "n": len(past), "from": past[0]["d"][:4]},
            "check": like_check(rows), "scripts": scripts}


def dots_svg(ms, k, W=360, H=78):
    vals = [m[k] for m in ms if m[k] is not None]
    if not vals:
        return ""
    lim = max(max(abs(v) for v in vals), 1)
    x = lambda v: W / 2 + v / lim * (W / 2 - 14)
    seen, dots = {}, ""
    for v in sorted(vals):
        b = round(x(v) / 9)
        seen[b] = seen.get(b, 0) + 1
        dots += f'<circle cx="{x(v):.1f}" cy="{52 - (seen[b] - 1) * 9}" r="4" fill="{"#4ade80" if v > 0 else "#f87171"}"/>'
    md = median(vals)
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Moves on the similar days"><line x1="10" x2="{W - 10}" y1="58" y2="58" stroke="rgba(255,255,255,.25)"/>'
            f'<line x1="{W / 2}" x2="{W / 2}" y1="6" y2="62" stroke="rgba(255,255,255,.35)" stroke-dasharray="3 3"/>{dots}'
            f'<path d="M{x(md):.1f} 60 l-5 8 h10 z" fill="#f9b862"/><g fill="rgba(255,255,255,.6)" font-size="10">'
            f'<text x="10" y="74">−{lim:.1f}%</text><text x="{W / 2 + 4}" y="14">0</text><text x="{W - 10}" y="74" text-anchor="end">+{lim:.1f}%</text></g></svg>')


def like_card(now):
    d, t = cached("like", 0.4, lambda: like_data(now), now, 2)
    if not d:
        return P.card("Days like today", '<div class="dim">Price history is unavailable right now.</div>', "", "wide", "i-like")
    ms, b, x = d["matches"], d["base"], d["x"]
    fm = {"vix": lambda v: f"{math.exp(v):.1f}", "vix5": lambda v: f"{(math.exp(v) - 1) * 100:+.0f}%", "tnx5": lambda v: f"{v:+.2f} pts"}
    show = lambda k, v: fm.get(k, lambda z: f"{z:+.1f}%")(v)
    snap = "".join(f'<div class="k"><div class="kl">{n}</div><div class="kv">{show(k, x[k])}</div></div>' for k, n in FEATURES)

    def side(k, name, what):
        v = [m[k] for m in ms if m[k] is not None]
        if not v:
            return ""
        up = sum(a > 0 for a in v)
        return (f'<div class="isub"><h3>{name}</h3><div class="ibig">Up on <b>{up} of {len(v)}</b></div>'
                f'<div class="dim">{what}. Typical (median) move {median(v):+.2f}%. All days since {b["from"]}: up {b[k]:.0f}% of the time, median {b[k + "m"]:+.2f}%.</div>'
                f'{dots_svg(ms, k)}</div>')
    size = median(abs(m["nq"]) for m in ms)
    calm = "bigger" if size > b["abs"] * 1.15 else "smaller" if size < b["abs"] * .85 else "about normal"
    sc = ""
    for key, name in (("nasdaq", "Nasdaq script"), ("gold", "Gold script")):
        s = d["scripts"][key]
        if len(s["days"]) >= 5:
            won, avg = sum(n > 0 for _, n in s["days"]), mean(n for _, n in s["days"])
            sc += (f'<div class="k"><div class="kl">{name}: its {len(s["days"])} most similar days</div><div class="kv {cls(avg)}">{P.money(avg)} avg</div>'
                   f'<div class="ks">won {won} of {len(s["days"])} · average of all {s["n"]} days: {P.money(s["all"])}</div></div>')
    tbl = "".join(f'<tr><td>{nice(m["d"], True)}</td><td class="{cls(m["nq"])}">{m["nq"]:+.2f}%</td>'
                  f'<td class="{cls(m["au"] or 0)}">{"–" if m["au"] is None else format(m["au"], "+.2f") + "%"}</td>'
                  f'<td>{show("vix", m["x"]["vix"])}</td><td>{show("gap", m["x"]["gap"])}</td></tr>' for m in ms)
    c = d["check"]
    edge = c["hit"] - max(c["up"], 100 - c["up"])
    verdict = ("No better than always guessing the usual direction, so treat it as background, not a signal." if edge < 2 else
               "Slightly better than always guessing the usual direction, but that can fade. Still not a signal by itself.")
    day = datetime.strptime(d["day"], "%Y-%m-%d")
    lab = ("Before the open, using the futures' overnight move" if d["live"] else
           f'Finished day: Nasdaq went {d["nq"]:+.2f}% from the open' if d["done"] else "Using the real 9:30 open")
    news = [e for e in P.ff_events(now) if e["dt"].date() == day.date() and e["impact"] == "High"]
    nt = ", ".join(f'{P.esc(e["title"])} ({e["time"]})' for e in news) or "none"
    body = (f'<div class="ilead"><b>{day:%A, %B %-d}</b> · {lab}</div><div class="kgrid">{snap}</div>'
            f'<div class="itwo">{side("nq", "Nasdaq (QQQ)", "Open to close")}{side("au", "Gold", "Whole day")}</div>'
            f'<p>Nasdaq\'s swings on those days were <b>{calm}</b>: {size:.2f}% open to close, against {b["abs"]:.2f}% on a normal day.</p>'
            + (f'<h3 class="ih">Your scripts on their most similar days</h3><div class="kgrid">{sc}</div><div class="fine">Script history is short and mostly replays of the rules, not real fills.</div>' if sc else "")
            + f'<div class="iwarn"><b>Has this worked?</b> Over the last {c["n"]} testable days, the majority direction was right {c["hit"]:.0f}% of the time. Nasdaq simply rose {c["up"]:.0f}% of days. {verdict}</div>'
            f'<div class="fine">Big US news that day: {nt}. News is not part of the matching.</div>'
            f'<details class="hot"><summary>The {len(ms)} most similar days<span class="n">closest first</span></summary><div class="hscroll"><table class="tbl"><tr><th>Day</th><th>Nasdaq</th><th>Gold</th><th>VIX</th><th>Overnight</th></tr>{tbl}</table></div></details>')
    return P.card("Days like today", body, "Compares the market at the open with every trading day since about 2000 on seven measures (fear, overnight move, "
                  "recent moves, yields) and finds the 20 closest. Green dots are days it rose, red days it fell, the gold arrow is the middle one. "
                  "The past does not decide what happens next.", "wide", "i-like")


# ====================================================================== 2. RIPPLE MAP

RIPPLES = [
    ("CL=F", "Oil", "When fuel costs move, companies that sell it gain and companies that burn it lose.",
     [("XLE", "Oil companies", 1), ("JETS", "Airlines", -1), ("^TNX", "10-yr yield", 1), ("QQQ", "Nasdaq", -1), ("GC=F", "Gold", 1)]),
    ("^TNX", "Bond yields", "Higher yields make borrowing dearer and future profits worth less today.",
     [("QQQ", "Nasdaq", -1), ("XHB", "Homebuilders", -1), ("GC=F", "Gold", -1), ("XLF", "Banks", 1), ("DX-Y.NYB", "Dollar", 1)]),
    ("^VIX", "Fear (VIX)", "When fear jumps, money usually leaves risky things and looks for safety.",
     [("QQQ", "Nasdaq", -1), ("IWM", "Small companies", -1), ("BTC-USD", "Bitcoin", -1), ("^TNX", "10-yr yield", -1), ("GC=F", "Gold", 1)]),
    ("DX-Y.NYB", "US dollar", "Metals and oil are priced in dollars, so a stronger dollar tends to push them down.",
     [("GC=F", "Gold", -1), ("SI=F", "Silver", -1), ("HG=F", "Copper", -1), ("EEM", "Emerging markets", -1), ("CL=F", "Oil", -1)]),
    ("SMH", "Chip stocks", "Chips lead the AI trade, so their moves spread to the rest of tech.",
     [("QQQ", "Nasdaq", 1), ("EWT", "Taiwan stocks", 1), ("EWY", "South Korea stocks", 1), ("BTC-USD", "Bitcoin", 1), ("XLU", "Power companies", 1)]),
    ("HG=F", "Copper", "Copper goes into almost everything built, so it hints at how busy the economy is.",
     [("COPX", "Copper miners", 1), ("FXI", "China stocks", 1), ("XLI", "Factories and machines", 1), ("^TNX", "10-yr yield", 1), ("GC=F", "Gold", 1)]),
]
BIG_MOVE = 1.5    # a "big move" = 1.5x the usual daily swing of the 60 days before


def ripple_data():
    syms = {r[0] for r in RIPPLES} | {b[0] for r in RIPPLES for b in r[3]}
    h = histories(sorted(syms), "2010-01-01")
    out = []
    for a, name, why, targets in RIPPLES:
        A = h.get(a) or {}
        ds = sorted(A)
        if len(ds) < 500:
            continue
        chg = [0] + [math.log(A[y][1] / A[x][1]) for x, y in zip(ds, ds[1:])]
        ev, z_now = [], 0
        for i in range(61, len(ds)):
            sd = pstdev(chg[i - 60:i])
            z = chg[i] / sd if sd else 0
            if i == len(ds) - 1:
                z_now = z
            elif abs(z) >= BIG_MOVE:
                ev.append((ds[i], 1 if z > 0 else -1))
        links = []
        for b, bn, sign in targets:
            B = h.get(b) or {}
            bs = sorted(B)
            at = {d: i for i, d in enumerate(bs)}
            same, week, base = [], [], []
            for d, s in ev:
                i = at.get(d)
                if not i:
                    continue
                same.append(math.copysign(1, B[d][1] - B[bs[i - 1]][1]) == s * sign if B[d][1] != B[bs[i - 1]][1] else False)
                if i + 5 < len(bs):
                    week.append((B[bs[i + 5]][1] > B[d][1]) == (s * sign > 0))
                    base.append(s * sign > 0)
            if len(same) < 30:
                continue
            up5 = mean(B[y][1] > B[x][1] for x, y in zip(bs, bs[5:]))   # how often it rises over any 5 days
            sb = mean(up5 if u else 1 - up5 for u in base) * 100 if base else 50
            i = at.get(ds[-1])
            links.append({"s": b, "n": bn, "sign": sign, "same": mean(same) * 100, "week": mean(week) * 100 if week else None, "base": sb,
                          "k": len(same), "now": (B[ds[-1]][1] / B[bs[i - 1]][1] - 1) * 100 if i else None})
        out.append({"s": a, "n": name, "why": why, "now": (math.exp(chg[-1]) - 1) * 100, "z": z_now, "day": ds[-1], "k": len(ev), "links": links})
    if len(out) < 4:
        raise ValueError("not enough price history")
    return out


# (key, button, what counts, symbol, size of the one-day move in %): None = Fed decisions
EVENTS = [("cut", "Fed cuts rates", "The Fed lowered its rate", None, -1), ("hike", "Fed raises rates", "The Fed raised its rate", None, 1),
          ("oilup", "Oil jumps", "Oil rose 5% or more in a day", "CL=F", 5), ("oildn", "Oil drops", "Oil fell 5% or more in a day", "CL=F", -5),
          ("fear", "Fear spikes", "The VIX fear index rose 20% or more in a day", "^VIX", 20), ("nqdn", "Nasdaq drops", "Nasdaq fell 3% or more in a day", "QQQ", -3),
          ("nqup", "Nasdaq jumps", "Nasdaq rose 3% or more in a day", "QQQ", 3), ("gold", "Gold jumps", "Gold rose 2.5% or more in a day", "GC=F", 2.5),
          ("btcdn", "Bitcoin drops", "Bitcoin fell 8% or more in a day", "BTC-USD", -8), ("usd", "Dollar jumps", "The dollar rose 1% or more in a day", "DX-Y.NYB", 1)]
EVENT_SHOW = [("QQQ", "Nasdaq"), ("GC=F", "Gold"), ("BTC-USD", "Bitcoin"), ("DX-Y.NYB", "Dollar")]
EVENT_STEPS = [("d", "That day", 0), ("w", "1 week on", 5), ("m", "1 month on", 21)]


def fed_days(cal):
    """[(decision day, change)] from the New York Fed's daily target range. A new range starts the day after the decision."""
    r = jget(f"https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate=2010-01-01&endDate={cal[-1]}&type=rate")["refRates"]
    out, prev = [], None
    for x in sorted(r, key=lambda x: x["effectiveDate"]):
        top = x.get("targetRateTo") or x.get("targetRateFrom")
        if prev is not None and top and top != prev:
            d = x["effectiveDate"]
            before = [c for c in cal if c < d]
            monday = datetime.strptime(d, "%Y-%m-%d").weekday() == 0     # an emergency weekend decision: Monday is the first day it traded
            if before:
                out.append((d if monday and d in cal else before[-1], top - prev))
        prev = top or prev
    return out


def event_data():
    h = histories(sorted({e[3] for e in EVENTS if e[3]} | {x[0] for x in EVENT_SHOW}), "2010-01-01")
    cal = sorted(h.get("QQQ") or {})
    if len(cal) < 2000:
        raise ValueError("not enough price history")
    lined = {}
    for s, H in h.items():       # each market's last close on or before every Nasdaq trading day
        ds, j, row = sorted(H), 0, []
        for c in cal:
            while j < len(ds) and ds[j] <= c:
                j += 1
            fresh = j and (datetime.strptime(c, "%Y-%m-%d") - datetime.strptime(ds[j - 1], "%Y-%m-%d")).days <= 4
            row.append(H[ds[j - 1]][1] if fresh else None)
        lined[s] = row
    pct = lambda s, a, b: (lined[s][b] / lined[s][a] - 1) * 100 if 0 <= a and b < len(cal) and lined[s][a] and lined[s][b] else None
    at = {c: i for i, c in enumerate(cal)}
    try:
        fed = fed_days(cal)
    except Exception as e:
        print("fed days", type(e).__name__, str(e)[:80])
        fed = []
    usual = {}
    for s, _ in EVENT_SHOW:
        for k, _, n in EVENT_STEPS:
            v = [x for x in (pct(s, i - 1 if n == 0 else i, i + n) for i in range(1, len(cal))) if x is not None]
            usual[f"{s}|{k}"] = [mean(x > 0 for x in v) * 100, median(v)] if v else None
    out = []
    for key, name, what, sym, size in EVENTS:
        if sym is None:
            hits = [(at[d], c) for d, c in fed if d in at and c * size > 0]
        else:
            hits = [(i, x) for i in range(1, len(cal)) for x in [pct(sym, i - 1, i)] if x is not None and (x >= size if size > 0 else x <= size)]
            apart = []
            for i, x in hits:       # a cluster of wild days is one event, or one crash would count ten times
                if not apart or i - apart[-1][0] > 10:
                    apart.append((i, x))
            hits = apart
        if len(hits) < 5:
            continue
        rows = [{"d": cal[i], "x": x, "r": {s: [pct(s, i - 1 if n == 0 else i, i + n) for _, _, n in EVENT_STEPS] for s, _ in EVENT_SHOW}} for i, x in hits]
        out.append({"k": key, "n": name, "what": what, "fed": sym is None, "rows": rows, "ago": len(cal) - 1 - hits[-1][0]})
    if not out:
        raise ValueError("no events")
    return {"ev": out, "usual": usual, "day": cal[-1]}


def event_view(d):
    if not d:
        return '<div class="dim">Event history is unavailable right now.</div>'
    cell = lambda v: "<td>–</td>" if v is None else f'<td class="{cls(round(v, 1))}">{pc(v)}</td>'
    views = []
    for e in d["ev"]:
        stat = ""
        for s, n in EVENT_SHOW:
            tds, k = "", 0
            for j, (step, _, _) in enumerate(EVENT_STEPS):
                v = [r["r"][s][j] for r in e["rows"] if r["r"][s][j] is not None]
                k = max(k, len(v))
                u = d["usual"].get(f"{s}|{step}")
                tds += (f'<td><b class="{cls(round(median(v), 1))}">{pc(median(v))}</b><small>rose {sum(x > 0 for x in v)} of {len(v)}</small><small class="dim">usually {u[0]:.0f}%</small></td>'
                        if v and u else "<td>–</td>")
            stat += f"<tr><td>{n}</td>{tds}</tr>"
        last = "".join(f'<tr><td>{nice(r["d"], True)} <i class="dim">{format(r["x"], "+.2f") + " pts" if e["fed"] else format(r["x"], "+.1f") + "%"}</i></td>'
                       + "".join(cell(r["r"][s][1]) for s, _ in EVENT_SHOW) + "</tr>" for r in e["rows"][:-9:-1])
        n = len(e["rows"])
        views.append((("● " if e["ago"] <= 5 else "") + e["n"],
                      f'<p>{P.esc(e["what"])}: <b>{n} times</b> since 2010, last on {nice(e["rows"][-1]["d"], True)}.{" <b>That is within the last week.</b>" if e["ago"] <= 5 else ""}'
                      f'{" Few cases, so treat this as history, not a pattern." if n < 20 else ""}</p>'
                      f'<div class="hscroll"><table class="tbl iev2"><tr><th>Typical move</th>{"".join(f"<th>{x[1]}</th>" for x in EVENT_STEPS)}</tr>{stat}</table></div>'
                      f'<h3 class="ih">The last {min(n, 8)} times, one week later</h3><div class="hscroll"><table class="tbl iev3"><tr><th>Day</th>{"".join(f"<th>{x[1]}</th>" for x in EVENT_SHOW)}</tr>{last}</table></div>'))
    return switch(views, "events") + ('<div class="fine">Typical = the middle result. "Usually" is how often that market rises over any stretch of the same length, so a gap from it is what matters. '
                                      'Wild days within two weeks of each other count once. Bitcoin prices start in 2014.</div>')


def ripple_svg(r):
    W, n = 360, len(r["links"])
    H = 30 + n * 44
    up = r["now"] >= 0
    s = f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="What usually moves after {P.esc(r["n"])}">'
    nodes = ""
    for i, l in enumerate(r["links"]):
        y = 26 + i * 44
        exp = l["sign"] * (1 if up else -1)
        ok = l["now"] is not None and l["now"] * exp > 0
        col = "#4ade80" if ok else "#f87171" if l["now"] is not None else "#999"
        w = 1 + max(0, l["same"] - 45) / 9
        s += (f'<path d="M112 {H / 2} C 165 {H / 2}, 160 {y}, 208 {y}" fill="none" stroke="{col}" stroke-opacity=".75" stroke-width="{w:.1f}"/>'
              f'<text x="203" y="{y - 6}" font-size="10" text-anchor="end" fill="rgba(255,255,255,.75)">{l["same"]:.0f}%</text>')
        nodes += (f'<rect x="208" y="{y - 17}" width="146" height="34" rx="10" fill="rgba(0,0,0,.35)" stroke="{col}" stroke-opacity=".6"/>'
                  f'<text x="217" y="{y - 3}" font-size="11.5" font-weight="600" fill="#fff">{P.esc(l["n"])}</text>'
                  f'<text x="217" y="{y + 11}" font-size="10" fill="rgba(255,255,255,.65)">usually {"up" if exp > 0 else "down"} · now {"–" if l["now"] is None else format(l["now"], "+.1f") + "%"}</text>')
    return (s + nodes + f'<rect x="4" y="{H / 2 - 26}" width="108" height="52" rx="12" fill="rgba(249,184,98,.2)" stroke="#f9b862"/>'
            f'<text x="58" y="{H / 2 - 5}" text-anchor="middle" font-size="13" font-weight="700" fill="#fff">{P.esc(r["n"])}</text>'
            f'<text x="58" y="{H / 2 + 13}" text-anchor="middle" font-size="12" fill="{"#4ade80" if up else "#f87171"}">{r["now"]:+.1f}%</text></svg>')


def ripple_card(now):
    d, t = cached("ripple", 0.9, ripple_data, now)
    if not d:
        return P.card("Ripple map", '<div class="dim">Price history is unavailable right now.</div>', "", "wide", "i-ripple")
    d = sorted(d, key=lambda r: -abs(r["z"]))
    hot = [r for r in d if abs(r["z"]) >= BIG_MOVE]
    lead = ("Big moves on the latest day: " + ", ".join(f'<b>{P.esc(r["n"])}</b> {r["now"]:+.1f}%' for r in hot) if hot else
            f'No unusually big moves on the latest day. The largest for its size was <b>{P.esc(d[0]["n"])}</b> ({d[0]["now"]:+.1f}%).')
    gaps = [abs(l["week"] - l["base"]) for r in d for l in r["links"] if l["week"] is not None]
    if gaps and median(gaps) < 4:
        lead += '<div class="fine">Most of these links show up the same day. Over the next 5 days they are close to chance, so by the time you see the move, most of the ripple has happened.</div>'
    views = []
    for r in d:
        rows = "".join(f'<tr><td>{P.esc(l["n"])}</td><td>{"same way" if l["sign"] > 0 else "opposite way"}</td><td>{l["same"]:.0f}%</td>'
                       f'<td>{"–" if l["week"] is None else format(l["week"], ".0f") + "%"} <i class="dim">vs {l["base"]:.0f}%</i></td><td>{l["k"]}</td></tr>' for l in r["links"])
        views.append((("● " if abs(r["z"]) >= BIG_MOVE else "") + r["n"],
                      f'<p>{P.esc(r["why"])}</p><div class="irip">{ripple_svg(r)}</div><div class="hscroll"><table class="tbl"><tr><th>Then</th><th>Usually moves</th>'
                      f'<th>Same day</th><th>Next 5 days</th><th>Times</th></tr>{rows}</table></div>'
                      f'<div class="fine">Latest day: {nice(r["day"])}. {r["k"]} big moves since 2010 (1.5x its usual daily swing or more).</div>'))
    ev, _ = cached("events", 5, event_data, now)
    return P.card("Ripple map", switch([("When it happened before", event_view(ev)), ("What moves together", f'<div class="ilead">{lead}</div>' + switch(views, "ripple"))], "ripmode"),
                  "When it happened before: pick an event to see how Nasdaq, gold, Bitcoin and the dollar moved each time. What moves together: pick a starting point to see what usually moves with it. The percentage is how often the link held on the same day as a big move; "
                  "50% is a coin flip. Green lines are holding now, red are not, thicker means more reliable. 'Next 5 days' is what followed after the "
                  "move, next to how often that happens over any 5 days. Moving together doesn't prove one caused the other.", "wide", "i-ripple")


# ====================================================================== 2b. INSIDER BUYING (SEC Form 4, read through openinsider.com)

INSIDER_MIN = 25     # thousands of dollars, so token purchases don't count


def insider_rows(d1, d2):
    """Open-market purchases by officers and directors, filed between two days. Newest first."""
    q = urllib.parse.urlencode({"pl": 2, "fd": -1, "fdr": f"{d1:%m/%d/%Y} - {d2:%m/%d/%Y}", "xp": 1, "vl": INSIDER_MIN, "isofficer": 1, "isceo": 1, "iscfo": 1, "isdirector": 1, "cnt": 1000, "page": 1})
    h = P.get("http://openinsider.com/screener?" + q, 60)
    h = h.decode("utf-8", "replace") if isinstance(h, bytes) else h
    table = re.search(r'<table[^>]*class="tinytable".*?</table>', h, re.S)
    if not table:
        raise ValueError("no insider table")
    num = lambda x: float(re.sub(r"[^\d.]", "", x) or 0)
    out, seen = [], set()
    for tr in re.findall(r"<tr.*?</tr>", table.group(), re.S)[1:]:
        td = re.findall(r"<td.*?</td>", tr, re.S)
        if len(td) < 13:
            continue
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in td]
        tick, link = re.search(r'href="/([A-Za-z][A-Za-z.\-]{0,6})"', td[3]), re.search(r'href="https?://(www\.sec\.gov/[^"\s]+)"', td[1])
        if not tick or not c[7].startswith("P") or re.search(r"\b(fund|funds|bdc)\b", c[4], re.I):
            continue
        own = c[11].replace(">", "").replace("%", "").replace("+", "").replace(",", "")
        x = {"f": c[1][:10], "d": c[2][:10], "t": tick.group(1).upper(), "n": c[4], "who": c[5], "role": c[6], "p": num(c[8]), "v": num(c[12]),
             "own": "new" if c[11].lower() == "new" else own if own.lstrip("-").isdigit() else "", "u": "https://" + link.group(1) if link else ""}
        key = (x["t"], x["who"], x["d"], round(x["v"], -2))      # a corrected filing repeats the first one
        if key not in seen:
            seen.add(key)
            out.append(x)
    return out


def insider_groups(rows):
    """One entry per company: who bought, how much, at what average price."""
    by = {}
    for x in rows:
        by.setdefault(x["t"], []).append(x)
    out = []
    for t, xs in by.items():
        v, sh = sum(x["v"] for x in xs), sum(x["v"] / x["p"] for x in xs if x["p"])
        people = {}
        for x in xs:
            q = people.setdefault(x["who"], {"who": x["who"], "role": x["role"], "v": 0, "own": x["own"], "u": x["u"], "d": x["d"]})
            q["v"] += x["v"]
        if sh:
            out.append({"t": t, "n": xs[0]["n"], "v": v, "p": v / sh, "k": len(people), "f": max(x["f"] for x in xs), "first": min(x["f"] for x in xs),
                        "boss": any(re.search(r"\b(CEO|CFO|Pres)\b", x["role"]) for x in xs), "who": sorted(people.values(), key=lambda q: -q["v"])[:6]})
    return out


def same_money(x, H):
    """False if the price paid is outside the stock's real range around the purchases: another currency, or a different share class."""
    lo = (datetime.strptime(x["first"], "%Y-%m-%d") - timedelta(days=14)).strftime("%Y-%m-%d")
    near = [H[d][1] for d in H if lo <= d <= x["f"]]
    return bool(near) and min(near) * .75 <= x["p"] <= max(near) * 1.25


def insider_data(now):
    rows = insider_rows(now.date() - timedelta(days=30), now.date())
    if len(rows) < 10:
        raise ValueError("too few insider filings")
    g = [x for x in insider_groups(rows) if x["p"] >= 2]
    many = sorted((x for x in g if x["k"] >= 2), key=lambda x: (-x["k"], -x["v"]))[:20]
    boss = sorted((x for x in g if x["boss"]), key=lambda x: -x["v"])[:20]
    want = {x["t"] for x in many + boss}
    h = histories([t.replace(".", "-") for t in sorted(want)], (now - timedelta(days=370)).strftime("%Y-%m-%d"))
    many, boss = ([x for x in xs if same_money(x, h.get(x["t"].replace(".", "-")) or {})][:12] for xs in (many, boss))
    for x in many + boss:
        H = h.get(x["t"].replace(".", "-")) or {}
        ds = sorted(H)
        x["now"] = H[ds[-1]][1] if ds else None
        x["hi"] = max(H[d][1] for d in ds) if len(ds) > 200 else None
    return {"many": many, "boss": boss, "n": len(rows), "c": len(g), "all": sum(x["k"] >= 2 for x in g)}


def insider_check(now):
    """What happened after past clusters, bought at the open after each 30-day window ended, against the S&P 500."""
    out, missing = [], 0
    for back in (330, 270, 210, 150):
        end = now.date() - timedelta(days=back)
        g = [x for x in insider_groups(insider_rows(end - timedelta(days=30), end)) if x["k"] >= 2 and x["p"] >= 2]
        h = histories(["SPY"] + [x["t"].replace(".", "-") for x in g], (end - timedelta(days=40)).strftime("%Y-%m-%d"))
        spy = h.get("SPY") or {}
        cal = [d for d in sorted(spy) if d > end.isoformat()]
        if len(cal) < 64:
            continue
        for x in g:
            H = h.get(x["t"].replace(".", "-")) or {}
            if H and not same_money(x, H):
                continue
            r = [((H[cal[n]][1] / H[cal[0]][0] - 1) - (spy[cal[n]][1] / spy[cal[0]][0] - 1)) * 100 if cal[0] in H and cal[n] in H else None for n in (21, 63)]
            if None in r:
                missing += 1
            else:
                out.append(r)
    if len(out) < 30:
        raise ValueError("too few past clusters")
    return {"k": len(out), "miss": missing, "m1": [median(r[0] for r in out), mean(r[0] > 0 for r in out) * 100], "m3": [median(r[1] for r in out), mean(r[1] > 0 for r in out) * 100]}


def insider_card(now):
    d, _ = cached("insider", 5, lambda: insider_data(now), now)
    if not d:
        return P.card("Insider buying", '<div class="dim">Insider filings are unavailable right now.</div>', "", "wide", "i-insider")
    chk, _ = cached("insidercheck", 24 * 7, lambda: insider_check(now), now)
    dollars = lambda v: f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:.0f}K"
    names = {"Dir": "Director", "Pres": "President", "COB": "Chairman", "10%": "owns 10%+"}
    role = lambda r: ", ".join(names.get(w.strip(), w.strip()) for w in r.split(","))

    def rows(xs):
        h = ""
        for x in xs:
            px = ""
            if x.get("now"):
                gain = (x["now"] / x["p"] - 1) * 100
                px = f'<span class="{cls(round(gain))}">{pc(gain, 0)} since</span>'
            own = lambda q: "first shares" if q["own"] == "new" else f'holding +{q["own"]}%' if q["own"] not in ("", "0") else "small add"
            who = "".join(f'<div class="ich"><b>{P.esc(q["who"])}</b> <i class="dim">{P.esc(role(q["role"]))}</i><span>{dollars(q["v"])} · {own(q)}'
                          + (f' · <a class="iwn" href="{P.esc(q["u"])}">filing</a>' if q["u"] else "") + "</span></div>" for q in x["who"])
            off = f' It is {(1 - x["now"] / x["hi"]) * 100:.0f}% below its 1-year high.' if x.get("now") and x.get("hi") else ""
            now_px = f' Now ${x["now"]:,.2f}.' if x.get("now") else ""
            h += (f'<details class="hot iins"><summary><b>{P.esc(x["t"])}</b> <i class="dim">{P.esc(x["n"])}</i><span class="n">{x["k"]} {"person" if x["k"] == 1 else "people"} · {dollars(x["v"])} {px}</span></summary>'
                  f'<div class="fine">Average price paid ${x["p"]:,.2f}.{now_px}{off} Last filed {nice(x["f"])}. <a class="iwn" href="{P.esc(P.chart_url(x["t"]))}">Chart</a></div>{who}'
                  + (f'<div class="fine">Showing the {len(x["who"])} biggest of {x["k"]} buyers.</div>' if x["k"] > len(x["who"]) else "") + "</details>")
        return h or '<div class="dim">None in the last 30 days.</div>'
    lead = f'<div class="ilead">In the last 30 days, insiders bought their own stock at <b>{d["c"]}</b> companies. At <b>{d["all"]}</b> of them, two or more people bought.</div>'
    rec = ""
    if chk:
        a, b = chk["m1"], chk["m3"]
        good = b[0] > 1 and b[1] > 52
        rec = (f'<div class="iwarn"><b>Has following them worked?</b> {"It has helped lately" if good else "Not reliably lately"}. In {chk["k"]} past cases with two or more buyers, the typical stock did '
               f'{a[0]:+.1f}% against the S&P 500 after a month ({a[1]:.0f}% beat it) and {b[0]:+.1f}% after three months ({b[1]:.0f}% beat it).'
               + (f' {chk["miss"]} more had no prices, often because they were bought out or delisted.' if chk["miss"] else "") + "</div>")
    return P.card("Insider buying", lead + switch([("Several people buying", rows(d["many"])), ("The top bosses", rows(d["boss"]))], "insider") + rec,
                  f"Executives and directors must report buying their own company's stock to the SEC within two business days. This counts open-market purchases of ${INSIDER_MIN},000 or more, at stocks priced "
                  "$2 and up, without funds. Tap a company to see who bought. 'Since' compares today's price with the average they paid. Bosses sell for many reasons but usually buy for one, "
                  "and they can still be wrong. The past check takes four 30-day windows from the last year and buys the morning after each one ends. The biggest single buys and sells are on the Brief page. Read from openinsider.com, with links to the official filings.", "wide", "i-insider")


# ====================================================================== 3. ATTENTION RADAR

WIKI_SKIP = re.compile(r"^(Main_Page|Special:|Wikipedia:|Portal:|Help:|File:|Category:|Talk:|User:|Template:|Deaths_in_|List_of_|\.|XXX|Lists_of_|HTTP$|HTTPS$)|disambiguation", re.I)
WIKI_ADULT = re.compile(r"porn|sex|erotic|nud(e|ity)|adult (film|video)", re.I)
MARKET_WORDS = re.compile(r"\b(compan\w*|corporation|conglomerate|bank\w*|cryptocurrency|blockchain|stock\w*|retailer|manufacturer|airline|automaker|semiconductor\w*|"
                          r"investment|investor|financial|financier|economic\w*|economist|currency|tariff\w*|oil|business\w*|entrepreneur|chief executive|startup|software|artificial intelligence|chatbot)\b", re.I)
BOOK_WORDS = re.compile(r"\b(psycholog\w*|disorder|health|medical|disease|condition|philosoph\w*|concept|theory|histor\w*|holiday|festival|tradition\w*|religio\w*|book|novel|"
                        r"author|writer|poet|diet|food|dish|science|scientif\w*|war|empire|ancient|astronom\w*|meteor|moon|planet|species|observance|celebration|folklore|myth\w*)\b", re.I)


def attention_data(now):
    def day(back):
        d = now.date() - timedelta(days=back)
        try:
            a = json.loads(P.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{d:%Y/%m/%d}", 20))["items"][0]["articles"]
            return d.isoformat(), {x["article"]: x["views"] for x in a}
        except Exception:
            return d.isoformat(), None
    with ThreadPoolExecutor(3) as ex:
        got = [x for x in ex.map(day, range(1, 10)) if x[1]]
    if len(got) < 5:
        raise ValueError("page views incomplete")
    (last, top), before = got[0], got[1:8]
    out = []
    for a, v in top.items():
        if WIKI_SKIP.search(a) or WIKI_ADULT.search(a):
            continue
        # a page outside that day's top 1000 had fewer views than the last one listed
        usual = median(b.get(a, min(b.values())) for _, b in before)
        if v >= 12_000 and v / usual >= 2:
            out.append({"a": a, "v": v, "x": v / usual, "new": all(a not in b for _, b in before),
                        "h": [b.get(a, 0) for _, b in reversed(before)] + [v]})
    out = sorted(out, key=lambda r: -(math.log(r["x"]) * math.log(r["v"])))[:100]
    desc = {}
    for i in range(0, len(out), 50):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "description", "titles": "|".join(r["a"] for r in out[i:i + 50])})
        r = jget("https://en.wikipedia.org/w/api.php?" + q)["query"]
        back = {n["to"]: n["from"] for n in r.get("normalized", [])}
        for p in r["pages"].values():
            desc[back.get(p["title"], p["title"])] = p.get("description", "")
    for r in out:
        r["desc"] = desc.get(r["a"], "")
        r["t"] = r["a"].replace("_", " ")
        s = r["desc"] + " " + r["t"]
        r["b"] = "market" if MARKET_WORDS.search(s) else "book" if BOOK_WORDS.search(s) else "video"
    # One big story lifts many pages (a person, their family, their films): keep the biggest and count the rest.
    kept = []
    for r in out:
        if WIKI_ADULT.search(r["desc"]):
            continue
        words = {w.lower() for w in re.findall(r"[^\W\d_]{5,}", r["t"])} - {"season", "united", "states", "series", "music", "world", "personal", "american", "first"}
        host = next((k for k in kept if k["words"] & words or k["t"].lower() in r["desc"].lower()), None)
        if host:
            host["rel"].append(r["t"])
        else:
            kept.append(dict(r, words=words, rel=[]))
    for r in kept:
        del r["words"]
    return {"day": last, "items": kept}


def attention_card(now):
    d, t = cached("wiki", 5, lambda: attention_data(now), now, 2)
    if not d or not d["items"]:
        return P.card("Attention radar", '<div class="dim">Page views are unavailable right now.</div>', "", "wide", "i-wiki")

    def rows(items):
        out = ""
        for r in items[:12]:
            mx = max(r["h"]) or 1
            bars = "".join(f'<i style="height:{max(v / mx * 22, 1):.0f}px"></i>' for v in r["h"])
            u = urllib.parse.quote(r["a"])
            times = f'{r["x"]:.0f}x' if r["x"] < 100 else "100x+"
            out += (f'<div class="iw"><div class="iwt"><a href="https://en.wikipedia.org/wiki/{u}">{P.esc(r["t"])}</a><span>{P.esc(r["desc"])}{f" · also rising: {P.esc(', '.join(r['rel'][:3]))}" + (f" and {len(r['rel']) - 3} more" if len(r["rel"]) > 3 else "") if r["rel"] else ""}</span>'
                    f'<a class="iwn" href="https://news.google.com/search?q={urllib.parse.quote(r["t"])}">Why? News ›</a></div><div class="ibars">{bars}</div>'
                    f'<div class="iwx"><b>{"over " if r["new"] else ""}{times}</b><small>{r["v"] / 1000:,.0f}K views</small></div></div>')
        return out or '<div class="dim">Nothing here is rising fast right now.</div>'
    it = d["items"]
    views = [("Everything", rows(it))] + [(n, rows([r for r in it if r["b"] == k])) for n, k in
                                          (("Video ideas", "video"), ("Book ideas", "book"), ("Markets", "market"))]
    return P.card("Attention radar", f'<div class="ilead">What people suddenly looked up on <b>{nice(d["day"])}</b></div>' + switch(views, "wiki"),
                  "English Wikipedia pages that jumped to at least twice their usual views (the middle of the 7 days before). 'Over' means the page wasn't in "
                  "the top 1,000 before, so the real jump is bigger. Small bars show 8 days. Topics are sorted by simple word matching, so some land "
                  "in the wrong group. Page views come out about a day late.", "wide", "i-wiki")


# ====================================================================== 4. GOVERNMENT MONEY

LISTED = [("LOCKHEED", "LMT"), ("RAYTHEON", "RTX"), ("RTX ", "RTX"), ("PRATT & WHITNEY", "RTX"), ("ROCKWELL COLLINS", "RTX"), ("BOEING", "BA"), ("GENERAL DYNAMICS", "GD"),
          ("ELECTRIC BOAT", "GD"), ("BATH IRON", "GD"), ("GULFSTREAM", "GD"), ("NORTHROP", "NOC"), ("L3HARRIS", "LHX"), ("L3 TECHNOLOGIES", "LHX"), ("AEROJET", "LHX"),
          ("HUNTINGTON INGALLS", "HII"), ("NEWPORT NEWS SHIP", "HII"), ("LEIDOS", "LDOS"), ("BOOZ ALLEN", "BAH"), ("SCIENCE APPLICATIONS INTER", "SAIC"), ("CACI", "CACI"),
          ("PALANTIR", "PLTR"), ("KBR ", "KBR"), ("KELLOGG BROWN", "KBR"), ("JACOBS ", "J"), ("FLUOR ", "FLR"), ("MICROSOFT", "MSFT"), ("AMAZON WEB", "AMZN"), ("ORACLE", "ORCL"),
          ("INTERNATIONAL BUSINESS MACHINES", "IBM"), ("ACCENTURE", "ACN"), ("DELL ", "DELL"), ("GENERAL ELECTRIC", "GE"), ("GE AVIATION", "GE"), ("HONEYWELL", "HON"),
          ("TEXTRON", "TXT"), ("BELL TEXTRON", "TXT"), ("PFIZER", "PFE"), ("MODERNA", "MRNA"), ("MERCK SHARP", "MRK"), ("MCKESSON", "MCK"), ("CARDINAL HEALTH", "CAH"),
          ("HUMANA", "HUM"), ("OPTUM", "UNH"), ("UNITEDHEALTH", "UNH"), ("OSHKOSH", "OSK"), ("CATERPILLAR", "CAT"), ("PARSONS ", "PSN"), ("AMENTUM", "AMTM"), ("VECTRUS", "VVX"),
          ("V2X", "VVX"), ("TETRA TECH", "TTEK"), ("GEO GROUP", "GEO"), ("CORECIVIC", "CXW"), ("AECOM", "ACM"), ("UNISYS", "UIS"), ("MAXIMUS", "MMS"), ("ICF ", "ICFI"),
          ("VIASAT", "VSAT"), ("IRIDIUM", "IRDM"), ("ROCKET LAB", "RKLB"), ("AEROVIRONMENT", "AVAV"), ("KRATOS", "KTOS"), ("MERCURY SYSTEMS", "MRCY"), ("LEONARDO DRS", "DRS"),
          ("CENTRUS", "LEU"), ("AMERICAN CENTRIFUGE", "LEU"), ("BWX", "BWXT"), ("GREAT LAKES DREDGE", "GLDD"), ("CDW ", "CDW"), ("VERIZON", "VZ"), ("AT&T", "T"), ("T-MOBILE", "TMUS"),
          ("FEDEX", "FDX"), ("FEDERAL EXPRESS", "FDX"), ("UNITED PARCEL", "UPS"), ("TYSON", "TSN"), ("VALERO", "VLO"), ("EXXON", "XOM"), ("GILEAD", "GILD"), ("EMERGENT BIO", "EBS")]


def ticker_of(name):
    n = " " + re.sub(r"[.,]", " ", name.upper()) + " "
    return next((t for k, t in LISTED if re.search(r"\b" + re.escape(k.strip()) + r"\b", n)), None)


def gov_data(now):
    end, start = now.date(), now.date() - timedelta(days=30)
    f = {"award_type_codes": ["A", "B", "C", "D"], "time_period": [{"start_date": str(start), "end_date": str(end), "date_type": "new_awards_only"}]}
    fields = ["Award ID", "Recipient Name", "Award Amount", "Awarding Agency", "Description", "Base Obligation Date", "generated_internal_id"]

    def page(n):
        return post("https://api.usaspending.gov/api/v2/search/spending_by_award/",
                    {"filters": f, "fields": fields, "sort": "Award Amount", "order": "desc", "limit": 100, "page": n})["results"]
    with ThreadPoolExecutor(3) as ex:
        rows = [r for p in ex.map(page, (1, 2, 3)) for r in p]
    seen, out = set(), []
    for r in rows:
        if r["generated_internal_id"] in seen or not r["Award Amount"]:
            continue
        seen.add(r["generated_internal_id"])
        out.append({"who": r["Recipient Name"] or "Not named", "amt": r["Award Amount"], "ag": r["Awarding Agency"] or "", "what": (r["Description"] or "").strip(),
                    "day": r["Base Obligation Date"] or "", "id": r["generated_internal_id"], "tk": ticker_of(r["Recipient Name"] or "")})
    return {"from": str(start), "to": str(end), "rows": out}


def gov_card(now):
    d, t = cached("gov", 11, lambda: gov_data(now), now)
    if not d or not d["rows"]:
        return P.card("Government money", '<div class="dim">Contract data is unavailable right now.</div>', "", "wide", "i-gov")

    def rows(rs):
        out = ""
        for r in rs[:10]:
            tk = f'<a class="itk" href="{P.esc(P.chart_url(r["tk"]))}">{r["tk"]} ›</a>' if r["tk"] else ""
            what = r["what"].capitalize()
            out += (f'<div class="ig"><b class="iga">{big(r["amt"])}</b><div><a href="https://www.usaspending.gov/award/{urllib.parse.quote(r["id"])}">{P.esc(r["who"].title())}</a> {tk}'
                    f'<div>{P.esc(what[:150] + ("…" if len(what) > 150 else ""))}</div><small>{P.esc(r["ag"])}{" · " + nice(r["day"]) if r["day"] else ""}</small></div></div>')
        return out or '<div class="dim">None in the 300 biggest new contracts.</div>'
    ag = {}
    for r in d["rows"]:
        ag[r["ag"]] = ag.get(r["ag"], 0) + r["amt"]
    top = sorted(ag.items(), key=lambda x: -x[1])[:8]
    bars = "".join(f'<div class="ibar"><span>{P.esc(a.replace("Department of", "Dept. of"))}</span><i><b style="width:{v / top[0][1] * 100:.0f}%"></b></i><em>{big(v)}</em></div>' for a, v in top)
    listed = [r for r in d["rows"] if r["tk"]]
    return P.card("Government money", f'<div class="ilead">Biggest new US contracts, <b>{nice(d["from"])} to {nice(d["to"])}</b></div>' +
                  switch([("Biggest", rows(d["rows"])), (f"Stock-market companies ({len(listed)})", rows(listed)), ("By department", bars)], "gov"),
                  "New federal contracts from USAspending.gov, from the 300 biggest. A tag like LMT means the winner matched a company on the stock market; "
                  "no tag means no match was found, not that it's private. Amounts are what's on the award so far. The military reports about 90 "
                  "days late, so recent defense contracts are missing.", "wide", "i-gov")


# ====================================================================== 5. BIG MONEY TRACKER

FUNDS = [("1067983", "Berkshire Hathaway", "Warren Buffett's company"), ("1350694", "Bridgewater", "founded by Ray Dalio"), ("1336528", "Pershing Square", "Bill Ackman"),
         ("1656456", "Appaloosa", "David Tepper"), ("1536411", "Duquesne", "Stanley Druckenmiller"), ("1040273", "Third Point", "Dan Loeb"),
         ("1167483", "Tiger Global", "Chase Coleman"), ("1029160", "Soros Fund", "founded by George Soros")]


def cot_data():
    def one(ds, code, longs, shorts):
        q = urllib.parse.urlencode({"cftc_contract_market_code": code, "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": 157,
                                    "$select": f"report_date_as_yyyy_mm_dd as d,open_interest_all as oi,{longs} as l,{shorts} as s"})
        r = jget(f"https://publicreporting.cftc.gov/resource/{ds}.json?{q}")
        return [(x["d"][:10], int(x["l"]) - int(x["s"]), int(x["oi"])) for x in reversed(r)]
    jobs = [("Nasdaq futures", "Hedge funds", "gpe5-46if", "209742", "lev_money_positions_long", "lev_money_positions_short"),
            ("Nasdaq futures", "Big asset managers", "gpe5-46if", "209742", "asset_mgr_positions_long", "asset_mgr_positions_short"),
            ("Gold futures", "Hedge funds and money managers", "72hh-3qpy", "088691", "m_money_positions_long_all", "m_money_positions_short_all")]
    with ThreadPoolExecutor(3) as ex:
        got = list(ex.map(lambda j: one(*j[2:]), jobs))
    return [{"m": j[0], "w": j[1], "h": g} for j, g in zip(jobs, got) if len(g) > 50]


def fund_data():
    def one(f):
        cik, name, who = f
        try:
            r = jget(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")["filings"]["recent"]
            fl = [(a.replace("-", ""), d, q) for a, d, q, form in zip(r["accessionNumber"], r["filingDate"], r["reportDate"], r["form"]) if form == "13F-HR"][:2]
            hold = []
            for acc, _, _ in fl:
                m = {}
                for x in jget(f"https://13f.info/data/13f/{acc}")["data"]:
                    kind = next((str(z).lower() for z in x[7:] if str(z).lower() in ("put", "call")), "")
                    k = f'{x[3]}|{kind}'
                    o = m.setdefault(k, {"t": x[0] or "", "n": x[1], "o": kind, "v": 0, "s": 0})
                    o["v"] += (x[4] or 0) * 1000
                    o["s"] += x[6] or 0
                hold.append(m)
            new, old = hold[0], hold[1] if len(hold) > 1 else {}
            tot = sum(o["v"] for o in new.values()) or 1
            top = [dict(o, p=o["v"] / tot * 100) for o in sorted(new.values(), key=lambda o: -o["v"])[:6]]
            ch = []
            for k in set(new) | set(old):
                a, b = new.get(k), old.get(k)
                if a and b and b["s"]:
                    delta = a["s"] / b["s"] - 1
                    if abs(delta) >= .1:
                        ch.append(dict(a, c=delta, w=a["v"] * delta / (1 + delta) if delta > -1 else -b["v"], k="more" if delta > 0 else "less"))
                elif a and old:
                    ch.append(dict(a, c=None, w=a["v"], k="new"))
                elif b:
                    ch.append(dict(b, c=None, w=-b["v"], k="sold"))
            ch.sort(key=lambda x: -abs(x["w"]))
            return {"n": name, "who": who, "filed": fl[0][1], "q": fl[0][2], "tot": tot, "cnt": len(new), "top": top, "ch": ch[:8],
                    "buys": [x["t"] for x in ch if x["w"] > 0 and not x["o"] and x["t"]], "sells": [x["t"] for x in ch if x["w"] < 0 and not x["o"] and x["t"]]}
        except Exception as e:
            print("fund", name, type(e).__name__, str(e)[:80])
            return None
    with ThreadPoolExecutor(4) as ex:
        got = [x for x in ex.map(one, FUNDS) if x]
    if len(got) < 3:
        raise ValueError("fund filings incomplete")
    return got


def line(vals, W=360, H=70):
    lo, hi = min(vals + [0]), max(vals + [0])
    y = lambda v: 4 + (hi - v) / ((hi - lo) or 1) * (H - 8)
    pts = " ".join(f"{i * W / (len(vals) - 1):.1f},{y(v):.1f}" for i, v in enumerate(vals))
    return (f'<svg viewBox="0 0 {W} {H}"><line x1="0" x2="{W}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="rgba(255,255,255,.3)" stroke-dasharray="3 3"/>'
            f'<polyline points="{pts}" fill="none" stroke="#f9b862" stroke-width="1.8"/></svg>')


def fund_perf(funds, today):
    """Each fund's biggest new or added stocks: the move since the filing came out, against the S&P 500."""
    buys = {f["n"]: [c for c in f["ch"] if c["w"] > 0 and c["t"] and not c["o"]] for f in funds if (today - datetime.strptime(f["q"], "%Y-%m-%d").date()).days <= 200}
    h = histories(["SPY"] + sorted({c["t"].replace(".", "-") for b in buys.values() for c in b}), (today - timedelta(days=240)).strftime("%Y-%m-%d"))
    spy = h.get("SPY") or {}

    def move(H, day):      # from the last close on or before that day
        ds = sorted(H)
        a = [d for d in ds if d <= day]
        return (H[ds[-1]][1] / H[a[-1]][1] - 1) * 100 if a else None
    out = []
    for f in funds:
        rows = []
        for c in buys.get(f["n"], []):
            H = h.get(c["t"].replace(".", "-")) or {}
            q, s = move(H, f["q"]), move(H, f["filed"])
            if q is not None and s is not None:
                rows.append({"t": c["t"], "k": c["k"], "q": q, "s": s})
        if rows and spy:
            out.append({"n": f["n"], "filed": f["filed"], "q": f["q"], "rows": rows, "spy": move(spy, f["filed"]), "avg": mean(r["s"] for r in rows)})
    if not out:
        raise ValueError("no fund prices")
    return sorted(out, key=lambda x: x["spy"] - x["avg"])


def money_card(now):
    cot, _ = cached("cot", 11, cot_data, now)
    funds, _ = cached("funds", 23, fund_data, now)
    fut = ""
    for c in cot or []:
        v = [x[1] for x in c["h"]]
        cur, prev = v[-1], v[-2]
        rank = mean(x <= cur for x in v) * 100
        tone = ("more bullish than usual" if rank >= 80 else "more bearish than usual" if rank <= 20 else "in the middle of its usual range")
        fut += (f'<div class="isub"><h3>{c["m"]}: {c["w"].lower()}</h3><div class="ibig"><b>{abs(cur):,}</b> contracts net {"long (betting up)" if cur >= 0 else "short (betting down)"}</div>'
                f'<div class="dim">{cur - prev:+,} in a week. {tone.capitalize()}: higher than {rank:.0f}% of weeks in 3 years. As of {nice(c["h"][-1][0])}.</div>{line(v)}</div>')
    fut = (f'<div class="itwo">{fut}</div><div class="fine">Dashed line = zero. Many funds short Nasdaq futures only to protect stocks they own, so net short isn\'t always a bet on a fall.</div>'
           if fut else '<div class="dim">Futures positions are unavailable right now.</div>')
    word = {"new": "New", "sold": "Sold all", "more": "Added", "less": "Cut"}
    fh = agree = ""
    old = lambda f: (now.date() - datetime.strptime(f["q"], "%Y-%m-%d").date()).days > 200   # no recent filing under this name
    if funds:
        def tally(k):
            n = {}
            for f in funds:
                if old(f):
                    continue
                for x in set(f[k]):
                    n[x] = n.get(x, 0) + 1
            return [x for x in sorted(n.items(), key=lambda x: (-x[1], x[0])) if x[1] >= 2][:10]
        chips = lambda xs: "".join(f'<a class="itk" href="{P.esc(P.chart_url(a))}">{P.esc(a)} · {n} funds</a>' for a, n in xs) or '<span class="dim">No overlap.</span>'
        agree = f'<h3 class="ih">Bought by the most funds</h3><div class="ichips">{chips(tally("buys"))}</div><h3 class="ih">Cut by the most funds</h3><div class="ichips">{chips(tally("sells"))}</div>'
        for f in funds:
            opt = lambda o: f' <i class="dim">({o["o"]} options)</i>' if o["o"] else ""
            top = "".join(f'<div class="ibar"><span>{P.esc(o["t"] or o["n"].title())}{opt(o)}</span><i><b style="width:{o["p"] / f["top"][0]["p"] * 100:.0f}%"></b></i><em>{o["p"]:.0f}%</em></div>' for o in f["top"])
            ch = "".join(f'<div class="ich"><b class="{"up" if c["w"] > 0 else "down"}">{word[c["k"]]}</b> {P.esc(c["t"] or c["n"].title())}{opt(c)}'
                         f'<span>{format(c["c"] * 100, "+,.0f") + "% shares" if c["c"] is not None else big(c["v"])}</span></div>' for c in f["ch"])
            fh += (f'<details class="hot"><summary>{P.esc(f["n"])} <i class="dim">{P.esc(f["who"])}</i><span class="n">{big(f["tot"])}</span></summary>'
                   f'<div class="fine">What it held on {nice(f["q"], True)}, filed {nice(f["filed"])}. {f["cnt"]} positions.{" <b>This is old: no newer filing under this name, so it is left out of Where funds agree.</b>" if old(f) else ""}</div>'
                   f'<div class="itwo"><div class="isub"><h3>Biggest holdings</h3>{top}</div><div class="isub"><h3>Biggest changes</h3>{ch or "<div class=dim>No big changes.</div>"}</div></div></details>')
    fh = fh or '<div class="dim">Fund filings are unavailable right now.</div>'
    perf = cached("fundperf", 11, lambda: fund_perf(funds, now.date()), now)[0] if funds else None
    since = '<div class="dim">Prices for these are unavailable right now.</div>'
    if perf:
        won = sum(x["avg"] > x["spy"] for x in perf)
        since = f'<div class="ilead">If you had copied their biggest buys the day the filing came out, <b>{won} of {len(perf)}</b> funds would be ahead of the S&P 500 so far.</div>'
        for x in perf:
            rows = "".join(f'<tr><td><a class="itk" href="{P.esc(P.chart_url(r["t"]))}">{P.esc(r["t"])}</a> <i class="dim">{word[r["k"]].lower()}</i></td><td class="{cls(r["q"])}">{r["q"]:+.1f}%</td>'
                           f'<td class="{cls(r["s"])}">{r["s"]:+.1f}%</td></tr>' for r in x["rows"])
            since += (f'<details class="hot"><summary>{P.esc(x["n"])}<span class="n"><span class="{cls(x["avg"])}">{x["avg"]:+.1f}%</span> vs S&P {x["spy"]:+.1f}%</span></summary>'
                      f'<table class="tbl"><tr><th>Bought</th><th>Since {nice(x["q"])}</th><th>Since filed {nice(x["filed"])}</th></tr>{rows}</table></details>')
        since += '<div class="fine">Only the buys among each fund\'s 8 biggest changes, weighted equally, without options. A few weeks or months says little about skill, and the fund may have sold since.</div>'
    return P.card("Big money tracker", switch([("Futures bets", fut), ("Fund by fund", fh), ("Did their buys work?", since), ("Where funds agree", agree or fh)], "money"),
                  "Futures positions come from the CFTC every Friday and show Tuesday's numbers. Fund holdings come from 13F filings, due 45 days after each quarter, so "
                  "they can be months old and leave out short bets, cash and most foreign stocks. Stock splits can look like buying. For the big picture, not for timing trades.",
                  "wide", "i-money")


# ====================================================================== 6. ECONOMY X-RAY

FISCAL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"


def econ_data(now):
    def bls():
        r = post("https://api.bls.gov/publicAPI/v1/timeseries/data/", {"seriesid": ["LNS14000000", "CUSR0000SA0", "CUSR0000SA0L1E", "CES0000000001", "CES0500000003"],
                                                                       "startyear": str(now.year - 2), "endyear": str(now.year)})
        if r["status"] != "REQUEST_SUCCEEDED":
            raise ValueError("BLS: " + str(r.get("message"))[:80])
        out = {}
        for s in r["Results"]["series"]:
            m = {}
            for x in s["data"]:
                try:
                    m[f'{x["year"]}-{x["period"][1:]}'] = float(x["value"].replace(",", ""))
                except ValueError:
                    pass     # a month that was never collected
            out[s["seriesID"]] = dict(sorted(m.items()))
        return out

    def debt():
        since = now.date() - timedelta(days=430)
        r = jget(FISCAL + f"v2/accounting/od/debt_to_penny?fields=record_date,tot_pub_debt_out_amt&filter=record_date:gte:{since}&sort=record_date&page[size]=400")
        return [(x["record_date"], float(x["tot_pub_debt_out_amt"])) for x in r["data"]]

    def tga():
        since = now.date() - timedelta(days=130)
        r = jget(FISCAL + "v1/accounting/dts/operating_cash_balance?fields=record_date,account_type,open_today_bal&filter=record_date:gte:"
                 f"{since},account_type:eq:{urllib.parse.quote('Treasury General Account (TGA) Opening Balance')}&sort=record_date&page[size]=200")
        return [(x["record_date"], float(x["open_today_bal"]) * 1e6) for x in r["data"] if x["open_today_bal"] != "null"]

    def rrp():
        r = jget(f"https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate={now.date() - timedelta(days=130)}")
        m = {}
        for x in r["repo"]["operations"]:
            m[x["operationDate"]] = m.get(x["operationDate"], 0) + float(x.get("totalAmtAccepted") or 0)
        return sorted(m.items())

    def soma():
        return [(x["asOfDate"], float(x["total"])) for x in jget("https://markets.newyorkfed.org/api/soma/summary.json")["soma"]["summary"][-60:]]

    def mort():
        out = []
        for row in P.get("https://www.freddiemac.com/pmms/docs/PMMS_history.csv", 20).decode("utf-8", "replace").splitlines()[1:]:
            c = row.split(",")
            try:
                out.append((datetime.strptime(c[0], "%m/%d/%Y").strftime("%Y-%m-%d"), float(c[1])))
            except Exception:
                pass
        return out[-60:]

    def curve():
        h = histories(["^TNX", "^IRX"], str(now.date() - timedelta(days=120)))
        ds = sorted(set(h["^TNX"]) & set(h["^IRX"]))
        return [(d, h["^TNX"][d][1] - h["^IRX"][d][1]) for d in ds]
    jobs = {"bls": bls, "debt": debt, "tga": tga, "rrp": rrp, "soma": soma, "mort": mort, "curve": curve}
    old = (P.load_state("ins-econ", {}) or {}).get("d") or {}

    def run(k):
        try:
            return k, jobs[k]() or old.get(k)
        except Exception as e:
            print("econ", k, type(e).__name__, str(e)[:100])
            return k, old.get(k)
    with ThreadPoolExecutor(7) as ex:
        d = {k: v for k, v in ex.map(run, jobs) if v}
    if len(d) < 3:
        raise ValueError("too few economy sources")
    return d


def at(series, day):
    """Last value on or before a day."""
    v = [x for x in series if x[0] <= day]
    return v[-1][1] if v else series[0][1]


def econ_rows(d, now):
    """(title, value, light 0-2, when, change since the month before, what it means, how the light is set)"""
    out = []
    lt = lambda bad, warn: 2 if bad else 1 if warn else 0
    mon = lambda k: f'{datetime.strptime(k, "%Y-%m"):%b %Y}'

    def yoy(m, k):
        p = f"{int(k[:4]) - 1}{k[4:]}"
        return (m[k] / m[p] - 1) * 100 if p in m else None
    b = d.get("bls") or {}
    un = b.get("LNS14000000")
    if un and len(un) >= 15:
        k, v = list(un), list(un.values())
        avg3 = [mean(v[i - 2:i + 1]) for i in range(2, len(v))]
        rise = avg3[-1] - min(avg3[-13:-1])
        out.append(("Unemployment", f"{v[-1]:.1f}%", lt(rise >= .5, rise >= .3), mon(k[-1]), f"{v[-1] - v[-2]:+.1f} pts",
                    f"Its 3-month average is {max(rise, 0):.1f} points above the low of the past year. A rise of half a point has usually meant a recession.", "amber at 0.3, red at 0.5"))
    pay = b.get("CES0000000001")
    if pay and len(pay) >= 5:
        k, v = list(pay), list(pay.values())
        a = (v[-1] - v[-4]) / 3
        out.append(("New jobs", f"{(v[-1] - v[-2]):+,.0f}K", lt(a < 0, a < 75), mon(k[-1]), f"{(v[-1] - v[-2]) - (v[-2] - v[-3]):+,.0f}K",
                    f"The 3-month average is {a:+,.0f}K jobs a month.", "amber under 75K, red under 0"))
    infl = None
    for sid, name in (("CUSR0000SA0", "Inflation"), ("CUSR0000SA0L1E", "Inflation without food and energy")):
        m = b.get(sid)
        ks = [k for k in (m or {}) if yoy(m, k) is not None]
        if len(ks) >= 2:
            y, py = yoy(m, ks[-1]), yoy(m, ks[-2])
            infl = (ks[-1], y) if sid == "CUSR0000SA0" else infl
            out.append((name, f"{y:.1f}%", lt(y > 3.5, y > 2.5), mon(ks[-1]), f"{y - py:+.1f} pts", "Prices compared with a year ago. The Fed aims for about 2%.", "amber over 2.5%, red over 3.5%"))
    w = b.get("CES0500000003")
    ks = [k for k in (w or {}) if yoy(w, k) is not None]
    if ks and infl:
        same = infl[0] if infl[0] in ks else ks[-1]
        real = yoy(w, same) - infl[1]
        prev = [k for k in ks if k < same]
        out.append(("Pay compared with prices", f"{real:+.1f}%", lt(real < 0, real < .5), mon(same), f"{yoy(w, same) - yoy(w, prev[-1]):+.1f} pts pay growth" if prev else "",
                    f"Hourly pay is up {yoy(w, same):.1f}% in a year and prices {infl[1]:.1f}%. " + ("Paychecks are buying more." if real > 0 else "Paychecks are buying less."), "amber under +0.5, red under 0"))
    today = str(now.date())
    back = lambda n: str(now.date() - timedelta(days=n))
    m = d.get("mort")
    if m:
        y = m[-1][1] - at(m, back(365))
        out.append(("30-year mortgage", f"{m[-1][1]:.2f}%", lt(y >= .5, y > -.1), nice(m[-1][0]), f"{m[-1][1] - at(m, back(30)):+.2f} pts",
                    f"{abs(y):.2f} points {'higher' if y > 0 else 'lower'} than a year ago. Lower rates help people buy homes.", "green when falling over a year, red if up 0.5"))
    db = d.get("debt")
    if db:
        y = (db[-1][1] / at(db, back(365)) - 1) * 100
        out.append(("US government debt", f"${db[-1][1] / 1e12:.2f}T", lt(y > 7, y > 4), nice(db[-1][0]), f"{(db[-1][1] - at(db, back(30))) / 1e9:+,.0f}B",
                    f"Up {y:.1f}% in a year.", "amber over 4% a year, red over 7%"))
    if all(d.get(k) for k in ("soma", "tga", "rrp")):
        liq = lambda day: at(d["soma"], day) - at(d["tga"], day) - at(d["rrp"], day)
        cur, q, mo = liq(today), liq(back(91)), liq(back(30))
        c = (cur / q - 1) * 100
        out.append(("Cash in the system", f"${cur / 1e12:.2f}T", lt(c < -2, c < 0), nice(d["tga"][-1][0]), f"{(cur - mo) / 1e9:+,.0f}B",
                    f"{c:+.1f}% in 3 months. The Fed's bonds minus cash parked at the Treasury and the Fed. More cash has often helped stocks.", "amber if falling over 3 months, red if down 2%"))
    cv = d.get("curve")
    if cv:
        v = cv[-1][1]
        out.append(("Yield curve", f"{v:+.2f} pts", lt(v < 0, v < .5), nice(cv[-1][0]), f"{v - at(cv, back(30)):+.2f} pts",
                    "10-year minus 3-month interest rate. Below zero has often come before recessions.", "amber under 0.5, red under 0"))
    return out


def econ_card(now):
    d, t = cached("econ", 11, lambda: econ_data(now), now)
    rows = econ_rows(d, now) if d else []
    if not rows:
        return P.card("Economy X-ray", '<div class="dim">Economy data is unavailable right now.</div>', "", "wide", "i-econ")
    col, word = ("#4ade80", "#f9b862", "#f87171"), ("Healthy", "Watch", "Trouble")
    n = [sum(r[2] == i for r in rows) for i in range(3)]
    tiles = "".join(f'<div class="ie"><div class="iet"><i style="background:{col[l]}"></i>{P.esc(name)}<em style="color:{col[l]}">{word[l]}</em></div>'
                    f'<div class="iev">{P.esc(v)}</div><small>{P.esc(when)}{" · " + P.esc(ch) + " since the month before" if ch else ""}</small><p>{P.esc(why)}</p>'
                    f'<small>Light: {P.esc(rule)}</small></div>' for name, v, l, when, ch, why, rule in rows)
    return P.card("Economy X-ray", f'<div class="ilead">{" · ".join(f"<b>{n[i]}</b> {word[i].lower()}" for i in range(3))}</div><div class="ieg">{tiles}</div>',
                  "Official numbers from the Bureau of Labor Statistics, US Treasury, New York Fed and Freddie Mac. The lights use simple fixed cut-offs "
                  "(shown on each tile) that I picked as rules of thumb, not official warnings.", "wide", "i-econ")


CSS = """
.dash { grid-template-columns: minmax(0, 1fr); } .dash > .card { min-width: 0; scroll-margin-top: 58px; }
.ilead { font-size: 13.5px; margin-bottom: 10px; } .ih { font-size: 13px; margin: 14px 0 6px; } .hscroll { overflow-x: auto; }
.itwo { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(270px, 100%), 1fr)); gap: 10px; margin-top: 10px; }
.isub { background: rgba(0,0,0,.22); border: 1px solid rgba(255,255,255,.07); border-radius: 12px; padding: 11px 13px; min-width: 0; } .isub h3 { margin: 0 0 4px; font-size: 13px; }
.isub svg, .irip svg { display: block; width: 100%; height: auto; margin-top: 6px; } .irip { max-width: 520px; margin: 0 auto; }
.ibig { font-size: 15px; } .isub .dim { font-size: 12px; } .iwarn { margin: 12px 0 8px; padding: 10px 12px; border-radius: 12px; border: 1px solid rgba(249,184,98,.4); background: rgba(249,184,98,.1); font-size: 12.5px; }
table.tbl { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }
table.tbl th, table.tbl td { padding: 6px; text-align: right; border-bottom: 1px solid rgba(255,255,255,.07); white-space: nowrap; }
table.tbl th:first-child, table.tbl td:first-child { text-align: left; } table.tbl i, .hot i.dim, .ibar i.dim, .ich i.dim { font-style: normal; }
.iw { display: grid; grid-template-columns: 1fr 62px 74px; gap: 10px; align-items: center; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,.08); }
.iwt { min-width: 0; } .iwt a { color: #fff; font-weight: 650; font-size: 13.5px; text-decoration: none; } .iwt span { display: block; font-size: 12px; color: rgba(255,255,255,.65); }
.iwt a.iwn { color: #f9b862; font-size: 11.5px; font-weight: 600; } .ibars { display: flex; align-items: flex-end; gap: 2px; height: 22px; } .ibars i { flex: 1; background: rgba(255,255,255,.35); border-radius: 1px; }
.ibars i:last-child { background: #f9b862; } .iwx { text-align: right; } .iwx small { display: block; font-size: 11px; color: rgba(255,255,255,.6); }
.ig { display: grid; grid-template-columns: 62px 1fr; gap: 10px; padding: 9px 0; border-bottom: 1px solid rgba(255,255,255,.08); font-size: 12.5px; } .ig a { color: #fff; font-weight: 650; text-decoration: none; }
.iga { font-size: 15px; color: #f9b862; } .ig small { color: rgba(255,255,255,.6); } .ig > div { min-width: 0; overflow-wrap: anywhere; }
a.itk { display: inline-block; color: #f9b862; font-size: 11.5px; font-weight: 700; text-decoration: none; padding: 2px 8px; border-radius: 999px; border: 1px solid rgba(249,184,98,.45); }
.ichips { display: flex; flex-wrap: wrap; gap: 6px; }
.ibar { display: grid; grid-template-columns: minmax(90px, 38%) 1fr 54px; gap: 8px; align-items: center; font-size: 12px; padding: 4px 0; }
.ibar i:not(.dim) { height: 8px; border-radius: 9px; background: rgba(255,255,255,.1); overflow: hidden; } .ibar i b { display: block; height: 100%; background: #f9b862; } .ibar em { font-style: normal; text-align: right; font-weight: 650; }
.iev2 small { display: block; font-size: 11px; font-weight: 400; color: rgba(255,255,255,.65); } a.iwn { color: #f9b862; text-decoration: none; font-weight: 600; }
@media (max-width: 480px) { table.iev2 th, table.iev2 td, table.iev3 th, table.iev3 td { padding: 6px 2px; font-size: 11.5px; } .iev2 small { font-size: 10.5px; } .iev3 td i { display: block; } }
.iins .ich { display: flex; flex-wrap: wrap; gap: 2px 8px; align-items: baseline; } .iins .ich span { float: none; margin-left: auto; } .iins .ich i { font-style: normal; font-size: 11.5px; }
.ich { font-size: 12.5px; padding: 4px 0; } .ich span { float: right; color: rgba(255,255,255,.7); }
.iupc { max-width: 760px; margin: 0 auto 6px; } .iupc svg { display: block; width: 100%; height: auto; }
.upn { font-weight: 500; font-size: 12px; color: rgba(255,255,255,.7); } .upp { font: 650 22px -apple-system, sans-serif; margin: 4px 0 6px; }
.upm { display: flex; gap: 6px; margin-bottom: 6px; } .upm span { flex: 1; background: rgba(255,255,255,.07); border-radius: 9px; padding: 5px 7px; } .upm small { display: block; font-size: 10.5px; color: rgba(255,255,255,.65); }
.upm b.up { color: #4ade80; } .upm b.down { color: #f87171; } .upm b { font-size: 12.5px; }
.upf { display: flex; justify-content: space-between; gap: 10px; font-size: 12px; padding: 3.5px 0; } .upf span { color: rgba(255,255,255,.65); } .upf b { text-align: right; font-weight: 600; }
.pin:focus-visible { outline: 2px solid #fff; border-radius: 50%; }
.iu { display: grid; grid-template-columns: 22px 1fr auto 44px; gap: 8px; align-items: center; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,.08); color: inherit; text-decoration: none; font-size: 13px; }
.iu small { display: block; font-size: 11.5px; color: rgba(255,255,255,.65); } .iu small.up { color: #4ade80; } .iu small.down { color: #f87171; } .iun { color: #f9b862; } .iut { min-width: 0; }
.iup, .ius { text-align: right; font-variant-numeric: tabular-nums; } .ius b { font-size: 16px; color: #f9b862; }
#i-like .kgrid { grid-template-columns: repeat(auto-fill, minmax(128px, 1fr)); }
.ieg { display: grid; grid-template-columns: repeat(auto-fill, minmax(235px, 1fr)); gap: 8px; } .ie { background: rgba(0,0,0,.22); border: 1px solid rgba(255,255,255,.07); border-radius: 12px; padding: 11px 13px; }
.iet { display: flex; align-items: center; gap: 7px; font-size: 13px; font-weight: 650; } .iet i { width: 10px; height: 10px; border-radius: 50%; flex: none; } .iet em { margin-left: auto; font-style: normal; font-size: 11.5px; }
.iev { font: 650 22px -apple-system, sans-serif; margin-top: 3px; } .ie small { font-size: 11px; color: rgba(255,255,255,.6); } .ie p { margin: 5px 0; font-size: 12.5px; }
"""


def build(panels):
    global P
    P = panels
    now = datetime.now(P.NY)
    import jumps
    import labpages
    cards = [("i-jumps", "What just happened?", lambda t: jumps.card(t, sys.modules[__name__])), ("i-next", "Next up", next_card), ("i-like", "Days like today", like_card), ("i-ripple", "Ripple map", ripple_card), ("i-insider", "Insider buying", insider_card), ("i-wiki", "Attention", attention_card),
             ("i-gov", "Government money", gov_card), ("i-money", "Big money", money_card), ("i-econ", "Economy", econ_card), ("i-grades", "App grades", lambda t: labpages.grades(P))]

    def run(c):
        try:
            return c[2](now).replace('<div class="chead">', labpages.tag(P, c[0]) + '<div class="chead">', 1)
        except Exception as e:
            print("insights card", c[1], type(e).__name__, str(e)[:160])
            return P.card(c[1], '<div class="dim">This card could not be built right now.</div>', "", "wide", c[0])
    with ThreadPoolExecutor(8) as ex:
        body = "".join(ex.map(run, cards))
    chips = "".join(f'<a href="#{i}" target="_self">{P.esc(n)}</a>' for i, n, _ in cards)
    (P.OUT / "insights.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{P.BRIEF_CSS}{P.EXTRA_CSS}{P.LOOK_CSS}{CSS}</style></head><body>
<header><div><div class="kicker">INSIGHTS</div><h1>The bigger picture</h1></div><div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<nav class="chips">{chips}</nav>
<div class="dash">{body}</div>
<footer>Free public data, no AI. For background only, not financial advice.</footer>
{P.SWITCH_JS}{P.POP_JS}{HOVER_JS}</body></html>""")
