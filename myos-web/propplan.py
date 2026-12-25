"""
propplan.py - the Prop plan tab of the Trading page in My OS (the same file sits next to build_panels.py on the Mac and panels.py for the phone).

Treats prop trading as a small business: buy an evaluation, pass it, trade the funded account, get paid, or lose it and buy again.
It plays that year thousands of times with the replay's own days in random order, and asks what matters for a business: how much cash
you need before the first payout, how long that takes, and which set of accounts does best. Plain math, no AI, free. Not advice.
"""
from datetime import datetime, timedelta

P = None
STATE = "propplan1"
PATHS, DAYS, WEEK = 4000, 260, 5            # futures played, trading dates in a year (Sun-Thu), dates a week
MONTH = DAYS / 12
SLIP = {"nasdaq": 1.5, "gold": 2.0}
FEES = {"50K": (165, 109), "100K": (265, 169)}      # (new evaluation, reset) from Tradeify's help center, Dec 2026, one-time, no activation fee
EDGES = [("half", "Careful", .5), ("none", "If the edge is gone", 0.0), ("full", "As replayed", 1.0)]
SETUPS = [("n1", "Nasdaq, one 50K", [("nasdaq", "50K", 1)]), ("g1", "Gold, one 50K", [("gold", "50K", 1)]), ("ng", "Nasdaq 50K + gold 50K", [("nasdaq", "50K", 1), ("gold", "50K", 1)]),
          ("n2", "Nasdaq on two 50Ks", [("nasdaq", "50K", 1), ("nasdaq", "50K", 1)]), ("n100", "Nasdaq, one 100K", [("nasdaq", "100K", 1.5)])]
BUDGETS = [200, 400, 600, 1000, 1500]


def table(lab, edge):
    """{market: day results at 6 contracts after slippage}, lined up by date so both markets get the same kind of day."""
    per = {}
    for mk in ("nasdaq", "gold"):
        per[mk] = {}
        for d, net, _ in lab[mk]["ratios"]["script"]:
            per[mk][d] = per[mk].get(d, 0) + net - 12 * SLIP[mk]
        cut = sum(per[mk].values()) / len(per[mk]) * (1 - edge)
        per[mk] = {d: n - cut for d, n in per[mk].items()}
    a, b = max(min(x) for x in per.values()), min(max(x) for x in per.values())
    a, b = (datetime.strptime(x, "%Y-%m-%d").date() for x in (a, b))
    dates = []
    while a <= b:
        if any(a.weekday() in P.WINDOWS[mk]["days"] and not P.no_session(mk, a) for mk in per):
            dates.append(a.isoformat())
        a += timedelta(days=1)
    return {mk: [per[mk].get(d, 0.0) for d in dates] for mk in per}, len(dates)


def play(res, accounts, pick):
    """Every path at once. res: {market: day results}, pick: which day each path gets on each date. -> cash per date, first payout date, spent before it, accounts bought"""
    import numpy as np
    n, T = pick.shape
    cash, flow = np.zeros(n), np.zeros((T + 1, n))
    first, before, bought, paid = np.full(n, 10 ** 6), np.zeros(n), np.zeros(n), np.zeros(n)
    st = []
    for mk, size, mult in accounts:
        A = P.ACCT50 if size == "50K" else P.ACCT100
        cash -= FEES[size][0]
        bought += 1
        z = lambda v=0.0: np.full(n, float(v))
        st.append(dict(A=A, r=np.array(res[mk]) * mult, fee=FEES[size], bal=z(A["start"]), peak=z(A["start"]), fund=np.zeros(n, bool), k=z(), best=z(), wins=z()))
    flow[0] = cash
    for t in range(T):
        for s in st:
            A, x = s["A"], np.maximum(s["r"][pick[:, t]], -s["A"]["day_stop"])
            s["bal"] += x
            s["peak"] = np.maximum(s["peak"], s["bal"])
            floor = s["peak"] - A["dd"]
            floor = np.where(s["fund"], np.minimum(floor, A["lock"]), floor)
            s["k"] += x != 0
            s["best"] = np.maximum(s["best"], x)
            prof = s["bal"] - A["start"]
            # a payout comes first (the balance drops by what is taken out), then the floor check
            s["wins"] += s["fund"] & (x >= A["pay_min"])
            lost = s["bal"] - floor <= A["buffer"]                 # inside the buffer the script stops for good, so the account is done
            pay = s["fund"] & ~lost & (s["wins"] >= P.PAYOUT_DAYS) & (prof > 0)
            amt = np.where(pay, np.minimum(P.PAYOUT_SHARE * prof, A["pay_max"]), 0)
            s["bal"] -= amt
            cash += amt * P.TRADER_SPLIT
            paid += pay
            new = pay & (first > T)
            first[new] = t + 1
            s["wins"][pay] = 0
            passed = ~s["fund"] & ~lost & (prof >= A["target"]) & (s["k"] >= 3) & (s["best"] <= A["cons"] * prof)
            cost = np.where(lost, np.where(s["fund"], s["fee"][0], s["fee"][1]), 0)
            cash -= cost
            before += np.where(first > T, cost, 0)
            bought += lost
            s["fund"] = np.where(passed, True, np.where(lost, False, s["fund"]))
            again = passed | lost
            for k, v in (("bal", A["start"]), ("peak", A["start"]), ("k", 0), ("best", 0), ("wins", 0)):
                s[k][again] = v
        flow[t + 1] = cash
    return flow, first, before + sum(s["fee"][0] for s in st), bought, paid


