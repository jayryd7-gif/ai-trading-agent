"""
test_gold_jan3_rules.py - checks that MAMBA's log and the trade checker know gold's pause and its Jan 3, 2027 rules.

Uses MADE-UP 5-minute candles (sample data, not real prices) and changes no file: nothing is downloaded or saved.
  - Dec 30, 2026 - Jan 2, 2027: gold is paused (mamba_log.PAUSED), the log records nothing and the checker expects nothing.
  - Every saved setting still runs in the replay (the My OS Trading Lab passes them straight to it).
  - From Sun Jan 3, 2027: no entry on the 8:00 PM candle, the next candle confirms, 3 micros (1 / 1 + runner),
    2 micros (1 + runner) on a try after a loss, and the script's own smaller size near the drawdown floor.

Run: python3 agents/test_gold_jan3_rules.py
"""
import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "agents"), os.path.join(ROOT, "experiments")]

import main as R
import mamba_log as L
import trade_checker as C
from key_levels import Candle

FLAT = 3600.0


def night_win(start):
    """A long breakout at 8:05 PM, confirmed at 8:10 (entry 3,604), Target 1, Target 2, runner stopped at 3,609."""
    return {start + timedelta(minutes=m): v for m, v in {
        5: (3600.2, 3603.1, 3600.1, 3603.0),      # (open, high, low, close): the breakout candle
        10: (3602.5, 3604.1, 3602.4, 3604.0),     # the confirming candle: entry at its close
        15: (3604.0, 3611.0, 3603.8, 3610.5),     # Target 1 (3,610): stop to 2 points behind the entry
        20: (3610.5, 3617.0, 3610.0, 3616.5),     # Target 2 (3,616): stop to 1 point under this candle (3,609)
        25: (3616.5, 3616.6, 3608.0, 3608.0),     # the runner is stopped at 3,609
    }.items()}


def night_loss_then_retry(start):
    """A long that is stopped out (3 micros), then a confirmed short at 8:55 PM (the try after a loss, 2 micros)."""
    bars = {start + timedelta(minutes=5): (3600.2, 3603.1, 3600.1, 3603.0),
            start + timedelta(minutes=10): (3602.5, 3604.1, 3602.4, 3604.0),
            start + timedelta(minutes=15): (3604.0, 3604.5, 3599.0, 3599.0)}        # stop 3,599.90
    for m in range(20, 50, 5):                                                       # quiet, just under the old lows
        bars[start + timedelta(minutes=m)] = (3599.2, 3599.6, 3599.1, 3599.4) if m % 10 else (3599.4, 3599.6, 3599.1, 3599.2)
    bars[start + timedelta(minutes=50)] = (3599.3, 3599.4, 3596.4, 3596.5)          # the short breakout
    bars[start + timedelta(minutes=55)] = (3596.5, 3596.6, 3595.4, 3595.5)          # confirmed: entry 3,595.50
    bars[start + timedelta(minutes=60)] = (3595.5, 3595.6, 3589.0, 3590.0)          # Target 1 (3,589.50)
    bars[start + timedelta(minutes=65)] = (3590.0, 3597.6, 3590.0, 3597.0)          # runner stopped at 3,597.50
    return bars


def candles(nights):
    """Made-up 5-minute candles from Dec 29, 2026 noon to Jan 5, 2027 6 AM: quiet around 3,600, plus the given nights."""
    special = {}
    for d, build in nights.items():
        special.update(build(datetime(d.year, d.month, d.day, 20, 0)))
    out, t, level, k = [], datetime(2026, 12, 29, 12, 0), FLAT, 0
    while t < datetime(2027, 1, 5, 6, 0):
        if t.hour == 12 and t.minute == 0:
            level = FLAT                          # back to the quiet level at noon, far from the gold window
        if t in special:
            o, h, lo, c = special[t]
            level = c
        else:
            o, c = (level, level + 0.2) if k % 2 else (level + 0.2, level)
            h, lo = max(o, c) + 0.1, min(o, c) - 0.1
        out.append(Candle(time=f"{t:%Y-%m-%d %H:%M}", high=h, low=lo, close=c, open=o, volume=100.0))
        t, k = t + timedelta(minutes=5), k + 1
    return out


DEC30, JAN3, JAN4 = date(2026, 12, 30), date(2027, 1, 3), date(2027, 1, 4)
PRICES = candles({DEC30: night_win, JAN3: night_win, JAN4: night_loss_then_retry})
BARS = R.timeline(PRICES)
LATER = datetime(2027, 1, 6, 12, 0)

WIN_3 = ("TradingView script result: long 3 @ 3,604.00 (8:10 PM); T1 1 @ 3,610.00 (8:15, +$60), "
         "T2 1 @ 3,616.00 (8:20, +$120), stop 1 @ 3,609.00 (8:25, +$50).")
WIN_6 = ("TradingView script result: long 6 @ 3,604.00 (8:10 PM); T1 2 @ 3,610.00 (8:15, +$120), "
         "T2 2 @ 3,616.00 (8:20, +$240), stop 2 @ 3,609.00 (8:25, +$100).")
