"""
labpages.py - pages for what the nightly checks found, in My OS (the same file sits next to build_panels.py on the Mac and panels.py for the phone):
  truth(), crash()   Trading page tabs: agents/truth_check.py and agents/crash_lab.py
  grades(), tag()    Insights card and warning labels: agents/self_grade.py
  proof()            Journal card: agents/trade_record.py
Only shows saved results. Nothing here changes a script or a trade.
"""
import json
from datetime import datetime
from statistics import mean

NEED = 20           # scored calls before a section gets a verdict
CSS = """
.xlt { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; } .xlt th { font-size: 10.5px; text-align: right; vertical-align: bottom; } .xlt td { text-align: right; padding: 7px 4px; border-top: 1px solid #ece9e2; vertical-align: top; }
.xlt th:first-child, .xlt td:first-child { text-align: left; } .xlt td small { display: block; font-size: 11px; color: #77736c; } .xlt tr.on td { background: #f6f4ef; font-weight: 650; }
.xlv { display: inline-block; font-size: 11px; font-weight: 700; padding: 1px 8px; border-radius: 999px; } .xlv.a { background: #dcfce7; color: #166534; } .xlv.b { background: #fef3c7; color: #92400e; } .xlv.c { background: #fee2e2; color: #991b1b; } .xlv { white-space: nowrap; }
@media (max-width: 560px) { .xhide { display: none; } }
"""


def saved(P, name):
    f = P.REPO / "paper-trading" / name
    return json.loads(f.read_text()) if f.exists() else None


def page(P, key, kicker, title, name, fn, foot):
    """A Trading page tab built from one saved file."""
    when = ""
    try:
        d = saved(P, name)
        if d:
            body = fn(P, d)
            when = f'Last ran {datetime.fromisoformat(d["at"]):%b %-d, %-I:%M %p} NY'
        else:
            body = '<p class="note">This has not run yet. It runs every night before the 9:30 AM open, New York time.</p>'
    except Exception as e:
        print(key, "page", type(e).__name__, str(e)[:160])
        body = '<p class="note">The results could not be read right now.</p>'
    return (f'<div class="mkt" id="m-{key}"><style>{CSS}</style><header><div><div class="kicker">{kicker}</div><h1>{title}</h1></div><div class="updated">{when}</div></header>'
            f'<section class="card">{body}{foot}</section></div>')


# ---------------------------------------------------------------- truth check

def size_table(P, rows):
    tr = "".join(f'<tr{" class=on" if i == 0 else ""}><td>{P.esc(r["name"])}</td><td class="{"good" if r["net"] >= 0 else "bad"}">{P.money(r["net"])}</td><td>{r["won"]} of {r["n"]}</td><td>${r["risk"]:,}</td></tr>' for i, r in enumerate(rows))
    return f'<table class="xlt"><tr><th>Chart size</th><th>Result</th><th>Trades won</th><th>Risk a trade</th></tr>{tr}</table>'


def truth_market(P, m):
    ts = m["trades"]
    five, one = sum(t["five"] for t in ts), sum(t["one"] for t in ts)
    off = [t for t in ts if abs(t["five"] - t["one"]) > 20]
    gap, usual = one - five, sum(abs(t["five"]) for t in ts) or 1
    word = ("The replays hold up." if abs(gap) < usual * .1 else "The replays look too good." if gap < 0 else "The replays look too harsh.")
    h = (f'<p><b>{word}</b> On the same {len(ts)} trades, the minute-by-minute result is {P.money(one)} against {P.money(five)} in the 5-minute replay. '
         f'{len(ts) - len(off)} of {len(ts)} trades came out the same (within $20).</p>')
    if off:
        h += ('<h3 class="wh">Trades that differ</h3><table class="xlt"><tr><th>Trade</th><th>5-minute replay</th><th>Minute by minute</th></tr>'
              + "".join(f'<tr><td>{datetime.strptime(t["day"], "%Y-%m-%d"):%b %-d}, {t["side"]} {t["time"]}<small>{"A target was hit before the stop, inside one candle" if t["one"] > t["five"] else "The stop was hit sooner than the replay saw"}</small></td>'
                        f'<td>{P.money(t["five"])}</td><td>{P.money(t["one"])}</td></tr>' for t in off[::-1][:12]) + "</table>")
    if m.get("ideas"):
        h += '<h3 class="wh">The researcher\'s ideas, minute by minute</h3>' + "".join(f'<p class="fine">{P.esc(i["words"])}: {P.money(i["one"])}, against {P.money(i["five"])} in the 5-minute replay ({i["n"]} trades).</p>' for i in m["ideas"])
    h += (f'<h3 class="wh">Would another chart size do better?</h3><p class="fine">After slippage, on the {m["days"]} days with 1-minute prices. This is a small sample.</p>{size_table(P, m["sizes"])}'
          f'<p class="fine" style="margin-top:12px">The 10-minute chart over a longer stretch, {m["long"]} days of 5-minute prices:</p>{size_table(P, m["sizes60"])}')
    return h


