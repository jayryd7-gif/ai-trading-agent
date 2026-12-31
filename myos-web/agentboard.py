"""
agentboard.py - the Agents page of My OS: which agents are live, when they last ran, what each run costs,
and (Mac only) how much of the Claude plan is used, with a warning near the limit.

SAME FILE in my-os/panels/ and ai-trading-agent/myos-web/ (keep them identical).
Free: GitHub's public run list, the cost logs in reports/costs/, git history, and Claude Code's own records on this
Mac. The phone page is public, so private projects and Claude plan usage are never put on it.
"""
import csv
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

P = None
UTC = timezone.utc
API = "https://api.github.com/repos/jayryd7-gif/ai-trading-agent/actions/"
RUNS = "https://github.com/jayryd7-gif/ai-trading-agent/actions/workflows/"
BILLING = "https://platform.claude.com/settings/billing"      # API credits: pays for the AI agents
PLAN = "https://claude.ai/settings/usage"                     # Claude plan: limits and extra usage
CAP = 25.0                                                    # monthly stop in agents/research_tools.py
CLAUDE = Path.home() / ".claude"
WARN = (80, 95)

# workflow file: (name, what it does, its cost logs; none = no AI, free)
AGENTS = {
    "paper-trading.yml": ("Paper trader", "Runs the paper-trading scripts and logs the trades", ()),
    "overnight-researcher.yml": ("Overnight researcher", "Tests script changes, checks the replays, runs the crash lab, scores the app and seals the trade record. Only suggests", ()),
    "ceo-check.yml": ("CEO check", "Checks that every agent did its job", ()),
    "myos-web.yml": ("My OS phone app", "Rebuilds the phone app every 30 minutes", ()),
    "crypto-bots.yml": ("Crypto bots", "Paper-trades the crypto strategies", ()),
    "wheel-paper.yml": ("Options paper trader", "Runs the wheel and iron condor paper accounts", ()),
    "score-briefs.yml": ("Brief scorer", "Grades how right the market briefs were", ()),
    "update-dashboard.yml": ("Dashboard updater", "Refreshes the dashboards after other agents run", ()),
    "weekly-report.yml": ("Weekly report", "Sums up the trading week every Sunday", ()),
    "world-news-brief.yml": ("World news brief", "Researches and writes the world news brief", ("world-brief",)),
    "crypto-brief.yml": ("Crypto brief", "Researches and writes the crypto brief", ("crypto-brief",)),
    "stock-brief.yml": ("Stock brief", "Researches and writes the stock brief", ("stock-brief",)),
    "test-api.yml": ("Market brief", "Writes the Nasdaq and gold briefs", ("market-brief-nasdaq", "market-brief-gold")),
    "post-session-review.yml": ("Post-session review", "Reviews each trading session", ("review-gold", "review-nasdaq")),
    "myos-news.yml": ("My OS news summary", "Writes the news overview on the Brief", ("myos-news",)),
    "x-posts.yml": ("X post drafts", "Drafts posts for X", ("x-posts",)),
    "golive-reminder.yml": ("Go-live reminders", "Phone reminders for go-live dates", ()),
    "credits-reminder.yml": ("Credits reminder", "Finished on Nov 20; it still starts daily but sends nothing", ()),
}
# Private projects (Mac only): folder, git author of its commits, name, what it does, cron (UTC)
PRIVATE = [("ai-business-agents", "video-tracker", "YouTube view tracker", "Logs views on the YouTube channels", ["15 */3 * * *"]),
           ("ai-business-agents", "research-agents", "Product research", "Looks for product ideas", ["0 13 * * *"]),
           ("tradeify-50k-agent", "paper-trader", "Paper trader (old Tradeify 50K project)", "Paper-trades the first Tradeify scripts", ["7 13-21 * * 1-5", "7 0-8 * * 1-5"]),
           ("tradeify-50k-agent", "ceo-agent", "CEO check (old Tradeify 50K project)", "Checks the first Tradeify agents", ["30 9 * * 1-5", "15 22 * * 1-5"])]
