"""
jumps.py - "What just happened?" on the Insights page of My OS (the same file sits next to build_panels.py on the Mac and panels.py for the phone).

When Nasdaq or gold jumps, it lines up that minute with the economic calendar, the headlines and whichever other market moved first,
and names the likeliest cause with how sure it is. "How sure" is checked: if headlines of that kind were around most of the day anyway,
matching one proves little, so it says so. Plain rules, free data, no AI.
"""
import json
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from statistics import median

P = None
MAIN = {"NQ=F": ("Nasdaq", .30), "GC=F": ("Gold", .25)}             # smallest 5-minute move (percent) worth explaining
OTHERS = {"ZN=F": "10-year bonds", "DX-Y.NYB": "The dollar", "CL=F": "Oil", "BTC-USD": "Bitcoin"}
BIG = 4.0                   # times the usual 5-minute move at that time of day
SPAN, HOURS = 5, 48
TOPICS = [("the Fed or interest rates", r"\b(fed|fomc|powell|rate (cut|hike)s?|interest rates?|yields?|treasur\w+|central bank)\b", ("NQ=F", "GC=F")),
          ("inflation or jobs data", r"\b(inflation|cpi|ppi|pce|jobs report|payrolls?|unemployment|jobless|retail sales|gdp)\b", ("NQ=F", "GC=F")),
          ("tariffs or trade", r"\b(tariffs?|trade (war|deal|talks)|export (ban|controls?)|sanctions?)\b", ("NQ=F", "GC=F")),
          ("war or conflict", r"\b(war|missiles?|strikes? on|attacks?|ceasefire|invasion|airstrikes?|nuclear|troops)\b", ("NQ=F", "GC=F")),
          ("chips or AI", r"\b(nvidia|semiconductors?|chip(s|makers?)?|openai|artificial intelligence|ai stocks?|data cent(er|re)s?)\b", ("NQ=F",)),
          ("big tech", r"\b(apple|microsoft|amazon|alphabet|google|meta|tesla|broadcom|netflix)\b", ("NQ=F",)),
          ("gold itself", r"\b(gold (price|futures|hits|falls|drops|slides|jumps|surges|rall\w+)|bullion|spot gold)\b", ("GC=F",))]
SEARCH = ["stock market OR Nasdaq when:2d", "gold price when:2d", "Federal Reserve OR inflation when:2d", "tariffs OR sanctions when:2d", "Nvidia OR chip stocks when:2d", "missile OR ceasefire OR airstrike when:2d"]