def truth(P):
    return page(P, "truth", "TRUTH CHECK", "Can you trust the replays?", "truth.json",
                lambda P, d: P.switcher([(P.TRADE_MARKETS[k]["name"], truth_market(P, m)) for k, m in d["markets"].items() if k in P.TRADE_MARKETS], "lt"),
                '<p class="fine"><b>How it works:</b> the what-ifs, size map and researcher replay 5-minute candles, which hide the order things happened in. This plays the same trades on 1-minute prices. A stop fills at the worse price '
                'if the market jumped past it. Yahoo only keeps 1-minute prices for about 30 days, so the app now saves them each night and this check grows.</p>'
                '<p class="fine"><b>Limits:</b> even 1-minute prices are a summary, and Yahoo can differ a little from TradingView. Real fills are in the journal\'s slippage card. Nothing here changes a script.</p>')


# ---------------------------------------------------------------- crash lab

def verdict(r):
    if r["net"] <= 0:
        return "c", "Loses money"
    if r["lost"] >= 1:
        return "b", "Loses accounts"
    return "a", "Holds up"


def crash_market(P, m):
    base, rows = m["rows"][0], m["rows"][1:]
    broke = [r for r in rows if verdict(r)[0] == "c"]
    s, tip = m["streak"], m["tip"]
    first = f'<b>What breaks it:</b> {", ".join(r["name"][0].lower() + r["name"][1:] if not r["name"].startswith("The 2") else r["name"] for r in broke)}.' if broke else "<b>Nothing here turned it into a loss.</b>"
    jump = f'It would stop making money if every stop filled about {tip["jump"]:g} points late.' if tip.get("jump") else ""
    tr = "".join(f'<tr{" class=on" if i == 0 else ""}><td>{P.esc(r["name"])}<small>{P.esc(r["what"])}</small></td><td class="{"good" if r["net"] >= 0 else "bad"}">{P.money(r["net"])}</td><td>${r["dip"]:,}</td><td class="xhide">${r["maxrisk"]:,}</td>'
                 f'<td><span class="xlv {verdict(r)[0]}">{verdict(r)[1]}</span></td></tr>' for i, r in enumerate(m["rows"]))
    odds = "".join(f'<tr><td>{k} losing days in a row</td><td>{s["odds"][k]}%</td></tr>' for k in ("3", "4", "5", "6", "7") if s["odds"].get(k))
    return (f'<p>{first} {jump}</p><table class="xlt"><tr><th>Market</th><th>60 days</th><th>Deepest dip</th><th class="xhide">Biggest risk</th><th></th></tr>{tr}</table>'
            f'<h3 class="wh">Losing streaks to expect</h3><p>A fresh account has ${s["room"]:,} to lose before the script stops trading. That is <b>{s["kill"]} typical losing days in a row</b>, or {s["bad"]} bad ones.</p>'
            f'<table class="xlt"><tr><th>In the next 3 months</th><th>Chance</th></tr>{odds}</table>')


def crash(P):
    return page(P, "crash", "CRASH LAB", "What would break the scripts?", "crash.json",
                lambda P, d: P.switcher([(P.TRADE_MARKETS[k]["name"], crash_market(P, m)) for k, m in d["markets"].items() if k in P.TRADE_MARKETS], "lc"),
                '<p class="fine"><b>How it works:</b> it replays the last 60 days with one thing made worse each time, after slippage, at 6 contracts. The crash rows stretch every move to match how big daily swings were back then compared with now. '
                '"Loses accounts" means at least one practice Select 50K account would have been lost on the way. The real scripts trade fewer contracts when 6 would risk more than $1,250, which this does not copy, so the biggest risks are overstated.</p>'
                '<p class="fine"><b>Limits:</b> these are bent copies of recent days, not real 2008 prices, which were never free at this detail. A real crash also has price gaps and trading halts. Streaks assume days come in random order, and real losing days can bunch up more. Nothing here changes a script.</p>')


