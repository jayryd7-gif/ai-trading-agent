"""
script_notes.py - Writes the "Trading Scripts" notes in the Obsidian vault (added Dec 30, 2026 at the user's request):
every TradingView script by name, each with a complete copy-and-paste version, linked to its Trading Records days.

  Trading Records/Trading Scripts.md                   the scripts in use now, in full, plus the list of all of them
  Trading Records/Trading Scripts - older versions.md  the older ones, in full

The code comes from the repo's .pine files. tradingview/tradingview-copies/ holds exact copies of what is saved on
TradingView (checked by fingerprint on Dec 30, 2026): when a script is changed on TradingView, update its file here.
The 10 PM script is read from the private tradeify-50k-agent repo and must not be copied into this public one.
trade_records.py runs this; nothing in the vault is ever deleted.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TV = ROOT / "tradingview"
COPIES = "tradingview-copies/"
MAIN, OLD = "Trading Scripts", "Trading Scripts - older versions"

# heading (also the link target), name on TradingView, file, status, what it does, key of its results in trade_records.py
CURRENT = [
    ("Nasdaq new rules", "MAMBA NQ - Select 50K - NEW RULES (tracker)", COPIES + "mamba_nq_new_rules_tracker.pine", "Being tracked from Dec 31, 2026, no alert",
     "The original with two changes: stronger confirm (the next candle must close past the breakout candle's own low / high) and the stop moves to the entry after Target 1. 60-day backtest $10,734 vs $6,116.", "nqnew"),
    ("Nasdaq original", "MAMBA NQ - Tradeify Select 50K (fresh Dec 15)", COPIES + "mamba_nq_select50k_LIVE.pine", "In use, on the chart",
     "The main Nasdaq script. 6 micros, Monday to Thursday, entries 9:30-11:00 AM New York. After each target the stop goes 5 points past that candle.", "nasdaq"),
    ("Nasdaq stop to entry after Target 1", "MAMBA NQ - Select 50K - STOP TO ENTRY AFTER T1 (tracker)", COPIES + "mamba_nq_stop_to_entry_tracker.pine", "Being tracked, on the chart, no alert",
     "The original with one change: when Target 1 is hit, the stop moves to the entry price. Tracked next to the original from Dec 30, 2026.", "nqbe"),
    ("Nasdaq 8 contracts", "MAMBA NQ - Select 50K - 8 CONTRACTS (tracker) - NEW RULES", COPIES + "mamba_nq_8_contracts_tracker.pine", "Being tracked, on the chart, no alert",
     "The NEW RULES (stronger confirm + stop to entry after Target 1) sized at 8 micros (3 / 3 / 1 + 1 runner). Switched Dec 30, 2026, "
     "counted from Thu Dec 31. Why: 60-day backtest +$13,364 vs +$7,696 for the old 8-contract script, worst day -$936 vs -$1,948. "
     "The old version (original rules at 8, Dec 21-30) is under older versions.", "nq8"),
    ("Gold original", "MAMBA GOLD - Select 50K (fresh Jan 3)", "mamba_gold_select50k_strategy.pine", "In use from Sun Jan 3, 2027 (fresh start): 3 contracts, skip 8 PM, confirm (Dec 31 change)",
     "The main gold script. 6 micros, Sunday to Thursday nights, entries 8:00-11:00 PM New York. Same rules as Dec 17-30, 2026, started fresh with no days traded.", "gold"),
    ("Gold skip the 8 PM candle", "not on TradingView yet", "mamba_gold_select50k_skip8pm_PLANNED.pine", "Planned, not in use",
     "The gold script without entries on the 8:00 PM candle. Goes live only when you decide.", None),
    ("Gold confirm candle", "not saved on TradingView", "mamba_gold_confirm_tracker.pine", "Test version, not in use",
     "The gold script, but it waits for the next candle to close past the breakout candle.", None),
]
OLDER = [
    ("Nasdaq 8 contracts Dec 21-30, 2026", "MAMBA NQ - Select 50K - 8 CONTRACTS (tracker)", "archive/mamba_nq_8_contracts_tracker_2026-12-30.pine", "Older",
     "The 8-contract tracker as it ran Dec 21-30, 2026: the original rules at 8 micros. Replaced by the NEW RULES at 8 on Dec 30.", None),
    ("Gold Dec 17-30, 2026", "MAMBA GOLD - Select 50K (TradersPost paper)", "archive/mamba_gold_select50k_2026-12-30_live.pine", "Older", "The gold script as it ran until Dec 30, 2026 (same rules as the fresh one; only the start date and name differ).", None),
    ("Gold first version", "MAMBA GOLD - Select 50K (TradersPost paper)", COPIES + "mamba_gold_first_version.pine", "Older", "The gold script as it was on Dec 17, 2026, before the later stop and retry changes.", None),
    ("Nasdaq Growth 50K", "MAMBA NQ - Tradeify 50K Growth (automated)", "mamba_tradeify_50k_strategy.pine", "Older", "The Growth-account script that the Select script was built from.", None),
    ("Nasdaq Breakout Scalp", "MAMBA NQ - Breakout Scalp (50K tracking)", COPIES + "mamba_nq_breakout_scalp.pine", "Older", "The earlier 50K tracking version.", None),
    ("Micros Alpha 100K", "MAMBA MICROS - Alpha Funded 100K Flex", "mamba_micros_alpha_strategy.pine", "Older", "Alpha Funded 100K version. Alpha does not allow bots.", None),
    ("Micros Alpha 100K fresh", "MAMBA MICROS - Alpha Funded 100K Flex (fresh from Nov 30)", "mamba_micros_alpha_fresh_strategy.pine", "Older", "The same, started fresh on Nov 30, 2026.", None),
    ("Minis Alpha 100K", "not saved on TradingView", "mamba_minis_alpha_100k_strategy.pine", "Older", "Alpha 100K with mini contracts.", None),
    ("Minis", "not saved on TradingView", "mamba_minis_strategy.pine", "Older", "Mini-contract version.", None),
    ("Opening range tracking", "OPENING RANGE - Session Breakout (tracking)", COPIES + "opening_range_tracking.pine", "Older", "Tracks breakouts of the 9:30-10:00 range.", None),
    ("Tradeify 50K 10 PM", "Tradeify 50K LIVE 10PM - Clean Start", "private:30ed375f0e", "Older", "Session breakout with the 10 PM gold window.", None),
    ("Tradeify 50K clean start", "Tradeify 50K LIVE - Clean Start", COPIES + "tradeify_50k_live_clean_start.pine", "Older", "", None),
    ("Session Breakout 50K", "Session Breakout - Tradeify 50K", "breakout_strategy_original.pine", "Older", "", None),
    ("Session Breakout", "Session Breakout (ai-trading-agent)", COPIES + "session_breakout.pine", "Older", "", None),
    ("Session Breakout copy", "Session Breakout (ai-trading-agent) copy", COPIES + "session_breakout_copy.pine", "Older", "", None),
    ("Test 3", "Test#3 ai agent trading", COPIES + "test3_ai_agent_trading.pine", "Older", "", None),
]


def code(file):
    """A script's full text. "private:<id>" = that exact saved version in the private tradeify-50k-agent repo."""
    if file.startswith("private:"):
        r = subprocess.run(["git", "-C", str(ROOT.parent / "tradeify-50k-agent"), "cat-file", "-p", file[8:]], capture_output=True, text=True)
        return r.stdout.replace("\r\n", "\n").rstrip() or "Not available on this computer."
    return (TV / file).read_text().rstrip()


