"""
journal.py - the Trade Journal page of My OS: one entry per trading day (Nasdaq in the morning, gold that night),
written from the trade logs. No AI, free.

SAME FILE in my-os/panels/ and ai-trading-agent/myos-web/ (keep them identical).
"""
import json
import re
from datetime import datetime, timedelta

P = None
UNIT = {"nasdaq": {"pt": 2.0, "gap": 30.0, "name": "Nasdaq"}, "gold": {"pt": 10.0, "gap": 6.0, "name": "Gold"}}   # dollars a point per micro, points between targets
RISK_OK = 500.0          # a quarter of the $2,000 drawdown
FILLS = {"nasdaq": "paper-trading/select50k-fills.csv", "gold": "paper-trading/gold-fills.csv"}


def num(rx, text):
    m = re.search(rx, text)
    return float(m.group(1).replace(",", "")) if m else None


def grade(side, entry, stop, contracts, mk, why, ctx):
    """Fixed rules, the same for every trade: [(rule, passed, detail)] and a letter. None if too little is known."""
    text, u, out = " ".join(why), UNIT[mk], []
    line = num(r"\(([\d,]+\.?\d*)\) after the", text)
    body = num(r"body ([\d.]+)x", text)
    if body is not None:
        out.append(("Strong push", body >= 2, f"breakout candle {body:.1f}x the average (wants 2x)"))
    if line and entry:
        d = (entry - line) * (1 if side == "long" else -1)
        out.append(("Not chasing", d <= u["gap"], f"entered {d:.1f} points past the breakout line (wants {u['gap']:.0f} or less)"))
    if entry and stop:
        r = abs(entry - stop) * u["pt"] * contracts
        out.append(("Risk in bounds", r <= RISK_OK, f"${r:,.0f} at risk (wants ${RISK_OK:.0f} or less)"))
        out.append(("First target worth it", abs(entry - stop) <= u["gap"] * 1.5, f"stop {abs(entry - stop):.1f} points away, first target {u['gap']:.0f}"))
    if ctx:
        out.append(("No big news", not ctx.get("news"), ctx.get("news") or "nothing major that day"))
        if ctx.get("vix"):
            out.append(("Calm market", ctx["vix"] < 20, f"VIX {ctx['vix']:.1f} (wants under 20)"))
    core = [x for x in out if x[0] not in ("No big news", "Calm market")]
    if len(core) < 3:
        return out, None
    miss = sum(not ok for _, ok, _ in out)
    return out, "A+" if miss == 0 else "A" if miss == 1 else "B" if miss == 2 else "C"


def split(note):
    """The trades inside one day's log line: [(side, contracts, entry, time, legs)], with the stop legs included."""
    out = []
    for part in re.split(r"\(\d\) (?=long|short)", note)[1:] or [note]:
        x = P.parse_note(part)
        if not x:
            continue
        for m in re.finditer(r"stop (\d+) @ ([\d,]+\.?\d*) \((\d+:\d+)[^)]*?([+\-−]?)\$([\d,]+)\)", part):
            v = float(m.group(5).replace(",", ""))
            x["legs"].append({"leg": "Stop", "contracts": int(m.group(1)), "price": float(m.group(2).replace(",", "")), "time": m.group(3), "profit": -v if m.group(4) in "-−" and m.group(4) else v})
        out.append(x)
    return out


def slippage(mk):
    """{(day, trade number): [dollars lost to slippage, fills]} from real paper fills: the price the script sent against the price filled."""
    out = {}
    for r in P.read_csv(FILLS[mk]):
        try:
            d = abs(float(r["fill_price"]) - float(r["signal_price"])) * UNIT[mk]["pt"] * float(r["contracts"])
        except (ValueError, KeyError, TypeError):
            continue
        n = re.search(r"trade (\d)", r["note"] or "")
        x = out.setdefault((r["day"], int(n.group(1)) if n else 1), [0, 0])
        x[0] += d
        x[1] += 1
    return out


