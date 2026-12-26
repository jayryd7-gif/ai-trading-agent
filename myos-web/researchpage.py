"""
researchpage.py - the Researcher tab of the Trading page in My OS (the same file sits next to build_panels.py on the Mac and panels.py for the phone).
Shows what agents/researcher.py found overnight (paper-trading/researcher.json). Only suggestions: nothing here changes a script.
"""
import json
from datetime import datetime

P = None
NEED = 30       # new trading days before a verdict (same as agents/researcher.py)

CSS = """
.rx { border: 1px solid #e4e1da; border-radius: 12px; padding: 11px 13px; margin: 8px 0; } .rx h4 { margin: 0 0 4px; font-size: 14px; line-height: 1.35; } .rx p { margin: 4px 0; font-size: 12.5px; }
.rxb { height: 8px; background: #f1efea; border-radius: 9px; overflow: hidden; margin: 8px 0 5px; } .rxb b { display: block; height: 100%; background: #2563eb; border-radius: 9px; }
.rx.pass { border: 2px solid #16a34a; } .rxr { display: grid; grid-template-columns: minmax(130px, 1.1fr) 2fr 44px; gap: 8px; align-items: center; font-size: 12.5px; padding: 3px 0; }
.rxr i { height: 9px; background: #f1efea; border-radius: 9px; overflow: hidden; } .rxr i b { display: block; height: 100%; background: #9ca3af; } .rxr em { font-style: normal; text-align: right; font-variant-numeric: tabular-nums; }
.rxn { border-left: 3px solid #d97706; padding: 2px 0 2px 11px; margin: 12px 0; font-size: 13px; }
"""
WHY = {"made less": "Made less than the script", "only worked in one part": "Only worked part of the time", "risked more": "Risked more per trade", "too few trades": "Too few trades to judge",
       "one lucky day": "One lucky day did it all", "lost more accounts": "Lost more practice accounts", "good enough": "Good enough to consider"}


def day(d):
    return f'{datetime.strptime(d[:10], "%Y-%m-%d"):%b %-d}'


def score(t):
    use = [v for _, v in sorted(t["days"].items()) if v[0] or v[1]]
    return len(use), sum(a - b for a, b in use)


def trial(t):
    n, ahead = score(t)
    o, m = t["old"], P.money
    if t["status"] == "running":
        now = (f'<b class="{"good" if ahead >= 0 else "bad"}">{m(ahead)}</b> against the script so far.' + (" Too early to mean anything." if n < 15 else " No verdict until day 30.")) if n else "Its first new trading day hasn't happened yet."
        return (f'<div class="rx"><h4>{P.esc(t["words"])}</h4><div class="rxb"><b style="width:{min(n / NEED, 1) * 100:.0f}%"></b></div><p>Day {n} of {NEED} on new prices, on trial since {day(t["born"])}. {now}</p>'
                f'<p class="fine">On old prices it made {m(o["net"])} against the script\'s {m(o["base"])}. That only earned it a trial.</p></div>')
    word = {"passed": "Passed", "failed": "Failed", "dropped": "Dropped", "ended": "Stopped"}[t["status"]]
    more = ("<p><b>Worth a paper test next to the real script, not a straight swap.</b> About 1 useless idea in 20 still gets this far by luck. Tell Claude if you want to set that up.</p>" if t["status"] == "passed" else "")
    return (f'<div class="rx{" pass" if t["status"] == "passed" else ""}"><h4>{word}: {P.esc(t["words"])}</h4><p>{P.esc(t.get("why", "")).capitalize()}. {m(ahead)} against the script over {n} new days, ended {day(t.get("end", t["born"]))}.</p>{more}</div>')