WIN_AT_8 = ("TradingView script result: long 3 @ 3,600.20 (8:00 PM); T1 1 @ 3,606.20 (8:15, +$60), "
            "T2 1 @ 3,612.20 (8:15, +$120), stop 1 @ 3,609.00 (8:25, +$88).")
WIN_2 = ("TradingView script result: long 2 @ 3,604.00 (8:10 PM); T1 1 @ 3,610.00 (8:15, +$60), "
         "T2 1 @ 3,616.00 (8:20, +$120).")
RETRY_2 = ("TradingView script result: 2 trades: (1) long 3 @ 3,604.00 (8:10 PM); stop 3 @ 3,599.90 (8:15, -$123). "
           "(2) short 2 @ 3,595.50 (8:55 PM); T1 1 @ 3,589.50 (9:00, +$60), stop 1 @ 3,597.50 (9:05, -$20).")
RETRY_3 = ("TradingView script result: 2 trades: (1) long 3 @ 3,604.00 (8:10 PM); stop 3 @ 3,599.90 (8:15, -$123). "
           "(2) short 3 @ 3,595.50 (8:55 PM); T1 1 @ 3,589.50 (9:00, +$60), T2 1 @ 3,583.50 (9:05, +$0), "
           "stop 1 @ 3,597.50 (9:05, -$20).")


def record(d, note):
    """One saved night, the way trade_checker.recorded() reads a TradingView result."""
    start = C.session_start("gold", d)
    trades = C.from_note(note, start, 0)
    return {"kind": "TV estimate", "note": note, "late": 0, "fee": 1, "trades": trades,
            "net": round(sum(C.result_of(t, "gold", 1) for t in trades), 2)}


def check(d, note=None, room=(50000.0, 48000.0)):
    recs = {d.isoformat(): record(d, note)} if note else {}
    return C.check_session("gold", d, recs, {"gold": PRICES}, BARS, room, LATER)


def levels(s):
    return [lv for lv, _ in s["findings"]]


class Settings(unittest.TestCase):
    def test_pause_and_jan3_rules(self):
        by_day = lambda day: next(c for a, b, c in L.configs("gold") if a <= day < b)
        for day in ("2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"):
            self.assertTrue(L.paused("gold", day), day)
            self.assertTrue(C.settings("gold", day).get("off"), day)
        for day in ("2026-12-29", "2027-01-03", "2027-01-04"):
            self.assertFalse(L.paused("gold", day), day)
            self.assertFalse(C.settings("gold", day).get("off"), day)
        self.assertFalse(L.paused("nasdaq", "2026-12-31"))
        new = by_day("2027-01-03")
        self.assertEqual((new["plan"], new["retry_plan"], new["confirm"], new["before"], new["stop_mode"]),
                         ((1, 1, 0, 1), (1, 0, 0, 1), True, -5, "last2"))
        old = by_day("2026-12-29")
        self.assertEqual((old["plan"], old["retry_plan"], old.get("confirm", False)), ((2, 2, 1, 1), (1, 1, 0, 1), False))
        self.assertEqual(L.configs("nasdaq")[-1][2].get("confirm"), True)        # Nasdaq untouched
        self.assertEqual(C.ACCOUNT_FROM["gold"], ["2026-12-17", "2027-01-03"])   # the account restarts on Jan 3

    def test_every_setting_runs_in_the_replay(self):
        """The My OS Trading Lab (myos-web/panels.py) and agents/researcher.py pass configs()[-1][2] straight to mamba().
        Build #77's first try put the pause into these settings and that broke every gold replay on the Lab."""
        for market in ("nasdaq", "gold"):
            for since, until, cfg in L.configs(market):
                L.M.mamba(market, {market: list(PRICES)}, 60, **cfg)                # must not raise
        L.M.mamba("gold", {"gold": list(PRICES)}, 60, **L.configs("gold")[-1][2])
        self.assertTrue(L.M.mamba.details)                                        # and it finds the made-up trades

    def test_sizes(self):
        new = C.settings("gold", "2027-01-03")
        self.assertEqual(C.plan_for(new, False), (1, 1, 0, 1))
        self.assertEqual(C.plan_for(new, True), (1, 0, 0, 1))
        self.assertEqual(C.plan_for(new, False, 41, 1000), (1, 1, 0, 1))
        self.assertEqual(C.plan_for(new, True, 41, 1000), (1, 0, 0, 1))
        self.assertEqual(C.plan_for(new, False, 41, 100), (1, 1, 0, 0))     # near the floor: 2, then 1, then none
        self.assertEqual(C.plan_for(new, True, 41, 60), (1, 0, 0, 0))
        self.assertIsNone(C.plan_for(new, False, 41, 30))
        old = C.settings("gold", "2026-12-28")                               # the old 6-micro steps: 6, 4, 3, 2, 1
        self.assertEqual([sum(C.plan_for(old, False, 100, a) or ()) for a in (700, 500, 350, 250, 150, 90)],
                         [6, 4, 3, 2, 1, 0])


