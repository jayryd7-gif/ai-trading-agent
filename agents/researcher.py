"""
researcher.py - the overnight researcher: tries small changes to the Nasdaq and gold scripts and reports which ones hold up.

IT ONLY SUGGESTS. It never edits a script, an alert, a paper account or a trade. It is plain math: no AI, no cost.

Every night, for each market:
  1. TRY      about 100 new ideas (1 to 3 small rule changes) on the last 60 days of prices, next to the script as it is now.
  2. PICK     at most one goes on trial. It must beat the script in both the older and the newer part of those days, after slippage,
              without risking more, losing more practice accounts, or leaning on one lucky day.
  3. PROVE    a trial is scored only on days that came AFTER it was picked, so it can't have been fitted to them. After 30 new
              trading days there is one verdict. Most ideas should fail: testing hundreds always turns up some lucky ones.

Fixed limits: the same markets, days and entry windows as the scripts (Nasdaq stays Mon-Thu 9:30-11:00), 6 contracts,
and a Nasdaq stop of at most 60 points.

Run: python agents/researcher.py            (.github/workflows/overnight-researcher.yml runs it every night)
     python agents/researcher.py --proof    (checks on made-up and held-back data that luck does not get through)
Saved in paper-trading/researcher.json; My OS shows it (Trading page, Researcher).
"""
import hashlib
import json
import os
import random
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "agents"), str(ROOT / "experiments"), str(ROOT / "myos-web")]

import numpy as np

import panels as P

FILE = ROOT / "paper-trading" / "researcher.json"
PER_NIGHT = 100          # new ideas per market
NEED = 30                # new trading days before the verdict
EARLY = 15               # a trial that is clearly behind by now is dropped
SLOTS = 3                # trials at the same time per market
PASS = .03               # tuned with --proof: about 1 useless idea in 20 still passes its trial
SLIP = {"nasdaq": 1.5, "gold": 2.0}      # dollars per contract each way, same as the trade journal
SIZE = 6

# Every change it may make: setting -> [(short key, words, values for the engine)]. The script's own value is left out at run time.
T = lambda first, runner: ("pts", [first, first * 2, first * 3, runner])
PLANS = [("3111", "sell 3 / 1 / 1 and keep 1 runner", (3, 1, 1, 1)), ("1221", "sell 1 / 2 / 2 and keep 1 runner", (1, 2, 2, 1)),
         ("1122", "sell 1 / 1 / 2 and keep 2 runners", (1, 1, 2, 2)), ("2220", "sell 2 / 2 / 2 with no runner", (2, 2, 2, 0)),
         ("3210", "sell 3 / 2 / 1 with no runner", (3, 2, 1, 0)), ("2112", "sell 2 / 1 / 1 and keep 2 runners", (2, 1, 1, 2))]


def moves(first, room):
    return {1: first, 2: ("candle", room), 3: ("candle", room)}