# ---------------------------------------------------------------- the app grades itself

SECTIONS = [("next", "Next up: stocks", "stock", "i-next"), ("hot", "Hot this week: stocks", "stock", "i-next"), ("nextcoin", "Next up: crypto", "coin", "i-next"), ("hotcoin", "Hot this week: coins", "coin", "i-next"),
            ("insider", "Insider buying", "stock", "i-insider"), ("like", "Days like today", "day", "i-like")]


def results(calls, sec, kind):
    """-> [(n scored, average against the market, share that beat it)] for the short and the long look"""
    out = []
    for n in {"stock": ("5", "21"), "coin": ("7", "30")}.get(kind, ("0",)):
        r = [c["res"][n] for c in calls if c["sec"] == sec and (c.get("res") or {}).get(n)]
        if kind == "day":
            out.append((len(r), None, mean(x["right"] for x in r) if r else None))
        else:
            d = [x["us"] - x["mkt"] for x in r]
            out.append((len(d), mean(d) if d else None, mean(x > 0 for x in d) if d else None))
    return out


def mark(kind, res):
    n, avg, share = max(res, key=lambda x: (x[0] >= NEED, res.index(x)))          # the longest look that has enough scores
    if n < NEED:
        return "b", "Too early"
    if kind == "day":
        return ("a", "Working") if share >= .56 else ("c", "Not working") if share <= .5 else ("b", "Mixed")
    return ("a", "Beating the market") if avg > 0 and share >= .55 else ("c", "Losing to the market") if avg < 0 and share < .5 else ("b", "Mixed")


def tag(P, cid):
    """A warning for a section that keeps being wrong ('' if it is fine or still too early)."""
    try:
        calls = (saved(P, "app-calls.json") or {}).get("calls", [])
        bad = [name for sec, name, kind, c in SECTIONS if c == cid and mark(kind, results(calls, sec, kind))[0] == "c"]
        how = "been right no more often than a coin flip" if cid == "i-like" else "been doing worse than simply holding the market"
        return f'<div class="iwarn"><b>Warning:</b> {" and ".join(bad)} {"has" if len(bad) == 1 else "have"} {how}. See "The app grades itself" below.</div>' if bad else ""
    except Exception:
        return ""


def grades(P):
    d = saved(P, "app-calls.json")
    if not d:
        return P.card("The app grades itself", '<div class="dim">Nothing saved yet. It starts with the first nightly run.</div>', "", "wide", "i-grades")
    calls, rows = d["calls"], ""
    for sec, name, kind, _ in SECTIONS:
        mine, res = [c for c in calls if c["sec"] == sec], results(calls, sec, kind)
        k, word = mark(kind, res)
        if not mine:
            det = "No calls saved yet"
        elif not any(n for n, _, _ in res):
            det = f'{len(mine)} call{"s" if len(mine) != 1 else ""} saved, first score {"the next trading day" if kind == "day" else "after 5 trading days" if kind == "stock" else "after 7 days"}'
        elif kind == "day":
            det = f'Right on {res[0][2] * 100:.0f}% of {res[0][0]} days'
        else:
            lab = ("1 week", "1 month")
            det = " · ".join(f'{lab[i]}: {a:+.1f}% against the market, ahead {s * 100:.0f}% of {n} times' for i, (n, a, s) in enumerate(res) if n)
        rows += f'<div class="gx"><span><b>{name}</b><small>{det}</small></span><em class="xlv {k}">{word}</em></div>'
    since = min(c["said"] for c in calls)[:10]
    return P.card("The app grades itself", f'<style>{CSS}.gx {{ display: flex; justify-content: space-between; gap: 10px; align-items: center; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,.09); font-size: 13px; }} .gx small {{ display: block; font-size: 12px; opacity: .72; }} .gx em {{ font-style: normal; white-space: nowrap; }}</style>'
                  f'<div class="ilead">Every morning the app writes down what these sections say, then checks later if they were right. Saved since {datetime.strptime(since, "%Y-%m-%d"):%b %-d}.</div>{rows}'
                  f'<div class="fine">A section gets a verdict after {NEED} scored calls. One that keeps losing to the market gets a warning at the top.</div>',
                  "Stocks are compared with the S&P 500 and coins with Bitcoin, using the top 10 names each time. Saved calls are never changed. Daily calls overlap, so 20 of them are worth less than 20 separate tests. Costs are not counted.", "wide", "i-grades")


