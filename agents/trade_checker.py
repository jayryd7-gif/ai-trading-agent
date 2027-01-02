"""
trade_checker.py - goes over every Select 50K trade, Nasdaq and gold, and checks it against the script's own rules.

For every session since each script went live it answers:
  Did we miss an entry?       replays the session on micro prices with the script's rules and looks for a trade we don't have
  Should we have been in?     a trade the rules do not explain, or one outside the hours or on the wrong day
  Did it enter properly?      side, candle, price and number of contracts (including the smaller size near the drawdown floor)
  Did it exit properly?       targets at the right prices and sizes, the stop where the script would have it, back to 0 contracts
  Is it written down right?   the legs add up to the saved result, nothing filled late or at a bad price

Records:  select50k-paper.csv, gold-paper.csv (real paper fills), script-results.csv (TradingView, when TradersPost is off),
          nq8-tracker.csv (8 contracts; new rules from Dec 31), nq-new-rules-tracker.csv (6-contract new rules, from Dec 31),
          nq-stop-to-entry-tracker.csv (retired Dec 30, its one day still checked), select50k-actual.csv (the live account), *-fills.csv (each order).
Rules:    tradingview/mamba_*_select50k_strategy.pine, replayed with experiments/mamba_test.py and agents/mamba_log.py's settings.
Prices:   Yahoo's MNQ and MGC, which can differ a little from TradingView's. A miss by less than that difference is called a
          close call, never a mistake.

IT CHANGES NOTHING but its own two files: paper-trading/trade-check.json and paper-trading/trade-check.md. Plain math, no AI.
A session keeps its last result once Yahoo no longer has its prices (about 60 days).

Run: python3 agents/trade_checker.py            every session
     python3 agents/trade_checker.py 2026-12-22 also prints that day in full
"""
import csv
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "agents"), str(ROOT / "experiments")]

import main as R
import mamba_log as L
import mamba_test as M
from data import load_from_yahoo

PAPER = ROOT / "paper-trading"
JSON, PAGE = PAPER / "trade-check.json", PAPER / "trade-check.md"
YAHOO = {"nasdaq": "MNQ=F", "gold": "MGC=F"}
NAME = {"nasdaq": "Nasdaq", "gold": "Gold"}
STEP, PV = {"nasdaq": 30, "gold": 6}, {"nasdaq": 2, "gold": 10}
RUNNER = {"nasdaq": 300, "gold": 60}
NEAR = {"nasdaq": 6.0, "gold": 1.2}               # points Yahoo and TradingView can differ
OPEN = {"nasdaq": (9, 30), "gold": (20, 0)}
WINDOW = {"nasdaq": 90, "gold": 180}              # minutes entries are allowed after the open
DAYS = {"nasdaq": {0, 1, 2, 3}, "gold": {6, 0, 1, 2, 3}}     # Mon-Thu; Sun-Thu nights
SINCE = {"nasdaq": date(2026, 12, 15), "gold": date(2026, 12, 17)}
DONE = {"nasdaq": timedelta(hours=6, minutes=30), "gold": timedelta(hours=8, minutes=15)}
# The paper accounts' first day (the live one ended Dec 16). Gold starts fresh at $50,000 on Sun Jan 3, 2027 (its
# script counts nothing before then), so the drawdown room from that night on comes from the new account only.
ACCOUNT_FROM = {"nasdaq": ["2026-12-17"], "gold": ["2026-12-17"] + L.FRESH["gold"]}
OK, NOTE, BAD = "ok", "note", "problem"
MARK = {OK: "✅", NOTE: "🟡", BAD: "❌"}


