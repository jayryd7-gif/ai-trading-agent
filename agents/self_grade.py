"""
self_grade.py - writes down what My OS says every morning, then checks weeks later whether it was right.

Every night it saves the names on Next up, Hot this week and Insider buying, and which way "Days like today" leans, BEFORE anything
happens. Later it compares them with simply holding the market: the S&P 500 for stocks, Bitcoin for coins. A section that keeps
losing to the market gets a warning label in the app. Saved calls are never edited, only scored. No AI, free.

Run: python agents/self_grade.py      (.github/workflows/overnight-researcher.yml runs it every night)
Saved in paper-trading/app-calls.json; My OS shows it (Insights, The app grades itself).
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "myos-web")]

import insights as I
import panels as P

FILE = ROOT / "paper-trading" / "app-calls.json"
TOP = 10
STEPS = {"stock": (5, 21), "coin": (7, 30)}       # trading days for stocks, calendar days for coins
COINS = "coins/markets?vs_currency=usd&order=market_cap_desc&per_page=250&page=1&sparkline=false&price_change_percentage=24h,7d,30d"


def calls(now):
    """What the app says right now: [{section, kind, base day, names}]"""
    out = []

    def safe(name, fn):
        try:
            fn()
        except Exception as e:
            print("calls", name, type(e).__name__, str(e)[:140])

    def stocks():
        d = I.stock_data(now)
        out.append({"sec": "next", "kind": "stock", "base": d["day"], "names": [x["s"] for x in d["top"][:TOP]]})
        if len(d["hot"]) >= 5:
            out.append({"sec": "hot", "kind": "stock", "base": d["day"], "names": [x["s"] for x in d["hot"][:TOP]]})

    def coins():
        ids = {(c["symbol"].upper(), c["name"]): c for c in P.cg(COINS, ttl=1500)}
        d = I.coin_data(now)
        btc = next(c["current_price"] for c in ids.values() if c["id"] == "bitcoin")
        for sec, rows in (("nextcoin", d["top"]), ("hotcoin", d["hot"])):
            names = [ids[(x["s"], x["n"])] for x in rows[:TOP] if (x["s"], x["n"]) in ids]
            if len(names) >= 5:
                out.append({"sec": sec, "kind": "coin", "base": now.date().isoformat(), "names": [c["id"] for c in names], "px": [c["current_price"] for c in names], "mkt": btc})

    def insiders():
        d = I.insider_data(now)
        names = [x["t"].replace(".", "-") for x in d["many"][:TOP]]
        if len(names) >= 5:
            out.append({"sec": "insider", "kind": "stock", "base": None, "names": names})

    def like():
        if now.weekday() < 5 and (now.hour, now.minute) < (9, 30):      # only counts if it is said before the open
            d = I.like_data(now)
            up = [m["nq"] > 0 for m in d["matches"]]
            if d["live"] and sum(up) * 2 != len(up):
                out.append({"sec": "like", "kind": "day", "base": d["day"], "up": sum(up) * 2 > len(up), "share": round(sum(up) / len(up), 2)})
    for n, f in (("stocks", stocks), ("coins", coins), ("insiders", insiders), ("days like today", like)):
        safe(n, f)
    base = next((c["base"] for c in out if c["sec"] == "next"), None)
    return [dict(c, base=c["base"] or base, said=now.isoformat(timespec="minutes")) for c in out if c["base"] or base]


def score(book, today, hist, coin_px, bars):
    """Fills in the results that are due. hist: {symbol: {day: close}}; coin_px: {id: price now}; bars: {day: open-to-close % of the Nasdaq}"""
    days = sorted(hist.get("SPY", {}))
    for c in book:
        res = c.setdefault("res", {})
        if c["kind"] == "day":
            if "0" not in res and c["base"] in bars and c["base"] < today.isoformat():
                res["0"] = {"right": (bars[c["base"]] > 0) == c["up"], "move": round(bars[c["base"]], 2)}
        elif c["kind"] == "stock":
            if c["base"] not in days:
                continue
            i = days.index(c["base"])
            for n in STEPS["stock"]:
                if str(n) in res or i + n >= len(days) or days[i + n] >= today.isoformat():
                    continue
                a, b = c["base"], days[i + n]
                v = [(hist[s][b] / hist[s][a] - 1) * 100 for s in c["names"] if a in hist.get(s, {}) and b in hist.get(s, {})]
                if len(v) >= max(len(c["names"]) // 2, 3):
                    res[str(n)] = {"us": round(mean(v), 2), "mkt": round((hist["SPY"][b] / hist["SPY"][a] - 1) * 100, 2), "k": len(v), "gone": len(c["names"]) - len(v)}
        else:
            for n in STEPS["coin"]:
                due = date.fromisoformat(c["base"]) + timedelta(days=n)
                if str(n) in res or today < due or not coin_px.get("bitcoin"):
                    continue
                if today > due + timedelta(days=3):        # the nightly run was off: a late price would not be a fair score
                    res[str(n)] = None
                    continue
                v = [(coin_px[s] / p - 1) * 100 for s, p in zip(c["names"], c["px"]) if coin_px.get(s)]
                if len(v) >= 5:
                    res[str(n)] = {"us": round(mean(v), 2), "mkt": round((coin_px["bitcoin"] / c["mkt"] - 1) * 100, 2), "k": len(v), "gone": len(c["names"]) - len(v)}
    return book


def due(c, today):
    """Could this call still need a score?"""
    if c["kind"] == "day":
        return "0" not in c.get("res", {}) and date.fromisoformat(c["base"]) >= today - timedelta(days=10)
    return any(str(n) not in c.get("res", {}) for n in STEPS[c["kind"]]) and date.fromisoformat(c["base"]) >= today - timedelta(days=60)


def prices(book, today):
    want = [c for c in book if due(c, today)]
    syms = sorted({s for c in want if c["kind"] == "stock" and date.fromisoformat(c["base"]) <= today - timedelta(days=7) for s in c["names"]} | {"SPY"})

    def one(s):
        try:
            return s, {d: x[0] for d, x in I.up_history(s)[1].items()}
        except Exception:
            return s, {}
    with ThreadPoolExecutor(8) as ex:
        hist = {s: h for s, h in ex.map(one, syms) if h}
    coins, ids = {}, sorted({s for c in want if c["kind"] == "coin" and date.fromisoformat(c["base"]) <= today - timedelta(days=7) for s in c["names"]} | {"bitcoin"})
    for i in range(0, len(ids), 150):
        try:
            for r in P.cg("coins/markets?vs_currency=usd&per_page=250&ids=" + ",".join(ids[i:i + 150]), ttl=1500):
                coins[r["id"]] = r["current_price"]
        except Exception as e:
            print("coin prices", type(e).__name__)
        time.sleep(1)
    bars = {}
    try:
        q = I.jget("https://query1.finance.yahoo.com/v8/finance/chart/QQQ?range=1mo&interval=1d")["chart"]["result"][0]
        for t, o, c in zip(q["timestamp"], q["indicators"]["quote"][0]["open"], q["indicators"]["quote"][0]["close"]):
            if o and c:
                bars[datetime.fromtimestamp(t, P.NY).strftime("%Y-%m-%d")] = (c / o - 1) * 100
    except Exception as e:
        print("nasdaq days", type(e).__name__)
    return hist, coins, bars


def main():
    I.P = P
    now = datetime.now(P.NY)
    book = json.loads(FILE.read_text())["calls"] if FILE.exists() else []
    have = {(c["sec"], c["base"]) for c in book}
    new = [c for c in calls(now) if (c["sec"], c["base"]) not in have]
    score(book, now.date(), *prices(book, now.date()))
    book += new                                        # one call per section and day, and never changed afterward
    if book:
        FILE.write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "calls": book}, separators=(",", ":")))
    print("new calls:", [(c["sec"], c["base"], len(c.get("names", []))) for c in new], "| saved", len(book), "| scored", sum(bool(c.get("res")) for c in book))


if __name__ == "__main__":
    main()