# ---------------------------------------------------------------- tamper-proof record

CHECK_JS = """<script>
(() => { const b = document.getElementById('prgo'), o = document.getElementById('prout'); if (!b) return;
  const rows = JSON.parse(document.getElementById('prdata').textContent);
  const text = d => '{' + Object.keys(d).sort().map(k => JSON.stringify(k) + ':' + JSON.stringify(d[k])).join(',') + '}';
  b.onclick = async () => {
    if (!(window.crypto && crypto.subtle)) { o.textContent = 'This window cannot run the check. Open the phone version in a browser and try there.'; return; }
    let prev = '0'.repeat(64);
    for (let i = 0; i < rows.length; i++) { const r = rows[i];
      const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode([prev, r.at, r.type, text({ ...r.data, id: r.id })].join('|')));
      const x = [...new Uint8Array(h)].map(v => v.toString(16).padStart(2, '0')).join('');
      if (r.prev !== prev || x !== r.hash) { o.textContent = 'Line ' + (i + 1) + ' does not match. It was changed after it was recorded.'; return; }
      prev = x; }
    o.textContent = 'All ' + rows.length + ' lines match. Nothing was changed after it was recorded.'; };
})();</script>"""


def proof(P):
    try:
        d = saved(P, "trade-record.json")
        if not d or not d["rows"]:
            return P.card("Proof", '<div class="dim">The record starts with the first nightly run.</div>', "", "wide", "j-proof")
        rows, st = d["rows"], d.get("stamps") or []
        done = sum(s["done"] for s in st)
        first = datetime.fromisoformat(rows[0]["at"].replace("Z", "+00:00")).astimezone(P.NY)
        fixed = sum(r["type"] != "trade" for r in rows)
        names = {"trade": "", "corrected": " · corrected", "removed": " · removed"}
        last = "".join(f'<div class="jw"><span>{r["id"].split("|")[0][5:]} {P.TRADE_MARKETS.get(r["id"].split("|")[1], {}).get("name", "")}{names[r["type"]]}</span><span>{P.money(float(r["data"]["result"] or 0))}</span><span style="font-family:ui-monospace,monospace">{r["hash"][:10]}</span></div>' for r in rows[::-1][:8])
        data = json.dumps(rows, separators=(",", ":")).replace("</", "<\\/")
        stamp = (f"{len(st)} public timestamp{'s' if len(st) != 1 else ''}, {done} finished" if st else "The first public timestamp comes with the next nightly run")
        return P.card("Proof", f'<div>{len(rows)} lines recorded since {first:%b %-d}, {fixed} corrected or removed. {stamp}.</div>{last}'
                      f'<p><button class="sw on" id="prgo">Check every line now</button></p><p id="prout" aria-live="polite"></p>'
                      f'<p class="dim">Trades before {first:%b %-d} were added that day, so the record only proves they have not changed since. Most of these are paper trades or TradingView estimates, and each line says which. This proves nothing was edited, not that real money was made.</p>'
                      f'<script type="application/json" id="prdata">{data}</script>{CHECK_JS}',
                      "Each line gets a fingerprint made from the trade and the line before it, so changing one old number breaks every line after it. The newest fingerprint is stamped on the Bitcoin blockchain with OpenTimestamps, a free service. "
                      "Only the fingerprint is sent. Anyone can check the files in paper-trading/proofs on opentimestamps.org.", "wide", "j-proof")
    except Exception as e:
        print("proof card", type(e).__name__, str(e)[:120])
        return P.card("Proof", '<div class="dim">The record could not be read right now.</div>', "", "wide", "j-proof")