OPTIONS = {
    "nasdaq": {
        "lookback": [(str(n), f"measure the range over the last {n * 5} minutes", dict(lookback=n)) for n in (4, 5, 7, 8, 10, 12)],
        "push": [(str(x), f"breakout candle must be {x:g}x the normal size", dict(push=x)) for x in (.8, 1.25, 1.5, 2.0, 2.5)],
        "near_key": [(str(n), f"close must be {n} points past the 7:30-9:30 high or low" if n else "no minimum distance past the 7:30-9:30 high or low", dict(near_key=n)) for n in (0, 5, 15, 20, 30)],
        "cap": [(str(n), f"stop at most {n} points away", dict(max_stop=n)) for n in (25, 30, 40, 50)],
        "room": [(str(n), f"stop {n} points beyond the candle", dict(room=n)) for n in (3, 6, 10)],
        "after": [(str(n), f"stop entering after {n} minutes", dict(after=n)) for n in (30, 45, 60, 75)],
        "confirm": [("off", "don't wait for a second candle", dict(confirm=False)), ("buys", "wait for a second candle on buys only", dict(confirm=1)),
                    ("sells", "wait for a second candle on sells only", dict(confirm=-1))],
        "tries": [("2", "allow a second try after a loss", dict(max_trades=2))],
        "margin": [(str(n), f"close must clear the line by {n} points", dict(margin=n)) for n in (3, 6, 10)],
        "targets": [(f"{a}-{b}", f"targets every {a} points, runner to {b}", dict(exits=T(a, b))) for a, b in ((20, 300), (25, 300), (40, 300), (50, 300), (30, 150), (30, 200), (30, 400))],
        "trail": [("be", "stop to the entry after Target 1", dict(moves=moves("entry", 5))), ("b5", "stop to 5 points behind the entry after Target 1", dict(moves=moves(("below", 5), 5))),
                  ("b15", "stop to 15 points behind the entry after Target 1", dict(moves=moves(("below", 15), 5))), ("c15", "trail the stop 15 points under each target's candle", dict(moves=moves(("candle", 15), 15))),
                  ("t2", "leave the stop alone until Target 2", dict(moves={2: ("candle", 5), 3: ("candle", 5)}))],
        "plan": [(k, w, dict(plan=v)) for k, w, v in PLANS],
    },
    "gold": {
        "lookback": [(str(n), f"measure the range over the last {n * 5} minutes", dict(lookback=n)) for n in (4, 5, 7, 8, 10, 12)],
        "push": [(str(x), f"breakout candle must be {x:g}x the normal size", dict(push=x)) for x in (1.0, 1.25, 1.75, 2.0, 2.5)],
        "near_key": [(str(n), f"close must be {n} points past the 6-8 PM high or low", dict(near_key=n)) for n in (1, 2, 3, 5)],
        "cap": [(str(n), f"stop at most {n} points away", dict(max_stop=n)) for n in (5, 7, 9, 12)],
        "room": [(str(n), f"stop {n:g} points beyond the candle", dict(room=n)) for n in (.5, 1, 2)],
        "after": [(str(n), f"stop entering after {n} minutes", dict(after=n)) for n in (60, 90, 120, 150)],
        "confirm": [("on", "wait for a second candle", dict(confirm=True)), ("buys", "wait for a second candle on buys only", dict(confirm=1)),
                    ("sells", "wait for a second candle on sells only", dict(confirm=-1))],
        "tries": [("1", "only one try a night", dict(max_trades=1))],
        "margin": [(str(n), f"close must clear the line by {n:g} points", dict(margin=n)) for n in (.5, 1, 2)],
        "targets": [(f"{a}-{b}", f"targets every {a} points, runner to {b}", dict(exits=T(a, b))) for a, b in ((4, 60), (5, 60), (8, 60), (10, 60), (6, 30), (6, 40), (6, 80))],
        "trail": [("be", "stop to the entry after Target 1", dict(moves=moves("entry", 1))), ("b1", "stop to 1 point behind the entry after Target 1", dict(moves=moves(("below", 1), 1))),
                  ("b4", "stop to 4 points behind the entry after Target 1", dict(moves=moves(("below", 4), 1))), ("c3", "trail the stop 3 points under each target's candle", dict(moves=moves(("candle", 3), 3))),
                  ("t2", "leave the stop alone until Target 2", dict(moves={2: ("candle", 1), 3: ("candle", 1)}))],
        "plan": [(k, w, dict(plan=v)) for k, w, v in PLANS],
    },
}


# ---------------------------------------------------------------- the script now, and an idea

def base_settings(L, mk):
    cfg = dict(L.configs(mk)[-1][2])
    if mk == "nasdaq":
        cfg["max_stop"] = 60           # the live Select script's cap
    return cfg


def menu(mk, base):
    """The changes that really change something compared with the script as it is now."""
    out = {}
    for name, opts in OPTIONS[mk].items():
        real = [o for o in opts if any(base.get(k) != v for k, v in o[2].items())]
        if real:
            out[name] = {o[0]: o for o in real}
    return out


