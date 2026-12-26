"""
earnings.py - the Earnings page of My OS: a calendar of who reports each day, with expected and past results.

SAME FILE in my-os/panels/ and ai-trading-agent/myos-web/ (keep them identical).
Free data only, no keys, no AI: Nasdaq's public calendar (every company, every day) and Yahoo Finance
(expected EPS and revenue, the last four quarters, prices).
"""
import json
import os
import re
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timedelta

P = None                 # the panels module, set by build()
WEEKS_BACK, WEEKS_AHEAD = 1, 7
BIG_CAP, DETAIL_CAP = 1e10, 3e8      # "Big names" size; the smallest company we fetch past results for
BUDGET = 25              # most seconds one build spends on company details (the rest come next build)
HOLIDAYS = {"2026-12-24": "Market closes at 1 PM", "2026-12-25": "Christmas · market closed", "2027-01-01": "New Year's Day · market closed",
            "2027-01-18": "MLK Day · market closed", "2027-02-15": "Presidents' Day · market closed", "2027-03-26": "Good Friday · market closed",
            "2027-05-31": "Memorial Day · market closed", "2027-06-18": "Juneteenth · market closed", "2027-07-05": "Independence Day · market closed",
            "2027-09-06": "Labor Day · market closed", "2027-11-25": "Thanksgiving · market closed", "2027-11-26": "Market closes at 1 PM",
            "2027-12-24": "Christmas · market closed"}


MINE = Path.home() / "Library/Application Support/MyOS/holdings.json"      # the stocks you hold: private, on this Mac only


def mine():
    """{"t": ms, "list": [[ticker, shares]]} on the Mac app, None everywhere else (the phone page is public)."""
    if os.environ.get("GITHUB_ACTIONS") or Path(P.__file__).resolve().parent.parent.name != "my-os":
        return None
    try:
        d = json.loads(MINE.read_text())
        return {"t": d.get("t", 0), "list": [[str(a).upper(), float(b)] for a, b in d["list"] if re.fullmatch(r"[A-Za-z0-9.\-]{1,12}", str(a))]}
    except (OSError, ValueError, KeyError, TypeError):
        return {"t": 0, "list": []}


def holdings_alert(panels):
    """Mac notifications for stocks you hold: the day before a report, that day, and when the result is out. Called on every
    Mac build; it refreshes the calendar itself every 3 hours (hourly while a result is due)."""
    global P
    P = panels
    m = mine()
    if not m or not m["list"]:
        return
    now = datetime.now(P.NY)
    st, ev = P.load_state("earn-days", None), P.load_state("hold-events", None) or {"events": []}
    due = any(e["d"] <= f"{now:%Y-%m-%d}" and e["got"] is None for e in ev["events"])
    if not st or (now - datetime.fromisoformat(st["t"])).total_seconds() > (3600 if due else 3 * 3600) or ev.get("t0") != m["t"]:
        build(panels)
        ev = P.load_state("hold-events", None) or {"events": []}
    sent, eps = (P.load_state("hold-sent", None) or {"sent": []})["sent"], lambda v: f'{"-" if v < 0 else ""}${abs(v):.2f}'
    for e in ev["events"]:
        gap = (datetime.strptime(e["d"], "%Y-%m-%d").date() - now.date()).days
        when = {"b": " before the open", "a": " after the close"}.get(e["w"], "")
        est = f' Expected EPS {eps(e["est"])}.' if e["est"] is not None else ""
        if e["got"] is not None:
            d = e["got"] - e["est"] if e["est"] is not None else 0
            kind, text = "out", f'{e["s"]} reported EPS {eps(e["got"])}' + ("." if e["est"] is None else f', expected {eps(e["est"])}: ' + ("beat." if d > .005 else "missed." if d < -.005 else "in line."))
        elif gap in (0, 1) and now.hour >= 7:
            kind, text = f"d{gap}", f'{e["s"]} reports {"today" if gap == 0 else "tomorrow"}{when}.{est}'
        else:
            continue
        k = f'{e["s"]}:{e["d"]}:{kind}'
        if k not in sent:
            sent.append(k)
            P.save_state("hold-sent", {"sent": sent[-200:]})
            subprocess.run(["osascript", "-e", f'display notification "{text}" with title "Earnings: a stock you hold" sound name "Glass"'], timeout=10, check=False, capture_output=True)


def money_num(t):
    """'$5.92' -> 5.92, '($0.41)' -> -0.41, '' or 'N/A' -> None."""
    m = re.search(r"[\d,]*\.?\d+", t or "")
    if not m:
        return None
    v = float(m.group(0).replace(",", ""))
    return -v if "(" in t or "-" in t else v


def nasdaq_day(d):
    """Every company Nasdaq lists for one day, biggest first: [sym, name, size, when, quarter end, EPS forecast, analysts, EPS a year ago, actual EPS]."""
    h = dict(P.UA, **{"Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9"})
    r = urllib.request.Request("https://api.nasdaq.com/api/calendar/earnings?date=" + d, headers=h)
    data = json.loads(urllib.request.urlopen(r, timeout=15, context=P.SSL).read())["data"] or {}
    out = []
    for x in data.get("rows") or []:
        when = {"time-pre-market": "b", "time-after-hours": "a"}.get(x.get("time"), "")
        out.append([x["symbol"].strip().replace("/", "-").replace(".", "-"), x["name"].strip(), money_num(x.get("marketCap")) or 0, when, x.get("fiscalQuarterEnding") or "",
                    money_num(x.get("epsForecast")), int(money_num(x.get("noOfEsts")) or 0), money_num(x.get("lastYearEPS")), money_num(x.get("eps"))])
    return sorted(out, key=lambda r: -r[2])


def calendar(now, days):
    """The days we show. Days near today are re-read every build, the others every 8 hours; a failed day keeps its old copy."""
    old = P.load_state("earn-cal", None) or {"days": {}}
    have = old["days"]

    def one(d):
        k = have.get(d)
        gap = abs((datetime.strptime(d, "%Y-%m-%d").date() - now.date()).days)
        try:
            if k and gap > 2 and (now - datetime.fromisoformat(k["t"])).total_seconds() < 8 * 3600:
                return d, k
        except Exception:
            pass
        try:
            return d, {"t": now.isoformat(), "r": nasdaq_day(d)}
        except Exception as e:
            print("earnings", d, type(e).__name__)
            return d, k
    with ThreadPoolExecutor(5) as ex:
        got = {d: k for d, k in ex.map(one, days) if k}
    if not got:
        raise ValueError("no earnings calendar")
    P.save_state("earn-cal", {"days": got})
    return {d: [list(r) for r in k["r"]] for d, k in got.items()}


def yahoo():
    """yfinance's signed-in-free session (it handles Yahoo's cookie). None if it isn't available."""
    try:
        from yfinance.data import YfData
        return YfData()
    except Exception as e:
        print("earnings: no yfinance", type(e).__name__)
        return None