def load():
    rd = lambda f: json.loads((P.REPO / "paper-trading" / f).read_text()) if (P.REPO / "paper-trading" / f).exists() else {}
    det, ctx, out = rd("mamba-details.json"), {"nasdaq": rd("select50k-context.json"), "gold": rd("gold-context.json")}, []
    log = {}
    for r in P.read_csv("paper-trading/mamba.csv"):
        log.setdefault((r["day"], r["market"]), []).append(r)
    for mk, m in P.TRADE_MARKETS.items():
        slip = slippage(mk)
        for t in P.trades(m):
            d, c = det.get(f"{t['day']}|{mk}", {}), ctx[mk].get(t["day"]) or {}
            parts, rows = split(t["note"]), log.get((t["day"], mk), [])
            for i, x in enumerate(parts or [None]):
                e, one = dict(t, mk=mk, no=i + 1, of=max(len(parts), 1)), len(parts) < 2
                if x:
                    e.update(side=x["side"], contracts=x["contracts"], entry=x["price"], time=x["time"], legs=x["legs"])
                    if not one:
                        e["net"] = sum(l["profit"] for l in x["legs"])
                        near = [r for r in rows if r["direction"] == x["side"] and abs(float(r["entry"]) - x["price"]) < UNIT[mk]["gap"]]
                        e["stop"] = float(near[-1]["stop"]) if near else None
                        e["risk"] = abs(e["entry"] - e["stop"]) * UNIT[mk]["pt"] * e["contracts"] if near else None
                # the replay's reasons only belong to this trade if it took the same side; its after-the-fact numbers
                # only if it was the one real trade of the day
                same = bool(d.get("why")) and d["why"][0].lower().startswith(e["side"] or "?")
                real = same and one and t["kind"] in ("Paper", "Live eval", "Estimate")
                e.update(why=d["why"] if same else [], lessons=t["lessons"] if real else [], slip=slip.get((t["day"], i + 1)), counted=t["kind"] not in P.SCRIPT_KINDS,
                         ctx=c if real else {k: v for k, v in c.items() if k not in ("mfe", "mae", "ran_after")})
                e["checks"], e["grade"] = grade(e["side"], e["entry"], e["stop"], e["contracts"], mk, e["why"], c) if e["side"] else ([], None)
                out.append(e)
    # do the grades mean anything? the same rules on every trade in the permanent log
    test = {}
    for (day, mk), rows in log.items():
        r, d = rows[-1], det.get(f"{day}|{mk}")
        if mk in UNIT and d and len(rows) == 1:
            _, g = grade(r["direction"], float(r["entry"]), float(r["stop"]), 6, mk, d.get("why", []), None)
            if g:
                test.setdefault(g, []).append(float(r["net"]))
    return sorted(out, key=lambda t: (t["day"], t["mk"] == "gold")), test


def stopped(t):
    """How the trade ended, in words, and whether it was a losing stop-out."""
    legs = [l["leg"] for l in t["legs"]]
    if t["kind"] == "Live eval" and "TRADERSPOST" in t["note"].upper():
        return "Stopped out as planned, then a TradersPost order error opened a second trade by accident and that closed the account", True
    hit = [x for x in ("T1", "T2", "T3") if x in legs]
    if any("stop" in l.lower() for l in legs):
        return (f"Stopped out after {hit[-1]}" if hit else "Stopped out before any target"), t["net"] < 0
    return (f"Reached {hit[-1]}, then the runner closed" if hit else "Closed by the script"), False