def picks(n_days, seed=5):
    """Which replayed day each future gets. Each future first redraws the 60 days themselves, because they are only a sample too."""
    import numpy as np
    rng = np.random.default_rng(seed)
    pool = rng.integers(0, n_days, (PATHS, n_days))
    return np.take_along_axis(pool, rng.integers(0, n_days, (PATHS, DAYS)), axis=1)


def summary(flow, first, before, bought, paid):
    import numpy as np
    q = lambda v, p: round(float(np.percentile(v, p)))
    got = first <= DAYS
    end, low = flow[-1], -flow.min(axis=0)
    marks = [round(i * MONTH) for i in range(13)]
    return {"by": {str(m): round(float((first <= m * MONTH).mean()), 3) for m in (3, 6, 12)}, "when": round(float(np.median(np.where(got, first, 10 ** 6))) / MONTH, 1) if got.mean() > .5 else None,
            "need50": q(low, 50), "need90": q(low, 90), "end": [q(end, p) for p in (10, 50, 90)], "minus": round(float((end < 0).mean()), 3), "avg": round(float(end.mean())),
            "bought": round(float(bought.mean()), 1), "paid": round(float(paid.mean()), 1),
            "budget": {str(b): round(float((got & (before <= b)).mean()), 3) for b in BUDGETS}, "fan": [[q(flow[m], p) for p in (10, 50, 90)] for m in marks]}


def data(lab, now):
    key = {"day": now.date().isoformat(), "n": [len(lab[k]["ratios"]["script"]) for k in ("nasdaq", "gold")], "fees": [list(v) for v in FEES.values()]}
    old = P.load_state(STATE, None)
    if old and old.get("key") == key:
        P.save_state(STATE, old)
        return old
    out = {"key": key, "e": {}}
    for e, _, edge in EDGES:
        res, n = table(lab, edge)
        pk = picks(n)
        out["n"] = n
        out["e"][e] = {k: summary(*play(res, acc, pk)) for k, _, acc in SETUPS}
    P.save_state(STATE, out)
    return out


CSS = """
.pp { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; } .pp th { font-size: 10.5px; text-align: right; vertical-align: bottom; } .pp td { text-align: right; padding: 7px 4px; border-top: 1px solid #ece9e2; }
.pp th:first-child, .pp td:first-child { text-align: left; } .ppk { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px; margin: 10px 0; } .ppk div { background: #f6f4ef; border-radius: 11px; padding: 9px 11px; font-size: 12px; }
.ppk b { display: block; font-size: 19px; } .ppb { display: grid; grid-template-columns: 62px 1fr 44px; gap: 8px; align-items: center; font-size: 12.5px; padding: 3px 0; } .ppb i { height: 10px; background: #f1efea; border-radius: 9px; overflow: hidden; }
.ppb i b { display: block; height: 100%; background: #2563eb; } .ppb em { font-style: normal; text-align: right; }
"""
pct = lambda v: "under 1%" if 0 < v < .01 else f"{v * 100:.0f}%"