# Tasks the Claude app runs on this Mac: they use the Claude plan, not API credits. Cron in New York time.
MAC_TASKS = {"nasdaq-paper-fill-check": ("Nasdaq trade check", "Reads the day's Nasdaq trades from TradingView", "30 12 * * 1-4"),
             "gold-paper-fill-check": ("Gold trade check", "Reads last night's gold trades from TradingView", "30 7 * * 1-5"),
             "call-accountant-reminder": ("CPA reminder", "Reminds you to call a CPA about the book", "0 10 * * *")}


# ---------------------------------------------------------------- schedules
def field(t, lo, hi):
    out = set()
    for part in t.split(","):
        rng, _, step = part.partition("/")
        a, b = (lo, hi) if rng == "*" else (int(rng.split("-")[0]), int(rng.split("-")[-1]))
        out.update(range(a, b + 1, int(step or 1)))
    return out


def due(crons, start, days):
    """Every start time of these cron lines in the `days` days after `start` (same time zone as start)."""
    out = set()
    for c in crons:
        m, h, _, _, w = c.split()
        ms, hs, ws = field(m, 0, 59), field(h, 0, 23), {x % 7 for x in field(w, 0, 7)}
        for i in range(days + 1):
            d = (start + timedelta(days=i)).replace(hour=0, minute=0, second=0, microsecond=0)
            if (d.weekday() + 1) % 7 in ws:
                out.update(t for t in (d.replace(hour=a, minute=b) for a in hs for b in ms) if start < t <= start + timedelta(days=days))
    return sorted(out)


def crons_of(wf):
    """The schedule lines that are switched on in a workflow file, and whether anything else starts it."""
    try:
        t = (P.REPO / ".github" / "workflows" / wf).read_text()
    except OSError:
        return [], False
    return re.findall(r'^\s*- cron:\s*"([^"]+)"', t, re.M), bool(re.search(r"^  (push|workflow_run):", t, re.M))


# ---------------------------------------------------------------- GitHub runs
def gh(path):
    """GitHub's answer. The Mac has no sign-in for it, so once the project is private it reads the copy that the
    Update Dashboard run saves in reports/github."""
    h = dict(P.UA, Accept="application/vnd.github+json")
    if os.environ.get("GITHUB_TOKEN"):
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(API + path, headers=h), timeout=15, context=P.SSL).read())
    except urllib.error.HTTPError as e:
        saved = P.REPO / "reports" / "github" / (path.split("?")[0] + ".json")
        if e.code != 404 or not saved.exists():
            if e.code == 404 and path.startswith("workflows/"):      # an agent that has not run lately
                return {"workflow_runs": []}
            raise
        return json.loads(saved.read_text())


def slim(r):
    return {"at": r["run_started_at"], "end": r["updated_at"], "status": r["status"], "ok": r["conclusion"], "url": r["html_url"]}


def runs(now):
    """Latest run of each workflow, and the last good run of the failing ones. Saved 10 minutes; older copy if GitHub is down."""
    old = P.load_state("agents-gh", None) or {}
    age = lambda t: (now - datetime.fromisoformat(t)).total_seconds() if t else 1e9
    if old and age(old.get("t")) < 600:
        return old
    try:
        last, live = {}, {w["path"].split("/")[-1]: w["state"] for w in gh("workflows?per_page=100")["workflows"]}
        for r in gh("runs?per_page=100")["workflow_runs"]:
            last.setdefault(r["path"].split("/")[-1].split("@")[0], slim(r))
        extra, good = old.get("extra", {}), old.get("good", {})

        def one(w):         # agents that have not run lately are not in the newest 100: ask for each (kept 2 hours)
            if w not in last and not (w in extra and age(extra[w]["t"]) < 7200):
                r = gh(f"workflows/{w}/runs?per_page=1")["workflow_runs"]
                extra[w] = {"t": now.isoformat(), "r": slim(r[0]) if r else None}
            x = last.get(w) or extra[w]["r"]
            if x and x["ok"] == "failure" and not (w in good and age(good[w]["t"]) < 7200):
                r = gh(f"workflows/{w}/runs?status=success&per_page=1")["workflow_runs"]
                good[w] = {"t": now.isoformat(), "at": r[0]["run_started_at"] if r else None}
            return w, x
        with ThreadPoolExecutor(4) as ex:
            last.update({w: x for w, x in ex.map(one, AGENTS) if x})
        new = {"t": now.isoformat(), "last": last, "live": live, "extra": extra, "good": good}
        P.save_state("agents-gh", new)
        return new
    except Exception as e:
        print("agents: GitHub", type(e).__name__, str(e)[:100])
        if old:
            P.save_state("agents-gh", old)
        return old