# ---------------------------------------------------------------- what was recorded
def rows(name):
    try:
        with open(PAPER / name, newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


NUM = r"([\d,]+(?:\.\d+)?)"


def clock(text, start):
    """'9:40' or '8:05 PM' as a time in this session."""
    m = re.match(r"(\d+):(\d+)\s*(AM|PM)?", text)
    h, mi = int(m[1]), int(m[2])
    if m[3]:
        h = h % 12 + (12 if m[3] == "PM" else 0)
    elif start.hour >= 18 and 6 <= h < 12:         # gold notes leave out PM after the first time
        h += 12
    t = start.replace(hour=h, minute=mi)
    return t + timedelta(days=1) if t < start - timedelta(hours=1) else t


def from_note(note, start, late):
    """The trades written in a record's note. late = minutes between the entry candle and the time written (5 for fills)."""
    out = []
    for part in re.split(r"\(\d\)\s", note):
        e = re.search(rf"\b(long|short) (\d+)(?: \w+)? @ {NUM} \((\d+:\d+(?: [AP]M)?)", part)
        if not e:
            continue
        f = lambda x: float(x.replace(",", ""))
        legs = []
        for m in re.finditer(rf"\b(T[123]|stop|runner) (\d+)(?: exit)? @ {NUM} \((\d+:\d+(?: [AP]M)?)", part[e.end():]):
            legs.append({"what": "Stop" if m[1] == "stop" else "Runner" if m[1] == "runner" else m[1], "contracts": int(m[2]), "price": f(m[3]),
                         "time": clock(m[4], start)})
        out.append({"direction": e[1], "contracts": int(e[2]), "entry": f(e[3]), "entry_time": clock(e[4], start) - timedelta(minutes=late), "legs": legs})
    return out


def session_start(mk, d):
    return datetime(d.year, d.month, d.day, *OPEN[mk])


def recorded(mk):
    """{day: {kind, net, trades, fees}} from every place this market's results are kept."""
    out = {}
    if mk == "nasdaq":
        for r in rows("select50k-actual.csv"):
            legs = [x for x in rows("select50k-fills.csv") if x["day"] == r["day"]]
            out[r["day"]] = {"kind": "live account", "net": float(r["net"]), "note": r["note"], "legs": legs}
    for r in rows("select50k-paper.csv" if mk == "nasdaq" else "gold-paper.csv"):
        out[r["day"]] = {"kind": "paper fills", "net": float(r["net"]), "note": r["note"], "late": 5, "fee": 0}
    for r in rows("script-results.csv"):
        if r["market"] == mk and r["day"] not in out:
            out[r["day"]] = {"kind": r["kind"], "net": float(r["script_net"]), "note": r["note"], "late": 0, "fee": 1}
    for day, r in out.items():
        r["trades"] = from_note(r["note"], session_start(mk, date.fromisoformat(day)), r["late"]) if "late" in r else []
    return out


# ---------------------------------------------------------------- what the rules say
def settings(mk, day, newest=False):
    """The rules for one session, from agents/mamba_log.py. newest = the script as it is now (a TradingView replay), but
    never one that starts fresh after this day: a fresh script (gold from Jan 3, 2027) shows no trades before its start.
    A paused night (mamba_log.PAUSED) gives the rules of that time with off=True added, so the caller knows."""
    steps = L.configs(mk)
    if newest:
        later = [f for f in L.FRESH.get(mk, []) if f > day]
        cfg = [c for a, b, c in steps if not later or a < later[0]][-1]
    else:
        cfg = next(c for a, b, c in steps if a <= day < b)
        if L.paused(mk, day):
            cfg = dict(cfg, off=True)
    return dict(cfg, max_stop=60) if mk == "nasdaq" else cfg


def plan_for(cfg, retry, risk=None, allow=None):
    """(contracts sold at T1, T2, T3, runner) the script uses for one trade, or None for no trade.
    retry = a try after a losing trade that night. Near the drawdown floor (risk per contract * full size >= allow) the
    script steps down on its own, the same way in both gold scripts and the Nasdaq one: 1/1/1+1, 1/1/1, 1/1, 1."""
    full = tuple(cfg["plan"])
    if allow is None or risk * sum(full) < allow:
        return tuple(cfg["retry_plan"]) if retry and cfg.get("retry_plan") else full
    for plan in ((1, 1, 1, 1 if full[3] else 0), (1, 1, 1, 0), (1, 1, 0, 0), (1, 0, 0, 0)):
        if risk * (4 if plan == (1, 1, 1, 1) else sum(plan)) < allow:
            return plan
    return None


def first_stop(bars, t, d, cfg):
    """The script's first stop for an entry on the candle at t: past the far end of that candle, or of it and the candle
    before it ("last2", gold since Dec 27, 2026). With confirm on, that is the confirming candle and the breakout candle."""
    mode = cfg.get("stop_mode", "candle")
    n = int(mode[4:]) if mode.startswith("last") else 1
    i = next((k for k, (x, _) in enumerate(bars) if x == t), None)
    if i is None:
        return None
    xs = [c for _, c in bars[max(0, i - n + 1): i + 1]]
    return min(c.low for c in xs) if d == 1 else max(c.high for c in xs)


def replay(mk, data, day, cfg):
    """The trades and skipped setups the rules give for one session."""
    M.mamba(mk, data, 62, **cfg)
    return [t for t in M.mamba.details if t["day"].isoformat() == day], [s for s in M.mamba.skips if s["day"].isoformat() == day]


def holes(bars, a, b):
    """Minutes of prices missing between a and b."""
    have = {t for t, _ in bars if a <= t < b}
    n = int((b - a).total_seconds() // 300)
    return 5 * sum(a + timedelta(minutes=5 * k) not in have for k in range(n))


def rules_at(mk, bars, t, d, cfg):
    """[(rule, passed, how close, a miss this small could be the price feed)] for an entry on the candle that starts at t."""
    i = next((k for k, (x, _) in enumerate(bars) if x == t), None)
    if i is None or i < 8:
        return []
    b = i - 1 if cfg.get("confirm") else i
    prior, c = [x for _, x in bars[b - 6:b]], bars[b][1]
    start = session_start(mk, t.date() if t.hour >= OPEN[mk][0] else t.date() - timedelta(days=1))
    first = start + timedelta(minutes=max(0, -cfg.get("before", 0)))
    line = max(x.high for x in prior) if d == 1 else min(x.low for x in prior)
    avg = sum(abs(x.close - x.open) for x in prior) / 6
    size, past, need = abs(c.close - c.open) / avg if avg else 9, d * (c.close - line), cfg["push"]
    out = [(f"breakout candle closed {past:+.2f} points past the last 30 minutes' {'high' if d == 1 else 'low'}", past > 0, abs(past) < NEAR[mk]),
           (f"its body was {size:.2f}x the average (needs {need:g}x)", size >= need, abs(size - need) < .25 * need)]
    if first > start:
        out.append((f"the breakout candle was the {bars[b][0]:%-I:%M %p} candle (the rules skip the first {(first - start).seconds // 60} minutes)",
                     bars[b][0] >= first, False))
    if cfg.get("near_key"):
        start = session_start(mk, t.date())
        pre = [x for tt, x in bars if start - timedelta(hours=2) <= tt < start]
        if pre:
            key = d * (c.close - (max(x.high for x in pre) if d == 1 else min(x.low for x in pre)))
            out.append((f"it closed {key:+.2f} points from the 7:30-9:30 {'high' if d == 1 else 'low'} (0 to 10 past it is skipped)", not 0 <= key < 10,
                        min(abs(key), abs(key - 10)) < NEAR[mk]))
    if cfg.get("confirm"):
        n = bars[i][1]
        far, body = d * (n.close - line), d * (n.close - n.open)
        out.append((f"the next candle closed {far:+.2f} points past the line, {'in the same direction' if body > 0 else 'against it'}", far > 0 and body > 0,
                    min(abs(far), abs(body)) < NEAR[mk]))
    return out


def walk(bars, start, d, entry, entry_time, stop, plan, cfg, mk):
    """The exits the script should make from this entry, 5-minute candle by candle, moving the stop only when a candle closes."""
    step, moves = STEP[mk], cfg["moves"]
    aims = [("T1", step), ("T2", 2 * step), ("T3", 3 * step), ("Runner", RUNNER[mk])]
    legs, left, hit, moved = [], sum(plan), 0, 0
    end = start + (timedelta(hours=6, minutes=25) if mk == "nasdaq" else timedelta(hours=8))
    for t, c in bars:
        if t <= entry_time:
            continue
        far, best = (c.low, c.high) if d == 1 else (c.high, c.low)
        if d * (far - stop) <= 0:
            legs.append({"what": "Stop", "contracts": left, "price": stop, "time": t})
            return legs
        while hit < 4 and d * (best - (entry + d * aims[hit][1])) >= 0:
            if plan[hit]:
                legs.append({"what": aims[hit][0], "contracts": plan[hit], "price": entry + d * aims[hit][1], "time": t})
                left -= plan[hit]
            hit += 1
        if not left:
            return legs
        if min(hit, 3) > moved:
            moved = min(hit, 3)
            rule = moves[moved]
            new = entry if rule == "entry" else entry - d * rule[1] if rule[0] == "below" else far - d * rule[1]
            stop = new if d * (new - stop) > 0 else stop
        if t >= end:
            break
        last = (t, c)
    legs.append({"what": "Close", "contracts": left, "price": c.close, "time": t})
    return legs


PLANS = {8: (3, 3, 1, 1), 6: (2, 2, 1, 1), 4: (1, 1, 1, 1), 3: (1, 1, 1, 0), 2: (1, 1, 0, 0), 1: (1, 0, 0, 0)}


# ---------------------------------------------------------------- one trade
def money(v):
    return f"{'-' if v < 0 else '+'}${abs(v):,.0f}"


def check_trade(mk, tr, want, bars, cfg, start, room, retry=False):
    """[(level, text)] for one recorded trade. want = the matching trade from the replay, or None. room = the loss the script
    allows before this trade (None = not known). retry = a try after a losing trade that night."""
    out, d, near = [], 1 if tr["direction"] == "long" else -1, NEAR[mk]
    say = lambda level, text: out.append((level, text))
    when = (tr["entry_time"] - start).total_seconds() / 60
    skip = max(0, -cfg.get("before", 0))                 # gold from Jan 3, 2027: no entry on the 8:00 PM candle
    if not 0 <= when < WINDOW[mk]:
        say(BAD, f"Entered on the {tr['entry_time']:%-I:%M %p} candle, outside the entry hours")
    elif when < skip:
        say(BAD, f"Entered on the {tr['entry_time']:%-I:%M %p} candle, which the rules skip (no entry in the first {skip} minutes)")
    gone = holes(bars, tr["entry_time"] - timedelta(minutes=125 if mk == "nasdaq" else 40), tr["entry_time"] + timedelta(minutes=5))
    if want is None and gone:
        say(NOTE, f"Can't confirm the entry: Yahoo is missing {gone} minutes of prices before it. Check it on the TradingView chart")
    elif want is None:
        why = rules_at(mk, bars, tr["entry_time"], d, cfg)
        failed = [w for w in why if not w[1]]
        close = failed and all(w[2] for w in failed)
        say(NOTE if close or not why else BAD, "The replay does not take this trade" + (": " + "; ".join(w[0] for w in failed) if failed else "")
            + (". That is close enough to be the difference between price feeds" if close else ""))
    else:
        if want["direction"] != tr["direction"]:
            say(BAD, f"Went {tr['direction']}, the rules say {want['direction']}")
        gap = (tr["entry_time"] - want["entry_time"]).total_seconds() / 60
        off = tr["entry"] - want["entry"]
        if gap:
            say(NOTE if abs(gap) <= 5 else BAD, f"Entered on the {tr['entry_time']:%-I:%M} candle, the replay on the {want['entry_time']:%-I:%M} candle")
        elif abs(off) > near:
            say(NOTE if abs(off) < 3 * near else BAD, f"Entry price {tr['entry']:,.2f} is {abs(off):.2f} points from the replay's {want['entry']:,.2f}")
        else:
            say(OK, f"Right side, right candle ({tr['entry_time']:%-I:%M %p}) and right price (within {abs(off):.2f} points)")

    # the stop: the far end of the entry candle (the confirming one when confirm is on), or of it and the candle before it
    # (gold since Dec 27, 2026), at most 60 points on Nasdaq
    stop = first_stop(bars, tr["entry_time"], d, cfg)
    if stop is None:
        say(NOTE, "No price data for the entry candle, so the stop and exits could not be checked")
        return out
    if mk == "nasdaq" and abs(tr["entry"] - stop) > 60:
        stop = tr["entry"] - d * 60
    risk = abs(tr["entry"] - stop) * PV[mk]

    # the size: the script's plan (3 micros for gold from Jan 3, 2027, 2 on a try after a loss), or its own smaller
    # size near the drawdown floor
    n, normal = tr["contracts"], plan_for(cfg, retry)
    full, again = sum(normal), " on a try after a loss" if retry and cfg.get("retry_plan") else ""
    if room is None:
        plan = normal
        say(OK if n == full else NOTE, f"{n} contracts{again}" + ("" if n == full else f", not {full}"))
    else:
        plan = plan_for(cfg, retry, risk, room)
        right = sum(plan) if plan else 0
        top = sum(cfg["plan"])
        nearby = [plan_for(cfg, retry, risk + e, room) for e in [x * near * PV[mk] / 10 for x in range(-10, 11)]]
        if n == right:
            say(OK, f"{n} contracts{again}, the right size" + ("" if plan == normal else f": a full {top} would have risked ${risk * top:,.0f} with only ${room:,.0f} allowed before the drawdown floor"))
        elif any(p and sum(p) == n for p in nearby):
            plan = next(p for p in nearby if p and sum(p) == n)
            say(NOTE, f"{n} contracts instead of {right}: right at the script's limit near the drawdown floor (risk ${risk * top:,.0f}, allowed ${room:,.0f}), so a small price difference decides it")
        else:
            say(BAD, f"{n} contracts{again}, the rules say {right} (risk ${risk:,.0f} each, ${room:,.0f} allowed)")
            plan = None

    # targets, position and exits
    if plan is None or sum(plan) != n:
        plan = PLANS.get(n)
    sold = sum(x["contracts"] for x in tr["legs"])
    if sold != n:
        say(BAD, f"Entered {n} contracts but the exits add up to {sold}")
    else:
        say(OK, "Every contract was closed, back to 0")
    if plan:
        for x in tr["legs"]:
            if x["what"] in ("T1", "T2", "T3"):
                k = int(x["what"][1])
                aim = tr["entry"] + d * k * STEP[mk]
                if abs(x["price"] - aim) > .051 * PV[mk] or x["contracts"] != plan[k - 1]:
                    say(BAD, f"{x['what']}: {x['contracts']} at {x['price']:,.2f}, should be {plan[k - 1]} at {aim:,.2f}")
        should = walk(bars, start, d, tr["entry"], tr["entry_time"], stop, plan, cfg, mk)
        real_hit = [x["what"] for x in tr["legs"] if x["what"][0] == "T"]
        want_hit = [x["what"] for x in should if x["what"][0] == "T"]
        end, aim = tr["legs"][-1] if tr["legs"] else None, should[-1]
        if tr["legs"] and holes(bars, tr["entry_time"], tr["legs"][-1]["time"].replace(second=0)):
            say(NOTE, "Can't confirm the exits: Yahoo is missing prices during the trade. Check them on the TradingView chart")
        elif real_hit != want_hit:
            say(NOTE, f"Reached {', '.join(real_hit) or 'no target'}; the replay reached {', '.join(want_hit) or 'no target'}. Check it on the chart")
        elif end:
            off = abs(end["price"] - aim["price"])
            text = f"last exit at {end['price']:,.2f} ({end['time']:%-I:%M %p}), the replay's at {aim['price']:,.2f} ({aim['time']:%-I:%M %p})"
            say(OK if off <= near else NOTE, ("Targets and stop were right: " if off <= near else f"Targets were right, but the final exit is {off:.2f} points off: ") + text)
    return out


def result_of(tr, mk, fee):
    d = 1 if tr["direction"] == "long" else -1
    return sum(d * (x["price"] - tr["entry"]) * PV[mk] * x["contracts"] for x in tr["legs"]) - fee * tr["contracts"]


def check_orders(mk, day):
    """Each order's delay and price (only on days TradersPost was on)."""
    out, held = [], 0
    for r in rows("select50k-fills.csv" if mk == "nasdaq" else "gold-fills.csv"):
        if r["day"] != day:
            continue
        n = int(r["contracts"])
        if r["leg"] == "entry":
            if held:
                out.append((BAD, f"A new entry was sent while {held} contracts were still open"))
            held += n
        elif not held:
            out.append((BAD, f"{r['leg']}: {n} contracts traded with nothing open, which opened an accidental position"))
            held = n
        elif n > held:
            out.append((BAD, f"{r['leg']}: {n} contracts traded with only {held} open"))
            held = n - held
        else:
            held -= n
        if r["status"] != "filled":
            out.append((BAD, f"{r['leg']}: {r['status']}"))
        try:
            wait = sum(a * b for a, b in zip((int(y) - int(x) for x, y in zip(r["signal_time"].split(":"), r["fill_time"].split(":"))), (3600, 60, 1)))
            slip = abs(float(r["fill_price"]) - float(r["signal_price"]))
        except ValueError:
            continue
        if wait > 5:
            out.append((NOTE, f"{r['leg']} filled {wait} seconds after its signal"))
        if slip > NEAR[mk]:
            out.append((NOTE, f"{r['leg']} filled {slip:.2f} points from its signal"))
    if held:
        out.append((BAD, f"{held} contracts were still open after the last order"))
    return out


# ---------------------------------------------------------------- one session
def rooms(mk, recs):
    """{day: loss the script allows on the first trade} from the account's own balance: $1,250 a day, $250 kept above the floor."""
    out, bal, peak, starts = {}, 50000.0, 50000.0, list(ACCOUNT_FROM[mk])
    for day in sorted(recs):
        if day < starts[0]:
            continue
        while len(starts) > 1 and day >= starts[1]:     # a fresh account: back to $50,000
            starts.pop(0)
            bal = peak = 50000.0
        floor = peak - 2000 if mk == "gold" else min(peak - 2000, 50100)
        out[day] = (bal, floor)
        r = recs[day]
        bal += sum(result_of(t, mk, 1) for t in r["trades"])
        peak = max(peak, bal)
    return out


def check_session(mk, d, recs, data, bars, room, now):
    day, start = d.isoformat(), session_start(mk, d)
    rec, findings = recs.get(day), []
    base = {"day": day, "market": mk, "kind": rec["kind"] if rec else "", "net": rec["net"] if rec else None}
    if now < start + DONE[mk]:
        return dict(base, state="open", title="Session not finished yet", findings=[])
    during = [c for t, c in bars if start <= t < start + timedelta(minutes=WINDOW[mk])]
    if not during and not rec:
        return dict(base, state=OK, title="Market closed", findings=[])
    gone = holes(bars, start - timedelta(minutes=120 if mk == "nasdaq" else 30), start + timedelta(minutes=WINDOW[mk]))
    if gone and not (rec and rec.get("trades")):
        findings.append((NOTE, f"Yahoo is missing {gone} minutes of prices, so a missed entry can't be ruled out. Check the TradingView chart"))
    cfg = settings(mk, day, newest=bool(rec and rec["kind"] == "TV replay"))
    if cfg.get("off") and not rec:
        return dict(base, state=OK, title="Script paused, no trade expected", findings=[[OK, "The gold script was paused this night, so no trade was expected"]])
    if cfg.get("off"):
        findings.append((NOTE, "The script was paused this night, but a trade is saved. Checked with the rules from before the pause"))
    cfg = {k: v for k, v in cfg.items() if k != "off"}    # "off" is the checker's own note, not a replay setting
    want, skips = replay(mk, data, day, cfg)
    trades = rec["trades"] if rec else []
    if rec and rec["kind"] == "live account":
        findings += check_orders(mk, day)
        findings += [(NOTE, f"The rules gave a {t['direction']} from {t['entry']:,.2f} on the {t['entry_time']:%-I:%M} candle that day") for t in want]
        return finish(base, findings, "Order problem on the live account")
    if rec and not trades:
        findings.append((BAD, "The saved note could not be read, so this trade was not checked"))

    used, spent = [], 0.0
    for k, tr in enumerate(trades):
        same = [w for w in want if w not in used and w["direction"] == tr["direction"] and abs((w["entry_time"] - tr["entry_time"]).total_seconds()) <= 900]
        w = min(same, key=lambda x: abs(x["entry_time"] - tr["entry_time"]), default=None)
        used += [w] if w else []
        allow = None
        if room:
            allow = min(1250 + spent, room[0] + spent - room[1] - 250)
        head = f"Trade {k + 1}: " if len(trades) > 1 else ""
        lost = any(result_of(t, mk, 1) <= 0 for t in trades[:k])   # a win ends the night, so an earlier trade lost
        findings += [(lv, head + tx) for lv, tx in check_trade(mk, tr, w, bars, cfg, start, allow, lost)]
        spent += result_of(tr, mk, 1)
    for w in want:
        if w in used:
            continue
        if trades and mk == "nasdaq":                   # one trade a day
            findings.append((NOTE, f"The replay's own trade that day is a {w['direction']} at {w['entry']:,.2f} on the {w['entry_time']:%-I:%M %p} candle"))
            continue
        if trades and any(result_of(t, mk, 1) > 0 for t in trades if t["entry_time"] < w["entry_time"]):
            continue                                    # a win ends the night
        why = rules_at(mk, bars, w["entry_time"], 1 if w["direction"] == "long" else -1, cfg)
        close = any(x[2] for x in why)
        findings.append((NOTE if close else BAD, f"{'Possible missed' if close else 'MISSED'} entry: {w['direction']} at {w['entry']:,.2f} on the {w['entry_time']:%-I:%M %p} candle, "
                         f"about {money(w['net'])} with {sum(x['contracts'] for x in w['fills']) or sum(cfg['plan'])} contracts. " + "; ".join(x[0] for x in why) + (". Close enough to be the price feed, so check the chart" if close else "")))
    if rec and trades:
        total = sum(result_of(t, mk, rec["fee"]) for t in trades)
        findings.append((OK, f"The legs add up to the saved result ({money(rec['net'])})") if abs(total - rec["net"]) < 1.01 else
                        (BAD, f"The legs add up to {money(total)} but {money(rec['net'])} is saved"))
        findings += check_orders(mk, day)
    if not trades and not want:
        findings.append((OK, "No trade, and the rules gave none"))
    for s in skips if not trades else []:
        findings.append((OK, f"Skipped on purpose: a {s['direction']} at {s['time']:%-I:%M %p}, {s['why']}"))
    return finish(base, findings, "")


def finish(base, findings, title):
    worst = BAD if any(l == BAD for l, _ in findings) else NOTE if any(l == NOTE for l, _ in findings) else OK
    if not title:
        missed = [t for l, t in findings if t.startswith(("MISSED", "Possible missed"))]
        title = missed[0].split(":")[0] if missed else {OK: "Followed the rules", NOTE: "Worth a look", BAD: "Something is wrong"}[worst]
        if worst == OK and base["net"] is None:
            title = "No trade, correctly"
    return dict(base, state=worst, title=title, findings=[list(x) for x in findings])


NQ8_NEW_RULES_FROM = "2026-12-31"


def check_tracker(recs, file="nq8-tracker.csv", size=8, market="nasdaq 8"):
    """A Nasdaq tracker (8 contracts, or stop to entry after Target 1) must take the same entries as the original script."""
    out = []
    # From Thu Dec 31, 2026 the 8-contract tracker runs the NEW RULES (user, Dec 30): its entries must then match the
    # 6-contract NEW RULES tracker, not the original script. Earlier days stay checked against the original.
    newrules = {r["day"]: r for r in rows("nq-new-rules-tracker.csv")} if file == "nq8-tracker.csv" else {}
    for r in rows(file):
        start = session_start("nasdaq", date.fromisoformat(r["day"]))
        if file == "nq8-tracker.csv" and r["day"] >= NQ8_NEW_RULES_FROM:
            ref = newrules.get(r["day"])
            six = from_note(ref["note"], start, 0) if ref else []
        else:
            six = recs.get(r["day"], {}).get("trades") or []
        t8, f = from_note(r["note"], start, 0), []
        if not t8 or not six:
            f.append((NOTE if file == "nq-new-rules-tracker.csv" else BAD if six or t8 else NOTE, "Only one of the two scripts has a readable trade that day"))
        else:
            a, b = t8[0], six[0]
            same = a["direction"] == b["direction"] and a["entry_time"] == b["entry_time"] and abs(a["entry"] - b["entry"]) <= NEAR["nasdaq"]
            other = "the 6-contract NEW RULES tracker" if file == "nq8-tracker.csv" and r["day"] >= NQ8_NEW_RULES_FROM else "the 6-contract script"
            soft = file == "nq-new-rules-tracker.csv"      # the stronger confirm can wait or skip where the original enters
            f.append((OK, f"Same entry as {other}") if same else (NOTE if soft else BAD, f"Different entry: {a['direction']} {a['entry']:,.2f} at {a['entry_time']:%-I:%M}, {other} {b['direction']} {b['entry']:,.2f} at {b['entry_time']:%-I:%M}"))
            total = sum(result_of(t, "nasdaq", 1) for t in t8)
            f.append((OK, "The legs add up to the saved result") if abs(total - float(r["net"])) < 1.01 else (BAD, f"The legs add up to {money(total)}, saved {money(float(r['net']))}"))
            if a["contracts"] != size or sum(x["contracts"] for x in a["legs"]) != size:
                f.append((BAD, f"Not {size} contracts in and {size} out"))
        out.append(finish({"day": r["day"], "market": market, "kind": "TV tracker", "net": float(r["net"])}, f, ""))
    return out


# ---------------------------------------------------------------- everything
def main():
    now = datetime.now(ZoneInfo("America/New_York")).replace(tzinfo=None)
    try:
        old = {f"{s['day']}|{s['market']}": s for s in json.loads(JSON.read_text())["sessions"]}
    except (OSError, ValueError, KeyError):
        old = {}
    found = dict(old)
    for mk in ("nasdaq", "gold"):
        recs = recorded(mk)
        data = {mk: load_from_yahoo(YAHOO[mk], "5m", "60d")}
        bars = R.timeline(data[mk])
        room, d = rooms(mk, recs), SINCE[mk]
        while d <= now.date():
            if d.weekday() in DAYS[mk] and session_start(mk, d) > bars[0][0] + timedelta(hours=3):
                found[f"{d.isoformat()}|{mk}"] = check_session(mk, d, recs, data, bars, room.get(d.isoformat()), now)
            d += timedelta(days=1)
        for day in recs:                       # a trade on a day the script should not trade at all
            x = date.fromisoformat(day)
            if x >= SINCE[mk] and x.weekday() not in DAYS[mk]:
                found[f"{day}|{mk}"] = finish({"day": day, "market": mk, "kind": recs[day]["kind"], "net": recs[day]["net"]}, [(BAD, f"Traded on a {x:%A}, which this script never trades")], "")
        if mk == "nasdaq":
            found.update({f"{s['day']}|{s['market']}": s for s in check_tracker(recs) + check_tracker(recs, "nq-stop-to-entry-tracker.csv", 6, "nasdaq stop to entry")
                          + check_tracker(recs, "nq-new-rules-tracker.csv", 6, "nasdaq new rules")})
    sessions = sorted(found.values(), key=lambda s: (s["day"], s["market"]), reverse=True)
    JSON.write_text(json.dumps({"at": now.isoformat(timespec="minutes"), "sessions": sessions}, indent=1, ensure_ascii=False) + "\n")
    PAGE.write_text(page(sessions, now))
    count = lambda st: sum(s["state"] == st for s in sessions)
    print(f"{len(sessions)} sessions checked: {count(OK)} fine, {count(NOTE)} worth a look, {count(BAD)} with a problem, {count('open')} not finished")
    changed = [s for s in sessions if s != old.get(f"{s['day']}|{s['market']}")]
    print("NEW OR CHANGED SINCE THE LAST CHECK" if changed else "Nothing changed since the last check")
    for s in changed if len(sys.argv) < 2 else [s for s in sessions if s["day"] == sys.argv[1]]:
        print(f"\n{MARK.get(s['state'], '⏳')} {s['day']} {s['market']} {s['kind']} {'' if s['net'] is None else money(s['net'])}: {s['title']}")
        print("\n".join(f"   {MARK[l]} {t}" for l, t in s["findings"]))


def page(sessions, now):
    out = ["# 🔎 Trade check", "", f"*Checked {now:%Y-%m-%d %H:%M} New York time by agents/trade_checker.py. Plain math, no AI.*", "",
           "Every Select 50K session, Nasdaq and gold, against the script's own rules. ✅ right · 🟡 worth a look · ❌ a problem.", "",
           "| Day | Market | Result | Check |", "|---|---|---|---|"]
    out += [f"| {s['day']} | {s['market']} | {'no trade' if s['net'] is None else money(s['net'])} | {MARK.get(s['state'], '⏳')} {s['title']} |" for s in sessions]
    for s in sessions:
        if s["findings"]:
            out += ["", f"### {s['day']} · {s['market']}" + (f" · {s['kind']}" if s["kind"] else ""), ""] + [f"- {MARK[l]} {t}" for l, t in s["findings"]]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