def fan(f):
    """Money in or out over the year: the middle path and the band that holds 8 in 10 futures."""
    W, H, L, B = 640, 230, 62, 24
    lo, hi = min(min(x) for x in f + [[0]]), max(max(x) for x in f + [[0]])
    pad = (hi - lo or 1) * .06
    lo, hi = lo - pad, hi + pad
    X, Y = lambda i: L + i * (W - L - 12) / 12, lambda v: 8 + (H - 8 - B) * (1 - (v - lo) / (hi - lo))
    pts = lambda k: [f"{X(i):.1f},{Y(x[k]):.1f}" for i, x in enumerate(f)]
    lab = "".join(f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="12" fill="#77736c">{P.money(v)}</text>' for v in {f[-1][0], 0, f[-1][2]} if v == 0 or abs(Y(v) - Y(0)) > 15)
    return (f'<svg viewBox="0 0 {W} {H}" style="width:100%" role="img" aria-label="Money in or out over a year"><polygon points="{" ".join(pts(2) + pts(0)[::-1])}" fill="#2563eb" opacity=".15"/>'
            f'<line x1="{L}" x2="{W - 12}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="#77736c" stroke-dasharray="4 4"/><polyline points="{" ".join(pts(1))}" fill="none" stroke="#2563eb" stroke-width="2.5"/>{lab}'
            + "".join(f'<text x="{X(i):.1f}" y="{H - 6}" text-anchor="{"end" if i == 12 else "middle"}" font-size="12" fill="#77736c">{"start" if not i else f"{i} mo"}</text>' for i in (0, 3, 6, 9, 12)) + "</svg>")


def pane(s):
    m = P.money
    bars = "".join(f'<div class="ppb"><span>${b:,}</span><i><b style="width:{s["budget"][str(b)] * 100:.0f}%"></b></i><em>{pct(s["budget"][str(b)])}</em></div>' for b in BUDGETS)
    when = f'{s["when"]:g} months' if s["when"] else "Over a year"
    return (f'<div class="ppk"><div><b>{when}</b>typical wait for a first payout</div><div><b>${s["need90"]:,}</b>cash that covers 9 in 10 futures</div><div><b>{pct(s["minus"])}</b>of years end with money lost</div>'
            f'<div><b>{s["bought"]:g}</b>accounts bought or reset in a year, {s["paid"]:g} payouts</div></div>{fan(s["fan"])}'
            f'<p class="fine">Money after fees over a year. The line is the middle future, the band holds 8 in 10. Year end: {m(s["end"][0])} in a bad one, {m(s["end"][1])} in the middle, {m(s["end"][2])} in a good one.</p>'
            f'<h3 class="wh">If you set a limit on fees</h3><p class="fine">Chance of a payout within a year before spending more than this:</p>{bars}')


def build(panels, lab, now):
    global P
    P = panels
    try:
        d = data(lab, now)
        views = []
        for e, name, _ in EDGES:
            v = d["e"][e]
            rows = "".join(f'<tr><td>{n}</td><td>{pct(v[k]["by"]["6"])}</td><td>${v[k]["need90"]:,}</td><td class="{"good" if v[k]["end"][1] >= 0 else "bad"}">{P.money(v[k]["end"][1])}</td><td>{pct(v[k]["minus"])}</td></tr>' for k, n, _ in SETUPS)
            views.append((name, f'<table class="pp"><tr><th>Accounts</th><th>Paid within 6 months</th><th>Cash to have ready</th><th>Middle year</th><th>Years that lose</th></tr>{rows}</table>'
                          f'<h3 class="wh">One setup up close</h3>' + P.switcher([(n, pane(v[k])) for k, n, _ in SETUPS], "pq" + e)))
        two, big, both = (d["e"]["half"][k] for k in ("n2", "n100", "ng"))
        gone = d["e"]["none"]["n1"]
        word = (f'<b>Best use of the money:</b> two 50K accounts beat one 100K. On the careful view, Nasdaq and gold on separate 50Ks get paid within 6 months in {pct(both["by"]["6"])} of futures, against {pct(big["by"]["6"])} for one 100K. '
                if both["by"]["6"] > big["by"]["6"] and two["end"][1] > big["end"][1] else "")
        word += (f'<b>The real risk:</b> if the script has no edge, {pct(gone["minus"])} of years on one Nasdaq account lose money, and you would want ${gone["need90"]:,} ready. '
                 f'<b>Use the dollar figures to compare setups, not as a forecast.</b> They assume the next year looks like the last 60 days.')
        body = f"<p>{word}</p>" + P.switcher(views, "pp")
    except Exception as e:
        print("prop plan", type(e).__name__, str(e)[:160])
        body = '<p class="note">The plan could not be worked out right now.</p>'
    return f"""<div class="mkt" id="m-plan"><style>{CSS}</style>
<header><div><div class="kicker">PROP PLAN</div><h1>What this takes as a business</h1></div><div class="updated">Worked out {now:%b %-d}</div></header>
<section class="card">{body}
<p class="fine"><b>How it works:</b> {PATHS:,} made-up years. Each one draws its days at random from the 60-day replay, after slippage. Every lost account is replaced the next day. The careful view keeps only half of the replay's average profit. Trust that one more.</p>
<p class="fine"><b>Prices used:</b> a 50K evaluation costs $165 and a reset $109. A 100K costs $265 and a reset $169. These are one-time prices from Tradeify's help center, found through a search in December 2026, so check them at checkout. Not counted: taxes, TradingView, TradersPost and discount codes.</p>
<p class="fine"><b>Limits:</b> the payout rules are the ones in your Select 50K notes (5 winning days, half the profit, you keep 90%). Rules and prices can change, and a prop firm can refuse a payout. Two accounts running the same script win and lose together. The 100K trades 9 contracts. Not advice.</p></section></div>"""