def quotes(yd, syms):
    """Price, day change and Yahoo's report date for many companies at once: {sym: [price, change %, next, last, next is a guess]}."""
    def one(part):
        try:
            r = yd.get_raw_json("https://query1.finance.yahoo.com/v7/finance/quote", params={"symbols": ",".join(part), "formatted": "false"})
            return r["quoteResponse"]["result"]
        except Exception as e:
            print("earnings quotes", type(e).__name__)
            return []
    parts = [syms[i:i + 100] for i in range(0, len(syms), 100)]
    if not parts:
        return {}
    first = one(parts[0])          # the first call sets the cookie, then the rest can share it
    with ThreadPoolExecutor(4) as ex:
        rows = first + [x for r in ex.map(one, parts[1:]) for x in r]
    return {x["symbol"]: [x.get("regularMarketPrice"), x.get("regularMarketChangePercent"), x.get("earningsTimestampStart"), x.get("earningsTimestamp"),
                          bool(x.get("isEarningsDateEstimate"))] for x in rows}


def raw(x):
    return x.get("raw") if isinstance(x, dict) else x


def company(yd, sym):
    """Expected EPS and revenue for the next two quarters, and the last four quarters of results."""
    r = yd.get_raw_json("https://query2.finance.yahoo.com/v10/finance/quoteSummary/" + sym, params={"modules": "earningsTrend,earnings", "formatted": "false"})
    r = r["quoteSummary"]["result"][0]
    nxt = []
    for t in (r.get("earningsTrend") or {}).get("trend", []):
        if t.get("period") not in ("0q", "+1q"):
            continue
        e, v = t.get("earningsEstimate") or {}, t.get("revenueEstimate") or {}
        ne, nr = raw(e.get("numberOfAnalysts")) or 0, raw(v.get("numberOfAnalysts")) or 0
        nxt.append({"end": t.get("endDate"), "e": raw(e.get("avg")) if ne else None, "lo": raw(e.get("low")), "hi": raw(e.get("high")), "ya": raw(e.get("yearAgoEps")), "n": ne,
                    "r": raw(v.get("avg")) if nr else None, "rlo": raw(v.get("low")), "rhi": raw(v.get("high")), "rya": raw(v.get("yearAgoRevenue")), "rn": nr,
                    "c": v.get("revenueCurrency") or "USD", "ec": e.get("earningsCurrency") or "USD"})
    er = r.get("earnings") or {}
    rev = {q["date"]: raw(q.get("revenue")) for q in (er.get("financialsChart") or {}).get("quarterly", [])}
    past = []
    for q in (er.get("earningsChart") or {}).get("quarterly", []):
        at = lambda k: datetime.fromtimestamp(raw(q[k]), P.NY) if raw(q.get(k)) else None
        rep, end = at("reportedDate"), datetime.fromtimestamp(raw(q["periodEndDate"]), P.UTC) if raw(q.get("periodEndDate")) else None
        past.append({"q": q.get("fiscalQuarter") or q.get("date"), "d": f"{rep:%Y-%m-%d}" if rep else "", "h": rep.hour + rep.minute / 60 if rep else None,
                     "end": f"{end:%Y-%m-%d}" if end else "", "e": raw(q.get("estimate")), "a": raw(q.get("actual")), "r": rev.get(q.get("date"))})
    return {"next": nxt, "past": past, "cur": er.get("financialCurrency") or "USD"}


def months_apart(a, b):
    return abs((int(a[:4]) - int(b[:4])) * 12 + int(a[5:7]) - int(b[5:7]))


def quarter_end(t):
    """'Dec/2026' -> '2026-12'."""
    try:
        return f"{datetime.strptime(t, '%b/%Y'):%Y-%m}"
    except ValueError:
        return ""


def details(yd, now, cal):
    """Company details, saved between builds. Soonest and biggest first, within BUDGET seconds. The revenue forecast
    is remembered once a company reports, so its result can still be compared with what was expected."""
    old = P.load_state("earn-co", None) or {}
    today, want, seen = f"{now:%Y-%m-%d}", [], set()
    for d, rows in cal.items():
        for r in rows:
            if r[0] in seen or r[2] < DETAIL_CAP:
                continue
            seen.add(r[0])
            gap = (datetime.strptime(d, "%Y-%m-%d").date() - now.date()).days
            k = old.get(r[0])
            age = (now - datetime.fromisoformat(k["t"])).total_seconds() / 3600 if k else 1e9
            waiting = d <= today and gap >= -5 and k and not any(p["d"] and abs((datetime.strptime(p["d"], "%Y-%m-%d") - datetime.strptime(d, "%Y-%m-%d")).days) <= 3 for p in k["past"])
            if age > (1 if waiting else 20 if abs(gap) <= 10 else 72):
                want.append((0 if r[2] >= BIG_CAP and abs(gap) <= 14 else 1 if abs(gap) <= 7 else 2 if r[2] >= BIG_CAP else 3, abs(gap), -r[2], r[0]))
    new, t0, miss = {}, time.time(), 0

    def one(w):
        if time.time() - t0 > BUDGET:
            return None
        try:
            return w[3], company(yd, w[3])
        except Exception:
            return w[3], None
    if yd:
        with ThreadPoolExecutor(5) as ex:
            for r in ex.map(one, sorted(want)):
                if r and r[1]:
                    new[r[0]] = r[1]
                elif r:
                    miss += 1
    out = {s: k for s, k in old.items() if s in seen}
    for s, c in new.items():
        keep = dict((out.get(s) or {}).get("was", {}))
        for n in (out.get(s) or {}).get("next", []):       # yesterday's forecast, kept for after the report
            if n["end"] and n["r"]:
                keep[n["end"][:7]] = n["r"]
        out[s] = dict(c, t=now.isoformat(), was={k: v for k, v in sorted(keep.items())[-4:]})
    P.save_state("earn-co", out)
    print(f"earnings: {len(new)} companies read, {miss} without data, {max(len(want) - len(new) - miss, 0)} left for the next build, {time.time() - t0:.0f}s")
    return out


def short(name):
    """'Graco Inc.' -> 'Graco', 'Progressive Corporation (The)' -> 'Progressive'."""
    n = re.sub(r"\s*\((The|DE|Del|Delaware)\)", "", name, flags=re.I)
    n = re.sub(r"\s+(Common Stock|Ordinary Shares?|American Depositary.*|Class [A-Z]\b.*)$", "", n, flags=re.I)
    for _ in range(3):
        n = re.sub(r"[\s,]+(&\s*Co|Incorporated|Corporation|Company|Companies|Corp|Inc|Limited|Ltd|Holdings?|N\.?V|S\.?A|A\.?G|S\.?E|plc|Co|L\.?P)\.?$", "", n, flags=re.I).strip(" ,&")
    return n[:34] or name[:34]