def better(t):
    """What would have helped, from the numbers of this trade."""
    out, c, u, bad = list(t["lessons"]), t["ctx"], UNIT[t["mk"]], stopped(t)[1]
    if bad and c.get("mfe") is not None and c.get("traded") and not any(l["leg"] == "T1" for l in t["legs"]) and not any("never reached" in x for x in out):
        if c["mfe"] >= u["gap"] * .7:
            out.append(f"Price got {c['mfe']:.1f} points in your favour first. A smaller first target would have locked in some profit.")
        elif c["mfe"] <= u["gap"] * .2:
            out.append(f"Price only went {c['mfe']:.1f} points your way, so a different target would not have saved it. Only skipping the trade would have.")
        if not any("then price reached" in x or "After the stop" in x for x in out) and c.get("ran_after") and c["ran_after"] > u["gap"]:
            out.append(f"After the stop, price ran {c['ran_after']:.1f} points in your direction: right idea, stop too tight or entry too early.")
    if t["kind"] == "Live eval" and "TRADERSPOST" in t["note"].upper():
        out.insert(0, "Most of this loss was the order error, not the trade. It is fixed: the script now sends one exit signal per stop.")
    for name, ok, detail in t["checks"]:
        if bad and not ok and not (name == "Not chasing" and any("chasing" in x for x in out)):
            out.append({"Not chasing": "Waiting for a pullback to the breakout line would have meant a closer stop.", "Risk in bounds": "Fewer contracts would have kept the loss near $500.",
                        "Strong push": "The breakout candle was weak. Skipping weak pushes would have avoided it.", "No big news": f"It was a news day ({P.esc(detail)}). Sitting it out was an option.",
                        "Calm market": "The market was jumpy, which makes stops easier to hit.", "First target worth it": "The stop was much further away than the first target, so the odds had to be very good."}[name])
    return list(dict.fromkeys(out))


def entry_html(t):
    u, m = UNIT[t["mk"]], P.money
    how, bad = stopped(t)
    r = t["net"] / t["risk"] if t["risk"] else None
    cell = lambda a, b, c="": f'<div class="k"><div class="kl">{a}</div><div class="kv {c}">{b}</div></div>'
    h = (f'<div class="jt"><div class="jth"><b>{u["name"]}{f" · trade {t["no"]} of {t["of"]}" if t["of"] > 1 else ""}</b><span>{P.esc((t["side"] or "").title())} {t["contracts"]} at {t["entry"]:,.2f}{" · " + P.esc(str(t["time"])) if t["time"] else ""}</span>' if t["entry"] else
         f'<div class="jt"><div class="jth"><b>{u["name"]}</b><span></span>')
    h += (f'<em class="jg g{(t["grade"] or "x")[0]}">{t["grade"]} setup</em>' if t["grade"] else "") + "</div>"
    if not t["counted"]:
        h += '<div class="fine">A replay with newer rules. Shown here, not counted in your totals.</div>'
    h += '<div class="kgrid">' + cell("Result", m(t["net"]), "up" if t["net"] >= 0 else "down") + cell("Risked", m(t["risk"], False) if t["risk"] else "not logged") + cell("Result ÷ risk", f"{r:+.2f}R" if r is not None else "–")
    h += cell("Slippage", f'${t["slip"][0]:,.0f}' if t["slip"] else "estimated") + "</div>"
    if t["legs"]:
        h += '<table class="jl"><tr><th>Sold at</th><th>Contracts</th><th>Price</th><th>Time</th><th>Profit</th></tr>' + "".join(
            f'<tr><td>{P.esc(l["leg"])}</td><td>{l["contracts"]}</td><td>{l["price"]:,.2f}</td><td>{P.esc(str(l["time"]))}</td><td class="{"up" if l["profit"] >= 0 else "down"}">{m(l["profit"])}</td></tr>' for l in t["legs"]) + "</table>"
    h += f'<div class="jq">How it ended</div><p>{how}.</p>'
    h += '<div class="jq">Why we entered</div>' + ("<ul>" + "".join(f"<li>{P.esc(x)}</li>" for x in t["why"]) + "</ul>" if t["why"] else "<p class='dim'>The log has no entry reasons for this one.</p>")
    if t["checks"]:
        h += f'<div class="jq">Setup check{": why it is an " + t["grade"] if t["grade"] == "A+" else ""}</div><ul class="jc">' + "".join(f'<li>{"✅" if ok else "❌"} <b>{n}</b>: {P.esc(d)}</li>' for n, ok, d in t["checks"]) + "</ul>"
    b = better(t)
    if b:
        h += f'<div class="jq">{"How the stop-out could have been avoided" if bad else "What could be better"}</div><ul>' + "".join(f"<li>{P.esc(x)}</li>" for x in b) + "</ul>"
    c = t["ctx"]
    facts = [f"Best move {c['mfe']:+.1f} points, worst {c['mae']:+.1f}" if c.get("mfe") is not None and c.get("mae") is not None and c.get("traded") else "", f"VIX {c['vix']:.1f}" if c.get("vix") else "",
             f"First 15 minutes moved {c['first15_range']:.1f} points" if c.get("first15_range") else "", P.esc(c.get("news") or "")]
    facts = [f for f in facts if f]
    h += f'<div class="jq">Market that day</div><p>{" · ".join(facts)}</p>' if facts else ""
    return h + f'<details class="hot"><summary>Full log</summary><p class="dim">{P.esc(t["note"])}</p></details></div>'