# ---------------------------------------------------------------- costs
def costs():
    """{agent log name: [(time, dollars)]} from reports/costs."""
    out = {}
    for p in sorted((P.REPO / "reports" / "costs").glob("*.csv")):
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                try:
                    out.setdefault(p.stem, []).append((datetime.strptime(r["time_utc"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC), float(r["cost_usd"])))
                except (ValueError, KeyError, TypeError):
                    continue
    return out


def out_of_credits():
    """True if an AI agent's last log says the API balance is empty."""
    for p in (P.REPO / "reports").glob("*/last-run-log.txt"):
        try:
            if "credit balance is too low" in p.read_text(errors="ignore"):
                return True
        except OSError:
            pass
    return False


# ---------------------------------------------------------------- Claude plan usage (Mac only)
def is_mac():
    return not os.environ.get("GITHUB_ACTIONS") and not os.environ.get("MYOS_OUT") and (CLAUDE / "projects").exists()


def usage_events():
    """Every Claude reply on this Mac in the last 8 days: (time, weight, tokens), plus each scheduled task's runs.
    Weight counts tokens roughly the way limits do: written tokens cost most, re-read ones least."""
    ev, tasks, seen, cut = [], {}, set(), time.time() - 8 * 86400
    for f in (CLAUDE / "projects").rglob("*.jsonl"):
        if f.stat().st_mtime < cut:
            continue
        name, tot, began = None, 0, None
        with open(f, errors="ignore") as fh:
            for i, line in enumerate(fh):
                if i < 12 and name is None:
                    m = re.search(r'"content":\s*"?[^{]{0,40}<scheduled-task name=\\"([\w-]+)\\"', line)
                    name = m.group(1) if m else None
                if '"usage"' not in line or '"assistant"' not in line:
                    continue
                try:
                    d = json.loads(line)
                    u, k = d["message"]["usage"], (d["message"].get("id"), d.get("requestId"))
                    at = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
                except (ValueError, KeyError, TypeError):
                    continue
                if d.get("type") != "assistant" or k in seen:
                    continue
                seen.add(k)
                g = lambda n: u.get(n) or 0
                w = g("input_tokens") + 2 * g("cache_creation_input_tokens") + .1 * g("cache_read_input_tokens") + 5 * g("output_tokens")
                if "haiku" in (d["message"].get("model") or ""):
                    w *= .2
                ev.append((at, w, g("output_tokens")))
                tot, began = tot + w, began or at
        if name and began:
            tasks.setdefault(name, []).append((began, tot))
    return sorted(ev), {k: sorted(v) for k, v in tasks.items()}


def plan_usage(now):
    """Estimated % used of the 5-hour and weekly limits. Claude gives no free live feed of these to other apps, so each
    real reading (saved in out/state/claude-usage.json) sets how much one % is worth, and this Mac's own records do the rest."""
    ev, tasks = usage_events()
    reads = (P.load_state("claude-usage", None) or {}).get("reads", [])
    out = {"events": ev, "tasks": tasks, "read": None}
    if not reads:
        return out
    r = reads[-1]
    at = datetime.fromisoformat(r["t"])
    between = lambda a, b: sum(w for t, w, _ in ev if a <= t <= b)
    out["read"] = at
    for key, span in (("five", timedelta(hours=5)), ("week", timedelta(days=7))):
        # the size of one %, from the newest reading that was big enough to trust
        size = r.get(key + "_size")
        reset = datetime.fromisoformat(r[key]["reset"])
        if not size and r[key]["pct"] >= 3:
            size = between(reset - span, at) / r[key]["pct"]
            r[key + "_size"] = size            # kept, because the records it came from age out
            P.save_state("claude-usage", {"reads": reads})
        if not size:
            continue
        if now < reset:
            pct = r[key]["pct"] + between(at, now) / size
        elif key == "week":
            while reset <= now:
                reset += span
            pct = between(reset - span, now) / size
        else:                                    # a new 5-hour window starts with the first message after the old one ends
            start = None
            for t, _, _ in ev:
                if t >= reset and (start is None or t >= start + span):
                    start = t
            live = start and now < start + span
            pct, reset = (between(start, now) / size, start + span) if live else (0, None)
        out[key] = {"pct": pct, "reset": reset, "size": size}
    return out


def usage_alert(panels):
    """Called on every Mac page build: one Mac notification when a limit passes 80% and again at 95%."""
    global P
    P = panels
    if not is_mac():
        return
    try:                       # new ideas to pick from (claudeagents.py is on the Mac only)
        import claudeagents
        claudeagents.tell(P)
    except ImportError:
        pass
    now = datetime.now(UTC)
    st = P.load_state("claude-alerts", None) or {}
    if st.get("t") and (now - datetime.fromisoformat(st["t"])).total_seconds() < 270:
        return
    u, sent = plan_usage(now), st.get("sent", [])
    for key, name in (("five", "5-hour"), ("week", "weekly")):
        x = u.get(key)
        if not x or not x["reset"]:
            continue
        for lim in reversed(WARN):
            k = f"{key}:{x['reset']:%Y-%m-%dT%H}:{lim}"
            if x["pct"] >= lim:
                if k not in sent:
                    text = f"About {min(x['pct'], 100):.0f}% of your {name} Claude limit is used. Resets {when(x['reset'], now)}."
                    subprocess.run(["osascript", "-e", f'display notification "{text}" with title "Claude limit is close" sound name "Glass"'], timeout=10, check=False, capture_output=True)
                    sent += [f"{key}:{x['reset']:%Y-%m-%dT%H}:{w}" for w in WARN if w <= lim]
                break
    P.save_state("claude-alerts", {"t": now.isoformat(), "sent": sent[-40:]})


# ---------------------------------------------------------------- the page
def ago(t, now):
    s = (now - t).total_seconds()
    return "just now" if s < 90 else f"{s / 60:.0f} min ago" if s < 5400 else f"{s / 3600:.0f} h ago" if s < 129600 else f"{s / 86400:.0f} days ago"


def when(t, now):
    t, n = t.astimezone(P.NY), now.astimezone(P.NY)
    d = (t.date() - n.date()).days
    return (f"{t:%-I:%M %p}" if d == 0 else f"tomorrow {t:%-I:%M %p}" if d == 1 else f"{t:%a %b %-d, %-I:%M %p}") + " NY"


def usd(v):
    return "$0" if not v else f"${v:.2f}" if v >= .1 else f"{v * 100:.1f}¢"


def board(now):
    """Every agent as a dict: name, what, state, last, next, costs."""
    g, money, broke, out = runs(now), costs(), out_of_credits(), []
    for wf, (name, what, logs) in AGENTS.items():
        crons, other = crons_of(wf)
        x, spent = (g.get("last") or {}).get(wf), sorted(c for n in logs for c in money.get(n, []))
        last = datetime.fromisoformat(x["at"].replace("Z", "+00:00")) if x else None
        nxt = due(crons, now, 8)[:1]
        a = {"name": name, "what": what, "last": last, "next": nxt[0] if nxt else None, "url": RUNS + wf, "ai": bool(logs), "spent": spent, "note": "", "price": None,
             "month": len(due(crons, now, 28)) / 28 * 30}
        if not g:
            a["state"] = "unknown"
        elif x and x["status"] != "completed":
            a["state"] = "running"
        elif not (crons or other) or (g.get("live") or {}).get(wf, "active") != "active":
            a["state"] = "off"
            try:
                if "# PAUSED" in (P.REPO / ".github" / "workflows" / wf).read_text():
                    a["note"] = "Paused to save money until the trading pays"
            except OSError:
                pass
        elif x and x["ok"] in ("failure", "timed_out", "startup_failure"):
            a["state"] = "failing"
            ok = (g.get("good", {}).get(wf) or {}).get("at")
            a["note"] = ("Out of API credits" if broke and logs else "Its last run failed") + (f" · last worked {datetime.fromisoformat(ok.replace('Z', '+00:00')).astimezone(P.NY):%b %-d}" if ok else "")
        else:
            a["state"] = "live"
            past = due(crons, now - timedelta(days=8), 8)
            if crons and len(past) > 3 and last and last < past[-3] - timedelta(hours=8):
                a["state"], a["note"] = "failing", "Missed its last runs"
        out.append(a)
    return out


def private_board(now):
    """Agents in the private projects, from the commits they leave (the project is fetched at most every 3 hours)."""
    out = []
    for repo in dict.fromkeys(r[0] for r in PRIVATE):
        d = P.REPO.parent / repo
        if not d.exists():
            continue
        git = lambda *a: subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, timeout=25, env=dict(os.environ, GIT_TERMINAL_PROMPT="0")).stdout
        try:
            mark = d / ".git" / "FETCH_HEAD"
            if not mark.exists() or time.time() - mark.stat().st_mtime > 3 * 3600:
                git("fetch", "-q")
            log = [x.split("|") for x in git("log", "origin/main", "-300", "--format=%cI|%an").split()]
        except (OSError, subprocess.SubprocessError):
            log = []
        for r, who, name, what, crons in PRIVATE:
            if r != repo:
                continue
            last = next((datetime.fromisoformat(x[0].replace("Z", "+00:00")) for x in log if x[-1] == who), None)
            past, nxt = due(crons, now - timedelta(days=5), 5), due(crons, now, 5)[:1]
            late = last and len(past) > 3 and last < past[-1] - timedelta(days=4)
            out.append({"name": name, "what": what, "last": last, "next": nxt[0] if nxt else None, "url": "", "ai": False, "spent": [], "price": None, "month": 0,
                        "state": "unknown" if not last else "failing" if late else "live", "note": "Nothing saved lately" if late else "Last run = last time it saved something"})
    return out