class Log(unittest.TestCase):
    def test_paused_nights_add_no_rows_and_jan3_is_recorded(self):
        saved = L.load_from_yahoo, L.SETTINGS
        L.load_from_yahoo, L.SETTINGS = (lambda *a: list(PRICES)), {"gold": L.SETTINGS["gold"]}
        try:
            rows = L.new_rows(LATER, {}, None)
        finally:
            L.load_from_yahoo, L.SETTINGS = saved
        days = [(r["day"], r["entry_time"], r["direction"]) for r in rows]
        self.assertNotIn("2026-12-30", [d for d, _, _ in days])              # the same setup, but paused
        self.assertIn(("2027-01-03", "20:10", "long"), days)                  # entry on the confirming candle
        self.assertIn(("2027-01-04", "20:10", "long"), days)
        self.assertIn(("2027-01-04", "20:55", "short"), days)
        jan3 = next(r for r in rows if r["day"] == "2027-01-03")
        self.assertAlmostEqual(float(jan3["net"]), 230 - 1.5)                 # +6 +12 +5 points, $0.50 a micro

    def test_missing_details_file(self):
        saved = L.DETAILS_PATH
        L.DETAILS_PATH = os.path.join(tempfile.mkdtemp(), "nothing-here.json")
        try:
            self.assertEqual(L.read_details(), {})
        finally:
            L.DETAILS_PATH = saved


class Checker(unittest.TestCase):
    def test_paused_night_is_not_a_missed_entry(self):
        s = check(DEC30)
        self.assertEqual(s["state"], C.OK)
        self.assertIn("paused", s["title"])

    def test_missed_entry_from_jan3_is_found(self):
        s = check(JAN3)
        self.assertEqual(s["state"], C.BAD)
        self.assertTrue(any("MISSED" in t and "3 contracts" in t and "8:10 PM" in t for _, t in s["findings"]), s["findings"])

    def test_right_3_micro_trade_passes(self):
        s = check(JAN3, WIN_3)
        self.assertNotIn(C.BAD, levels(s), s["findings"])
        self.assertTrue(any("3 contracts, the right size" in t for _, t in s["findings"]))
        self.assertTrue(any(t.startswith("Targets and stop were right") for _, t in s["findings"]), s["findings"])

    def test_6_micros_fails(self):
        s = check(JAN3, WIN_6)
        self.assertEqual(s["state"], C.BAD)
        self.assertTrue(any(lv == C.BAD and "6 contracts" in t and "say 3" in t for lv, t in s["findings"]), s["findings"])

    def test_entry_on_the_8pm_candle_fails(self):
        s = check(JAN3, WIN_AT_8)
        self.assertTrue(any(lv == C.BAD and "8:00 PM candle, which the rules skip" in t for lv, t in s["findings"]), s["findings"])

    def test_2_micro_second_try_passes(self):
        s = check(JAN4, RETRY_2)
        self.assertNotIn(C.BAD, levels(s), s["findings"])
        self.assertTrue(any("Trade 2: 2 contracts on a try after a loss, the right size" in t for _, t in s["findings"]), s["findings"])

    def test_full_size_second_try_fails(self):
        s = check(JAN4, RETRY_3)
        self.assertTrue(any(lv == C.BAD and "Trade 2: 3 contracts on a try after a loss, the rules say 2" in t
                            for lv, t in s["findings"]), s["findings"])

    def test_smaller_size_near_the_floor(self):
        # $39 risk per micro (3.9 points) and only $80 allowed ($330 above the floor, $250 kept): the script trades 2 (1 / 1)
        near = (48330.0, 48000.0)
        s = check(JAN3, WIN_2, room=near)
        self.assertNotIn(C.BAD, levels(s), s["findings"])
        self.assertTrue(any(t.startswith("2 contracts, the right size: a full 3") for _, t in s["findings"]), s["findings"])
        s = check(JAN3, WIN_3, room=near)
        self.assertTrue(any(lv == C.BAD and "3 contracts, the rules say 2" in t for lv, t in s["findings"]), s["findings"])

    def test_unreadable_note(self):
        s = check(JAN3, "TradingView script result: something went wrong")
        self.assertTrue(any(lv == C.BAD and "could not be read" in t for lv, t in s["findings"]))

    def test_gold_account_restarts_at_50000(self):
        recs = {"2026-12-21": record(JAN4, RETRY_2), "2027-01-03": record(JAN3, WIN_3), "2027-01-04": record(JAN4, RETRY_2)}
        room = C.rooms("gold", recs)
        self.assertEqual(room["2026-12-21"], (50000.0, 48000.0))
        self.assertEqual(room["2027-01-03"], (50000.0, 48000.0))              # not the December balance
        self.assertEqual(room["2027-01-04"], (50227.0, 48227.0))                   # +$230 less $3 fees

    def test_missing_record_files(self):
        saved = C.PAPER
        C.PAPER = C.Path(tempfile.mkdtemp())
        try:
            self.assertEqual(C.recorded("gold"), {})
        finally:
            C.PAPER = saved


if __name__ == "__main__":
    unittest.main(verbosity=2)