def totals(ts):
    ts = [t for t in ts if t["counted"]]
    rs = [t["net"] / t["risk"] for t in ts if t["risk"]]
    return {"n": len(ts), "net": sum(t["net"] for t in ts), "win": sum(t["net"] > 0 for t in ts), "r": sum(rs) / len(rs) if rs else None, "best": max(ts, key=lambda t: t["net"], default=None), "worst": min(ts, key=lambda t: t["net"], default=None)}


def week_card(ts, now):
    mon = now.date() - timedelta(days=now.weekday())
    wk = [t for t in ts if t["day"] >= f"{mon:%Y-%m-%d}"]
    name = "This week"
    if not wk:
        mon -= timedelta(days=7)
        wk, name = [t for t in ts if t["day"] >= f"{mon:%Y-%m-%d}"], "Last week"
    a, al, m = totals(wk), totals(ts), P.money
    if not a["n"]:
        return P.card("Sunday report", '<div class="dim">No trades yet this week or last week.</div>', "", "wide", "j-week")
    k = lambda l, v, s, c="": f'<div class="k"><div class="kl">{l}</div><div class="kv {c}">{v}</div><div class="ks">{s}</div></div>'
    who = lambda t: f'{UNIT[t["mk"]]["name"]}, {datetime.strptime(t["day"], "%Y-%m-%d"):%a}'
    h = '<div class="kgrid">' + k(name, m(a["net"]), f'{a["win"]} of {a["n"]} trades won', "up" if a["net"] >= 0 else "down") + k("Best trade", m(a["best"]["net"]), who(a["best"]), "up" if a["best"]["net"] >= 0 else "down") + k("Worst trade", m(a["worst"]["net"]), who(a["worst"]), "up" if a["worst"]["net"] >= 0 else "down")
    h += k("Average result ÷ risk", f'{a["r"]:+.2f}R' if a["r"] is not None else "–", "1R = what you risked") + k("Since the start", m(al["net"]), f'{al["win"]} of {al["n"]} won', "up" if al["net"] >= 0 else "down") + "</div>"
    for mk, u in UNIT.items():
        x = totals([t for t in wk if t["mk"] == mk])
        h += f'<div class="jw"><span>{u["name"]}</span><b class="{"up" if x["net"] >= 0 else "down"}">{m(x["net"]) if x["n"] else "no trades"}</b></div>'
    tips = {}
    for t in wk:
        for n, ok, _ in t["checks"]:
            if not ok:
                tips[n] = tips.get(n, 0) + 1
    if tips:
        n, c = max(tips.items(), key=lambda x: x[1])
        h += f'<p>Most common miss: <b>{n}</b> failed on {c} of {sum(any(x[0] == n for x in t["checks"]) for t in wk)} trades.</p>'
    won, lost = [t["net"] for t in wk if t["counted"] and t["net"] > 0], [t["net"] for t in wk if t["counted"] and t["net"] < 0]
    if won and lost:
        h += f'<p>Average win <b class="up">{m(sum(won) / len(won))}</b>, average loss <b class="down">{m(sum(lost) / len(lost))}</b>.</p>'
    slip = [t["slip"][0] for t in wk if t["slip"]]
    if slip:
        h += f'<p>Slippage on {len(slip)} paper trades: <b>${sum(slip):,.0f}</b>. Paper fills are near perfect, so expect some with real money.</p>'
    end = mon + timedelta(days=6)
    h += f'<div class="fine">{f"Final for the week of {mon:%b %-d}." if now.date() >= end else f"Week of {mon:%b %-d} so far. The full report is ready Sunday, {end:%b %-d}."}</div>'
    return P.card("Sunday report", h, "Paper and script results, the same ones the Trading page counts. Replays made with newer rules are left out. The Dec 16 live loss is included in the start-to-date total.", "wide", "j-week")


