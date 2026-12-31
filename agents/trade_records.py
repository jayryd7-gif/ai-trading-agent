"""
trade_records.py - Saves every Nasdaq and gold trade into the Obsidian vault, one note per trading day, with
its pictures (added Dec 30, 2026 at the user's request).

Where:  ~/Documents/Obsidian Vault/Trading Records/
          Trading Records.md                  index: every day, newest first, with results
          2026/2026-12 December/2026-12-29.md  one note per trading day (gold = the night that starts that day)
          pictures/charts/                    the chart drawn for each trade (small SVG files, about 8 KB each)
          pictures/tradingview/               real TradingView pictures, saved when Claude reviews a trade
                                              (name them 2026-12-29-gold.jpg / 2026-12-29-nasdaq-2.jpg ...)

From:   paper-trading/mamba.csv (every trade the script rules took, Python replay), mamba-details.json (why, sales,
        what could have gone better, chart), and the real records: select50k-paper.csv / gold-paper.csv (TradersPost
        paper fills), select50k-actual.csv (live account), script-results.csv (TradingView, when TradersPost is off),
        nq8-tracker.csv (8-contract Nasdaq tracker), nq-stop-to-entry-tracker.csv (stop to entry after Target 1).

Also writes the "Trading Scripts" notes (script_notes.py): every script in full, linked to these days.

Run:    python3 agents/trade_records.py          (My OS runs it with the Trading page, at most every 30 minutes)
Only files whose text changed are written, and nothing in the vault is ever deleted.
"""
import csv
import json
import shutil
import sys
from datetime import date
from pathlib import Path

import script_notes
import rules_compare

ROOT = Path(__file__).resolve().parent.parent
PT = ROOT / "paper-trading"
VAULT = Path.home() / "Documents" / "Obsidian Vault"
OUT = VAULT / "Trading Records"
PICS = OUT / "pictures"
NAMES = {"nasdaq": "Nasdaq (MNQ)", "gold": "Gold (MGC)"}
TRACKERS = (("nqnew", "nq-new-rules-tracker.csv"), ("nqbe", "nq-stop-to-entry-tracker.csv"), ("nq8", "nq8-tracker.csv"))


def rows(name):
    p = PT / name
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def money(x):
    x = float(x)
    return f"{'+' if x > 0 else '−' if x < 0 else ''}${abs(x):,.0f}"