def mac_board(now, use):
    out, size = [], (use.get("week") or {}).get("size")
    for key, (name, what, cron) in MAC_TASKS.items():
        if not (CLAUDE / "scheduled-tasks" / key / "SKILL.md").exists():
            continue
        r, nxt = use["tasks"].get(key, []), due([cron], now.astimezone(P.NY), 8)[:1]
        avg = sum(w for _, w in r) / len(r) if r else None
        out.append({"name": name, "what": what, "last": r[-1][0] if r else None, "next": nxt[0] if nxt else None, "url": "", "ai": False, "spent": [], "month": 0, "state": "live",
                    "price": f"~{avg / size:.1f}% of week" if avg and size else "Claude plan", "note": "Runs in the Claude app on this Mac, on your Claude plan" + ("" if r else " · no run in the last 8 days")})
    return out


def backup_row(now):
    """The nightly backup (Mac only, see backup.py)."""
    try:
        import backup
    except ImportError:
        return []
    st = backup.status()
    last = datetime.fromisoformat(st["t"]).astimezone(UTC) if st.get("t") else None
    ny = datetime.now().astimezone()
    nxt = ny.replace(hour=backup.HOUR, minute=0, second=0, microsecond=0)
    nxt += timedelta(days=1 if nxt <= ny else 0)
    late = last and now - last > timedelta(days=3)
    note = ("Problem: " + "; ".join(st["bad"])[:200] if st.get("bad") else "No backup for 3 days" if late else
            f'{st.get("size", 0) / 1e6:,.0f} MB in the My OS Backups folder · checked after saving · on this Mac only' if last else "First backup is still to come")
    return [{"name": "Nightly backup", "what": "Saves your projects, notes and My OS data", "last": last, "next": nxt, "url": "", "ai": False, "spent": [], "price": None, "month": 0,
             "state": "failing" if st.get("bad") or late else "live", "note": note}]