def grade_card(test):
    rows = [(g, test[g]) for g in ("A+", "A", "B", "C") if test.get(g)]
    if not rows:
        return ""
    h = '<table class="jl"><tr><th>Grade</th><th>Trades</th><th>Won</th><th>Average</th></tr>' + "".join(
        f'<tr><td><em class="jg g{g[0]}">{g}</em></td><td>{len(v)}</td><td>{sum(x > 0 for x in v) / len(v) * 100:.0f}%</td><td class="{"up" if sum(v) >= 0 else "down"}">{P.money(sum(v) / len(v))}</td></tr>' for g, v in rows) + "</table>"
    h += ('<div class="jq">What makes an A+ setup</div><ul><li>The breakout candle is at least 2x the average size.</li><li>You get in close to the breakout line, not after a long run.</li>'
          f'<li>The stop risks ${RISK_OK:.0f} or less, and is at most 1.5x as far away as the first target.</li><li>No big news that day, and VIX is under 20.</li></ul>')
    top, low = rows[0], rows[-1]
    av = lambda v: sum(v) / len(v)
    few = min(len(top[1]), len(low[1])) < 20
    word = "There are too few trades in some grades to trust this yet." if few else "Better grades did make more so far." if av(top[1]) > av(low[1]) else "Better grades have not made more so far, so don't skip trades because of a grade."
    return P.card("Do better setups win more?", h + f'<p>{word}</p><div class="fine">The setup rules (without news and VIX) on {sum(len(v) for _, v in rows)} trades in your permanent log, replayed on Yahoo prices.</div>',
                  "The grade counts how many fixed rules a setup passed: A+ all, A one miss, B two, C three or more. The rules are common sense, not proven, so this table checks them.", "wide", "j-grade")