def settings(base, m, idea):
    cfg = dict(base)
    for name, key in idea:
        cfg.update(m[name][key][2])
    return cfg


def words(m, idea):
    t = "; ".join(m[n][k][1] for n, k in idea)
    return t[0].upper() + t[1:]


def tag(mk, idea):
    return hashlib.sha1((mk + json.dumps(idea)).encode()).hexdigest()[:8]


def finger(cfg):
    return hashlib.sha1(repr(sorted(cfg.items(), key=lambda x: x[0])).encode()).hexdigest()[:10]


class Market:
    """Prices for one market and a fast way to replay any settings on them."""

    def __init__(self, mk, M, candles, now):
        self.mk, self.M, self.data = mk, M, {mk: candles}
        line = M.R.timeline(candles)
        self.last = line[-1][0]
        self.days = [d for d in sorted({t.date() for t, _ in line}) if d.weekday() in P.WINDOWS[mk]["days"] and not P.no_session(mk, d) and self.finished(d, now)]
        self.days = [d for d in self.days if d >= (self.last - timedelta(days=60)).date()]
        self.line = line

    def finished(self, d, now):
        h, m = (9, 30) if self.mk == "nasdaq" else (20, 0)
        return now.replace(tzinfo=None) >= datetime(d.year, d.month, d.day, h, m) + timedelta(hours=8, minutes=20)

    def run(self, cfg):
        """-> {day: [result after slippage, trades, biggest risk]}"""
        old, self.M.R.timeline = self.M.R.timeline, lambda _: self.line      # the prices are already sorted once
        try:
            self.M.mamba(self.mk, self.data, 60, **cfg)
        finally:
            self.M.R.timeline = old
        ok, out = set(self.days), {}
        for t in self.M.mamba.details:
            if t["day"] in ok:
                x = out.setdefault(t["day"], [0.0, 0, 0.0])
                x[0] += t["net"] - 2 * SLIP[self.mk] * SIZE
                x[1] += 1
                x[2] = max(x[2], abs(t["entry"] - t["stop"]) * P.POINT_VALUE[self.mk] * SIZE)
        return out


# ---------------------------------------------------------------- luck

def flips(n, k=4000, seed=7):
    return np.random.default_rng(seed).choice([-1.0, 1.0], size=(k, n))


def tstat(x):
    """How big the average daily gain is next to its own noise."""
    x = np.asarray(x, float)
    s = x.std(axis=-1, ddof=1) if x.shape[-1] > 1 else np.zeros(x.shape[:-1])
    return np.where(s > 0, x.mean(axis=-1) / np.where(s > 0, s, 1) * np.sqrt(x.shape[-1]), 0.0)


def luck(x, k=20000):
    """The chance of a gain this big if the change did nothing (each day's gain could as easily have been a loss)."""
    x = np.asarray(x, float)
    if x.sum() <= 0 or not x.any():
        return 1.0
    return float(((flips(len(x), k) @ x) >= x.sum() - 1e-9).mean())


def best_by_luck(D):
    """Flip the days for ALL ideas together and keep the best one each time: how good the luckiest useless idea looks."""
    F = flips(D.shape[1], 1500, 11)
    n = D.shape[1]
    total = F @ D.T                               # worlds x ideas
    mean = total / n
    var = ((D ** 2).sum(axis=1)[None, :] - n * mean ** 2) / (n - 1)
    t = np.where(var > 1e-9, mean / np.sqrt(np.maximum(var, 1e-9)) * np.sqrt(n), 0)
    return t.max(axis=1)


# ---------------------------------------------------------------- picking

def sim(days, res):
    """Practice Select 50K accounts passed and lost (too close to the floor to trade counts as lost)."""
    r = P.eval_sim([(d.isoformat(), res.get(d, [0])[0]) for d in days])
    end = r["path"][-1]
    return r["passes"], r["blows"] + (1 if not end[3] and end[1] - end[2] <= P.ACCT50["buffer"] else 0)