STATES = {"running": ("Running now", "#60a5fa"), "live": ("Live", "#4ade80"), "failing": ("Needs attention", "#f87171"), "off": ("Off", "#9ca3af"), "unknown": ("Can't tell right now", "#fbbf24")}


def agent_row(a, now):
    s, c = STATES[a["state"]]
    sp = a["spent"]
    avg = sum(v for _, v in sp[-10:]) / len(sp[-10:]) if sp else None
    price = a["price"] or (usd(avg) if avg is not None else "no runs logged" if a["ai"] else "Free")
    last = ago(a["last"], now) if a["last"] else "–"
    nxt = when(a["next"], now) if a["next"] and a["state"] != "off" else "after other agents" if a["state"] in ("live", "running") else "not scheduled"
    more = ""
    if sp:
        cut = now - timedelta(days=30)
        more += (f'<div class="agk"><span>Last run cost <b>{usd(sp[-1][1])}</b></span><span>Last 30 days <b>{usd(sum(v for t, v in sp if t > cut))}</b></span>'
                 f'<span>All time <b>{usd(sum(v for _, v in sp))}</b> · {len(sp)} runs</span>' + (f'<span>If running, about <b>{usd(avg * a["month"])}</b> a month</span>' if a["month"] else "") + "</div>")
    more += f'<div class="dim">{P.esc(a["note"])}</div>' if a["note"] and a["state"] != "failing" else ""
    more += f'<a class="aglink" href="{a["url"]}">See its runs on GitHub ↗</a>' if a["url"] else ""
    return (f'<details class="ag"><summary><i style="background:{c}"></i><span class="agn"><b>{P.esc(a["name"])}</b><small>{P.esc(a["note"] if a["state"] == "failing" else a["what"])}</small></span>'
            f'<span class="agt"><b>{last}</b><small>last ran</small></span><span class="agt"><b>{price}</b><small>{"per run" if price != "Free" and price != "no runs logged" else "no AI" if price == "Free" else "&nbsp;"}</small></span></summary>'
            f'<div class="agm">{f'<div>{P.esc(a["what"])}.</div>' if a["state"] == "failing" else ""}<div class="agk"><span>Status <b style="color:{c}">{s}</b></span><span>Next <b>{nxt}</b></span></div>{more}</div></details>')


