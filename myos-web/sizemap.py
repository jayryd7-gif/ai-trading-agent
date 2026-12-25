"""
sizemap.py - the Size map tab of the Trading page in My OS (the same file sits next to build_panels.py on the Mac and panels.py for the phone).

Question it answers: with this much room above the floor and this much profit still needed, how many contracts gave the best
odds of passing the evaluation before the deadline, without losing the account?

How: every script day of the 60-day replay is one possible "tomorrow", equally likely. Working backwards from the deadline
(dynamic programming), every spot on the map gets the size with the best odds, knowing that size can change again the next day.
A second run cuts the average profit in half, because 60 days of replay usually flatter a script. Plain math: no AI, free.
It only shows odds. It never touches the scripts.
"""
from datetime import date, datetime, timedelta

P = None                       # the panels module, set by build()
SIZES = [1, 2, 3, 4, 5, 6, 7, 8]      # 8 is the biggest size being tracked; above it the $1,250 daily stop would cut trades the replay counts as winners
STEP = 100                     # dollars between grid points; results in between are interpolated
WEEKS = [4, 8, 12]
SLIP = {"nasdaq": 1.5, "gold": 2.0}      # estimated slippage per contract, each way (same as the journal)
CLOSE = .001                   # a smaller size wins when it is within 0.1 points of the best odds
STATE = "sizemap2"


def day_table(rows, ok_days, market, edge=1.0):
    """Every script day in the replay: [(result at 6 contracts, trades)], with 0 for days without a trade."""
    per = {}
    for d, net, _ in rows:
        x = per.setdefault(d, [0.0, 0])
        x[0] += net
        x[1] += 1
    a, b = (datetime.strptime(x, "%Y-%m-%d").date() for x in (min(per), max(per)))
    out = []
    while a <= b:
        if a.weekday() in ok_days and not P.no_session(market, a):
            out.append(tuple(per.get(a.isoformat(), (0.0, 0))))
        a += timedelta(days=1)
    if edge != 1:
        traded = [n - k * 12 * SLIP[market] for n, k in out if k]
        cut = sum(traded) / len(traded) * (1 - edge)
        out = [(n - cut if k else n, k) for n, k in out]
    return out


def day_result(n, k, size, market, A):
    """One day at another size: scaled from 6 contracts, less slippage, never worse than the script's own daily stop."""
    return max((n / 6 - k * 2 * SLIP[market]) * size, -A["day_stop"])


