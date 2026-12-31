"""
rules_compare.py - The Obsidian note "Nasdaq Original vs New Rules" (asked for by the user on Dec 30, 2026).

Compares the live Nasdaq script (original rules) with the NEW RULES tracker (stronger confirm + stop to entry after
Target 1), side by side:
  1. the last 60 days as a backtest (paper-trading/nq-rules-backtest-60d.json, made Dec 30, 2026, never rewritten),
  1b. the 8-contract versions (paper-trading/nq-8-contracts-backtest-60d.json; the 8-contract tracker runs the new
     rules from Thu Dec 31, 2026),
  2. every session from Thu Dec 31, 2026 on, from the real records (TradingView's own numbers before slippage for both,
     so they compare like with like): script-results.csv / select50k-paper.csv for the original,
     nq-new-rules-tracker.csv for the new rules,
  3. the TradingView picture of each day (pictures/tradingview/YYYY-MM-DD-nasdaq*.jpg; both scripts are on the same
     chart, so one picture shows both trades).
trade_records.py runs this. The note is rebuilt each time, so edits in it get replaced.
"""
import csv
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PT = ROOT / "paper-trading"
NOTE = "Nasdaq Original vs New Rules"
START = "2026-12-31"
REVIEW = "Fri Jan 29, 2027"


def rows(name):
    p = PT / name
    return list(csv.DictReader(open(p))) if p.exists() else []