def minute_px(sym):
    r = json.loads(P.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=7d&interval=1m", timeout=20))["chart"]["result"][0]
    return {datetime.fromtimestamp(t, P.NY).replace(second=0): c for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c}


def moves(px):
    """{minute: percent change over the last 5 minutes}, only where both prices exist."""
    return {t: (c / px[t - timedelta(minutes=SPAN)] - 1) * 100 for t, c in px.items() if t - timedelta(minutes=SPAN) in px}


def usual(mv):
    """The usual size of a 5-minute move for each half hour of the day, so the busy open isn't called a jump every day."""
    by = {}
    for t, v in mv.items():
        by.setdefault((t.hour, t.minute // 30), []).append(abs(v))
    every = median(abs(v) for v in mv.values())
    return {k: max(median(v), every * .5) if len(v) >= 40 else every for k, v in by.items()}


def find(px, floor, since):
    """Separate jumps, biggest first: [{at, start, move, times}]"""
    mv = moves(px)
    if len(mv) < 500:
        return []
    u = usual(mv)
    hot = [(abs(v) / u[(t.hour, t.minute // 30)], t, v) for t, v in mv.items() if t >= since and abs(v) >= floor]
    out = []
    for x, t, v in sorted((h for h in hot if h[0] >= BIG), reverse=True, key=lambda h: h[0]):
        if all(abs((t - o["at"]).total_seconds()) > 2700 for o in out):
            sign, start = 1 if v > 0 else -1, t - timedelta(minutes=SPAN)
            # the jump starts at its fastest minute, not at the first drift
            step = [(sign * (px[m] - px[m - timedelta(minutes=1)]), m) for m in (start + timedelta(minutes=i) for i in range(1, SPAN + 1)) if m in px and m - timedelta(minutes=1) in px]
            hour = px.get(t + timedelta(minutes=55))
            out.append({"at": t, "start": max(step)[1] if step else start, "move": v, "times": x, "from": px[start], "to": px[t],
                        "later": (hour / px[start] - 1) * 100 if hour else None})
    return out


def topic(sym, title):
    return next((name for name, rx, who in TOPICS if sym in who and re.search(rx, title, re.I)), None)


def headlines(now):
    urls = ["https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}) for q in SEARCH]
    urls += [u for _, fs in P.PUB_FEEDS for _, u in fs if "cointelegraph" not in u]
    with ThreadPoolExecutor(6) as ex:
        got = [i for x in ex.map(lambda u: P.rss_items(u, 100), urls) for i in x]
    return sorted((i for i in P.dedupe(got) if i["when"] and i["when"] <= now), key=lambda i: i["when"])


def cause(sym, j, news, events, others, base):
    """-> (what, how sure 0-3, why it thinks so)"""
    s, up, out = j["start"], j["move"] > 0, []
    for e in events:
        gap = (s - e["dt"]).total_seconds() / 60
        if not e["allday"] and -1 <= gap <= 6:
            out.append((3.5 if e["impact"] == "High" else 2.5, e["title"], f'It came out at {e["time"]}, {"the same minute" if abs(gap) < 1 else f"{gap:.0f} min before the jump"}.'))
        elif not e["allday"] and e["impact"] == "High" and 6 < gap <= 30:
            out.append((1.5, f'Aftershock of {e["title"]}', f'It came out at {e["time"]}, {gap:.0f} min before the jump. Traders may still have been reacting.'))
    near = {}
    for i in news:
        gap = (i["when"] - s).total_seconds() / 60
        k = topic(sym, i["title"])
        if k and -20 <= gap <= 20:
            near.setdefault(k, []).append((abs(gap), i))
    for k, xs in near.items():
        chance = base.get((sym, k), 1)                    # how often such a headline is around at any random moment
        if len(xs) >= 2 and chance < .2:
            out.append((2, f"News about {k}", f"{len(xs)} headlines within 20 minutes. That happens only {max(chance * 100, 1):.0f}% of the time."))
        elif chance < .5:
            out.append((1, f"Maybe news about {k}", "Only one headline within 20 minutes, which proves little." if len(xs) == 1 else f"{len(xs)} headlines within 20 minutes, but that happens {chance * 100:.0f}% of the time anyway."))
    if (s.hour, s.minute) in {(9, m) for m in range(30, 36)} and s.weekday() < 5:
        out.append((1, "The opening bell", "Stocks opened within these minutes, when overnight orders all hit at once."))
    out.sort(key=lambda x: -x[0])
    lead = [(m, n, v) for n, m, v in others if m <= -2]
    first = min(lead) if lead else None
    note = f"{first[1]} moved first, {-first[0]:.0f} min earlier ({first[2]:+.2f}%)." if first else ""
    same = {n: v for n, _, v in others}
    if not out:
        bonds, usd = same.get("10-year bonds"), same.get("The dollar")
        if first:
            out.append((1, "It followed " + {"The dollar": "the dollar", "Oil": "oil", "Gold": "gold"}.get(first[1], first[1]), "No news or data matched."))
        elif bonds and usd and bonds < 0 < usd and not up:
            out.append((1, "Interest rate worries", "Bonds fell and the dollar rose at the same time."))
        elif bonds and bonds > 0 and not up and sym == "NQ=F":
            out.append((1, "Nervous selling", "Money went into bonds at the same time."))
        else:
            out.append((0, "No clear cause", "No data release, headline or other market lines up. Big orders in a thin market can do this alone."))
    what, sure, why = out[0][1], int(out[0][0]), out[0][2]
    arts = sorted((x for k, xs in near.items() if k in what for x in xs), key=lambda x: x[0])[:2]
    return {"what": what, "sure": sure, "why": why, "note": note, "news": [{"t": i["title"], "s": i["source"], "u": i["link"], "at": i["when"].strftime("%-I:%M %p")} for _, i in arts]}


def calendar(now):
    """This week's US releases, or the last copy that loaded if the calendar site refuses. -> (events, could we see it?)"""
    ev = P.ff_events(now)
    if ev:
        P.save_state("jumps-cal", {"at": now.isoformat(), "ev": [dict(e, dt=e["dt"].isoformat()) for e in ev]})
        return ev, True
    old = P.load_state("jumps-cal", None)
    if old:
        P.save_state("jumps-cal", old)
        if now - datetime.fromisoformat(old["at"]) < timedelta(days=2):
            return [dict(e, dt=datetime.fromisoformat(e["dt"])) for e in old["ev"]], True
    return [], False


def data(now):
    syms = [*MAIN, *OTHERS]

    def one(s):
        try:
            return s, minute_px(s)
        except Exception:
            return s, {}
    with ThreadPoolExecutor(6) as ex:
        px = dict(ex.map(one, syms))
    if not any(px[s] for s in MAIN):
        raise ValueError("no 1-minute prices")
    since, news, (events, seen) = now - timedelta(hours=HOURS), headlines(now), calendar(now)
    mv = {s: moves(px[s]) for s in OTHERS if px[s]}
    us = {s: usual(v) for s, v in mv.items() if v}
    slots = [since + timedelta(minutes=30 * i) for i in range(HOURS * 2)]
    base = {}
    for sym in MAIN:
        tagged = [(topic(sym, i["title"]), i["when"]) for i in news]
        for k, _, who in TOPICS:
            if sym in who:
                ts = [w for n, w in tagged if n == k]
                base[(sym, k)] = sum(any(abs((w - s).total_seconds()) <= 1200 for w in ts) for s in slots) / len(slots)
    out = []
    for sym, (name, floor) in MAIN.items():
        for j in find(px[sym], floor, since)[:4]:
            others = []
            for s, n in [*OTHERS.items(), *((a, b[0]) for a, b in MAIN.items() if a != sym)]:
                m = mv.get(s) if s in OTHERS else moves(px[s])
                u = us.get(s) if s in OTHERS else usual(m) if m else None
                if not m or not u:
                    continue
                win = [(t, m[t]) for t in (j["at"] + timedelta(minutes=i) for i in range(-10, 4)) if t in m and abs(m[t]) >= 3 * u[(t.hour, t.minute // 30)]]
                if win:
                    others.append((n, (win[0][0] - (j["start"] + timedelta(minutes=1))).total_seconds() / 60, win[0][1]))
            out.append({"sym": sym, "name": name, "at": j["start"].isoformat(), "move": round(j["move"], 2), "pts": round(j["to"] - j["from"], 1), "times": round(j["times"], 1),
                        "later": None if j["later"] is None else round(j["later"], 2), **cause(sym, j, news, events, others, base)})
    return {"rows": sorted(out, key=lambda x: x["at"], reverse=True)[:8], "since": since.isoformat(), "news": len(news), "cal": seen}


CSS = """
.jx { border-top: 1px solid rgba(255,255,255,.1); padding: 10px 0; } .jx:first-of-type { border: 0; } .jxh { display: flex; flex-wrap: wrap; gap: 4px 9px; align-items: baseline; font-size: 13.5px; } .jxh b { font-size: 14.5px; }
.jxh span:last-child { margin-left: auto; font-size: 11.5px; padding: 2px 9px; border-radius: 999px; background: rgba(255,255,255,.14); } .jxh .s3 { background: #15803d !important; } .jxh .s2 { background: #b45309 !important; }
.jx p { margin: 4px 0; font-size: 12.5px; }
"""
SURE = ["No idea", "A guess", "Likely", "Quite sure"]


def card(now, I):
    global P
    P = I.P
    d, t = I.cached("jumps", .3, lambda: data(now), now, 1)
    if not d:
        return P.card("What just happened?", '<div class="dim">Minute-by-minute prices are unavailable right now.</div>', "", "wide", "i-jumps")
    body = ""
    for x in d["rows"]:
        when = datetime.fromisoformat(x["at"])
        later = "" if x["later"] is None else f' An hour later it was {x["later"]:+.2f}% from where it started.'
        links = "".join(f'<p class="dim"><a href="{P.esc(P.web(n["u"]))}">{P.esc(n["t"])}</a> · {P.esc(n["s"])} {n["at"]}</p>' for n in x["news"])
        body += (f'<div class="jx"><div class="jxh"><b>{P.esc(x["what"])}</b><span class="s{x["sure"]}">{SURE[x["sure"]]}</span></div>'
                 f'<p>{x["name"]} <b class="{"up" if x["move"] > 0 else "down"}">{x["move"]:+.2f}%</b> ({x["pts"]:+,.0f} points) in 5 minutes, {when:%a %-I:%M %p}. That is {x["times"]:.0f}x its usual move at that hour.{later}</p>'
                 f'<p class="dim">{P.esc(x["why"])} {P.esc(x["note"])}</p>{links}</div>')
    if body and not d["cal"]:
        body += '<div class="iwarn">The economic calendar could not be loaded, so a data release may be the real cause of a jump above.</div>'
    body = body or '<div class="ilead">Nothing unusual in the last 2 days. Nasdaq and gold made no sudden jumps.</div>'
    return P.card("What just happened?", f"<style>{CSS}</style>{body}", "Sudden 5-minute jumps in Nasdaq and gold over the last 2 days, matched to the economic calendar, headlines and other markets. "
                  "Things that happen together don't always cause each other, so read \"likely\" as likely. Prices and headlines can be 10 to 15 minutes late.", "wide", "i-jumps")