def bar(name, x, now):
    p = min(x["pct"], 100)
    c = "#f87171" if p >= WARN[1] else "#fbbf24" if p >= WARN[0] else "#4ade80"
    word = "Almost out" if p >= WARN[1] else "Getting close" if p >= WARN[0] else "Plenty left"
    return (f'<div class="ub"><div class="ubh"><b>{name}</b><span style="color:{c}">{word}</span><em>~{p:.0f}%</em></div><div class="ubt"><b style="width:{max(p, 1):.0f}%;background:{c}"></b><i style="left:{WARN[0]}%"></i></div>'
            f'<small>{"Resets " + when(x["reset"], now) if x["reset"] else "No window running. It starts with your next message."}</small></div>')


def usage_card(now, use):
    btn = f'<div class="agb"><a class="agbtn" href="{PLAN}">See exact usage or add extra usage ↗</a></div>'
    if use is None:
        return P.card("Claude usage", '<div class="dim">Your plan usage shows in the Mac app only, because this phone page is public. Tap below to see it on Claude.</div>' + btn, "", "wide", "a-usage")
    body = "".join(bar(n, use[k], now) for k, n in (("five", "5-hour limit"), ("week", "Weekly limit")) if use.get(k)) or '<div class="dim">No reading of your plan limits yet. Ask Claude to check your usage.</div>'
    today, size = now.astimezone(P.NY).date(), (use.get("week") or {}).get("size")
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    tot = {d: [0, 0] for d in days}
    for t, w, _ in use["events"]:
        d = t.astimezone(P.NY).date()
        if d in tot:
            tot[d][0] += w
            tot[d][1] += 1
    mx = max(v[0] for v in tot.values()) or 1
    lab = lambda v: f"{v / size:.0f}%" if size and v / size >= 1 else "&lt;1%" if v and size else "0" if not v else ""
    body += ('<div class="ubd"><b>By day</b><small>share of the weekly limit</small></div><div class="ud">' + "".join(
        f'<div title="{v[1]} replies"><em>{lab(v[0])}</em><span><b style="height:{max(v[0] / mx * 100, 2):.0f}%{";background:#f9b862" if d == today else ""}"></b></span><small>{"Today" if d == today else f"{d:%a}"}</small></div>' for d, v in tot.items()) + "</div>")
    note = f'Estimate from this Mac\'s records, set by a real reading {ago(use["read"], now)}. Chats on claude.ai or your phone are not counted, so the real number can be higher.' if use["read"] else ""
    return P.card("Claude usage", body + btn + f'<div class="fine">{note} My OS sends a Mac notification at {WARN[0]}% and {WARN[1]}%.</div>',
                  "Your Claude plan has a 5-hour limit and a weekly limit. Claude does not share a live number with other apps, so this is an estimate; the button shows the exact one.", "wide", "a-usage")