def build(panels):
    global P
    P = panels
    import insights
    now = datetime.now(P.NY)
    mon = now.date() - timedelta(days=now.weekday()) - timedelta(weeks=WEEKS_BACK)
    days = [f"{mon + timedelta(days=7 * w + i):%Y-%m-%d}" for w in range(WEEKS_BACK + WEEKS_AHEAD + 1) for i in range(5)]
    today = f"{now:%Y-%m-%d}"
    cal = calendar(now, days)
    yd = yahoo()
    syms = list(dict.fromkeys(r[0] for d in days for r in cal.get(d, []) if r[2] >= DETAIL_CAP))
    own = mine()
    syms = list(dict.fromkeys(syms + [a for a, _ in own["list"]])) if own else syms
    qs = quotes(yd, syms) if yd else {}

    # Nasdaq guesses some future dates. Where the company has confirmed another day to Yahoo, use that one.
    moved = {}
    for d in days:
        keep = []
        for r in cal.get(d, []):
            q = qs.get(r[0])
            yday = f"{datetime.fromtimestamp(q[2], P.NY):%Y-%m-%d}" if q and q[2] and not q[4] else None
            if d > today and yday and yday != d and yday >= today and not r[3]:
                if yday in days:
                    moved.setdefault(yday, []).append(r)
                continue
            keep.append(r)
        cal[d] = keep
    for d, rows in moved.items():
        have = {r[0] for r in cal.get(d, [])}
        cal[d] = sorted(cal.get(d, []) + [r for r in rows if r[0] not in have], key=lambda r: -r[2])
    co = details(yd, now, cal)

    pop = set(P.BIG_STOCKS) | set(insights.STOCKS)
    out, det, used = {}, {}, set()
    r2 = lambda v, n=2: None if v is None else round(v, n)
    for d in days:
        rows = []
        for sym, name, cap, when, fq, ef, n, ly, act in cal.get(d, []):
            c, q, fend = co.get(sym), qs.get(sym), quarter_end(fq)
            near = lambda x: x and fend and months_apart(x, fend) <= 1
            done = next((p for p in (c or {}).get("past", []) if p["d"] and abs((datetime.strptime(p["d"], "%Y-%m-%d") - datetime.strptime(d, "%Y-%m-%d")).days) <= 3), None) if d <= today else None
            nx = None if done else next((x for x in (c or {}).get("next", []) if near(x["end"])), None)
            if not when:           # before the open or after the close: Yahoo knows more of these than Nasdaq
                hours = [t.hour + t.minute / 60 for t in (datetime.fromtimestamp(x, P.NY) for x in (q or [0, 0, 0, 0])[2:4] if x) if f"{t:%Y-%m-%d}" == d]
                h = hours[0] if hours else done["h"] if done and done["d"] == d else None
                when = "" if h is None or h < 1 else "b" if h < 9.5 else "a" if h >= 16 else ""
            est = done["e"] if done and done["e"] is not None else nx["e"] if nx and nx["e"] is not None else ef
            got = done["a"] if done and done["a"] is not None else act if d <= today else None
            rev = (c["was"].get(done["end"][:7]) if done and done["end"] else None) if done else nx["r"] if nx else None
            cur = nx["c"] if nx else c["cur"] if c else "USD"
            sure = bool(when) or d <= today or bool(q and q[2] and not q[4])
            rows.append([sym, short(name), round(cap / 1e9, 2), when, r2(est), r2(got), rev and round(rev), done and done["r"] and round(done["r"]), cur,
                         1 if sym in pop or cap >= BIG_CAP else 0, 1 if sure else 0, fend, r2(ly), n])
            if c and sym not in used:
                used.add(sym)
                det[sym] = {"p": [[p["q"], p["d"], r2(p["e"]), r2(p["a"]), p["r"] and round(p["r"]), p["end"] and c["was"].get(p["end"][:7])] for p in c["past"]],
                            "n": [[x["end"], r2(x["e"]), r2(x["lo"]), r2(x["hi"]), r2(x["ya"]), x["n"], x["r"] and round(x["r"]), x["rlo"], x["rhi"], x["rya"], x["rn"], x["c"], x["ec"]] for x in c["next"]],
                            "c": c["cur"]}
        out[d] = rows
    P.save_state("earn-days", {"t": now.isoformat(), "days": {d: r for d, r in out.items() if d >= today}})      # for the card on the Daily page
    if own is not None:
        held = {a for a, _ in own["list"]}
        P.save_state("hold-events", {"t0": own["t"], "events": [{"s": r[0], "d": d, "w": r[3], "est": r[4], "got": r[5]} for d, rows in out.items() for r in rows
                                                                if r[0] in held and -3 <= (datetime.strptime(d, "%Y-%m-%d").date() - now.date()).days <= 3]})
    soon = {r[0] for d, rows in out.items() if d >= today for r in rows}
    later = {s: [f"{datetime.fromtimestamp(q[2], P.NY):%Y-%m-%d}", 1 if q[4] else 0] for s, q in qs.items() if s not in soon and q[2] and q[2] > now.timestamp()}
    px = {s: [r2(q[0]), r2(q[1])] for s, q in qs.items() if q[0]}
    data = {"days": out, "co": det, "px": px, "hol": {d: HOLIDAYS[d] for d in days if d in HOLIDAYS}, "nq": sorted(P.NQ_HEAVY), "later": later, "mine": own}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (P.OUT / "earnings.html").write_text(PAGE.replace("__CSS__", P.BRIEF_CSS + P.EXTRA_CSS + P.LOOK_CSS + CSS).replace("__UPD__", f"{now:%-I:%M %p}")
                                         .replace("__INFO__", P.info(NOTE)).replace("__DATA__", blob))


def amount(v, cur="USD"):
    """96665390130 -> '$96.7B'."""
    if not v:
        return "–"
    sym = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "CAD": "C$", "INR": "₹"}.get(cur, cur + " ")
    a = abs(v)
    return ("-" if v < 0 else "") + sym + (f"{a / 1e12:.2f}T" if a >= 1e12 else f"{a / 1e9:.1f}B" if a >= 1e10 else f"{a / 1e9:.2f}B" if a >= 1e9 else f"{a / 1e6:.0f}M" if a >= 1e7 else f"{a / 1e6:.1f}M")