def write(path, text):
    """Write only when the text changed (Obsidian and the backups see fewer changes)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == text:
        return False
    path.write_text(text)
    return True


def real_results():
    """{(day, market): [(label, net, note)]} from the real / TradingView records."""
    out = {}

    def add(day, market, label, net, note):
        out.setdefault((day, market), []).append((label, float(net), note))
    for r in rows("select50k-actual.csv"):
        add(r["day"], "nasdaq", "Live Tradeify account", r["net"], r["note"])
    for r in rows("select50k-paper.csv"):
        add(r["day"], "nasdaq", "TradersPost paper fills", r["net"], r["note"])
    for r in rows("gold-paper.csv"):
        add(r["day"], "gold", "TradersPost paper fills", r["net"], r["note"])
    for r in rows("script-results.csv"):
        add(r["day"], r["market"], "TradingView script result (after estimated slippage)", r["net"], r["note"])
    for r in rows("nq8-tracker.csv"):
        add(r["day"], "nasdaq", "8-contract tracker (TradingView only)", r["net"], r["note"])
    for r in rows("nq-stop-to-entry-tracker.csv"):
        add(r["day"], "nasdaq", "Stop to entry after Target 1 tracker (TradingView only)", r["net"], r["note"])
    for r in rows("nq-new-rules-tracker.csv"):
        add(r["day"], "nasdaq", "New rules tracker: stronger confirm + stop to entry (TradingView only)", r["net"], r["note"])
    return out


def day_note(day, markets, trades, details, real, tv_pics):
    d = date.fromisoformat(day)
    lines = [f"# {d:%a %b} {d.day}, {d.year}", "",
             f"*Back to [[Trading Records]]. Gold trades are the night session that starts this evening (New York time).*", ""]
    changes = sorted((OUT / "Script Changes").glob(f"{day} *.md")) if (OUT / "Script Changes").exists() else []
    if changes:
        lines += ["**Script changes made this day:** " + " · ".join(f"[[{p.stem}]]" for p in changes), ""]
    for m in ("nasdaq", "gold"):
        if m not in markets:
            continue
        ts = [t for t in trades if t["market"] == m]
        lines += [f"## {NAMES[m]}", ""]
        used = [m] + ([k for k, f in TRACKERS if any(r["day"] == day for r in rows(f))] if m == "nasdaq" else [])
        lines += ["Scripts: " + " · ".join(script_notes.link(k) for k in used), ""]
        for label, net, note in real.get((day, m), []):
            lines += [f"**{label}: {money(net)}**", "", f"> {note}", ""]
        if ts:
            lines += ["**What the script rules did (Python replay of the same rules on Yahoo prices; within cents of TradingView):**", "",
                      "| # | Side | Entry time | Entry | First stop | Out at | Result |", "|---|---|---|---|---|---|---|"]
            for i, t in enumerate(ts, 1):
                out_at = t["exit_time"][11:16] if len(t["exit_time"]) > 10 else t["exit_time"]
                lines.append(f"| {i} | {t['direction']} | {t['entry_time']} | {float(t['entry']):,.2f} | "
                             f"{float(t['stop']):,.2f} | {out_at} | {money(t['net'])} |")
            lines.append("")
        det = details.get(f"{day}|{m}") or {}
        if det.get("fills"):
            lines += ["**Sales:** " + "; ".join(f"{f['what']} {f['contracts']:g} at {f['price']:,.2f} ({f['time']}, {money(f['profit'])})"
                                                 for f in det["fills"]), ""]
        if det.get("why"):
            lines += ["**Why:**"] + [f"- {w}" for w in det["why"]] + [""]
        if det.get("lessons"):
            lines += ["**What could have gone better:**"] + [f"- {w}" for w in det["lessons"]] + [""]
        if not ts and not real.get((day, m)):
            lines += ["No trade.", ""]
        pics = []
        chart = det.get("chart")
        if chart and (ROOT / chart).exists():
            dst = PICS / "charts" / Path(chart).name
            if not dst.exists() or dst.stat().st_size != (ROOT / chart).stat().st_size:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / chart, dst)
            pics.append(f"![[{dst.name}]]")
        pics += [f"![[{p.name}]]" for p in tv_pics.get((day, m), [])]
        if pics:
            lines += ["**Pictures:**", ""] + pics + [""]
    return "\n".join(lines).rstrip() + "\n"


def main():
    if not VAULT.exists():
        print("No Obsidian vault on this computer; skipped.")
        return
    (PICS / "tradingview").mkdir(parents=True, exist_ok=True)
    details = json.loads((PT / "mamba-details.json").read_text()) if (PT / "mamba-details.json").exists() else {}
    trades = rows("mamba.csv")
    real = real_results()
    tv_pics = {}
    for p in sorted((PICS / "tradingview").glob("*.*")):
        parts = p.stem.split("-")
        if len(parts) >= 4 and parts[3] in NAMES:
            tv_pics.setdefault(("-".join(parts[:3]), parts[3]), []).append(p)
    days = {}
    for t in trades:
        days.setdefault(t["day"], set()).add(t["market"])
    for (day, m) in list(real) + list(tv_pics):
        days.setdefault(day, set()).add(m)
    changed, index = 0, []
    for day in sorted(days, reverse=True):
        dt = [t for t in trades if t["day"] == day]
        d = date.fromisoformat(day)
        path = OUT / f"{d.year}" / f"{d:%Y-%m %B}" / f"{day}.md"
        changed += write(path, day_note(day, days[day], dt, details, real, tv_pics))
        cells = []
        for m in ("nasdaq", "gold"):
            r = real.get((day, m))
            s = [float(t["net"]) for t in dt if t["market"] == m]
            cells.append(money(r[0][1]) + " (real)" if r else money(sum(s)) if s else "")
        index.append(f"| [[{day}]] | {d:%a} | {cells[0]} | {cells[1]} |")
    head = ["# Trading Records", "",
            "Every Nasdaq and gold trading day, newest first. Each day has its own note with the trades, the sales, why, "
            "what could have gone better and the pictures. \"(real)\" = TradersPost paper fills, the live account or "
            "TradingView's own result; the rest is the Python replay of the script rules.", "",
            "Pictures: `pictures/charts` (drawn for every trade) and `pictures/tradingview` (real TradingView pictures, "
            "added when Claude reviews a trade). The whole folder is copied by **Back Up My Work** to the drive.", "",
            "**All the scripts, ready to copy and paste: [[Trading Scripts]]**", "", "**Nasdaq original vs new rules, side by side: [[Nasdaq Original vs New Rules]]**", "",
            "| Day | | Nasdaq | Gold |", "|---|---|---|---|"]
    changed += write(OUT / "Trading Records.md", "\n".join(head + index) + "\n")
    results = {k: [(r["day"], float(r["net"])) for r in rows(f)] for k, f in TRACKERS}
    for m in NAMES:
        main_only = {d: v for (d, mk), v in real.items() if mk == m}
        results[m] = [(d, next(n for label, n, _ in v if "tracker" not in label)) for d, v in main_only.items()
                      if any("tracker" not in label for label, _, _ in v)]
    changed += script_notes.build(OUT, write, results, money)
    changed += rules_compare.build(OUT, write, money)
    print(f"Trading Records: {len(days)} days, {changed} files updated -> {OUT}")


if __name__ == "__main__":
    sys.exit(main())