def build(panels):
    global P
    P = panels
    now = datetime.now(P.NY)
    ts, test = load()
    days = {}
    for t in ts:
        days.setdefault(t["day"], []).append(t)
    body = ""
    for i, (d, x) in enumerate(sorted(days.items(), reverse=True)):
        dt, net = datetime.strptime(d, "%Y-%m-%d"), sum(t["net"] for t in x if t["counted"])
        gold_day = dt.weekday() in P.WINDOWS["gold"]["days"]
        waiting = gold_day and not any(t["mk"] == "gold" for t in x) and now < (dt + timedelta(days=1, hours=4)).replace(tzinfo=P.NY)
        body += (f'<details class="card wide jd" id="j-{d}"{" open" if i == 0 else ""}><summary><span><b>{dt:%A, %b %-d}</b><small>{" + ".join(UNIT[t["mk"]]["name"] for t in x)}{" · gold still to come tonight" if waiting else ""}</small></span>'
                 f'<b class="{"up" if net >= 0 else "down"}">{P.money(net)}</b></summary>' + "".join(entry_html(t) for t in x) +
                 f'<div class="jq">My notes</div><textarea class="jn" data-d="{d}" rows="3" placeholder="What did you notice? Saved on this device only." aria-label="My notes for {dt:%b %-d}"></textarea></details>')
    (P.OUT / "journal.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{P.BRIEF_CSS}{P.EXTRA_CSS}{CSS}</style></head><body>
<header><div><div class="kicker">TRADE JOURNAL</div><h1>Every trade, and why</h1></div><div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<div class="dash">{week_card(ts, now)}{body or '<section class="card wide">No trades logged yet.</section>'}{grade_card(test)}</div>
<footer>Written from the scripts' own logs, no AI. Paper results. Hindsight always looks easy: test an idea in the What-if lab before changing a script.</footer>
<script>document.querySelectorAll('.jn').forEach(n => {{ const k = 'myos-journal-' + n.dataset.d; try {{ n.value = localStorage.getItem(k) || ''; }} catch (e) {{}}
  n.oninput = () => {{ try {{ n.value ? localStorage.setItem(k, n.value) : localStorage.removeItem(k); }} catch (e) {{}} }}; }});</script>
</body></html>""")


CSS = """
.dash { grid-template-columns: minmax(0, 1fr); } .dash > .card { min-width: 0; } .up { color: #4ade80; } .down { color: #f87171; }
.jd > summary { list-style: none; cursor: pointer; display: flex; justify-content: space-between; align-items: center; font-size: 15px; } .jd > summary::-webkit-details-marker { display: none; } .jd small { display: block; font-size: 11.5px; font-weight: 500; color: rgba(255,255,255,.68); }
.jt { background: rgba(0,0,0,.2); border: 1px solid rgba(255,255,255,.09); border-radius: 14px; padding: 12px; margin-top: 11px; } .jth { display: flex; flex-wrap: wrap; gap: 4px 9px; align-items: baseline; margin-bottom: 9px; } .jth b { font-size: 15px; } .jth span { font-size: 12px; color: rgba(255,255,255,.72); }
.jg { font-style: normal; font-size: 11.5px; font-weight: 750; padding: 2px 9px; border-radius: 999px; background: rgba(255,255,255,.14); } .jth .jg { margin-left: auto; } .jg.gA { background: #4ade80; color: #0c2414; } .jg.gB { background: #fbbf24; color: #2a1c02; } .jg.gC { background: #f87171; color: #2c0808; }
.jq { font-size: 12px; font-weight: 750; color: #f9b862; margin: 12px 0 3px; } .jt p, .dash p { margin: 4px 0; font-size: 12.5px; } .jt ul { margin: 3px 0; padding-left: 17px; font-size: 12.5px; } .jt li { margin: 3px 0; } .jt ul.jc { list-style: none; padding: 0; }
.jl { width: 100%; border-collapse: collapse; font-size: 12.5px; margin-top: 9px; font-variant-numeric: tabular-nums; } .jl th { font-size: 10.5px; color: rgba(255,255,255,.65); } .jl th, .jl td { text-align: right; padding: 5px 2px; border-bottom: 1px solid rgba(255,255,255,.08); } .jl th:first-child, .jl td:first-child { text-align: left; }
.jw { display: flex; justify-content: space-between; font-size: 13px; padding: 6px 2px; border-bottom: 1px solid rgba(255,255,255,.08); } .kgrid + .jw { margin-top: 8px; }
@media (max-width: 560px) { .kgrid { grid-template-columns: 1fr 1fr; } }
.jn { width: 100%; box-sizing: border-box; border-radius: 12px; border: 1px solid rgba(255,255,255,.18); background: rgba(0,0,0,.28); color: #fff; font: 16px/1.4 -apple-system, sans-serif; padding: 9px 11px; }
"""
