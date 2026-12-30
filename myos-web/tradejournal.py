"""
tradejournal.py - the Trade Journal page of My OS: one entry per trading day (Nasdaq in the morning, gold that night),
written from the trade logs. No AI, free.

SAME FILE in my-os/panels/ and ai-trading-agent/myos-web/ (keep them identical).
"""
import json
import random
import re
from datetime import datetime, timedelta

P = None
PROVEN = None            # do better grades win more in the replay? set by build()
UNIT = {"nasdaq": {"pt": 2.0, "gap": 30.0, "name": "Nasdaq"}, "gold": {"pt": 10.0, "gap": 6.0, "name": "Gold"}}   # dollars a point per micro, points between targets
# expected real slippage in dollars per contract, each way (the same as paper-trading/script-results.csv), and one tick in dollars
SLIP, TICK = {"nasdaq": 1.5, "gold": 2.0}, {"nasdaq": .5, "gold": 1.0}
RISK_OK = 500.0          # a quarter of the $2,000 drawdown
# the same limits the CEO check uses for "Ready to run on its own?" (agents/ceo.py)
READY_DAYS, READY_PF, READY_WORST = 15, 1.3, -1250
MIN_N = 8                # fewer trades than this proves nothing
LATE = {"nasdaq": "10:15", "gold": "21:30"}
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


def slip_cost(t):
    """(slippage to expect with real money, how much of it is still to come off this result)."""
    est = SLIP[t["mk"]] * t["contracts"] * 2
    # TradingView estimates already have it taken off, and the live day had real fills
    return est, est if t["kind"] in ("Paper", "TV result") else 0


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


def gold_reasons(t, facts):
    """Why a gold trade was taken, from the replay of the same trade. The log described the wrong candle until Dec 24, 2026."""
    mins = lambda x: int(x.split(":")[0]) * 60 + int(x.split(":")[1])
    for f in facts:
        if f["day"] == t["day"] and f["side"] == t["side"] and t["time"] and t["entry"] and abs(f["entry"] - t["entry"]) < 3:
            if abs((mins(f["time"]) - mins(str(t["time"]))) % 720) in (*range(0, 11), *range(709, 720)):
                hi = "high" if t["side"] == "long" else "low"
                return [f"{t['side'].title()}: price broke the last 30 minutes' {hi} ({f['line']:.2f}) after the 20:00 open.",
                        f"The breakout candle had a body {f['push']:.1f}x the average of the 6 candles before it (gold needs at least 1.5x).", "It entered when that candle closed.",
                        f"Stop at the breakout candle's far end ({f['stop']:.2f}, {abs(f['entry'] - f['stop']):.2f} points of risk)."], f["stop"]
    return [x for x in t["why"] if "breakout candle closed at" not in x and "next candle" not in x], None


def load(lab=None):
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
                # TradingView results: only when the log made the same trade (same entry, same targets reached)
                g, hits = UNIT[mk]["gap"] * (1 if e["side"] == "long" else -1), lambda names: sorted(n for n in names if re.fullmatch("T[123]", n))
                near = bool(d.get("targets") and e["entry"] and abs(d["targets"][0] - g - e["entry"]) < abs(g) * .2 and hits(f["what"] for f in d.get("fills", [])) == hits(l["leg"] for l in e["legs"]))
                real = same and (near if t["kind"] not in ("Paper", "Live eval", "Estimate") else one)
                e.update(why=d["why"] if same else [], lessons=[y for y in d.get("lessons", []) if not (e["net"] < 0 and "locked in the profit" in y)] if real else [], slip=None if t["kind"] == "TV result" else slip.get((t["day"], i + 1)), counted=t["kind"] not in P.SCRIPT_KINDS,
                         ctx=c if real else {k: v for k, v in c.items() if k not in ("mfe", "mae", "ran_after")})
                if mk == "gold":
                    e["why"], stop = gold_reasons(e, ((lab or {}).get("gold") or {}).get("facts", []))
                    if stop and not e["stop"]:
                        e.update(stop=stop, risk=abs(e["entry"] - stop) * UNIT[mk]["pt"] * e["contracts"])
                e["ratios"] = ((lab or {}).get("taken") or {}).get(f"{t['day']}|{mk}|{i + 1}")
                if e["ratios"]:            # the real stop, read from the entry candle (the log's replay sometimes used another candle)
                    e.update(stop=e["ratios"]["stop"], risk=e["ratios"]["risk"])
                    e["why"] = e["why"] or e["ratios"].get("why", [])
                if mk == "nasdaq" and e["stop"] and e["entry"] and abs(abs(e["entry"] - e["stop"]) - 60) < .01:
                    e["why"] = e["why"] + ["The script caps the stop at 60 points, so that is what it risked."] if e["why"] else []
                e["fact"] = next((f for f in ((lab or {}).get(mk) or {}).get("facts", []) if f["day"] == t["day"] and f["side"] == e["side"] and e["entry"] and abs(f["entry"] - e["entry"]) < abs(g) * .2), None)
                e["checks"], e["grade"] = grade(e["side"], e["entry"], e["stop"], e["contracts"], mk, e["why"], c) if e["side"] else ([], None)
                out.append(e)
    return sorted(out, key=lambda t: (t["day"], t["mk"] == "gold"))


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
    fine = any(n == "Not chasing" and ok for n, ok, _ in t["checks"])
    out, c, u, bad = [x for x in t["lessons"] if not (fine and "chasing a stretched move" in x)], t["ctx"], UNIT[t["mk"]], stopped(t)[1]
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