def judge(days, base, res):
    """-> (why it was turned down or "", facts). Days are in order; the last third is the newer part."""
    b, x = (np.array([r.get(d, [0.0])[0] for d in days]) for r in (base, res))
    diff, cut = x - b, len(days) * 2 // 3
    risk = lambda r: (np.mean([v[2] for v in r.values()]) if r else 0, max([v[2] for v in r.values()] + [0]))
    (ra, rm), (ba, bm) = risk(res), risk(base)
    n, bn = sum(v[1] for v in res.values()), sum(v[1] for v in base.values())
    f = {"net": round(float(x.sum())), "base": round(float(b.sum())), "n": n, "t": round(float(tstat(diff)), 2)}
    gain = diff.sum()
    if gain <= 0:
        return "made less", f
    if diff[:cut].sum() <= 0 or diff[cut:].sum() <= 0:
        return "only worked in one part", f
    if ra > ba * 1.05 or rm > bm * 1.05:
        return "risked more", f
    if n < bn * .6 or (abs(diff) > 1).sum() < 8:
        return "too few trades", f
    if diff.max() > gain * .5:
        return "one lucky day", f
    (p, l), (bp, bl) = sim(days, res), sim(days, base)
    f.update(p=p, l=l, bp=bp, bl=bl)
    if l > bl:
        return "lost more accounts", f
    return "", f


def new_ideas(mk, m, tried, best, rng, count):
    """Single changes first, then mixes. Half of the mixes build on ideas that did well before."""
    singles = [((n, k),) for n in m for k in m[n]]
    out = [list(map(list, i)) for i in singles if tag(mk, [list(x) for x in i]) not in tried][:count]
    seen, guard = {tag(mk, i) for i in out}, 0
    while len(out) < count and guard < count * 60:
        guard += 1
        idea = {}
        if best and rng.random() < .5:
            idea = {n: k for n, k in rng.choice(best) if n in m and k in m[n]}
        for n in rng.sample(list(m), min(rng.choice([1, 2]) + (0 if idea else 1), 3)):
            idea[n] = rng.choice(list(m[n]))
        idea = [list(x) for x in sorted(idea.items())]
        if 2 <= len(idea) <= 3 and tag(mk, idea) not in tried and tag(mk, idea) not in seen:
            seen.add(tag(mk, idea))
            out.append(idea)
    return out


def verdict(tr):
    """One look at 15 days (only to stop a clear loser), one verdict at 30. Checking every night would let luck through."""
    days = [v for _, v in sorted(tr["days"].items())]
    use = [v for v in days if v[0] or v[1]]
    if len(use) < EARLY:
        return
    if not tr.get("early"):
        tr["early"] = True
        d = [a - b for a, b in use[:EARLY]]
        if sum(d) < 0 and tstat(d) < -1:
            tr.update(status="dropped", why=f"clearly behind after {EARLY} new days")
            return
    if len(use) >= NEED:
        d = [a - b for a, b in use[:NEED]]
        tr["luck"] = round(luck(d), 3)
        lost = [sim([datetime.strptime(k, "%Y-%m-%d").date() for k in sorted(tr["days"])],
                    {datetime.strptime(k, "%Y-%m-%d").date(): [v[i]] for k, v in tr["days"].items()})[1] for i in (0, 1)]
        if tr["luck"] <= PASS and lost[0] <= lost[1]:
            tr.update(status="passed", why=f"beat the script over {NEED} new days")
        else:
            tr.update(status="failed", why="did not beat the script" if sum(d) <= 0 else "ahead, but it could easily be luck" if tr["luck"] > PASS else "lost more practice accounts")