def build(out_dir, write, money):
    bt = json.loads((PT / "nq-rules-backtest-60d.json").read_text())
    days = bt["days"]

    def day_net(k, d):
        return sum(t["net"] for t in days[d].get(k, []))

    def trade_txt(ts):
        return "; ".join(f"{t['side']} {t['time']} → {t['exit']} {money(t['net'])}" for t in ts) or "no trade"

    def dip(k):
        run = peak = worst = 0
        for d in sorted(days):
            run += day_net(k, d); peak = max(peak, run); worst = max(worst, peak - run)
        return worst

    o, n = bt["totals"]["original"], bt["totals"]["new"]
    won = lambda k: sum(1 for d in days if days[d].get(k) and day_net(k, d) > 0)
    traded = lambda k: sum(1 for d in days if days[d].get(k))
    L = [f"# {NOTE}", "",
         "*Back to [[Trading Records]] · scripts in [[Trading Scripts]]. Made automatically, so edits here get replaced.*", "",
         "**Original** = the live Nasdaq script, *MAMBA NQ - Tradeify Select 50K*. "
         "**New rules** = *MAMBA NQ - Select 50K - NEW RULES (tracker)* (TradingView only, no alert, from Thu Dec 31, 2026): "
         "the next candle must close past the breakout candle's own low (sells) / high (buys), and the stop moves to the "
         "entry after Target 1. Both 6 micros.", "",
         f"**Decision day: {REVIEW}** (about 20 sessions). Claude compares both then and says which one to keep.", "",
         "## Last 60 days (backtest)", "",
         f"{bt['data']}, {date.fromisoformat(bt['first']):%b %-d} – {date.fromisoformat(bt['last']):%b %-d, %Y}. Days with no trade under either rule are left out; Yahoo has no data for some holiday sessions (like Dec 24).", "",
         "| | Original | New rules |", "|---|---|---|",
         f"| **Profit** | {money(o)} | **{money(n)}** |",
         f"| Biggest dip | ${dip('original'):,.0f} | ${dip('new'):,.0f} |",
         f"| Days won | {won('original')} of {traded('original')} | {won('new')} of {traded('new')} |", "",
         f"**The new rules made {money(n - o)} more ({(n - o) / abs(o) * 100:.0f}% more) over the last 60 days.**", "",
         "| Day | Original | New rules | Difference |", "|---|---|---|---|"]
    for d in sorted(days, reverse=True):
        a, b = day_net("original", d), day_net("new", d)
        L.append(f"| {date.fromisoformat(d):%a %b %-d} | {money(a)} · {trade_txt(days[d].get('original', []))} | "
                 f"{money(b)} · {trade_txt(days[d].get('new', []))} | {money(b - a) if abs(b - a) >= 1 else 'same'} |")

    p8 = PT / "nq-8-contracts-backtest-60d.json"
    if p8.exists():
        b8 = json.loads(p8.read_text())
        r8 = {r["name"]: r for r in b8["rows"]}
        old8, new8 = r8["Original, 8 contracts (old 8 tracker)"], r8["New rules, 8 contracts (8 tracker from Dec 31)"]
        L += ["", "## 8 contracts (the 8-contract tracker)", "",
              "**Dec 30, 2026: the 8-contract tracker on TradingView was switched to the NEW RULES** (from Thu Dec 31). "
              "Its old version (original rules at 8 micros) ran Dec 21–30; those days stay in the records as they happened. "
              f"Why: over 60 days the new rules at 8 contracts made ${new8['profit'] - old8['profit']:,.0f} more and the worst day "
              f"was ${abs(old8['worst']) - abs(new8['worst']):,.0f} smaller.", "",
              f"Backtest, {b8['data']}, {date.fromisoformat(b8['first']):%b %-d} – {date.fromisoformat(b8['last']):%b %-d, %Y} "
              "(run Dec 30; numbers can move a little from the 6-contract table above because the 60-day window moved a day).", "",
              "| Version | Profit | Biggest dip | Days won | Worst day | Best day |", "|---|---|---|---|---|---|"]
        for r in b8["rows"]:
            bold = "**" if r is new8 else ""
            L.append(f"| {bold}{r['name']}{bold} | {bold}{money(r['profit'])}{bold} | ${r['dip']:,} | {r['won']} | {money(r['worst'])} | {money(r['best'])} |")

    # going forward: TradingView numbers before slippage for both
    orig = {r["day"]: float(r["script_net"]) for r in rows("script-results.csv") if r["market"] == "nasdaq" and r["day"] >= START}
    for r in rows("select50k-paper.csv"):
        if r["day"] >= START:
            orig.setdefault(r["day"], float(r["net"]))
    new = {r["day"]: float(r["net"]) for r in rows("nq-new-rules-tracker.csv") if r["day"] >= START}
    new8 = {r["day"]: float(r["net"]) for r in rows("nq8-tracker.csv") if r["day"] >= START}
    notes8 = {r["day"]: r["note"] for r in rows("nq8-tracker.csv")}
    notes = {r["day"]: r["note"] for r in rows("nq-new-rules-tracker.csv")}
    onotes = {r["day"]: r["note"] for r in rows("script-results.csv") if r["market"] == "nasdaq"}
    both = sorted(set(orig) | set(new))
    ta, tb = sum(orig.values()), sum(new.values())
    L += ["", f"## From Dec 31, 2026: side by side, every trade", ""]
    if not both:
        L += ["No sessions yet. The first one is Thu Dec 31, 2026, 9:30–11:00 AM New York. Each session is added here "
              "after the 12:30 PM check, with the TradingView picture after the 4:10 PM picture run.", ""]
    else:
        lead = tb - ta
        L += ["| | Original | New rules |", "|---|---|---|",
              f"| **Total** | {money(ta)} | {money(tb)} |",
              f"| Days won | {sum(v > 0 for v in orig.values())} of {len(orig)} | {sum(v > 0 for v in new.values())} of {len(new)} |",
              f"| New rules at 8 contracts | | {money(sum(new8.values()))} ({sum(v > 0 for v in new8.values())} of {len(new8)} days won) |", "",
              f"**{'New rules are ahead' if lead > 0 else 'The original is ahead' if lead < 0 else 'Level'}"
              f"{f' by {money(abs(lead))}' if lead else ''}** after {len(both)} session{'s' if len(both) != 1 else ''}. "
              "Both columns are TradingView's own numbers before slippage.", ""]
        pics = out_dir / "pictures" / "tradingview"
        for d in reversed(both):
            a, b = orig.get(d), new.get(d)
            fmt = lambda v: money(v) if v is not None else "no trade"
            L += [f"### {date.fromisoformat(d):%a %b %-d, %Y} · [[{d}|day note]]", "",
                  f"- **Original:** {fmt(a)}. {onotes.get(d, '')}",
                  f"- **New rules:** {fmt(b)}. {notes.get(d, '')}",
                  f"- **Difference:** {money((b or 0) - (a or 0))}",
                  f"- **New rules at 8 contracts:** {fmt(new8.get(d))}. {notes8.get(d, '')}", ""]
            shots = sorted(pics.glob(f"{d}-nasdaq*.jpg")) if pics.exists() else []
            L += [f"![[{p.name}]]" for p in shots] or ["*Picture comes after the 4:10 PM picture run.*"]
            L.append("")
    return int(write(out_dir / f"{NOTE}.md", "\n".join(L) + "\n"))