def rule_effect(facts, hit):
    """What skipping some trades would have done in the 60-day replay: (how many, dollars, helped in both halves)."""
    out, mid = [f for f in facts if hit(f)], facts[len(facts) // 2]["day"] if facts else ""
    a, b = -sum(f["net"] for f in out if f["day"] < mid), -sum(f["net"] for f in out if f["day"] >= mid)
    return len(out), a + b, a > 0 and b > 0


def skip_words(facts, hit, what):
    n, v, both = rule_effect(facts, hit)
    if n < MIN_N:
        return f"Not enough trades like this yet to know if skipping {what} helps ({n} in the 60-day replay)."
    if v <= 0:
        return f"Leave it. Skipping {what} would have cost {P.money(-v, False)} over the 60-day replay, because the good ones pay for the bad ones."
    return f"Skipping {what} would have made {P.money(v, False)} more over the 60-day replay" + (", in both halves of it. Worth testing on paper." if both else ", but only in one half of it, so it could be luck. Keep watching.")


def flagged():
    """The gold trades the user put on the fake-out watch list: {(day, "8:00")}: why."""
    f, out = P.REPO / "paper-trading" / "select50k-notes.md", {}
    if f.exists():
        for m in re.finditer(r"^\| \w{3} (\w{3} \d+, \d{4}), (\d+:\d+) PM \|[^|]*\|[^|]*\| ([^|]+) \|", f.read_text(), re.M):
            out[(datetime.strptime(m.group(1), "%b %d, %Y").strftime("%Y-%m-%d"), m.group(2))] = m.group(3).strip()
    return out


def problems(t, ts, lab, notes):
    """What went wrong in one trade: [(key, name, what happened, the fix, what to do next time)]. Fixed rules, no AI."""
    u, mk, m, out = UNIT[t["mk"]], t["mk"], P.money, []
    facts = ((lab or {}).get(mk) or {}).get("facts", [])
    names, bad = [l["leg"] for l in t["legs"]], t["net"] < 0
    hits = [n for n in names if re.fullmatch("T[123]", n)]
    lost = -sum(l["profit"] for l in t["legs"] if l["leg"] == "Stop")
    best = t["fact"]["best"] / (u["pt"] * 6) if t.get("fact") else t["ctx"].get("mfe")
    if t["kind"] == "Live eval" and "TRADERSPOST" in t["note"].upper():
        out.append(("order", "The order system opened a trade by accident", "The stop worked, but four exit alerts went out in the same second. TradersPost turned them into a new trade the script never asked for, and that closed the account.",
                    "Fixed. The script now sends one exit signal per stop, and exits can only close a trade.",
                    "After every exit, check that the account shows 0 contracts. If it doesn't, close the position by hand, switch off the TradersPost subscription, then find the cause before trading again."))
    elif bad and not hits and t["legs"]:
        near = best is not None and best >= u["gap"] * .7
        what = "Price hit the stop before Target 1, so all the contracts lost." + (f" The best it got was {best:.1f} of the {u['gap']:.0f} points it needed." if best is not None else "")
        ran = next((x for x in t["lessons"] if x.startswith("After the stop")), "")
        if ran:
            what += " " + ran.split(" The stop (")[0]
        fix = ("Already changed on Dec 27: the first stop sits past two candles instead of one. This result includes that, and price still hit it." if mk == "gold" else "The stop is already capped at 60 points, about $720. Some full losses are part of the plan.")
        out.append(("full", "So close to Target 1, then a full loss" if near else "Right idea, stopped out too early" if ran else "Stopped out before Target 1", what, fix,
                    "Let the stop do its job and don't jump back in by hand. " + ("The script can try once more that night, with half the contracts." if mk == "gold" else "The script takes one trade a day, so the day is done.")))
    if hits and lost > 0 and t["net"] < u["gap"] * u["pt"] * 2:
        kept = sum(l["profit"] for l in t["legs"] if l["leg"] in hits)
        out.append(("giveback", f"Reached Target {hits[-1][1]}, then gave it back", f"We banked {m(kept, False)}, then the rest was stopped out for {m(-lost)}. The trade ended at {m(t['net'])}.",
                    "Already limited since Dec 24: after Target 1 the stop moves to 2 points behind the entry. Moving it right to the entry was tested on Dec 30 and made about the same." if mk == "gold" else
                    "Being tested now. Moving the stop to the entry after Target 1 made $9,229 on TradingView from Nov 2 to Dec 29, against $8,516 with the original, with a smaller biggest dip. The new version runs next to the original on its own tracker from Dec 30 (Trading, NQ stop to entry).",
                    "Don't move the stop by hand. Note the day here, so the count here shows whether it keeps happening."))
    ran = next((x for x in t["lessons"] if x.startswith("The last contracts were stopped")), "")
    if ran and not bad:
        out.append(("runner", "Got out before the biggest part of the move", ran.split(" A looser stop")[0], "Leave it. A trade that locks in profit will sometimes miss the rest of a move, and this one still made money.", "Take the win. Don't chase the move by buying or selling again."))
    if t["no"] > 1 and bad:
        first = next((x for x in ts if x["day"] == t["day"] and x["mk"] == mk and x["no"] == 1), None)
        if first and first["net"] < 0:
            out.append(("second", "Lost twice in one night", f"The first trade lost {m(-first['net'], False)}, then the second lost {m(-t['net'], False)}" + (" going the same way." if first["side"] == t["side"] else " going the other way."),
                        "Fixed on Dec 29: a second try after a loss uses 3 contracts instead of 6. This result already shows it at half size.", "Two tries is the limit. Stop for the night and look at it in the morning."))
    if bad:
        c = {n: (ok, d) for n, ok, d in t["checks"]}
        miss = lambda n: n in c and not c[n][0]
        if miss("Not chasing"):
            out.append(("chase", "Got in late, after a big move", c["Not chasing"][1].split(" (wants")[0].capitalize() + ".", skip_words(facts, lambda f: f["chase"] > u["gap"], "late entries"), "Expect a wider stop and a bigger loss when this shows up. Don't add contracts."))
        if miss("Risk in bounds"):
            out.append(("risk", "A lot of money at risk", f"The stop put {m(t['risk'], False)} on the line. A quarter of the $2,000 drawdown is $500.", skip_words(facts, lambda f: f["risk"] > RISK_OK, f"trades risking over ${RISK_OK:.0f}"),
                        "If the account has less than about $1,000 of room left, sit the next one out or use fewer contracts."))
        if miss("Strong push"):
            out.append(("weak", "The breakout was weak", c["Strong push"][1].split(" (wants")[0].capitalize() + ".", skip_words(facts, lambda f: f["push"] is not None and f["push"] < 2, "weak breakouts"), "Be ready for it to turn around. Don't add contracts."))
        if miss("No big news"):
            out.append(("news", "It was a big news day", str(c["No big news"][1]), "No fix in the script. News days are marked in the calendar on the Daily Brief.", "Check the calendar before the session. Sitting out a big release is always an option."))
    why = notes.get((t["day"], str(t["time"]))) if mk == "gold" else None
    if why:
        n = sum(1 for d, h in notes if h == "8:00")
        out.append(("flag", "You marked this one as a trade to avoid", why, f"Your rule from Dec 30: if one more night gets in on the 8:00 PM candle and goes wrong, we test the version that skips it. {n} on the list so far." if str(t["time"]) == "8:00" else "Fixed on Dec 29: a second try after a loss is half size.",
                    "Tell Claude which night it was, and it goes on the list."))
    return out


def problem_html(t, seen):
    if not t["counted"] or not t["legs"] and not t["problems"]:
        return ""
    if not t["problems"]:
        return '<div class="jq">Problems and fixes</div><p>No problems with this one. The plan worked, so do the same next time.</p>'
    h = '<div class="jq">Problems and fixes</div>'
    for key, name, what, fix, again in t["problems"]:
        what = re.sub(r"\bby ([01]\d|2[0-3]):([0-5]\d)", lambda x: f"by {int(x.group(1)) % 12 or 12}:{x.group(2)} {'AM' if int(x.group(1)) < 12 else 'PM'}", what)
        x = seen[(t["mk"], key)]
        total = seen[(t["mk"], "all")]
        days = ", ".join(dict.fromkeys(f"{datetime.strptime(d, '%Y-%m-%d'):%b %-d}" for d in x))
        h += (f'<div class="jpb"><b>{P.esc(name)}</b><dl><dt>What happened</dt><dd>{P.esc(what)}</dd><dt>The fix</dt><dd>{P.esc(fix)}</dd><dt>If it happens again</dt><dd>{P.esc(again)}</dd>'
              f'<dt>Times it hurt</dt><dd>{len(x)} of {total} {UNIT[t["mk"]]["name"]} trades ({days})</dd></dl></div>')
    return h


def month_cal(days, now):
    """The month calendar. Clicking a day shows that day's card."""
    m, first, last = P.money, datetime.strptime(min(days), "%Y-%m-%d").date().replace(day=1), max(now.date(), datetime.strptime(max(days), "%Y-%m-%d").date())
    nets = {d: sum(t["net"] for t in x if t["counted"]) for d, x in days.items()}
    top, months, mo = max([abs(v) for v in nets.values()] + [1]), [], first
    while mo <= last:
        nxt = (mo.replace(day=28) + timedelta(days=4)).replace(day=1)
        mine = {d: v for d, v in nets.items() if d.startswith(f"{mo:%Y-%m}")}
        cells = "".join(f'<i class="jcw">{w}</i>' for w in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")) + "<i></i>" * mo.weekday()
        d = mo
        while d < nxt:
            k = d.isoformat()
            if k in days:
                v, a = nets[k], .22 + min(abs(nets[k]) / top, 1) * .5
                names = " + ".join(dict.fromkeys(UNIT[t["mk"]]["name"] for t in days[k]))
                cells += (f'<button class="jcd" data-d="{k}" style="background:rgba({"34,160,84" if v >= 0 else "214,58,58"},{a:.2f})" aria-label="{d:%A, %B %-d}: {m(v)}, {names}">'
                          f'<small>{d.day}</small><b>{m(v).replace('$', '<u>$</u>')}</b><em>{names}</em></button>')
            else:
                cells += f'<span class="jcd off"><small>{d.day}</small></span>'
            d += timedelta(days=1)
        won, tot = sum(v > 0 for v in mine.values()), sum(mine.values())
        months.append(f'<div class="jmo" data-m="{mo:%Y-%m}" hidden><div class="jmh"><button class="jmb" data-go="-1" aria-label="Earlier month">‹</button><b>{mo:%B %Y}</b><button class="jmb" data-go="1" aria-label="Later month">›</button>'
                      f'<span>{f"{won} of {len(mine)} days won" if mine else "No trades yet"}</span><b class="{"up" if tot >= 0 else "down"}">{m(tot) if mine else ""}</b></div><div class="jcg">{cells}</div></div>')
        mo = nxt
    return P.card("Pick a day", "".join(months) + '<p class="dim">Click a day to see its trades: the profit, why we got in, what went wrong, how to fix it and what to do next time.</p>',
                  "Nasdaq and gold together. A gold night counts on the day it started. Dec 16 is the live account; everything after it is paper or TradingView results.", "wide", "j-cal")


def entry_html(t, seen):
    u, m = UNIT[t["mk"]], P.money
    how, bad = stopped(t)
    r = t["net"] / t["risk"] if t["risk"] else None
    cell = lambda a, b, c="": f'<div class="k"><div class="kl">{a}</div><div class="kv {c}">{b}</div></div>'
    h = (f'<div class="jt"><div class="jth"><b>{u["name"]}{f" · trade {t["no"]} of {t["of"]}" if t["of"] > 1 else ""}</b><span>{P.esc((t["side"] or "").title())} {t["contracts"]} at {t["entry"]:,.2f}{" · " + P.esc(str(t["time"])) if t["time"] else ""}</span>' if t["entry"] else
         f'<div class="jt"><div class="jth"><b>{u["name"]}</b><span></span>')
    h += (f'<em class="jg g{(t["grade"] or "x")[0]}">{t["grade"]} by the textbook</em>' if t["grade"] else "") + "</div>"
    if not t["counted"]:
        h += '<div class="fine">A replay with newer rules. Shown here, not counted in your totals.</div>'
    h += '<div class="kgrid">' + cell("Result", m(t["net"]), "up" if t["net"] >= 0 else "down") + cell("Risked", m(t["risk"], False) if t["risk"] else "not logged") + cell("Result ÷ risk", f"{r:+.2f}R" if r is not None else "–")
    est, due = slip_cost(t)
    live = t["kind"] == "Live eval"
    h += cell("Slippage", "in the result" if live else f"~${est:,.0f}") + "</div>"
    if not live:
        h += (f'<div class="fine">Slippage: paper recorded ${t["slip"][0]:,.0f}, a real account would lose about ${est:,.0f}. After it: <b>{m(t["net"] - due)}</b>.</div>' if due and t["slip"] else
              f'<div class="fine">Slippage: about ${est:,.0f} with real money. After it: <b>{m(t["net"] - due)}</b>.</div>' if due else f'<div class="fine">Slippage: about ${est:,.0f}, already taken off this result.</div>')
    if t["legs"]:
        h += '<table class="jl"><tr><th>Sold at</th><th>Contracts</th><th>Price</th><th>Time</th><th>Profit</th></tr>' + "".join(
            f'<tr><td>{P.esc(l["leg"])}</td><td>{l["contracts"]}</td><td>{l["price"]:,.2f}</td><td>{P.esc(str(l["time"]))}</td><td class="{"up" if l["profit"] >= 0 else "down"}">{m(l["profit"])}</td></tr>' for l in t["legs"]) + "</table>"
    h += f'<div class="jq">How it ended</div><p>{how}.</p>'
    h += '<div class="jq">Why we entered</div>' + ("<ul>" + "".join(f"<li>{P.esc(x)}</li>" for x in t["why"]) + "</ul>" if t["why"] else "<p class='dim'>The log has no entry reasons for this one.</p>")
    if t["checks"]:
        h += f'<div class="jq">Setup check{": why it is an " + t["grade"] if t["grade"] == "A+" else ""}</div><ul class="jc">' + "".join(f'<li>{"✅" if ok else "❌"} <b>{n}</b>: {P.esc(d)}</li>' for n, ok, d in t["checks"]) + "</ul>"
        if t["grade"] and PROVEN is False:
            h += '<div class="fine">These are textbook rules. In the 60-day replay, better grades did not win more, so a low grade is not a reason to skip a trade.</div>'
    if t.get("ratios"):
        r = t["ratios"]["r"]
        top = max(r, key=r.get)
        h += ('<div class="jq">If we had used one target</div><div class="jrat">' + "".join(f'<span{" class=on" if n == top and v > t["net"] else ""}><small>{n}</small><b class="{"up" if v >= 0 else "down"}">{m(v)}</b></span>' for n, v in r.items())
              + f'</div><div class="fine">Reward : risk, all {t["contracts"]} contracts at one target ("with 2" uses a third of them). The script made {m(t["net"])}.</div>')
    b = better(t)
    if b:
        h += f'<div class="jq">{"What could have gone better" if bad else "What could be better"}</div><ul>' + "".join(f"<li>{P.esc(x)}</li>" for x in b) + "</ul>"
        if t["problems"]:
            h += '<div class="fine">This is hindsight on one trade. The fixes below are checked against 60 days of trades, so go by those.</div>'
    h += problem_html(t, seen)
    c = t["ctx"]
    facts = [f"Best move {c['mfe']:+.1f} points, worst {c['mae']:+.1f}" if c.get("mfe") is not None and c.get("mae") is not None and c.get("traded") else "", f"VIX {c['vix']:.1f}" if c.get("vix") else "",
             f"First 15 minutes moved {c['first15_range']:.1f} points" if c.get("first15_range") else "", P.esc(c.get("news") or "")]
    if c.get("mfe") and c.get("traded") and c["mfe"] > 0:
        top = c["mfe"] * u["pt"] * t["contracts"]
        if top >= t["net"] > 0:
            facts.insert(1, f"kept {t['net'] / top * 100:.0f}% of the ${top:,.0f} it was up at its best")
        elif t["net"] <= 0:
            facts.insert(1, f"it was up ${top:,.0f} at its best")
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
    due = sum(slip_cost(t)[1] for t in wk if t["counted"])
    if due:
        h += f'<p>After realistic slippage (about ${due:,.0f}) the week is <b class="{"up" if a["net"] - due >= 0 else "down"}">{m(a["net"] - due)}</b>.</p>'
    end = mon + timedelta(days=6)
    h += f'<div class="fine">{f"Final for the week of {mon:%b %-d}." if now.date() >= end else f"Week of {mon:%b %-d} so far. The full report is ready Sunday, {end:%b %-d}."}</div>'
    return P.card("Sunday report", h, "Paper and script results, the same ones the Trading page counts. Replays made with newer rules are left out. The Dec 16 live loss is included in the start-to-date total.", "wide", "j-week")


def grade_test(lab):
    """Do the grades mean anything? The same rules (without news and VIX) on every replayed trade of the last 60 days."""
    out = {}
    for mk, u in UNIT.items():
        for f in ((lab or {}).get(mk) or {}).get("facts", []):
            miss = sum([f["push"] is None or f["push"] < 2, f["chase"] > u["gap"], f["risk"] > RISK_OK, f["risk"] / (6 * u["pt"]) > u["gap"] * 1.5])
            out.setdefault("A+" if miss == 0 else "A" if miss == 1 else "B" if miss == 2 else "C", []).append(f["net"])
    return out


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
    few = min(len(top[1]), len(low[1])) < MIN_N
    avg = f"{top[0]} setups averaged {P.money(av(top[1]))} a trade and {low[0]} setups {P.money(av(low[1]))}"
    word = "There are too few trades in some grades to trust this yet." if few else f"Yes, so far. {avg}." if av(top[1]) > av(low[1]) else f"No. {avg}, so don't skip trades because of a grade."
    return P.card("Do better setups win more?", h + f'<p>{word}</p><div class="fine">The setup rules (without news and VIX) on the {sum(len(v) for _, v in rows)} trades of the 60-day replay, Nasdaq and gold together.</div>',
                  "The grade counts how many fixed rules a setup passed: A+ all, A one miss, B two, C three or more. The rules are common sense, not proven, so this table checks them.", "wide", "j-grade")


def day_card(d, x, now, ctx, seen, wait_gold=False):
    """One finished day: Nasdaq in the morning and gold that night, with the day's totals on top."""
    m, dt, counted = P.money, datetime.strptime(d, "%Y-%m-%d"), [t for t in x if t["counted"]]
    net, risks = sum(t["net"] for t in counted), [t["risk"] for t in counted]
    k = lambda l, v, s, c="": f'<div class="k"><div class="kl">{l}</div><div class="kv {c}">{v}</div><div class="ks">{s}</div></div>'
    known = [r for r in risks if r]
    h = '<div class="kgrid jday">' + k(f"P&L for {dt:%A}", m(net), f"{len(counted)} trade{'s' if len(counted) != 1 else ''} counted", "up" if net >= 0 else "down")
    h += k("Risked", m(sum(known), False) if known else "not logged", "all stops together" if len(known) == len(risks) else f"{len(known)} of {len(risks)} trades logged")
    h += k("Contracts", str(sum(t["contracts"] for t in counted)), ", ".join(f'{UNIT[mk]["name"]} {sum(t["contracts"] for t in counted if t["mk"] == mk)}' for mk in UNIT if any(t["mk"] == mk for t in counted)) or "none")
    due = sum(slip_cost(t)[1] for t in counted)
    h += k("After slippage", m(net - due), f"about ${due:,.0f} more to come off" if due else "already taken off", "up" if net - due >= 0 else "down")
    h += "</div>"
    for mk, u in UNIT.items():
        if dt.weekday() in P.WINDOWS[mk]["days"] and not any(t["mk"] == mk for t in x):
            why = (ctx[mk].get(d) or {}).get("reason")
            if mk == "gold" and wait_gold:
                h += '<p class="dim">Gold trades tonight. Its result joins this page after it finishes, by about 4 AM, and the day is final then.</p>'
                continue
            if P.no_session(mk, dt):
                h += f'<p class="dim">{u["name"]}: the market is closed for the holiday, so there is no trade.</p>'
                continue
            wait = mk == "gold" and now < (dt + timedelta(days=1, hours=9)).replace(tzinfo=P.NY)
            h += f'<p class="dim">{u["name"]}: {"its result is not in yet, it usually arrives by 9 AM" if wait else "no trade logged" + (f" ({P.esc(why)})" if why else "")}.</p>'
    worst = min(x, key=lambda t: t["net"])
    tips = [f"{pr[1]}. {pr[4]}" for pr in worst["problems"][:1]] if worst["net"] < 0 else []
    h += f'<p class="jles"><b>Lesson of the day:</b> {P.esc(tips[0]) if tips else "The plan did its job. Nothing in the numbers says to change it."}</p>'
    return (f'<details class="card wide jd" id="j-{d}" open><summary><span><b>{dt:%A, %b %-d}</b><small>{" + ".join(dict.fromkeys(UNIT[t["mk"]]["name"] for t in x))}{" · so far, gold still to come" if wait_gold else ""}</small></span>'
            f'<b class="{"up" if net >= 0 else "down"}">{m(net)}</b></summary>' + h + "".join(entry_html(t, seen) for t in x)
            + f'<div class="jq">My notes</div><textarea class="jn" data-d="{d}" rows="3" placeholder="What did you notice? Saved on this device only." aria-label="My notes for {dt:%b %-d}"></textarea></details>')


def live_days(ts, mk):
    """{day: dollars} of the paper record. The Dec 16 live day is left out: its loss came from an order error, not the script."""
    out = {}
    for t in ts:
        if t["mk"] == mk and t["counted"] and t["kind"] != "Live eval":
            out[t["day"]] = out.get(t["day"], 0) + t["net"]
    return dict(sorted(out.items()))


def health(ts, lab, mk):
    """Is the paper record in line with the 60-day replay? Draws 4,000 random runs of the same length from the replay."""
    live = live_days(ts, mk)
    past = {}
    for f in ((lab or {}).get(mk) or {}).get("facts", []):
        past[f["day"]] = past.get(f["day"], 0) + f["net"]
    old = [v for d, v in past.items() if d not in live]
    if not live or len(old) < 10:
        return None
    n, avg, rnd = len(live), sum(live.values()) / len(live), random.Random(7)
    low = sum(sum(rnd.choices(old, k=n)) / n <= avg for _ in range(4000)) / 4000
    both = [d for d in live if d in past]
    drift = sum(live[d] - past[d] for d in both) / len(both) if both else None
    word, color = ("Warning", "#f87171") if low < .05 else ("Watch it", "#fbbf24") if low < .2 else ("Healthy", "#4ade80")
    return {"n": n, "avg": avg, "old": sum(old) / len(old), "low": low, "word": word, "color": color, "drift": drift, "both": len(both), "live": live}


def health_card(ts, lab):
    h, m = "", P.money
    for mk, u in UNIT.items():
        x = health(ts, lab, mk)
        if not x:
            continue
        v = list(x["live"].values())
        won, lost = sum(a for a in v if a > 0), -sum(a for a in v if a < 0)
        pf = won / lost if lost else 99
        run = top = dip = 0
        for a in v:
            run += a
            top = max(top, run)
            dip = max(dip, top - run)
        checks = [(x["n"] >= READY_DAYS, f'{x["n"]} of {READY_DAYS} trading days recorded'), (sum(v) > 0, f"Total so far {m(sum(v))}"),
                  (pf >= READY_PF, f"Made ${pf:.2f} for every $1 lost (needs {READY_PF:.2f})" if lost else "No losing day yet"), (min(v) >= READY_WORST, f"Worst day {m(min(v))} (limit {m(READY_WORST)})"),
                  (dip < 1500, f"Deepest dip {m(-dip)} (limit −$1,500 of the $2,000 allowed)"), (P.eval_sim(list(x["live"].items()))["passes"] > 0, "Passed a practice 50K evaluation on paper"),
                  (x["low"] >= .2, "In line with the replay")]
        ok = sum(a for a, _ in checks)
        h += (f'<div class="jt"><div class="jth"><b>{u["name"]}</b><em class="jg" style="background:{x["color"]};color:#111">{x["word"]}{" (early)" if x["n"] < READY_DAYS else ""}</em></div>'
              f'<p>Averages <b>{m(x["avg"])}</b> a day on paper against <b>{m(x["old"])}</b> in the replay. A normal run of {x["n"]} days does this badly or worse <b>{x["low"] * 100:.0f}%</b> of the time.</p>'
              + (f'<p>On the same {x["both"]} days, paper made <b>{m(x["drift"])}</b> a day {"more" if x["drift"] >= 0 else "less"} than the replay.</p>'.replace("−", "").replace("+", "") if x["drift"] is not None else "")
              + f'<div class="jq">Ready for a broker? {ok} of {len(checks)}</div><ul class="jc">' + "".join(f'<li>{"✅" if a else "❌"} {b}</li>' for a, b in checks) + "</ul></div>")
    return P.card("Script health and broker check", h, "Compares the paper record with the last 60 days replayed under today's rules. Healthy: a normal stretch. Watch it: only 1 in 5 stretches is this bad. Warning: 1 in 20. "
                  "Paper fills are kinder than real ones, so passing every check is the least it should do, not a promise.", "wide", "j-health") if h else ""


def slip_card(ts, lab):
    """What slippage takes off the paper record, and how much each script can take before it stops making money."""
    h, m = "", P.money
    for mk, u in UNIT.items():
        mine = [t for t in ts if t["mk"] == mk and t["counted"] and t["kind"] != "Live eval"]
        facts = ((lab or {}).get(mk) or {}).get("facts", [])
        if not mine or not facts:
            continue
        net, due = sum(t["net"] for t in mine), sum(slip_cost(t)[1] for t in mine)
        rec, fills = sum(t["slip"][0] for t in mine if t["slip"]), sum(t["slip"][1] for t in mine if t["slip"])
        tot, each = sum(f["net"] for f in facts), len(facts) * 12                 # 6 contracts in, 6 out
        rows = "".join(f'<tr><td>{n}<small>${SLIP[mk] * x:.2f} a contract each way, {SLIP[mk] * x / TICK[mk]:.0f} ticks</small></td><td>{m(-SLIP[mk] * x * each) if x else "$0"}</td><td class="{"up" if tot - SLIP[mk] * x * each >= 0 else "down"}">{m(tot - SLIP[mk] * x * each)}</td></tr>'
                       for n, x in (("None", 0), ("Expected", 1), ("Double", 2), ("Four times", 4)))
        top = tot / each
        h += (f'<div class="jt"><div class="jth"><b>{u["name"]}</b><span>{len(mine)} trades so far</span></div><p>{f"Paper recorded <b>${rec:,.0f}</b> of slippage on {fills} fills. " if fills else ""}With real money, expect about <b>${due:,.0f}</b> off the {m(net)} so far, leaving <b class="{"up" if net - due >= 0 else "down"}">{m(net - due)}</b>.</p>'
              f'<table class="jl jr"><tr><th>60-day replay with slippage</th><th>Cost</th><th>Left</th></tr>{rows}</table>'
              + (f'<p>It stops making money at about <b>${top:.2f}</b> a contract each way ({top / TICK[mk]:.0f} ticks), {top / SLIP[mk]:.1f} times what we expect.</p>' if top > 0 else "") + "</div>")
    return P.card("Slippage", h, "Slippage is the gap between the price the script asked for and the price you really get. Paper accounts fill at the exact price, so they show almost none. "
                  "The expected amounts are estimates; the first real fills will show the true number.", "wide", "j-slip") if h else ""


def evidence_card(lab):
    """What each script rule saved, and what new rules would have done, on the 60-day replay."""
    h, m, wins = "", P.money, []
    for mk, u in UNIT.items():
        L = (lab or {}).get(mk) or {}
        facts = L.get("facts", [])
        if not facts:
            continue
        rows, groups = "", {}
        for s in L.get("skips", []):
            name = "Wait for the next candle to confirm" if "confirm" in s["why"] else "Skip closes just past the 7:30-9:30 level" if "pts past" in s["why"] else "Skip small breakout candles"
            groups.setdefault(name, []).append(s["net"])
        for name, v in groups.items():
            t = sum(v)
            word, c = ("Too few to say", "") if len(v) < MIN_N else ("Little effect", "") if abs(t) < 500 else ("Keep it", "up") if t < 0 else ("Look again", "down")
            rows += f'<tr><td>{name}<small>in the script now · skipped {len(v)}</small></td><td>{"saved" if t < 0 else "cost"} {m(abs(t), False)}</td><td class="{c}"><b>{word}</b></td></tr>'
        mid = facts[len(facts) // 2]["day"]
        tests = [(f'Skip entries over {u["gap"]:.0f} points past the line', lambda f: f["chase"] > u["gap"]), (f"Skip trades risking over ${RISK_OK:.0f}", lambda f: f["risk"] > RISK_OK),
                 ("Skip breakout candles under 2x average", lambda f: f["push"] is not None and f["push"] < 2), (f'Skip entries after {datetime.strptime(LATE[mk], "%H:%M"):%-I:%M %p}', lambda f: f["time"] > LATE[mk]),
                 ("No buys", lambda f: f["side"] == "long"), ("No sells", lambda f: f["side"] == "short")]
        if any(f["try"] > 1 for f in facts):
            tests.append(("No second trade in a night", lambda f: f["try"] > 1))
        for name, hit in tests:
            out = [f for f in facts if hit(f)]
            a, b = -sum(f["net"] for f in out if f["day"] < mid), -sum(f["net"] for f in out if f["day"] >= mid)
            word, c = ("Too few to say", "") if len(out) < MIN_N else ("Worth testing", "up") if a > 0 and b > 0 else ("Don't add", "down") if a + b <= 0 else ("Mixed", "")
            if word == "Worth testing":
                wins.append(f'{u["name"]}: {name[0].lower() + name[1:]}')
            rows += f'<tr><td>{name}<small>idea · would skip {len(out)} of {len(facts)}</small></td><td>{m(a + b)}</td><td class="{c}"><b>{word}</b></td></tr>'
        won, lost = [f for f in facts if f["net"] > 0], [f for f in facts if f["net"] <= 0]
        kept = sum(f["net"] for f in won) / max(sum(f["best"] for f in won), 1) * 100
        near = sum(f["best"] >= u["gap"] * u["pt"] * 6 * .7 for f in lost)
        h += (f'<div class="jt"><div class="jth"><b>{u["name"]}</b><span>{len(facts)} replayed trades, 60 days</span></div><table class="jl jr"><tr><th>Rule</th><th>Effect</th><th>Verdict</th></tr>{rows}</table>'
              f'<div class="jq">Exits</div><p>Winners kept <b>{kept:.0f}%</b> of their best point. <b>{near}</b> of {len(lost)} losers were at least 70% of the way to Target 1 first.</p></div>')
    if not h:
        return ""
    top = f'<p><b>{"Worth testing: " + "; ".join(wins) + "." if wins else "No new rule helped in both halves of the last 60 days, so the evidence says leave the scripts alone for now."}</b></p>'
    return P.card("Add or remove from the scripts?", top + h + '<div class="jq">My add or remove list</div><textarea class="jn" data-d="rules" rows="3" placeholder="Ideas to test. Saved on this device only." aria-label="My add or remove list"></textarea>',
                  "Worth testing means skipping those trades would have helped in both halves of the last 60 days. With this many ideas checked, one or two can look good by luck, so test an idea on paper before a script changes. "
                  "Each skipped setup is counted on its own, before slippage.", "wide", "j-rules")


def build(panels):
    global P, PROVEN
    import labpages
    P = panels
    now = datetime.now(P.NY)
    try:
        lab = P.lab_data(now)
    except Exception as e:
        print("journal lab", type(e).__name__, str(e)[:100])
        lab = {}
    ts = load(lab)
    g = grade_test(lab)
    best, worst = (g.get(k, []) for k in ("A+", "C"))
    PROVEN = sum(best) / len(best) > sum(worst) / len(worst) if min(len(best), len(worst)) >= MIN_N else None
    rd = lambda f: json.loads((P.REPO / "paper-trading" / f).read_text()) if (P.REPO / "paper-trading" / f).exists() else {}
    ctx, days = {"nasdaq": rd("select50k-context.json"), "gold": rd("gold-context.json")}, {}
    for t in ts:
        days.setdefault(t["day"], []).append(t)
    # today's trade shows as soon as it is logged; the day is final once gold is finished, 4 AM the next morning
    def waiting(d):
        dt = datetime.strptime(d, "%Y-%m-%d")
        return dt.weekday() in P.WINDOWS["gold"]["days"] and not P.no_session("gold", dt) and now < (dt + timedelta(days=1, hours=4)).replace(tzinfo=P.NY)
    notes, seen = flagged(), {}
    for t in ts:
        t["problems"] = problems(t, ts, lab, notes)
        if t["counted"]:
            seen[(t["mk"], "all")] = seen.get((t["mk"], "all"), 0) + 1
            for pr in t["problems"]:
                seen.setdefault((t["mk"], pr[0]), []).append(t["day"])
    cards = [day_card(d, x, now, ctx, seen, waiting(d)) for d, x in sorted(days.items(), reverse=True)]
    (P.OUT / "journal.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{P.BRIEF_CSS}{P.EXTRA_CSS}{P.LOOK_CSS}{CSS}</style></head><body>
<header><div><div class="kicker">TRADE JOURNAL</div><h1>Every trade, and why</h1></div><div class="updated">Updated {now:%-I:%M %p} NY</div></header>
<div class="dash">{month_cal(days, now) + '<div id="jdays">' + "".join(cards) + "</div>" if cards else '<section class="card wide">No trades logged yet.</section>'}{week_card(ts, now)}{health_card(ts, lab)}{slip_card(ts, lab)}{evidence_card(lab)}{grade_card(g)}{labpages.proof(P)}</div>
<footer>Written from the scripts' own logs, no AI. Paper results. Hindsight always looks easy: test an idea on paper before changing a script.</footer>
<script>document.querySelectorAll('.jn').forEach(n => {{ const k = 'myos-journal-' + n.dataset.d; try {{ n.value = localStorage.getItem(k) || ''; }} catch (e) {{}}
  n.oninput = () => {{ try {{ n.value ? localStorage.setItem(k, n.value) : localStorage.removeItem(k); }} catch (e) {{}} }}; }});</script>{CAL_JS}
</body></html>""")


CAL_JS = """<script>
(() => {
  const cards = [...document.querySelectorAll('.jd')], months = [...document.querySelectorAll('.jmo')], KEY = 'myos-journal-pick';
  if (!cards.length) return;
  const newest = cards[0].id.slice(2);
  let at = 0;
  const month = i => { at = Math.max(0, Math.min(months.length - 1, i)); months.forEach((m, j) => m.hidden = j !== at);
    months[at].querySelector('[data-go="-1"]').disabled = at === 0; months[at].querySelector('[data-go="1"]').disabled = at === months.length - 1; };
  const show = (d, turn) => { cards.forEach(c => { c.hidden = c.id !== 'j-' + d; if (!c.hidden) c.open = true; });
    document.querySelectorAll('.jcd[data-d]').forEach(b => { b.classList.toggle('on', b.dataset.d === d); b.setAttribute('aria-pressed', b.dataset.d === d); });
    if (turn) month(months.findIndex(m => m.dataset.m === d.slice(0, 7))); };
  document.querySelectorAll('.jcd[data-d]').forEach(b => b.onclick = () => { show(b.dataset.d); try { localStorage.setItem(KEY, b.dataset.d + '|' + newest); } catch (e) {}
    document.getElementById('jdays').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start'}); });
  document.querySelectorAll('.jmb').forEach(b => b.onclick = () => month(at + +b.dataset.go));
  const linked = () => { const h = location.hash.slice(1); return h.startsWith('j-2') && document.getElementById(h) ? h.slice(2) : ''; };
  let d = newest; try { const [p, n] = (localStorage.getItem(KEY) || '').split('|'); if (n === newest && document.getElementById('j-' + p)) d = p; } catch (e) {}   // a new trading day takes over
  show(linked() || d, true);
  addEventListener('hashchange', () => { if (linked()) show(linked(), true); });
})();
</script>"""


CSS = """
.jd[hidden], .jmo[hidden] { display: none; } #jdays { scroll-margin-top: 10px; min-width: 0; }
.jmh { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; margin: 4px 0 10px; } .jmh > b:first-of-type { font-size: 15px; min-width: 122px; text-align: center; } .jmh span { margin-left: auto; font-size: 12px; color: rgba(255,255,255,.72); }
.jmb { width: 32px; height: 32px; border-radius: 50%; border: 1px solid rgba(255,255,255,.2); background: rgba(0,0,0,.2); color: #fff; font-size: 17px; line-height: 1; cursor: pointer; } .jmb:disabled { opacity: .3; cursor: default; }
.jcg { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 5px; } .jcw { font-style: normal; font-size: 10.5px; text-align: center; color: rgba(255,255,255,.65); }
.jcd { display: flex; flex-direction: column; align-items: flex-start; min-width: 0; min-height: 60px; padding: 6px 7px; border-radius: 10px; border: 2px solid transparent; color: #fff; font: inherit; text-align: left; overflow: hidden; } button.jcd { cursor: pointer; } button.jcd:hover { border-color: rgba(255,255,255,.45); } button.jcd.on { border-color: #f9b862; }
.jcd:focus-visible, .jmb:focus-visible { outline: 2px solid #f9b862; outline-offset: 2px; } .jcd.off { background: rgba(255,255,255,.04); color: rgba(255,255,255,.45); }
.jcd small { font-size: 11px; } .jcd u { text-decoration: none; } .jcd b { white-space: nowrap; font-size: 13.5px; font-variant-numeric: tabular-nums; } .jcd em { font-style: normal; font-size: 10px; color: rgba(255,255,255,.8); white-space: nowrap; }
.jpb { background: rgba(0,0,0,.2); border-radius: 11px; padding: 10px 12px; margin-top: 7px; font-size: 12.5px; } .jpb > b { font-size: 13px; } .jpb dl { display: grid; grid-template-columns: 112px minmax(0, 1fr); gap: 5px 10px; margin: 7px 0 0; } .jpb dt { color: rgba(255,255,255,.68); } .jpb dd { margin: 0; }
@media (max-width: 560px) { .jcg { gap: 3px; } .jcd { min-height: 50px; padding: 4px 2px; } .jcd u { display: none; } .jcd b { font-size: 10px; letter-spacing: -.04em; } .jcd em { display: none; } .jpb dl { grid-template-columns: 1fr; gap: 1px; } .jpb dd { margin-bottom: 6px; } }
.dash { grid-template-columns: minmax(0, 1fr); } .dash > .card { min-width: 0; } .up { color: #4ade80; } .down { color: #f87171; }
.jd > summary { list-style: none; cursor: pointer; display: flex; justify-content: space-between; align-items: center; font-size: 15px; } .jd > summary::-webkit-details-marker { display: none; } .jd small { display: block; font-size: 11.5px; font-weight: 500; color: rgba(255,255,255,.68); }
.jt { background: rgba(0,0,0,.2); border: 1px solid rgba(255,255,255,.09); border-radius: 14px; padding: 12px; margin-top: 11px; } .jth { display: flex; flex-wrap: wrap; gap: 4px 9px; align-items: baseline; margin-bottom: 9px; } .jth b { font-size: 15px; } .jth span { font-size: 12px; color: rgba(255,255,255,.72); }
.jg { font-style: normal; font-size: 11.5px; font-weight: 750; padding: 2px 9px; border-radius: 999px; background: rgba(255,255,255,.14); } .jth .jg { margin-left: auto; } 
.jq { font-size: 12px; font-weight: 750; color: #f9b862; margin: 12px 0 3px; } .jt p, .dash p { margin: 4px 0; font-size: 12.5px; } .jt ul { margin: 3px 0; padding-left: 17px; font-size: 12.5px; } .jt li { margin: 3px 0; } .jt ul.jc { list-style: none; padding: 0; }
.jl { width: 100%; border-collapse: collapse; font-size: 12.5px; margin-top: 9px; font-variant-numeric: tabular-nums; } .jl th { font-size: 10.5px; color: rgba(255,255,255,.65); } .jl th, .jl td { text-align: right; padding: 5px 2px; border-bottom: 1px solid rgba(255,255,255,.08); } .jl th:first-child, .jl td:first-child { text-align: left; }
.kgrid.jday { margin-top: 11px; } .jrat { display: grid; grid-template-columns: repeat(auto-fit, minmax(74px, 1fr)); gap: 6px; } .jrat span { background: rgba(0,0,0,.22); border: 1px solid transparent; border-radius: 9px; padding: 6px 8px; font-size: 12.5px; } .jrat span.on { border-color: #f9b862; } .jrat small { display: block; font-size: 11px; color: rgba(255,255,255,.7); }
.jles { background: rgba(249,184,98,.13); border-radius: 11px; padding: 9px 11px; } .jold { font-size: 13px; margin: 6px 4px 0; }
.jr td { vertical-align: top; } .jr td small { display: block; font-size: 11px; color: rgba(255,255,255,.66); } .jr td:nth-child(2), .jr td:last-child { white-space: nowrap; padding-left: 8px; }
.jw { display: flex; justify-content: space-between; font-size: 13px; padding: 6px 2px; border-bottom: 1px solid rgba(255,255,255,.08); } .kgrid + .jw { margin-top: 8px; }
@media (max-width: 560px) { .kgrid { grid-template-columns: 1fr 1fr; } }
.jn { width: 100%; box-sizing: border-box; border-radius: 12px; border: 1px solid rgba(255,255,255,.18); background: rgba(0,0,0,.28); color: #fff; font: 16px/1.4 -apple-system, sans-serif; padding: 9px 11px; }
"""