def credit_card(now, ags):
    money = sorted(c for a in ags for c in a["spent"])
    month = sum(v for t, v in money if f"{t:%Y-%m}" == f"{now:%Y-%m}")
    stuck = [a for a in ags if a["note"].startswith("Out of API credits")]
    need = sum(sum(v for _, v in a["spent"][-10:]) / len(a["spent"][-10:]) * a["month"] for a in ags if a["ai"] and a["spent"] and a["state"] in ("live", "failing", "running"))
    by = {}
    for t, v in money:
        by[f"{t:%Y-%m}"] = by.get(f"{t:%Y-%m}", 0) + v
    warn = ""
    if stuck:
        warn = (f'<div class="agw"><b>API credits have run out.</b> {len(stuck)} AI agents are scheduled but fail every time: {", ".join(P.esc(a["name"]) for a in stuck)}. '
                f'Failed runs cost nothing. Turned back on, they would cost about <b>${need:.0f} a month</b>.</div>')
    elif month >= 21:
        warn = f'<div class="agw"><b>Close to the ${CAP:.0f} monthly cap.</b> ${month:.2f} spent so far. Every AI agent stops at the cap.</div>'
    rows = "".join(f'<div class="agmth"><span>{datetime.strptime(m, "%Y-%m"):%b %Y}</span><b>${v:.2f}</b></div>' for m, v in sorted(by.items())[-4:])
    return P.card("AI agent costs", warn + f'<div class="kgrid"><div class="k"><div class="kl">This month</div><div class="kv">${month:.2f}</div><div class="ks">stops at ${CAP:.0f}</div></div>'
                  f'<div class="k"><div class="kl">Average AI run</div><div class="kv">{usd(sum(v for _, v in money[-40:]) / max(len(money[-40:]), 1))}</div><div class="ks">last {len(money[-40:])} runs</div></div>'
                  f'<div class="k"><div class="kl">All time</div><div class="kv">${sum(v for _, v in money):.2f}</div><div class="ks">{len(money)} AI runs</div></div></div>{rows}'
                  f'<div class="agb"><a class="agbtn" href="{BILLING}">Add API credits ↗</a></div><div class="fine">API credits pay for the AI agents. They are separate from your Claude plan.</div>',
                  "Costs are estimates each agent logs from the words it read and wrote and its web searches. Claude Console has the exact balance.", "wide", "a-cost")