def link(key):
    """The Obsidian link to a script's section, for the day notes."""
    head = next(s[0] for s in CURRENT if s[5] == key)
    return f"[[{MAIN}#{head}|{head}]]"


def section(s, results, money):
    head, name, file, status, about, key = s
    out = [f"## {head}", "", f"**Name on TradingView:** {name}", f"**Status:** {status}", ""]
    if about:
        out += [about, ""]
    days = sorted(results.get(key, []), reverse=True) if key else []
    if days:
        out += [f"**Its trading days** (newest first, total {money(sum(n for _, n in days))}):", "",
                " · ".join(f"[[{d}]] {money(n)}" for d, n in days), ""]
    return out + ["**Copy and paste** (use the copy button in the corner of the box):", "", "```pine", code(file), "```", ""]


def build(out_dir, write, results, money):
    """Write both notes. results = {key: [(day, net), ...]}."""
    row = lambda s, note: f"| [[{note}#{s[0]}\\|{s[0]}]] | {s[1]} | {s[3]} |"
    how = ["**To use one:** open the Pine Editor on TradingView, choose Create new > Strategy, delete what is there, paste, save it under a NEW name, "
           "then Add to chart. Nasdaq scripts need the MNQ 5-minute chart, gold scripts the MGC 5-minute chart. "
           "Never paste over a script that is in use.", ""]
    main = [f"# {MAIN}", "", "*Back to [[Trading Records]]. This note is made automatically, so edits here get replaced.*", ""] + how + [
        "| Script | Name on TradingView | Status |", "|---|---|---|"] + [row(s, MAIN) for s in CURRENT] + [row(s, OLD) for s in OLDER] + [""]
    for s in CURRENT:
        main += section(s, results, money)
    old = [f"# {OLD}", "", f"*Back to [[{MAIN}]] or [[Trading Records]]. Made automatically.*", "", "Kept so any of them can be used again. None of these is in use.", ""]
    for s in OLDER:
        old += section(s, results, money)
    return write(out_dir / f"{MAIN}.md", "\n".join(main)) + write(out_dir / f"{OLD}.md", "\n".join(old))