def night(S, mk, market, base, now, count=PER_NIGHT):
    """One night of work for one market. Changes S, returns the trials that just passed."""
    m, today = menu(mk, base), now.date().isoformat()
    s = S["markets"].setdefault(mk, {"tried": [], "best": [], "trials": [], "nights": 0, "why": {}})
    mark, days = finger(base), market.days
    if s.get("script") and s["script"] != mark:       # the script itself was changed: old comparisons no longer mean anything
        for t in s["trials"]:
            if t["status"] == "running":
                t.update(status="ended", why="the script itself changed", end=today)
        s.update(tried=[], best=[], why={}, all=s.get("all", 0) + len(s["tried"]))
    s["script"] = mark
    now_run = market.run(base)
    passed = []
    for t in s["trials"]:                              # 3. score the trials on new days only
        if t["status"] != "running":
            continue
        try:
            res = market.run(settings(base, m, t["idea"]))
        except KeyError:
            t.update(status="ended", why="the script itself changed", end=today)
            continue
        for d in days:
            k = d.isoformat()
            if k > t["born"] and k not in t["days"]:      # kept for good, never recalculated
                t["days"][k] = [round(res.get(d, [0])[0], 2), round(now_run.get(d, [0])[0], 2)]
        verdict(t)
        if t["status"] != "running":
            t["end"] = today
        if t["status"] == "passed":
            passed.append(t)
    rng = random.Random(f"{mk}{today}{len(s['tried'])}")
    ideas = new_ideas(mk, m, set(s["tried"]), s["best"], rng, count)     # 1. try new ideas
    again = [i for i in s["best"] if all(n in m and k in m[n] for n, k in i)]
    done, rows = {}, []
    for idea in ideas + again:
        res = market.run(settings(base, m, idea))
        why, f = judge(days, now_run, res)
        diff = [res.get(d, [0])[0] - now_run.get(d, [0])[0] for d in days]
        rows.append((idea, why, f, diff))
        if idea in ideas:
            done[why or "good enough"] = done.get(why or "good enough", 0) + 1
    s["tried"] += [tag(mk, i) for i in ideas]
    s["nights"] += 1
    s["why"] = {k: s["why"].get(k, 0) + done.get(k, 0) for k in set(s["why"]) | set(done)}
    good = sorted((r for r in rows if not r[1]), key=lambda r: -r[2]["t"])
    s["best"] = [r[0] for r in good[:20]]
    s["last"] = {"day": today, "tried": len(ideas), "good": done.get("good enough", 0), "days": len(days)}
    if len(rows) > 5:                                     # how good would the luckiest useless idea look by now?
        D = np.array([r[3] for r in rows])
        top = best_by_luck(D)
        reps = max(len(s["tried"]) / len(rows), 1)
        chance = lambda t: 1 - (1 - float((top >= t).mean())) ** reps
        cut = D.shape[1] * 2 // 3                         # had we picked winners a few weeks ago, would they have kept winning?
        win = np.argsort(-tstat(D[:, :cut]))[:10]
        s["held"] = {"old": round(float(D[win, :cut].mean())), "new": round(float(D[win, cut:].mean())), "still": int((D[win, cut:].sum(axis=1) > 0).sum()),
                     "k": len(win), "a": cut, "b": D.shape[1] - cut}
        s["last"]["bar"] = round(float(np.quantile(top, .95 ** (1 / reps))), 2)
        for r in good:
            r[2]["chance"] = round(chance(r[2]["t"]), 3)
    s["top"] = [dict(r[2], words=words(m, r[0])) for r in good[:5]]
    active = [t for t in s["trials"] if t["status"] == "running"]          # 2. pick at most one
    if len(active) < SLOTS:
        had = {json.dumps(t["idea"]) for t in s["trials"] if t.get("script") == mark}
        lines = [[a.get(d, [0])[0] - now_run.get(d, [0])[0] for d in days] for a in (market.run(settings(base, m, t["idea"])) for t in active)]
        for idea, _, f, diff in good:
            if json.dumps(idea) in had or any(np.corrcoef(diff, x)[0, 1] > .8 for x in lines if np.std(x) and np.std(diff)):
                continue                                  # almost the same idea is already on trial
            s["trials"].append({"id": tag(mk, idea), "idea": idea, "words": words(m, idea), "born": max(today, days[-1].isoformat()), "script": mark,
                                "old": f, "days": {}, "status": "running"})
            break
    return passed