def build(panels):
    global P
    P = panels
    now = datetime.now(UTC)
    mac, use, C, team, tcss = is_mac(), None, None, "", ""
    if mac:
        try:                   # the Claude app's agents: private, so this file is never on the public phone page
            import claudeagents as C
            C.discover(P, __import__(__name__))
        except ImportError:
            C = None
    ags, cl = board(now), []
    public = list(ags)
    if mac:
        try:
            use = plan_usage(now)
        except Exception as e:
            print("agents: usage", type(e).__name__, str(e)[:120])
            use = {"events": [], "tasks": {}, "read": None}
        try:
            data = C and C.load(P, __import__(__name__), now)
            if data and data["team"]:
                team, tcss, cl = C.section(P, __import__(__name__), data, now), C.CSS, C.counts(data)
        except Exception as e:
            print("agents: Claude app", type(e).__name__, str(e)[:120])
        ags += ([] if cl else mac_board(now, use)) + backup_row(now) + private_board(now)
    n = lambda *s: sum(a["state"] in s for a in ags) + sum(x in s for x in cl)
    top = (f'<div class="kgrid"><div class="k"><div class="kl">Live</div><div class="kv" style="color:#4ade80">{n("live", "running")}</div><div class="ks">{n("running")} running this minute</div></div>'
           f'<div class="k"><div class="kl">Need attention</div><div class="kv" style="color:{"#f87171" if n("failing") else "#4ade80"}">{n("failing")}</div><div class="ks">failed or missed runs</div></div>'
           f'<div class="k"><div class="kl">Off</div><div class="kv">{n("off")}</div><div class="ks">switched off or run by hand</div></div></div>')
    lists = ""
    for title, st in (("Needs attention", ("failing",)), ("Can't tell right now", ("unknown",)), ("Live", ("running", "live")), ("Off", ("off",))):
        x = sorted((a for a in ags if a["state"] in st), key=lambda a: (a["state"] != "running", -(a["last"].timestamp() if a["last"] else 0)))
        if x:
            lists += f'<h3 class="agh">{title} · {len(x)}</h3>' + "".join(agent_row(a, now) for a in x)
    (P.OUT / "agents.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{P.BRIEF_CSS}{P.EXTRA_CSS}{P.LOOK_CSS}{CSS}{tcss}</style></head><body>
<header><div><div class="kicker">AGENTS</div><h1>Who's working for you</h1></div><div class="updated">Updated {now.astimezone(P.NY):%-I:%M %p} NY</div></header>
<div class="dash">{P.card("Right now", top, "", "wide", "a-now")}{team}{usage_card(now, use)}{credit_card(now, public)}
{P.card("Every agent", lists + '<div class="fine">Tap an agent for its next run and full costs. GitHub often starts agents a few hours late.</div>', "Live = its last run worked and another is scheduled. Off = no schedule; it only runs if you start it.", "wide", "a-list")}</div>
</body></html>""")


CSS = """
.dash { grid-template-columns: minmax(0, 1fr); } .dash > .card { min-width: 0; }
.ag { border-bottom: 1px solid rgba(255,255,255,.09); } .ag summary { list-style: none; cursor: pointer; display: grid; grid-template-columns: 10px minmax(0, 1fr) 84px 92px; gap: 9px; align-items: center; padding: 9px 2px; font-size: 13px; }
.ag summary::-webkit-details-marker { display: none; } .ag summary:hover, .ag summary:focus-visible { background: rgba(255,255,255,.05); } .ag summary > i { width: 10px; height: 10px; border-radius: 50%; }
.ag small { display: block; font-size: 11px; color: rgba(255,255,255,.68); overflow: hidden; text-overflow: ellipsis; } .agn { min-width: 0; } .agt { text-align: right; font-variant-numeric: tabular-nums; } .agt b { font-size: 12.5px; }
.agm { font-size: 12.5px; padding: 2px 4px 12px 21px; display: grid; gap: 6px; } .agk { display: flex; flex-wrap: wrap; gap: 4px 16px; color: rgba(255,255,255,.72); } .agk b { color: #fff; } .aglink { color: #f9b862; font-weight: 650; text-decoration: none; }
.agh { font-size: 12px; margin: 14px 0 2px; color: rgba(255,255,255,.8); } .agw { font-size: 13px; padding: 10px 12px; border-radius: 12px; border: 1px solid rgba(248,113,113,.5); background: rgba(248,113,113,.13); margin-bottom: 10px; }
.agb { margin: 12px 0 4px; } .agbtn { display: inline-block; background: #f9b862; color: #1b130b; font-weight: 700; font-size: 13px; padding: 9px 15px; border-radius: 999px; text-decoration: none; }
.agmth { display: flex; justify-content: space-between; font-size: 12.5px; padding: 5px 2px; border-bottom: 1px solid rgba(255,255,255,.07); } .kgrid + .agmth { margin-top: 8px; }
.ub { margin-bottom: 14px; } .ubh { display: flex; gap: 9px; align-items: baseline; font-size: 13px; } .ubh span { font-size: 11.5px; font-weight: 650; } .ubh em { margin-left: auto; font: 650 19px -apple-system, sans-serif; }
.ubt { position: relative; height: 11px; border-radius: 9px; background: rgba(255,255,255,.13); margin: 5px 0; overflow: hidden; } .ubt b { display: block; height: 100%; border-radius: 9px; } .ubt i { position: absolute; top: 0; bottom: 0; width: 2px; background: rgba(255,255,255,.55); }
.ub small, .ubd small { font-size: 11.5px; color: rgba(255,255,255,.7); } .ubd { display: flex; justify-content: space-between; font-size: 12.5px; }
.ud { display: grid; grid-template-columns: repeat(7, 1fr); gap: 7px; margin-top: 4px; text-align: center; } .ud em { font-style: normal; font-size: 11px; } .ud span { display: flex; align-items: flex-end; height: 64px; } .ud span b { display: block; width: 100%; border-radius: 5px 5px 0 0; background: rgba(120,170,255,.75); } .ud small { font-size: 10.5px; color: rgba(255,255,255,.7); }
@media (max-width: 560px) { .ag summary { grid-template-columns: 10px minmax(0, 1fr) 70px 66px; gap: 7px; } }
"""