def market(s):
    tried = len(s["tried"]) + s.get("all", 0)
    by = lambda *k: [t for t in s["trials"] if t["status"] in k]
    run, won, over = by("running"), by("passed"), by("failed", "dropped", "ended")
    lead = (f'<b>{len(won)} idea{"s have" if len(won) != 1 else " has"} passed.</b>' if won else "<b>No idea has beaten the script yet.</b>")
    h = f'<p>{lead} {tried:,} tried over {s["nights"]} night{"s" if s["nights"] != 1 else ""}, {len(run)} on trial now.</p>' + "".join(map(trial, won[::-1]))
    h += '<h3 class="wh">On trial</h3>' + ("".join(map(trial, run)) or '<p class="note">Nothing on trial. No idea has been good enough on old prices yet, which is normal.</p>')
    x = s.get("held")
    if x:
        better = x["new"] >= x["old"] * .7
        h += (f'<div class="rxn"><b>Why old results aren\'t enough:</b> the {x["k"]} best ideas on the first {x["a"]} days made {P.money(x["old"])} a day against the script. '
              f'Over the next {x["b"]} days, the same ideas made {P.money(x["new"])} a day, and {x["still"]} of {x["k"]} stayed ahead. '
              + ("They held up this time, but that's one short stretch." if better else "Most of the gain was luck.") + "</div>")
    if s.get("top"):
        rows = "".join(f'<tr><td style="white-space:normal">{P.esc(t["words"])}</td><td>{P.money(t["net"] - t["base"])}</td><td>{"under 1" if t.get("chance", 1) < .01 else format(t.get("chance", 1) * 100, ".0f")}%</td></tr>' for t in s["top"])
        h += (f'<h3 class="wh">Best on old prices</h3><div class="rtw"><table class="rt"><tr><th>Idea</th><th>vs script</th><th>Could be luck</th></tr>{rows}</table></div>'
              '<p class="fine">"Could be luck" is the chance that the luckiest of all the ideas tried so far would look this good even if none of them helped. It is an estimate, and it goes up as more ideas are tried.</p>')
    if s.get("why"):
        top = max(s["why"].values())
        h += '<h3 class="wh">What happened to every idea</h3>' + "".join(f'<div class="rxr"><span>{WHY.get(k, k)}</span><i><b style="width:{v / top * 100:.0f}%"></b></i><em>{v}</em></div>' for k, v in sorted(s["why"].items(), key=lambda x: -x[1]))
    if over:
        h += f'<details class="zd"><summary>Finished trials ({len(over)})</summary>{"".join(map(trial, over[::-1][:20]))}</details>'
    return h


def build(panels, now):
    global P
    P = panels
    when = ""
    try:
        d = json.loads((P.REPO / "paper-trading" / "researcher.json").read_text())
        body = P.switcher([(P.TRADE_MARKETS[k]["name"], market(s)) for k, s in d["markets"].items() if k in P.TRADE_MARKETS], "rx")
        when = f'Last ran {datetime.fromisoformat(d["at"]):%b %-d, %-I:%M %p} NY'
    except FileNotFoundError:
        body = '<p class="note">The researcher has not run yet. It runs every night before the 9:30 AM open, New York time.</p>'
    except Exception as e:
        print("researcher page", type(e).__name__, str(e)[:160])
        body = '<p class="note">The researcher\'s results could not be read right now.</p>'
    return f"""<div class="mkt" id="m-research"><style>{CSS}</style>
<header><div><div class="kicker">OVERNIGHT RESEARCHER</div><h1>Could the scripts be better?</h1></div><div class="updated">{when}</div></header>
<section class="card"><p><b>It only suggests.</b> It never changes your scripts, alerts or accounts.</p>{body}
<p class="fine"><b>How it works:</b> every night it tries up to 100 small changes per market on the last 60 days of prices, after slippage. At most one a night goes on trial, and only if it beat the script in both the older and newer days without risking more or leaning on one lucky day.
A trial is scored only on days after it was picked. It gets one verdict after {NEED} new trading days (about 6 to 9 weeks), or stops early if it is clearly behind.</p>
<p class="fine"><b>Limits it keeps:</b> the same markets, days and entry hours as your scripts, 6 contracts, and a Nasdaq stop of 60 points at most. Expect most ideas to fail. Small real improvements can fail too, because 30 days can't tell them apart from luck. It replays Yahoo 5-minute prices, which can differ from TradingView on some days. Not advice.</p></section></div>"""