def load():
    try:
        return json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {"markets": {}}


def tell(passed):
    """One phone alert when an idea passes (same private topic as the other agents)."""
    topic = os.environ.get("NTFY_TOPIC")
    if topic and passed:
        body = "An idea beat your script over 30 new trading days. Open My OS, Trading, Researcher. Nothing was changed."
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode(), headers={"Title": "Researcher: an idea passed", "Tags": "microscope"}), timeout=15)
        except Exception as e:
            print("phone alert failed:", type(e).__name__)


def proof(mk):
    """Does luck get through? Real ideas and real price days, but with every idea's edge removed, or a known edge put in."""
    M, L, _, fetch = P._engine()
    now = datetime.now(P.NY)
    market, base = Market(mk, M, fetch(P.LAB_YAHOO[mk], "5m", "60d"), now), base_settings(L, mk)
    m, rng = menu(mk, base), random.Random(3)
    b, days = market.run(base), market.days
    runs = [market.run(settings(base, m, i)) for i in new_ideas(mk, m, set(), [], rng, 100)]
    B = np.array([b.get(d, [0])[0] for d in days])
    X = np.array([[r.get(d, [0])[0] for d in days] for r in runs])
    D = X - B
    D = D[(abs(D) > 1).sum(axis=1) >= 8]
    pick, F = np.random.default_rng(5), flips(NEED, 2000, 9)

    def passes(edge, tries=3000):
        n = 0
        for _ in range(tries):
            d = D[pick.integers(len(D))]
            x = pick.choice(d - d.mean(), NEED) + edge
            n += x.sum() > 0 and ((F @ x) >= x.sum()).mean() <= PASS
        return n / tries * 100
    print(f"{mk}: useless ideas that pass: {passes(0):.1f}% | ideas truly worth +$50 a day: {passes(50):.0f}% | +$100: {passes(100):.0f}% | +$200: {passes(200):.0f}%")
    cut = len(days) * 2 // 3                      # hold back the newest third, pick winners on the rest
    old, new = D[:, :cut], D[:, cut:]
    win = np.argsort(-tstat(old))[:10]
    print(f"{mk}: the 10 best ideas on the first {cut} days made {old[win].mean():+.0f} a day more than the script; on the next {len(days) - cut} days {new[win].mean():+.0f} "
          f"({(new[win].sum(axis=1) > 0).sum()} of 10 still ahead)")


def main():
    if "--proof" in sys.argv:
        for mk in [a for a in sys.argv if a in OPTIONS] or list(OPTIONS):
            proof(mk)
        return
    now, t0 = datetime.now(P.NY), time.time()
    M, L, SYMBOLS, fetch = P._engine()
    S, passed = load(), []
    if S.get("day") == now.date().isoformat() and "--again" not in sys.argv:
        print("Already ran today")
        return
    ran = 0
    for mk in ("nasdaq", "gold"):
        try:
            market = Market(mk, M, fetch(P.LAB_YAHOO[mk], "5m", "60d"), now)
            if len(market.days) < 20:
                raise ValueError(f"only {len(market.days)} finished days of prices")
            passed += night(S, mk, market, base_settings(L, mk), now)
            ran += 1
        except Exception as e:
            print(mk, "skipped:", type(e).__name__, str(e)[:160])
            continue
        s = S["markets"][mk]
        print(mk, s["last"], "| tried in all", len(s["tried"]), "|", s["why"], "| on trial", sum(t["status"] == "running" for t in s["trials"]))
    if not ran:
        sys.exit("No market could be researched tonight")
    S.update(day=now.date().isoformat(), at=now.isoformat(timespec="minutes"), took=round(time.time() - t0))
    FILE.write_text(json.dumps(S, indent=1))
    tell(passed)


if __name__ == "__main__":
    main()