def solve(days, market, A, horizon, keep, sizes=None):
    """-> {sessions left: (odds, best size)} for the session counts in keep. Grid: room above the floor x profit so far x best day."""
    import numpy as np
    sizes = sizes or SIZES
    dd, target, cons = A["dd"], A["target"], A["cons"]
    base = target * cons                                    # a best day up to this never delays the pass
    top = max(day_result(n, k, max(sizes), market, A) for n, k in days)
    bests = [base] + [b for b in np.arange(base + 200, max(top, base) + 200, 200)]
    room = np.arange(0, dd + 1, STEP, dtype=float)
    prof = np.arange(-dd, max(bests) / cons + STEP + 1, STEP, dtype=float)
    R, F, B = np.meshgrid(room, prof, np.arange(len(bests)), indexing="ij")
    need = np.array(bests) / cons
    need[0] = target
    passed, dead = F >= need[B], R <= A["buffer"]           # inside the buffer the script stops trading: as good as lost
    V = np.where(passed, 1.0, 0.0)
    V[dead & ~passed] = 0
    plans = []
    for c in sizes:
        merged = {}
        for n, k in days:
            x = round(day_result(n, k, c, market, A), 2)
            merged[x] = merged.get(x, 0) + 1
        moves = []
        for x, w in merged.items():
            r, f = R + x, F + x
            lost = r <= 0
            r = np.clip(r, 0, dd)                           # a new high lifts the floor, so room never passes the drawdown
            b = np.maximum(B, int(np.searchsorted(bests, x - 1e-9)) if x > base else 0)
            f = np.clip(f, prof[0], prof[-1])
            ri, fi = np.minimum((r // STEP).astype(int), len(room) - 2), np.minimum(((f - prof[0]) // STEP).astype(int), len(prof) - 2)
            u, v = (r - room[ri]) / STEP, (f - prof[fi]) / STEP
            win = (F + x >= need[b]) & ~lost
            out = lost | ((R + x <= A["buffer"]) & ~win)
            sh = V.shape
            idx = [np.ravel_multi_index((ri + i, fi + j, b), sh).astype(np.int32) for i in (0, 1) for j in (0, 1)]
            wt = [(np.where(i, u, 1 - u) * np.where(j, v, 1 - v)).astype(np.float32) for i in (0, 1) for j in (0, 1)]
            moves.append((w / len(days), idx, wt, win, out))
        plans.append(moves)
    done, res = {}, None
    for t in range(1, horizon + 1):
        Q = np.empty((len(sizes),) + V.shape)
        flat = V.ravel()
        for s, moves in enumerate(plans):
            q = np.zeros(V.shape)
            for w, idx, wt, win, out in moves:
                nxt = sum(flat[i] * a for i, a in zip(idx, wt))
                q += w * np.where(win, 1.0, np.where(out, 0.0, nxt))
            Q[s] = q
        pick = np.argmax(Q >= Q.max(axis=0) - CLOSE, axis=0)          # the smallest size that is as good as the best
        V = np.take_along_axis(Q, pick[None], axis=0)[0]
        V[dead] = 0
        V[passed] = 1
        if t in keep:
            done[t] = (V.copy(), np.array(sizes)[pick], room, prof)
    return done


def at(res, room, profit, best=0, base=1200):
    """(odds, size) at one spot. Odds are interpolated, the size is the nearest grid point. best = the biggest winning day so far."""
    V, S, rs, fs = res
    b = 0 if best <= base else min(int(-(-(best - base) // 200)), V.shape[2] - 1)
    room, profit = min(max(room, 0), rs[-1]), min(max(profit, fs[0]), fs[-1])
    i, j = min(int(room // STEP), len(rs) - 2), min(int((profit - fs[0]) // STEP), len(fs) - 2)
    u, v = (room - rs[i]) / STEP, (profit - fs[j]) / STEP
    odds = V[i, j, b] * (1 - u) * (1 - v) + V[i + 1, j, b] * u * (1 - v) + V[i, j + 1, b] * (1 - u) * v + V[i + 1, j + 1, b] * u * v
    return float(odds), int(S[int(round(room / STEP)), int(round((profit - fs[0]) / STEP)), b])


ROOMS = [2000, 1500, 1000, 700, 500]
NEEDS = [4000, 3000, 2000, 1000, 500]
FIXED = [2, 4, 6, 8]
EDGES = [("half", "Careful", .5), ("full", "As replayed", 1.0)]


def data(lab, spots, now):
    """Every map, worked out once a day (or when a paper balance moves)."""
    key = {"day": now.date().isoformat(), "spots": spots, "n": {k: len(lab[k]["ratios"]["script"]) for k in spots}}
    old = P.load_state(STATE, None)
    if old and old.get("key") == key:
        P.save_state(STATE, old)
        return old
    A, out = P.ACCT50, {"key": key, "m": {}}
    for mk, spot in spots.items():
        ok = P.WINDOWS[mk]["days"]
        m = {"wk": len(ok), "views": {}}
        for e, _, edge in EDGES:
            days = day_table(lab[mk]["ratios"]["script"], ok, mk, edge)
            m["days"], m["traded"] = len(days), sum(k > 0 for _, k in days)
            m[e + "_avg"] = sum(day_result(n, k, 6, mk, A) for n, k in days) / len(days)
            keep = {w * len(ok) for w in WEEKS}
            plan = solve(days, mk, A, max(keep), keep)
            fixed = {c: solve(days, mk, A, max(keep), keep, [c]) for c in FIXED}
            for w in WEEKS:
                t = w * len(ok)
                m["views"][f"{e}|{w}"] = {
                    "map": [[at(plan[t], r, A["target"] - n) if n <= A["target"] + A["dd"] - r else None for n in NEEDS] for r in ROOMS],
                    "start": at(plan[t], A["dd"], 0), "now": at(plan[t], *spot),
                    "fixed": {str(c): at(fixed[c][t], A["dd"], 0)[0] for c in FIXED}, "now6": at(fixed[6][t], *spot)[0]}
        out["m"][mk] = m
    P.save_state(STATE, out)
    return out


CSS = """
.zm { width: 100%; border-collapse: separate; border-spacing: 4px; font-variant-numeric: tabular-nums; table-layout: fixed; }
.zm th { font-size: 11px; font-weight: 600; text-transform: none; letter-spacing: 0; border: 0; padding: 3px; text-align: center; color: #55534f; }
.zm th:first-child { text-align: left; width: 74px; } .zm td { border: 0; border-radius: 9px; text-align: center; padding: 8px 2px; font-size: 18px; font-weight: 750; color: #111; }
.zm td small { display: block; font-size: 11px; font-weight: 500; color: #33312e; } .zm td.zx { background: #f3f1ec; color: #a5a29c; font-size: 13px; font-weight: 400; }
.zm td.zn { outline: 3px solid #2563eb; outline-offset: -1px; }
.zf { display: grid; grid-template-columns: 96px 1fr 44px; gap: 8px; align-items: center; font-size: 12.5px; padding: 3px 0; } .zf i { height: 10px; background: #f1efea; border-radius: 9px; overflow: hidden; }
.zf i b { display: block; height: 100%; background: #9ca3af; border-radius: 9px; } .zf.on b { background: #16a34a; } .zf.on { font-weight: 700; } .zf em { font-style: normal; text-align: right; }
.zl { margin: 6px 0 12px; } .zl p { margin: 5px 0; } details.zd { margin-top: 12px; } details.zd summary { cursor: pointer; font-weight: 650; font-size: 13px; }
"""


def con(c):
    return f"{c} contract{'s' if c != 1 else ''}"


def grid(v, spot):
    tint = lambda o: f"rgba(22,163,74,{.12 + (o - .5) * 1.0:.2f})" if o >= .5 else f"rgba(217,119,6,{.12 + (.5 - o) * .9:.2f})" if o >= .25 else f"rgba(220,38,38,{.2 + (.25 - o) * 1.2:.2f})"
    need = P.ACCT50["target"] - spot[1]
    ok = [(abs(r - spot[0]) + abs(n - need), r, n) for r in ROOMS for n in NEEDS if n <= 5000 - r]
    here = min(ok)[1:]                                      # the square nearest to the paper account
    h = '<table class="zm"><tr><th>Room left</th>' + "".join(f"<th>${n:,}</th>" for n in NEEDS) + "</tr>"
    for r, row in zip(ROOMS, v["map"]):
        h += f"<tr><th>${r:,}</th>" + "".join('<td class="zx">–</td>' if x is None else
                                             f'<td{" class=zn" if (r, n) == here else ""} style="background:{tint(x[0])}">{x[1]}<small>{x[0] * 100:.0f}%</small></td>' for n, x in zip(NEEDS, row)) + "</tr>"
    return h + "</table>"


def pane(mk, m, w, spot):
    half, full = m["views"][f"half|{w}"], m["views"][f"full|{w}"]
    pct = lambda x: f"{x * 100:.0f}%"
    bal, need = P.START_BALANCE + spot[1], max(P.ACCT50["target"] - spot[1], P.ACCT50["cons"] and spot[2] / P.ACCT50["cons"] - spot[1])
    small = " Read that as going small, since so few contracts can't sell in four parts." if min(half["now"][1], full["now"][1]) <= 3 else ""
    gain = (half["start"][0] - half["fixed"]["6"]) * 100
    word = (f"Changing size with the map lifts the odds by about {gain:.0f} points over always using 6." if gain >= 1.5 else "Always using 6 does about as well, so there is little to gain here.")
    if need <= 0:
        here = "The paper account is already past its target."
    elif spot[0] <= P.ACCT50["buffer"]:
        here = f"The paper account is within ${P.ACCT50['buffer']} of its floor, where the script stops trading."
    else:
        a, b = half["now"], full["now"]
        size = con(a[1]) if a[1] == b[1] else f"{min(a[1], b[1])} to {con(max(a[1], b[1]))}"
        here = (f"<b>Paper account now:</b> ${bal:,.0f}, with ${spot[0]:,.0f} of room and ${need:,.0f} to go. The best odds came with <b>{size}</b>: "
                f"{pct(a[0])} to pass on the careful view and {pct(b[0])} as replayed. Staying at 6 gives {pct(half['now6'])} and {pct(full['now6'])}.{small}")
    rush = ('<p class="note">A short deadline makes the map gamble: with little room left it bets big because there is no time to recover. The evaluation has no time limit in our notes, so there is no reason to play it this way.</p>'
            if w == min(WEEKS) else "")

    def fixed(v):
        rows = [("The size map", v["start"][0], True)] + [(f"Always {c}", v["fixed"][str(c)], False) for c in FIXED]
        return "".join(f'<div class="zf{" on" if on else ""}"><span>{n}</span><i><b style="width:{o * 100:.0f}%"></b></i><em>{pct(o)}</em></div>' for n, o, on in rows)
    return f"""{rush}<div class="zl"><p>{here}</p>
<p><b>Fresh account:</b> start with <b>{con(half["start"][1])}</b> on the careful view ({con(full["start"][1])} as replayed). {word}</p></div>
<h3 class="wh">Contracts with the best odds · careful view</h3><p class="fine">Down the side: room above the floor. Across the top: profit still needed. Big number = contracts, small number = chance to pass within {w} weeks. Blue outline = nearest to the paper account.</p>
{grid(half, spot)}
<p class="fine">Read 1 to 3 as "go small": those sizes can't sell in four parts the way the script does. Below about $400 of room, almost any loss ends the account, so size stops mattering.</p>
<h3 class="wh">A fresh account: the map against one fixed size · careful view</h3>{fixed(half)}
<details class="zd"><summary>Same maps if the script keeps doing as well as the replay</summary>{grid(full, spot)}<h3 class="wh">The map against one fixed size</h3>{fixed(full)}</details>"""


def build(panels, lab, now):
    global P
    P = panels
    try:
        spots = {}
        for mk in P.TRADE_MARKETS:
            t = P.STATE.get("trading", {}).get(mk, {})
            if ((lab or {}).get(mk) or {}).get("ratios", {}).get("script"):
                nets = [n for _, n in t.get("paper", [])]
                spots[mk] = [round(t.get("room", P.DRAWDOWN)), round(sum(nets)), round(max(nets + [0]))]
        d = data(lab, spots, now)
        views = []
        for mk, spot in spots.items():
            m = d["m"][mk]
            views.append((P.TRADE_MARKETS[mk]["name"], P.switcher([(f"{w} weeks" + (" · rushed" if w == min(WEEKS) else ""), pane(mk, m, w, spot)) for w in (8, 12, 4)], "zw" + mk)
                          + f'<p class="fine">From {m["days"]} script days ({m["traded"]} with a trade) in the 60-day replay, after slippage: about ${m["full_avg"]:,.0f} a day at 6 contracts. '
                            f'The careful view assumes ${m["half_avg"]:,.0f}.</p>'))
        body = P.switcher(views, "zm")
    except Exception as e:
        print("size map", type(e).__name__, str(e)[:160])
        body = '<p class="note">The size map could not be worked out right now.</p>'
    return f"""<div class="mkt" id="m-size"><style>{CSS}</style>
<header><div><div class="kicker">SIZE MAP</div><h1>How many contracts, and when</h1></div><div class="updated">Worked out {now:%b %-d}</div></header>
<section class="card">{body}
<p class="fine"><b>How it works:</b> each replayed day is one possible tomorrow, all equally likely. The app works backwards from the deadline and finds the size with the best odds at every spot, knowing the size can change again the next day.
It uses the Select 50K rules: $3,000 target, $2,000 end-of-day trailing drawdown, best day at most 40% of the profit, the script's $1,250 daily stop, and no trading within $250 of the floor.</p>
<p class="fine"><b>Careful view:</b> the same days with half the average profit, because a short replay usually flatters a script. Trust that one more.</p>
<p class="fine"><b>Limits:</b> about 60 days of Yahoo prices is a small sample, and real losing days can come in clusters. Other sizes are scaled from 6 contracts, and the map stops at 8, the biggest size being tracked. The paper trades fall on days the replay already covers, so they are not counted twice.
The odds cover passing the evaluation, not the funded account after it. This is a research tool: it does not change the scripts and is not advice.</p></section></div>"""
