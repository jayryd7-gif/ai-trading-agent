"""
script_history.py - "Script History" in the Obsidian vault (asked for by the user on Dec 30, 2026): every script ever
saved on TradingView, every saved version as its own file, and a family tree from the first script to the ones in use.

Input: the newest "Trading Records/Script History/data/tradingview-scripts-*.json" (read from TradingView's own saved
versions in the built-in browser: pine-facade list?filter=saved, versions/<id>, get/<id>/<version>).
Output (vault only; the code never goes into this public repo):
  Script History/Script Family Tree.md        where each script came from, what it is now, every version with what changed
  Script History/files/<script>/vNN YYYY-MM-DD.pine
Run it again after a new TradingView read; nothing is ever deleted.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
OUT = Path.home() / "Documents" / "Obsidian Vault" / "Trading Records" / "Script History"

# name on TradingView: (family, parent, status, what it is). Parents come from each script's own header ("Copied from").
TREE = {
    "Session Breakout (ai-trading-agent)": ("1. Session Breakout", None, "Retired", "The very first script: the session breakout rules from trading-rules.md (key levels, two-candle confirmation, 3 targets)."),
    "Session Breakout (ai-trading-agent) copy": ("1. Session Breakout", "Session Breakout (ai-trading-agent)", "Retired", "A same-day copy of the first script."),
    "Test#3 ai agent trading": ("1. Session Breakout", "Session Breakout (ai-trading-agent)", "Retired", "Third test of the session breakout."),
    "Session Breakout - Tradeify 50K": ("1. Session Breakout", "Session Breakout (ai-trading-agent)", "Retired", "The session breakout inside the Tradeify 50K rules."),
    "Tradeify 50K LIVE 10PM - Clean Start": ("1. Session Breakout", "Session Breakout - Tradeify 50K", "Retired", "Copy with gold at 10:00 PM New York and a 60-minute gold window (the Nov 2 time test)."),
    "Tradeify 50K LIVE - Clean Start": ("1. Session Breakout", "Session Breakout - Tradeify 50K", "Retired", "The original 50K strategy for a real Tradeify Select 50K account (clean start)."),
    "OPENING RANGE - Session Breakout (tracking)": ("1. Session Breakout", "Session Breakout - Tradeify 50K", "Retired", "Tracking only: key levels = the first 30 minutes after each open. Taken off the chart Dec 19."),
    "MAMBA NQ - Breakout Scalp (50K tracking)": ("2. MAMBA", None, "Retired", "The first MAMBA: a breakout scalp on Nasdaq (2/2/1 + 1 runner, micros), built Nov 4 from public breakout tutorials."),
    "MAMBA MICROS - Alpha Funded 100K Flex": ("2. MAMBA", "MAMBA NQ - Breakout Scalp (50K tracking)", "Retired", "Same MAMBA in an Alpha Funded 100K Flex account (Alpha bans bots)."),
    "MAMBA MICROS - Alpha Funded 100K Flex (fresh from Nov 30)": ("2. MAMBA", "MAMBA MICROS - Alpha Funded 100K Flex", "Retired", "Clean copy starting Nov 30."),
    "MAMBA NQ - Tradeify 50K Growth (automated)": ("2. MAMBA", "MAMBA NQ - Breakout Scalp (50K tracking)", "Retired", "Wait-a-candle MAMBA, 6 micros, in Tradeify Growth 50K rules, built for TradersPost automation."),
    "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)": ("2. MAMBA", "MAMBA NQ - Tradeify 50K Growth (automated)", "IN USE: live Nasdaq", "The live Nasdaq script: Select 50K rules, Mon-Thu, entries 9:30-11:00 AM."),
    "MAMBA NQ - Select 50K - 8 CONTRACTS (tracker)": ("2. MAMBA", "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)", "Tracking (no alert)",
        "Same as live, 8 micros (3/3/1 + runner), Dec 21-30. On Dec 30 the user switched it to the NEW RULES at 8 contracts "
        "(new name \"MAMBA NQ - Select 50K - 8 CONTRACTS (tracker) - NEW RULES\", counted from Dec 31): 60-day backtest +$13,364 vs "
        "+$7,696, worst day -$936 vs -$1,948."),
    "MAMBA NQ - Select 50K - STOP TO ENTRY AFTER T1 (tracker)": ("2. MAMBA", "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)", "Tracking (no alert)", "Same as live, stop to the entry after Target 1, from Dec 30."),
    "MAMBA NQ - BREAKEVEN TEST (no alerts)": ("2. MAMBA", "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)", "Test only", "Copy with a setting for where the stop goes after Target 1, used for the Dec 30 test."),
    "MAMBA NQ - Select 50K - NEW RULES (tracker)": ("2. MAMBA", "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)", "Tracking from Dec 31 (no alert)", "Stronger confirm + stop to entry after Target 1. Decision day Jan 29, 2027."),
    "MAMBA NQ - Select 50K - 8 CONTRACTS (tracker) - NEW RULES": ("2. MAMBA", "MAMBA NQ - Select 50K - NEW RULES (tracker)", "Tracker (no alerts), from Dec 31, 2026", "The NEW RULES at 8 micros (3 / 3 / 1 + 1 runner). Saved by Jayden as its own script on Dec 30, 2026 and put in place of the old 8-contract tracker (same app tab, counted from Dec 31). 60-day backtest +$13,364, worst day -$936."),
    "MAMBA GOLD New Rules - Select 50K (fresh Jan 3)": ("3. MAMBA GOLD", "MAMBA GOLD - Select 50K (TradersPost paper)", "IN USE from Sun Jan 3, 2027", "Dec 31, 2026 (Jayden's pick): skip the 8:00 PM candle, the next candle must confirm, 3 micros (1 / 1 + 1 runner). Picked to stay inside the $2,000 drawdown with profit every month: 120 days +$4,021, biggest dip $1,468 (6 micros: +$8,422, dip $3,738). On the chart it is named 'MAMBA GOLD - Select 50K (fresh Jan 3)'."),
    "MAMBA GOLD - Select 50K (TradersPost paper)": ("3. MAMBA GOLD", "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)", "Retired", "First save of the gold version of the Select script (Dec 17)."),
    "MGC1 - Select 50K (TradersPost paper) 1": ("3. MAMBA GOLD", "MAMBA GOLD - Select 50K (TradersPost paper)", "IN USE: live gold (fresh start Jan 3)",
        "The live gold script. Chart name \"MAMBA GOLD - Select 50K (TradersPost paper)\" until v9, \"MAMBA GOLD - Select 50K (fresh Jan 3)\" from v10. "
        "Rules changed Dec 24 (v2), Dec 27 (v3), Dec 29 (v4). **Dec 30 mix-up:** v5-v8 (3:27-3:37 PM) are the NASDAQ script pasted into this gold "
        "slot by mistake while the Nasdaq rules were being changed, which is why gold looked deleted and TradingView's numbers stopped matching. "
        "The real Nasdaq script was never changed. v9 put gold back; v10 (3:59 PM) is the fresh start with the same rules."),
}
NOT_SAVED_YET = []


def ny(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(NY)


def slug(name):
    return re.sub(r"[^A-Za-z0-9]+", " ", name).strip()


def inputs(src):
    found = set()
    for line in src.split("\n"):
        if "input." in line:
            labels = [x for x in re.findall(r'"([^"]+)"', line) if not re.match(r"\d{4}-\d\d-\d\d", x) and len(x) > 3]
            if labels:
                found.add(labels[0] if "timestamp(" not in line else labels[-1])
    return found


def comments(src):
    return [l.strip() for l in src.split("\n") if l.strip().startswith("//") and len(l.strip()) > 4]


def changes(old, new):
    """Plain-English summary of what changed between two versions."""
    if new.count("\n") < 5:
        return "Empty save (the editor was cleared, then saved; the next version puts the code back)."
    if old is None:
        return "First save."
    out = []
    ai, ri = sorted(inputs(new) - inputs(old)), sorted(inputs(old) - inputs(new))
    if ai:
        out.append("New settings: " + "; ".join(ai[:4]) + (f" (+{len(ai) - 4} more)" if len(ai) > 4 else ""))
    if ri:
        out.append("Settings removed or renamed: " + "; ".join(ri[:3]) + (f" (+{len(ri) - 3} more)" if len(ri) > 3 else ""))
    co = set(comments(old))
    ac = [c.lstrip("/ -").strip() for c in comments(new) if c not in co]
    if ac:
        out.append("Notes added: " + " / ".join(x[:140] for x in ac[:2]) + (" …" if len(ac) > 2 else ""))
    a, b = set(old.split("\n")), set(new.split("\n"))
    n = len(b - a) + len(a - b)
    out.append(f"{n} lines changed" if n else "no code change (saved again)")
    return " · ".join(out)


def main():
    data = sorted((OUT / "data").glob("tradingview-scripts-*.json"))
    if not data:
        print("No TradingView read yet")
        return
    scripts = json.loads(data[-1].read_text())
    read_on = data[-1].stem.rsplit("-", 3)[-3:]
    for s in scripts:
        for v in s["versions"]:
            v["source"] = v["source"].replace("\r\n", "\n")
        s["versions"].sort(key=lambda v: float(v["v"]))
        s["first"], s["last"] = ny(s["versions"][0]["created"]), ny(s["versions"][-1]["created"])
    scripts.sort(key=lambda s: s["first"])
    files = 0
    for s in scripts:
        d = OUT / "files" / slug(s["name"])
        d.mkdir(parents=True, exist_ok=True)
        for v in s["versions"]:
            p = d / f"v{int(float(v['v'])):02d} {ny(v['created']):%Y-%m-%d}.pine"
            if not p.exists() or p.read_text() != v["source"]:
                p.write_text(v["source"])
                files += 1

    names = {s["name"] for s in scripts}
    L = ["# Script Family Tree", "",
         "*Back to [[Trading Records]] · [[Trading Scripts]]. Made automatically from TradingView's own saved versions "
         f"(read {'-'.join(read_on)}). Every version's code is in `Script History/files/`. Edits here get replaced.*", "",
         "## Where they are now", "", "| Script | Status | Saved versions | First → last save |", "|---|---|---|---|"]
    order = lambda n: (0 if n.startswith("IN USE") else 1 if "Tracking" in n or "Test" in n else 2)
    rows = [(TREE.get(s["name"], ("?", None, "Retired", ""))[2], s["name"], len(s["versions"]), f"{s['first']:%b %-d} → {s['last']:%b %-d, %Y}") for s in scripts]
    rows += [(TREE[n][2], n, 0, "not saved on TradingView yet") for n in NOT_SAVED_YET if n not in names]
    for st, n, k, when in sorted(rows, key=lambda r: (order(r[0]), r[1])):
        L.append(f"| [[#{n}\\|{n}]] | {'**' + st + '**' if order(st) == 0 else st} | {k or '—'} | {when} |")

    def branch(parent, depth):
        out = []
        kids = [n for n, t in TREE.items() if t[1] == parent]
        kids.sort(key=lambda n: next((s["first"] for s in scripts if s["name"] == n), datetime.max.replace(tzinfo=timezone.utc)))
        for n in kids:
            s = next((x for x in scripts if x["name"] == n), None)
            when = f"{s['first']:%b %-d}" if s else "Dec 30 (to be saved)"
            out.append(f"{'    ' * depth}- **{n}** · {when} · {TREE[n][2]}")
            out += branch(n, depth + 1)
        return out

    L += ["", "## How they evolved (oldest first)", "",
          "Each script under the one it was copied from. Three families: the **Session Breakout** scripts (Oct–Nov), "
          "the **MAMBA** Nasdaq scripts (Nov–now) and **MAMBA GOLD** (Dec–now, built from the Nasdaq Select script).", ""]
    L += branch(None, 0)
    L += ["", "## Every script, every version", ""]
    for s in scripts:
        fam, parent, st, what = TREE.get(s["name"], ("?", None, "Retired", ""))
        L += [f"### {s['name']}", "", f"**{st}** · {fam} family" + (f" · copied from [[#{parent}\\|{parent}]]" if parent else " · a starting point"), "", what, "",
              "| Version | Saved (New York) | Lines | What changed |", "|---|---|---|---|"]
        prev = None
        for v in s["versions"]:
            L.append(f"| v{int(float(v['v']))} | {ny(v['created']):%a %b %-d, %Y %-I:%M %p} | {v['source'].count(chr(10)) + 1} | {changes(prev, v['source'])} |")
            if v["source"].count("\n") >= 5:
                prev = v["source"]
        L.append("")
    for n in NOT_SAVED_YET:
        if n not in names:
            L += [f"### {n}", "", f"**{TREE[n][2]}** · copied from [[#{TREE[n][1]}\\|{TREE[n][1]}]]", "", TREE[n][3] + " Not saved on TradingView yet; the code is in [[Trading Scripts]].", ""]
    note = OUT / "Script Family Tree.md"
    text = "\n".join(L) + "\n"
    if not note.exists() or note.read_text() != text:
        note.write_text(text)
    print(f"Script History: {len(scripts)} scripts, {sum(len(s['versions']) for s in scripts)} versions, {files} files written -> {OUT}")


if __name__ == "__main__":
    main()