def daily_card(panels, now):
    """Today's reports for the Daily page: what is expected, or the result once it is out. Tapping one opens it on the Earnings page."""
    global P
    P = panels
    st = P.load_state("earn-days", None)
    if not st or (now - datetime.fromisoformat(st["t"])).total_seconds() > 3 * 3600:      # Daily can be opened when Earnings has not been built for a while
        try:
            build(panels)
            st = P.load_state("earn-days", None)
        except Exception as e:
            print("daily earnings", type(e).__name__, str(e)[:120])
    if not st:
        raise ValueError("no earnings data")
    days, today = st["days"], f"{now:%Y-%m-%d}"
    eps = lambda v: "–" if v is None else f'{"-" if v < 0 else ""}${abs(v):.2f}'

    def row(r):
        star = "★ " if r[0] in P.NQ_HEAVY else ""
        if r[5] is not None:
            d = r[5] - r[4] if r[4] is not None else 0
            word = "" if r[4] is None else ' · <b class="up">beat</b>' if d > .005 else ' · <b class="down">missed</b>' if d < -.005 else " · in line"
            e = f'EPS {eps(r[5])}<small>expected {eps(r[4])}{word}</small>'
        else:
            e = f'{eps(r[4])}<small>est. EPS</small>'
        v = f'{amount(r[7], r[8])}<small>revenue</small>' if r[7] else f'{amount(r[6], r[8])}<small>est. revenue</small>'
        return (f'<button class="der" data-e="{P.esc(r[0])}"><span><b>{star}{P.esc(r[0])}</b><small>{P.esc(r[1])}</small></span><span>{e}</span><span>{v}</span></button>')

    def listing(rows, most):
        h, left = "", most
        for k, name in (("b", "☀️ Before the open"), ("a", "🌙 After the close"), ("", "Time not given")):
            x = [r for r in rows if r[3] == k][:left]
            left -= len(x)
            if x:
                h += f'<div class="deh">{name}</div>' + "".join(map(row, x))
        return h
    rows, hol = days.get(today, []), HOLIDAYS.get(today, "")
    big, small = [r for r in rows if r[9]], [r for r in rows if not r[9] and (r[4] is not None or r[5] is not None)]
    big = sorted(big, key=lambda r: -r[2])[:12]
    body = f'<div class="fine" style="margin:0 0 6px">{P.esc(hol)}</div>' if hol else ""
    if big:
        body += listing(big, 12)
    elif "closed" in hol or now.weekday() > 4:
        body += "" if hol else '<div class="dim">The market is closed today.</div>'
    else:
        body += '<div class="dim">No big names report today.</div>' + (f'<div class="deh">Smaller companies</div>' + "".join(map(row, small[:4])) if small else "")
    more = len(rows) - (len(big) if big else min(len(small), 4))
    nxt = next(((d, [r for r in v if r[9]]) for d, v in sorted(days.items()) if d > today and any(r[9] for r in v)), None)
    if nxt:
        names = ", ".join(P.esc(r[0]) for r in nxt[1][:4]) + (f" and {len(nxt[1]) - 4} more" if len(nxt[1]) > 4 else "")
        body += f'<div class="den"><b>Next big names:</b> {datetime.strptime(nxt[0], "%Y-%m-%d"):%A, %b %-d} · {names}</div>'
    label = f"{more} more today · open the calendar" if more > 0 and "closed" not in hol and now.weekday() < 5 else "Open the earnings calendar"
    body += f'<button class="der dea" data-e="">{label} ›</button>'
    return P.card("Today's earnings", body, "Companies reporting today and what analysts expect: EPS is profit per share, revenue is total sales. The result replaces the forecast once it is out. "
                  "★ = one of the 10 heaviest Nasdaq-100 stocks. Tap one for its past results.", "wide", "d-earn") + DAILY_JS


DAILY_CARD_CSS = """
.der { all: unset; box-sizing: border-box; cursor: pointer; width: 100%; display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr) minmax(0, 1fr); gap: 8px; padding: 8px 4px; border-bottom: 1px solid rgba(255,255,255,.09); font-size: 13px; font-variant-numeric: tabular-nums; }
.der:hover, .der:focus-visible { background: rgba(255,255,255,.06); } .der span { min-width: 0; } .der span + span { text-align: right; font-weight: 650; }
.der small { display: block; font-size: 11px; font-weight: 500; color: rgba(255,255,255,.68); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .der small b.up { color: #4ade80; } .der small b.down { color: #f87171; }
.deh { font-size: 11px; font-weight: 700; color: rgba(255,255,255,.75); margin: 10px 0 2px; } .den { font-size: 12.5px; margin-top: 10px; } .der.dea { display: block; border: 0; color: #f9b862; font-weight: 650; margin-top: 4px; }
"""
DAILY_JS = """<script>document.querySelectorAll('.der').forEach(b => b.onclick = () => { const id = b.dataset.e ? 't-' + b.dataset.e : 'e-cal';
  if (window.parent !== window && parent.myosGo) parent.myosGo('earnings', id); else location.href = 'earnings.html#' + id; });</script>"""

NOTE = ("Which companies report their results, day by day. EPS is profit per share; revenue is total sales. Expected numbers are the average of analysts' forecasts "
        "(Yahoo Finance; Nasdaq's where Yahoo has none). A solid dot is the real result, a ring is what was expected. ★ = one of the 10 heaviest Nasdaq-100 stocks: "
        "their results can move Nasdaq futures sharply. Dates marked 'not confirmed' are estimates and often move. Big names = companies worth $10B or more, plus popular ones.")

CSS = """
#e-mine { margin-bottom: 14px; } #hform { display: flex; gap: 8px; margin-top: 10px; } #hform input { flex: 1; min-width: 0; box-sizing: border-box; font: 16px -apple-system, sans-serif; color: #fff; background: rgba(0,0,0,.28); border: 1px solid rgba(255,255,255,.18); border-radius: 11px; padding: 7px 11px; }
.hsum { display: flex; gap: 10px; align-items: baseline; margin: 4px 0 6px; font-size: 12.5px; } .hsum b { font-size: 21px; } .hrow { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 3fr) 32px; gap: 8px; align-items: center; padding: 8px 4px; border-bottom: 1px solid rgba(255,255,255,.09); font-size: 12.5px; }
.hrow.near { box-shadow: inset 3px 0 #f9b862; padding-left: 10px; } .hrow small { display: block; font-size: 11.5px; color: rgba(255,255,255,.7); } .hgo, .hx { background: none; border: 0; color: #fff; font: inherit; text-align: left; padding: 0; cursor: pointer; } .hgo b { font-size: 14px; } .hx { height: 32px; text-align: center; color: rgba(255,255,255,.55); }
.eh { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.eh .wk { font: 650 16px -apple-system, sans-serif; margin: 0 4px; } .eh .wk small { display: block; font-size: 10px; letter-spacing: .1em; color: #f9b862; font-weight: 800; }
.eb { border: 1px solid rgba(255,255,255,.18); background: rgba(255,255,255,.07); color: #fff; font: 600 13px -apple-system, sans-serif; padding: 6px 11px; border-radius: 999px; cursor: pointer; }
.eb:disabled { opacity: .3; cursor: default; } .eb.on { background: #f9b862; color: #1b130b; border-color: #f9b862; } .grow { flex: 1; } .egrp { display: flex; gap: 4px; }
#efind { width: 100%; padding: 8px 12px; border-radius: 12px; border: 1px solid rgba(255,255,255,.18); background: rgba(0,0,0,.28); color: #fff; font: 16px -apple-system, sans-serif; outline: none; margin-bottom: 10px; }
#efind:focus { border-color: #f9b862; } #efound { margin-bottom: 8px; display: flex; flex-wrap: wrap; gap: 6px; }
.ewk { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; }
.eday { min-width: 0; border-radius: 14px; padding: 7px 6px; background: rgba(0,0,0,.16); } .eday.now { background: rgba(249,184,98,.13); outline: 1px solid rgba(249,184,98,.5); }
.edh { text-align: center; font-weight: 700; font-size: 13px; margin-bottom: 6px; } .now .edh span { background: #f9b862; color: #1b130b; border-radius: 999px; padding: 2px 9px; }
.ehol { font-size: 11px; text-align: center; color: #f9b862; margin-bottom: 6px; } .enone { font-size: 11.5px; text-align: center; color: rgba(255,255,255,.6); padding: 6px 0; }
.esec { font-size: 10.5px; font-weight: 700; color: rgba(255,255,255,.75); margin: 8px 2px 4px; } .etl { display: grid; gap: 5px; }
.et { all: unset; box-sizing: border-box; display: block; min-width: 0; cursor: pointer; border-radius: 10px; padding: 6px 8px; background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.1); border-left: 3px solid rgba(255,255,255,.3); }
.et:hover, .et:focus-visible, .et.sel { border-color: #f9b862; } .et.beat { border-left-color: #4ade80; } .et.miss { border-left-color: #f87171; }
.et b { font-size: 13px; } .et small { display: block; font-size: 10.5px; line-height: 1.35; color: rgba(255,255,255,.72); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-variant-numeric: tabular-nums; }
.et small i, .up2 { font-style: normal; color: #4ade80; } .et small i.dn, .dn2 { color: #f87171; }
.emore { width: 100%; margin-top: 5px; font-size: 11px; padding: 5px; border-radius: 10px; }
.emon { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 5px; } .emon .mh { text-align: center; font-size: 10.5px; font-weight: 700; color: rgba(255,255,255,.6); }
.emc { all: unset; box-sizing: border-box; cursor: pointer; min-height: 88px; border-radius: 11px; padding: 6px; background: rgba(0,0,0,.18); font-size: 11.5px; min-width: 0; overflow: hidden; }
.emc:hover, .emc:focus-visible { outline: 1px solid #f9b862; } .emc.now { background: rgba(249,184,98,.16); } .emc.past { opacity: .6; } .emc em { display: block; font-style: normal; font-size: 10.5px; color: rgba(255,255,255,.65); margin-bottom: 2px; }
.emc span { display: block; font-weight: 650; overflow: hidden; text-overflow: ellipsis; } .emc u { text-decoration: none; color: #f9b862; font-size: 10.5px; font-weight: 700; }
#pop { width: min(340px, calc(100vw - 24px)); max-height: calc(100vh - 24px); overflow-y: auto; box-sizing: border-box; }
#pop .nm { font-weight: 500; font-size: 12px; color: rgba(255,255,255,.7); } .ex { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; margin: 7px 0; }
.ex > div { background: rgba(255,255,255,.07); border-radius: 11px; padding: 7px 9px; min-width: 0; } .ex small { display: block; font-size: 10.5px; color: rgba(255,255,255,.65); line-height: 1.4; } .ex b { font: 650 18px -apple-system, sans-serif; }
.ech { font-size: 11px; font-weight: 700; margin: 8px 0 0; display: flex; justify-content: space-between; } .ech span { font-weight: 500; color: rgba(255,255,255,.65); } #pop svg { display: block; width: 100%; height: auto; }
.ept { width: 100%; border-collapse: collapse; font-size: 11.5px; font-variant-numeric: tabular-nums; margin-top: 4px; } .ept th { font-size: 10px; color: rgba(255,255,255,.6); font-weight: 600; }
.ept th, .ept td { text-align: right; padding: 4px 2px; border-bottom: 1px solid rgba(255,255,255,.08); } .ept th:first-child, .ept td:first-child { text-align: left; }
@media (max-width: 560px) { .ewk { grid-template-columns: 1fr; } .etl { grid-template-columns: 1fr 1fr; } .edh { text-align: left; } .ehol, .enone { text-align: left; } }
"""

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>__CSS__</style></head><body>
<header><div><div class="kicker">EARNINGS</div><h1>Earnings calendar</h1></div><div class="updated">Updated __UPD__ NY</div></header>
<section class="card wide" id="e-mine"><div class="chead"><h2>Stocks you hold</h2></div><div id="hold"></div>
<form id="hform"><input id="hsym" placeholder="Ticker" maxlength="12" autocomplete="off" autocapitalize="characters" spellcheck="false" aria-label="Ticker"><input id="hqty" type="number" min="0" step="any" inputmode="decimal" placeholder="Shares" aria-label="Shares"><button class="eb">Add</button></form>
<div class="fine" id="hnote"></div></section>
<section class="card wide" id="e-cal"><div class="chead"><h2>Who reports, and what's expected</h2>__INFO__</div>
<div class="eh"><button class="eb" id="eprev" aria-label="Earlier">‹</button><button class="eb" id="enow">Today</button><button class="eb" id="enext" aria-label="Later">›</button>
<div class="wk" id="ettl"></div><span class="grow"></span>
<div class="egrp"><button class="eb on" data-v="week">Week</button><button class="eb" data-v="month">Month</button></div>
<div class="egrp"><button class="eb on" data-f="big">Big names</button><button class="eb" data-f="all">All</button></div></div>
<input id="efind" type="search" placeholder="Find a company or ticker" autocomplete="off" aria-label="Find a company or ticker"><div id="efound"></div>
<div id="ebody"></div>
<div class="fine">Hover or tap a company for its expected and past results. Green edge = beat expected EPS, red = missed.</div></section>
<footer>Free data from Nasdaq and Yahoo Finance, no AI. Dates and forecasts can change. For information only, not financial advice.</footer>
<div id="pop" hidden role="dialog" aria-label="Earnings details"></div>
<script id="edata" type="application/json">__DATA__</script>
<script>
(() => {
  const D = JSON.parse(document.getElementById('edata').textContent), $ = i => document.getElementById(i), pop = $('pop');
  const keys = Object.keys(D.days).sort(), weeks = []; for (let i = 0; i < keys.length; i += 5) weeks.push(keys.slice(i, i + 5));
  const today = new Date().toLocaleDateString('en-CA', {timeZone: 'America/New_York'});
  const cur0 = () => { const i = weeks.findIndex(w => w[4] >= today); return i < 0 ? weeks.length - 1 : i; };
  let wk = cur0(), view = 'week', all = false, open = new Set(), pinned = false, shown = null, timer;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const dt = (d, o) => new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', Object.assign({timeZone: 'UTC'}, o));
  const SYM = {USD: '$', EUR: '€', GBP: '£', JPY: '¥', CAD: 'C$', AUD: 'A$', INR: '₹', KRW: '₩', BRL: 'R$'}, sym = c => c ? SYM[c] || c + ' ' : '$';
  const eps = (v, c) => v == null ? '–' : (v < 0 ? '-' : '') + sym(c) + Math.abs(v).toFixed(2);
  const big = (v, c) => { if (!v) return '–'; const a = Math.abs(v), s = a >= 1e12 ? (a / 1e12).toFixed(2) + 'T' : a >= 1e10 ? (a / 1e9).toFixed(1) + 'B' : a >= 1e9 ? (a / 1e9).toFixed(2) + 'B' : (a / 1e6).toFixed(a >= 1e7 ? 0 : 1) + 'M';
    return (v < 0 ? '-' : '') + sym(c) + s; };
  const chg = (a, b) => a == null || !b ? null : (a - b) / Math.abs(b) * 100;
  // Near-zero forecasts make silly percentages (0.01 vs 0.05 = 400%), so those are shown in cents instead.
  const beat = (a, e) => { const d = a - e, t = Math.abs(d) < .005 ? 'in line' : Math.abs(e) >= .1 && Math.abs(d / e) < 5 ? (d > 0 ? '+' : '') + (d / Math.abs(e) * 100).toFixed(0) + '%' : (d > 0 ? '+' : '-') + '$' + Math.abs(d).toFixed(2); return [d, t]; };
  const col = d => Math.abs(d) < .005 ? '' : d > 0 ? 'up2' : 'dn2';
  const rows = d => D.days[d].filter(r => all || r[9]);

  // Your holdings: saved by the Mac app, or only on this phone. The newest copy wins.
  const HK = 'myos-holdings', mac = window.webkit && webkit.messageHandlers && webkit.messageHandlers.holdings;
  let H = D.mine || {t: 0, list: []}; try { const l = JSON.parse(localStorage.getItem(HK) || 'null'); if (l && l.t > H.t) H = l; } catch (e) {}
  const held = s => H.list.some(h => h[0] === s), usd = v => (v < 0 ? '−' : '') + '$' + Math.abs(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
  function keep() { H.t = Date.now(); try { localStorage.setItem(HK, JSON.stringify(H)); } catch (e) {} if (mac) mac.postMessage(JSON.stringify(H)); holdings(); draw(); }
  function holdings() {
    let sum = 0, day = 0, n = 0;
    const list = H.list.map(([s, q]) => { const d = keys.find(k => k >= today && D.days[k].some(r => r[0] === s)), r = d && D.days[d].find(x => x[0] === s), l = D.later[s], px = D.px[s];
      if (px && !s.includes('.')) { sum += px[0] * q; day += px[0] * q * (1 - 1 / (1 + (px[1] || 0) / 100)); n++; }
      return {s, q, d: d || (l && l[0]) || '', r, px, guess: r ? !r[10] : l ? l[1] : 0}; }).sort((a, b) => (a.d || '9') < (b.d || '9') ? -1 : 1);
    $('hold').innerHTML = (n ? '<div class="hsum"><b>' + usd(sum) + '</b><span class="' + (day < 0 ? 'dn2' : 'up2') + '">' + (day >= 0 ? '+' : '') + usd(day) + ' on the last trading day</span></div>' : '') + list.map(x => {
      const left = x.d ? Math.round((new Date(x.d) - new Date(today)) / 864e5) : 0, w = x.r ? {b: ', before the open', a: ', after the close'}[x.r[3]] || '' : '';
      const rep = !x.d ? 'No report date found' : (x.r && x.r[5] != null ? 'Reported today: EPS ' + eps(x.r[5]) : (left === 0 ? 'Reports today' : left === 1 ? 'Reports tomorrow' : 'Reports ' + dt(x.d, {weekday: 'short', month: 'short', day: 'numeric'})) + w + (left > 1 ? ' · in ' + left + ' days' : '')) + (x.guess ? ' (not confirmed)' : '');
      const est = x.r && x.r[5] == null ? 'est. EPS ' + eps(x.r[4]) + (x.r[6] ? ' · est. revenue ' + big(x.r[6], x.r[8]) : '') : '';
      return '<div class="hrow' + (x.d && left <= 7 ? ' near' : '') + '"><button class="hgo"' + (x.r ? ' data-go="' + x.d + '" data-s="' + esc(x.s) + '"' : '') + '><b>' + esc(x.s) + '</b><small>' + (+x.q).toLocaleString('en-US') + ' shares' + (x.px ? ' · ' + usd(x.px[0] * x.q) : '') + '</small></button><span><b>' + rep + '</b><small>' + est + '</small></span><button class="hx" data-hx="' + esc(x.s) + '" aria-label="Remove ' + esc(x.s) + '">✕</button></div>'; }).join('');
    $('hnote').textContent = (H.list.length ? '' : 'Add a stock and its next report shows here. ') + (mac ? 'Private: saved on this Mac only. You get a notification the day before, that day, and when results are out.' : 'Private: saved on this device only, never on the website.');
  }
  function tile(r, d) {
    let cls = '', l = 'EPS est ' + eps(r[4]);
    if (r[5] != null) { l = 'EPS ' + eps(r[5]); if (r[4] != null) { const [x, t] = beat(r[5], r[4]); cls = Math.abs(x) < .005 ? '' : x > 0 ? 'beat' : 'miss'; l += ' <i class="' + (x < -.005 ? 'dn' : '') + '">' + t + '</i>'; } }
    const rev = r[7] ? 'Rev ' + big(r[7], r[8]) : r[6] ? 'Rev est ' + big(r[6], r[8]) : '';
    return '<button class="et ' + cls + '" data-d="' + d + '" data-s="' + esc(r[0]) + '"><b>' + (held(r[0]) ? '💼 ' : '') + (D.nq.includes(r[0]) ? '★ ' : '') + esc(r[0]) + '</b><small>' + esc(r[1]) + '</small><small>' + l + '</small>' + (rev ? '<small>' + rev + '</small>' : '') + '</button>';
  }
  function week() {
    return '<div class="ewk">' + weeks[wk].map(d => {
      const rs = rows(d), hid = D.days[d].length - rs.length;
      let h = '<div class="eday' + (d === today ? ' now' : '') + '"><div class="edh"><span>' + dt(d, {weekday: 'short'}) + ' ' + +d.slice(8) + '</span></div>' + (D.hol[d] ? '<div class="ehol">' + D.hol[d] + '</div>' : '');
      for (const [k, n] of [['b', '☀️ Before open'], ['a', '🌙 After close'], ['', 'Time not given']]) {
        const x = rs.filter(r => r[3] === k), id = d + k, lim = open.has(id) ? x.length : 8;
        if (x.length) h += '<div class="esec">' + n + ' · ' + x.length + '</div><div class="etl">' + x.slice(0, lim).map(r => tile(r, d)).join('') + '</div>' + (x.length > lim ? '<button class="eb emore" data-more="' + id + '">Show ' + (x.length - lim) + ' more</button>' : '');
      }
      if (!rs.length) h += '<div class="enone">' + (hid ? 'No big names' : 'No earnings') + '</div>';
      return h + (hid ? '<button class="eb emore" data-all="1">+ ' + hid + ' smaller</button>' : '') + '</div>';
    }).join('') + '</div>';
  }
  function month() {
    return '<div class="emon">' + ['Mon', 'Tue', 'Wed', 'Thu', 'Fri'].map(x => '<div class="mh">' + x + '</div>').join('') + weeks.map((w, i) => w.map(d => {
      const rs = rows(d);
      return '<button class="emc' + (d === today ? ' now' : d < today ? ' past' : '') + '" data-w="' + i + '"><em>' + dt(d, {month: 'short', day: 'numeric'}) + '</em>' + rs.slice(0, 3).map(r => '<span>' + esc(r[0]) + '</span>').join('')
        + (rs.length > 3 ? '<u>+' + (rs.length - 3) + '</u>' : '') + (!rs.length && D.hol[d] && D.hol[d].includes('closed') ? '<em>Closed</em>' : '') + '</button>'; }).join('')).join('') + '</div>';
  }
  function draw() {
    hide(); const w = weeks[wk], m = view === 'month', a = m ? keys[0] : w[0], b = m ? keys[keys.length - 1] : w[4], diff = wk - cur0();
    $('ettl').innerHTML = '<small>' + (m ? 'ALL WEEKS' : diff === 0 ? (w[0] > today ? 'NEXT WEEK' : 'THIS WEEK') : diff === 1 && weeks[cur0()][0] <= today ? 'NEXT WEEK' : diff === -1 ? 'LAST WEEK' : 'WEEK OF') + '</small>' + dt(a, {month: 'short', day: 'numeric'}) + ' – ' + dt(b, {month: 'short', day: 'numeric'});
    $('eprev').disabled = m || wk === 0; $('enext').disabled = m || wk === weeks.length - 1;
    document.querySelectorAll('[data-v]').forEach(x => x.classList.toggle('on', x.dataset.v === view)); document.querySelectorAll('[data-f]').forEach(x => x.classList.toggle('on', (x.dataset.f === 'all') === all));
    $('ebody').innerHTML = m ? month() : week();
  }

  // ---- the pop-up: expected against past results
  function epsChart(ps, e) {
    const pts = ps.map(p => [p[0], p[2], p[3]]).concat(e == null ? [] : [['Next', e, null]]), v = pts.flatMap(p => [p[1], p[2]]).filter(x => x != null); if (v.length < 2) return '';
    let lo = Math.min(...v), hi = Math.max(...v); const pad = (hi - lo || Math.abs(hi) || 1) * .18; lo -= pad; hi += pad;
    const X = i => 32 + i * (256 / Math.max(pts.length - 1, 1)), Y = x => 78 - (x - lo) / (hi - lo) * 68;
    let s = '<svg viewBox="0 0 320 98" role="img" aria-label="EPS expected and actual by quarter">' + (lo < 0 && hi > 0 ? '<line x1="10" x2="310" y1="' + Y(0) + '" y2="' + Y(0) + '" stroke="rgba(255,255,255,.25)" stroke-dasharray="3 3"/>' : '');
    pts.forEach((p, i) => { const c = p[2] == null || p[1] == null ? '#f9b862' : p[2] >= p[1] - .005 ? '#4ade80' : '#f87171';
      if (p[1] != null) s += '<circle cx="' + X(i) + '" cy="' + Y(p[1]) + '" r="6" fill="none" stroke="' + (p[2] == null ? '#f9b862' : 'rgba(255,255,255,.6)') + '" stroke-width="1.8"/>';
      if (p[2] != null) s += '<circle cx="' + X(i) + '" cy="' + Y(p[2]) + '" r="5" fill="' + c + '"/>';
      s += '<text x="' + X(i) + '" y="94" text-anchor="middle" font-size="9.5" fill="rgba(255,255,255,.7)">' + qn(p[0]) + '</text>'; });
    return s + '</svg>';
  }
  function revChart(ps, r, cur) {
    const b = ps.filter(p => p[4]).map(p => [p[0], p[4], 0]).concat(r ? [['Next', r, 1]] : []); if (b.length < 2) return '';
    const m = Math.max(...b.map(x => x[1])), W = 300 / b.length;
    return '<svg viewBox="0 0 320 98" role="img" aria-label="Revenue by quarter">' + b.map((x, i) => { const h = Math.max(x[1] / m * 58, 1), a = 10 + i * W + W * .16, w = W * .68;
      return '<rect x="' + a + '" y="' + (80 - h) + '" width="' + w + '" height="' + h + '" rx="3" ' + (x[2] ? 'fill="rgba(249,184,98,.15)" stroke="#f9b862" stroke-dasharray="4 3"' : 'fill="rgba(120,170,255,.75)"') + '/><text x="' + (a + w / 2) + '" y="' + (75 - h) + '" text-anchor="middle" font-size="9.5" fill="#fff">'
        + big(x[1], 'USD').replace('$', '') + '</text><text x="' + (a + w / 2) + '" y="94" text-anchor="middle" font-size="9.5" fill="rgba(255,255,255,.7)">' + qn(x[0]) + '</text>'; }).join('') + '</svg>';
  }
  const qn = q => /^[1-4]Q\\d{4}$/.test(q) ? 'Q' + q[0] + " '" + q.slice(4) : esc(q);
  function html(r, d) {
    const c = D.co[r[0]], px = D.px[r[0]], done = r[5] != null, when = {b: 'before the open', a: 'after the close'}[r[3]] || '';
    const near = x => x && r[11] && Math.abs((+x.slice(0, 4) - +r[11].slice(0, 4)) * 12 + +x.slice(5, 7) - +r[11].slice(5, 7)) <= 1, nx = !done && c ? c.n.find(x => near(x[0])) : null;
    let h = '<button class="px" aria-label="Close">×</button><div class="ph">' + (D.nq.includes(r[0]) ? '★ ' : '') + esc(r[0]) + ' <span class="nm">' + esc(r[1]) + '</span></div><div class="pm">'
      + (px ? '$' + px[0].toFixed(2) + (px[1] == null ? '' : ' <span class="' + (px[1] >= 0 ? 'up2' : 'dn2') + '">' + (px[1] >= 0 ? '+' : '') + px[1].toFixed(1) + '%</span>') + ' · ' : '') + (r[2] ? big(r[2] * 1e9) + ' company' : '')
      + '<br>' + (done ? 'Reported ' : d < today ? 'Was due ' : 'Reports ') + dt(d, {weekday: 'long', month: 'short', day: 'numeric'}) + (when ? ' ' + when : '') + (!r[10] ? ' · date not confirmed' : '') + '</div>';
    const ya = nx ? nx[4] : r[12], g = nx ? chg(nx[6], nx[9]) : null, ec = nx ? nx[12] : 'USD';
    if (done) {
      const b = r[4] != null ? beat(r[5], r[4]) : null, rv = r[7] && r[6] ? chg(r[7], r[6]) : null;
      h += '<div class="ex"><div><small>EPS result</small><b>' + eps(r[5]) + '</b><small>expected ' + eps(r[4]) + (b ? ' · <span class="' + col(b[0]) + '">' + b[1] + '</span>' : '') + '</small></div><div><small>Revenue result</small><b>' + big(r[7], r[8]) + '</b><small>'
        + (r[7] ? r[6] ? 'expected ' + big(r[6], r[8]) + ' · <span class="' + col(rv) + '">' + (rv >= 0 ? '+' : '') + rv.toFixed(1) + '%</span>' : 'forecast not saved' : 'not in yet') + '</small></div></div>';
    } else h += '<div class="ex"><div><small>Expected EPS</small><b>' + eps(r[4], ec) + '</b><small>' + (nx && nx[5] ? 'range ' + eps(nx[2], ec) + ' to ' + eps(nx[3], ec) + '<br>' : '') + 'year ago ' + eps(ya, ec) + '<br>' + (nx ? nx[5] : r[13]) + ' analysts</small></div><div><small>Expected revenue</small><b>'
        + big(r[6], r[8]) + '</b><small>' + (nx && nx[6] ? 'range ' + big(nx[7], nx[11]) + ' to ' + big(nx[8], nx[11]) + '<br>year ago ' + big(nx[9], nx[11]) + (g == null ? '' : ' <span class="' + (g >= 0 ? 'up2' : 'dn2') + '">' + (g >= 0 ? '+' : '') + g.toFixed(0) + '%</span>') + '<br>' + nx[10] + ' analysts' : 'no forecast available') + '</small></div></div>';
    const ps = c ? c.p : [];
    if (ps.length) {
      const cmp = ps.filter(p => p[2] != null && p[3] != null), n = cmp.filter(p => p[3] - p[2] > .005).length;
      h += '<div class="ech">EPS: expected ○ against actual ●' + (cmp.length ? '<span>beat ' + n + ' of ' + cmp.length + '</span>' : '') + '</div>' + epsChart(ps, done ? null : r[4]) + '<div class="ech">Revenue' + (c.c !== 'USD' ? ' (' + esc(c.c) + ')' : '') + '</div>' + revChart(ps, done || (nx && nx[11] !== c.c) ? null : r[6])
        + '<table class="ept"><tr><th>Quarter</th><th>Expected</th><th>Actual</th><th>Surprise</th><th>Revenue</th></tr>' + ps.slice().reverse().map(p => { const b = p[2] != null && p[3] != null ? beat(p[3], p[2]) : null;
          return '<tr><td>' + qn(p[0]) + '</td><td>' + eps(p[2]) + '</td><td>' + eps(p[3]) + '</td><td class="' + (b ? col(b[0]) : '') + '">' + (b ? b[1] : '–') + '</td><td>' + big(p[4], c.c) + '</td></tr>'; }).join('') + '</table>';
    } else h += '<div class="pm">Past results are not available for this company yet.</div>';
    return h + '<a class="pchart" href="https://www.tradingview.com/chart/?symbol=' + encodeURIComponent(r[0].replace('-', '.')) + '">Open the chart on TradingView ↗</a>';
  }
  const hide = () => { pop.hidden = true; pinned = false; shown = null; document.querySelectorAll('.et.sel').forEach(x => x.classList.remove('sel')); };
  let opened = 0;      // the page may still be scrolling to a company when its details open
  function show(el, pin) {
    clearTimeout(timer); opened = Date.now(); const d = el.dataset.d, r = D.days[d].find(x => x[0] === el.dataset.s), k = d + el.dataset.s;
    if (shown !== k) { hide(); shown = k; pop.innerHTML = html(r, d); pop.hidden = false; pop.scrollTop = 0; el.classList.add('sel');
      const b = el.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight, foot = innerWidth < 560 ? 84 : 12;   // beside the tile if it fits, else under or over it
      let x = b.right + 8, y = b.top; if (x + w > innerWidth - 12) x = b.left - w - 8;
      if (x < 12) { x = Math.min(Math.max(b.left, 12), innerWidth - w - 12); y = b.bottom + 8; }
      pop.style.left = x + 'px'; pop.style.top = Math.max(Math.min(y, innerHeight - h - foot), 12) + 'px'; }
    if (pin) pinned = true;
  }
  if (matchMedia('(hover: hover)').matches) {
    $('ebody').addEventListener('mouseover', e => { const t = e.target.closest('.et'); if (t && !pinned) { clearTimeout(timer); timer = setTimeout(() => t.isConnected && show(t), 120); } });
    $('ebody').addEventListener('mouseout', e => { const t = e.target.closest('.et'); if (!t || t.contains(e.relatedTarget) || pinned) return; clearTimeout(timer); timer = setTimeout(hide, 300); });
    pop.addEventListener('mouseenter', () => clearTimeout(timer)); pop.addEventListener('mouseleave', () => { if (!pinned) timer = setTimeout(hide, 250); });
  }
  function goto(d, s) { wk = weeks.findIndex(w => w.includes(d)); view = 'week'; const r = D.days[d].find(x => x[0] === s); if (!r[9]) all = true; open.add(d + r[3]); draw();
    const el = [...document.querySelectorAll('.et')].find(x => x.dataset.d === d && x.dataset.s === s); if (el) { el.scrollIntoView({block: 'center'}); setTimeout(() => show(el, true), 150); } }
  document.addEventListener('click', e => {
    const q = s => e.target.closest(s); let t;
    if (t = q('[data-hx]')) { H.list = H.list.filter(h => h[0] !== t.dataset.hx); return keep(); }
    if (q('.px')) return hide();
    if (t = q('.et')) return show(t, true);
    if (q('#pop')) return;
    hide();
    if (t = q('[data-more]')) { open.add(t.dataset.more); const y = scrollY; draw(); scrollTo(0, y); }
    else if (q('[data-all]')) { all = true; const y = scrollY; draw(); scrollTo(0, y); }
    else if (t = q('[data-w]')) { wk = +t.dataset.w; view = 'week'; draw(); }
    else if (t = q('[data-v]')) { view = t.dataset.v; draw(); }
    else if (t = q('[data-f]')) { all = t.dataset.f === 'all'; draw(); }
    else if (t = q('[data-go]')) goto(t.dataset.go, t.dataset.s);
    else if (q('#eprev')) { wk--; draw(); } else if (q('#enext')) { wk++; draw(); } else if (q('#enow')) { wk = cur0(); view = 'week'; draw(); }
  });
  addEventListener('keydown', e => { if (e.key === 'Escape') hide(); });
  addEventListener('scroll', () => { if (!pinned) hide(); else if (innerWidth < 560 && Date.now() - opened > 600) hide(); }, {passive: true});
  $('efind').addEventListener('input', e => {
    const q = e.target.value.trim().toLowerCase(), hit = []; if (q) for (const d of keys) for (const r of D.days[d]) if (r[0].toLowerCase().startsWith(q) || (q.length > 1 && r[1].toLowerCase().includes(q))) hit.push([r[0].toLowerCase() === q ? 0 : 1, -r[2], d, r]);
    hit.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    $('efound').innerHTML = !q ? '' : hit.length ? hit.slice(0, 6).map(([, , d, r]) => '<button class="eb" data-go="' + d + '" data-s="' + esc(r[0]) + '">' + esc(r[0]) + ' · ' + dt(d, {month: 'short', day: 'numeric'}) + '</button>').join('') : '<span class="enone">No report found between ' + dt(keys[0], {month: 'short', day: 'numeric'}) + ' and ' + dt(keys[keys.length - 1], {month: 'short', day: 'numeric'}) + '.</span>';
  });
  $('hform').addEventListener('submit', e => { e.preventDefault(); const s = $('hsym').value.trim().toUpperCase(), n = parseFloat($('hqty').value);
    if (!/^[A-Z0-9.\\-]{1,12}$/.test(s) || !(n > 0)) { $('hnote').textContent = 'Type a ticker, like AAPL, and how many shares.'; return; }
    H.list = H.list.filter(h => h[0] !== s).concat([[s, n]]); $('hsym').value = $('hqty').value = ''; keep(); $('hsym').focus(); });
  draw(); holdings();
  // The Daily page links here with #t-TICKER: open that company at its nearest report from today on.
  const jump = () => { const s = decodeURIComponent(location.hash.slice(1)); if (!s.startsWith('t-')) return; const has = d => D.days[d].some(r => r[0] === s.slice(2)), d = keys.find(k => k >= today && has(k)) || keys.slice().reverse().find(has); if (d) goto(d, s.slice(2)); };
  addEventListener('hashchange', jump); jump();
})();
</script></body></html>"""
