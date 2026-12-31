#!/usr/bin/env python3
"""
build_web.py - the phone version of My OS: the same Daily Brief and Nasdaq trading pages as the
Mac app (my-os), inside a home-screen web app with the painting behind frosted-glass panels.

    python3 myos-web/build_web.py [out_dir]      (default: myos-web/site)

GitHub Actions (.github/workflows/myos-web.yml) runs it every 30 minutes and publishes the result
with GitHub Pages: https://jayryd7-gif.github.io/ai-trading-agent/
Free feeds only (Yahoo, Google News RSS, Forex Factory), no AI calls, no keys.
"""
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "site"
OUT.mkdir(parents=True, exist_ok=True)
os.environ["MYOS_OUT"] = str(OUT)
os.environ.setdefault("MYOS_REPO", str(HERE.parent))
sys.path.insert(0, str(HERE))
import panels as P  # noqa: E402

# Phone tweaks added to both pages (the Mac panes are wide; a phone is ~390 px).
PHONE_CSS = """
html { -webkit-text-size-adjust: 100%; }
body { padding: 10px 10px calc(96px + env(safe-area-inset-bottom)); }
header { margin: 2px 2px 10px; flex-wrap: wrap; gap: 2px 10px; }
.updated { width: 100%; }
h1 { font-size: 22px; }
@media (max-width: 560px) {
  .cols { columns: 1; }
  .ev { grid-template-columns: 92px 1fr; }
  .ev .evnum { grid-column: 2; }
  .kpis { grid-template-columns: repeat(2, 1fr); }
  .kval { font-size: 18px; }
  table { font-size: 12px; }
  td, th { padding: 6px 4px; }
}
"""

APP = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="My OS">
<meta name="theme-color" content="#120e0a">
<link rel="apple-touch-icon" href="assets/icon-180.png">
<link rel="icon" href="assets/icon-192.png">
<link rel="manifest" href="manifest.json">
<title>My OS</title>
<style>
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; background: #120e0a; color: #f3efe7;
  font: 14px/1.4 -apple-system, BlinkMacSystemFont, sans-serif; overflow: hidden; }
.bg { position: fixed; inset: 0; background: url(assets/background.jpg) center / cover no-repeat; }
.bg::after { content: ""; position: absolute; inset: 0; background: linear-gradient(rgba(0,0,0,.10), rgba(0,0,0,.28)); }
.top { position: fixed; left: 0; right: 0; top: 0; z-index: 3; padding: calc(env(safe-area-inset-top) + 8px) 18px 8px;
  display: flex; justify-content: space-between; align-items: baseline; }
.brand { font: 700 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif; letter-spacing: .18em; color: #f9b862; }
.clock { font: 400 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif; color: rgba(255,255,255,.75); font-variant-numeric: tabular-nums; }
.glass { position: fixed; z-index: 2; left: 10px; right: 10px; top: calc(env(safe-area-inset-top) + 38px); bottom: 0;
  border-radius: 22px 22px 0 0; overflow: hidden; background: transparent; }  /* gel: each box is its own glass */
iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: transparent; display: none; }
iframe.on { display: block; }
nav { position: fixed; z-index: 4; left: 50%; transform: translateX(-50%); bottom: calc(env(safe-area-inset-bottom) + 14px);
  display: flex; gap: 2px; padding: 5px; max-width: calc(100vw - 20px); overflow-x: auto; scrollbar-width: none; border-radius: 999px; border: 1px solid rgba(255,255,255,.18);
  background: rgba(20,16,12,.55); -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); }
nav button { all: unset; cursor: pointer; padding: 9px 9px; border-radius: 999px; font: 600 12.5px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif;
  color: rgba(255,255,255,.7); white-space: nowrap; }
nav button.on { background: rgba(249,184,98,.95); color: #1b130b; }
.find { all: unset; cursor: pointer; padding: 4px 12px; border-radius: 999px; font: 600 12px -apple-system, BlinkMacSystemFont, sans-serif;
  color: #fff; background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.2); }
.find.on { background: rgba(249,184,98,.95); color: #1b130b; }
nav a { padding: 9px 14px; border-radius: 999px; font: 600 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif; color: rgba(255,255,255,.7); text-decoration: none; white-space: nowrap; }
</style></head><body>
<div class="bg"></div>
<div class="top"><span class="brand">MY OS</span><button class="find" id="findbtn" aria-label="Search">⌕ Search</button><span class="clock" id="clock"></span></div>
<div class="glass">
  <iframe id="brief" src="brief.html?v=__V__" class="on" title="Daily brief"></iframe>
  <iframe id="daily" src="daily.html?v=__V__" title="Daily"></iframe>
  <iframe id="crypto" src="crypto.html?v=__V__" title="Crypto"></iframe>
  <iframe id="metals" src="metals.html?v=__V__" title="Metals"></iframe>
  <iframe id="weather" src="weather.html?v=__V__" title="Weather" allow="geolocation"></iframe>
  <iframe id="learn" src="learn.html?v=__V__" title="Learn"></iframe>
  <iframe id="world" src="world.html?v=__V__" title="World"></iframe>
  <iframe id="insights" src="insights.html?v=__V__" title="Insights"></iframe>
  <iframe id="earnings" src="earnings.html?v=__V__" title="Earnings"></iframe>
  <iframe id="journal" src="journal.html?v=__V__" title="Trade Journal"></iframe>
  <iframe id="agents" src="agents.html?v=__V__" title="Agents"></iframe>
  <iframe id="trading" src="trading.html?v=__V__" title="Trading"></iframe>
  <iframe id="business" src="business.html?v=__V__" title="Business"></iframe>
  <iframe id="links" src="links.html?v=__V__" title="Links"></iframe>
  <iframe id="search" src="search.html?v=__V__" title="Search"></iframe>
</div>
<nav>
  <button data-p="brief" class="on">Brief</button>
  <button data-p="daily">Daily</button>
  <button data-p="crypto">Crypto</button>
  <button data-p="metals">Metals</button>
  <button data-p="weather">Weather</button>
  <button data-p="learn">Learn</button>
  <button data-p="world">World</button>
  <button data-p="insights">Insights</button>
  <button data-p="earnings">Earnings</button>
  <button data-p="agents">Agents</button>
  <button data-p="trading">Trading</button>
  <button data-p="journal">Journal</button>
  <button data-p="business">Business</button>
  <button data-p="links">Links</button>
</nav>
<script>
const tabs = document.querySelectorAll('nav button');
function show(p) {
  tabs.forEach(b => b.classList.toggle('on', b.dataset.p === p));
  document.querySelectorAll('iframe').forEach(f => f.classList.toggle('on', f.id === p));
  document.getElementById('findbtn').classList.toggle('on', p === 'search');
  if (p === 'search') { try { const i = document.getElementById('search').contentDocument.getElementById('q'); i.focus(); } catch (e) {} return; }
  try { localStorage.setItem('myos-tab', p); } catch (e) {}
  try { myosWall(document.getElementById(p).contentWindow); } catch (e) {}
}
document.getElementById('findbtn').onclick = () => show('search');
// Search results jump here: open that page and scroll to the card (each page handles its own #id).
window.myosGo = (p, id) => {
  show(p);
  const f = document.getElementById(p);
  try { const w = f.contentWindow; if (w.location.hash === '#' + id) w.location.hash = ''; w.location.hash = id; }
  catch (e) { f.src = p + '.html?v=' + BUILD + '#' + id; }
};
tabs.forEach(b => b.onclick = () => show(b.dataset.p));
try { const t = localStorage.getItem('myos-tab'); if (t) show(t); } catch (e) {}
function tick() {
  document.getElementById('clock').textContent = new Date().toLocaleString('en-US',
    {timeZone: 'America/New_York', weekday: 'short', hour: 'numeric', minute: '2-digit'}) + ' NY';
}
tick(); setInterval(tick, 20000);
// Never stay on an old copy: whenever the app opens or comes back to the front, ask GitHub for the
// newest build number (no cache) and reload if this copy is older. GitHub rebuilds every 30 minutes.
const BUILD = '__V__';
function checkNew() {
  fetch('version.json?t=' + Date.now(), {cache: 'no-store'}).then(r => r.json()).then(d => {
    if (d.v && d.v !== BUILD) location.replace('./?v=' + d.v);
  }).catch(() => {});
}
checkNew();
document.addEventListener('visibilitychange', () => { if (!document.hidden) checkNew(); });
// A different painting every time the app opens (or comes back after a minute away): a shuffled deck,
// so every painting shows once before any repeats, reshuffled each round (never the same one twice in a row).
const WALLS = ['background.jpg'].concat(Array.from({length: 22}, (_, k) => 'bg-' + (k + 2) + '.jpg'));
// Each page draws the same painting behind its boxes, lined up with this one, so the boxes can blur it (gel glass).
let WALL = '';
window.myosWall = win => { try { if (!WALL || !win.setWall) return; const r = win.frameElement.getBoundingClientRect();
  if (r.width) win.setWall('assets/' + WALL, r.left, r.top, innerWidth, innerHeight, 'phone'); } catch (e) {} };
function wallAll() { document.querySelectorAll('iframe').forEach(f => { try { myosWall(f.contentWindow); } catch (e) {} }); }
addEventListener('resize', () => wallAll());
function nextWall() {
  let deck = [], last = '';
  try { deck = JSON.parse(localStorage.getItem('myos-walldeck') || '[]').filter(w => WALLS.includes(w)); last = localStorage.getItem('myos-walllast') || ''; } catch (e) {}
  if (!deck.length) {
    deck = WALLS.slice();
    for (let i = deck.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [deck[i], deck[j]] = [deck[j], deck[i]]; }
    if (deck[0] === last && deck.length > 1) deck.push(deck.shift());
  }
  const w = deck.shift();
  try { localStorage.setItem('myos-walldeck', JSON.stringify(deck)); localStorage.setItem('myos-walllast', w); } catch (e) {}
  const img = new Image(); img.onload = () => { document.querySelector('.bg').style.backgroundImage = 'url(assets/' + w + ')'; WALL = w; wallAll(); };
  img.src = 'assets/' + w;
}
nextWall();
let awayAt = 0;
document.addEventListener('visibilitychange', () => {
  if (document.hidden) awayAt = Date.now(); else if (awayAt && Date.now() - awayAt > 60000) nextWall();
});
</script></body></html>"""

MANIFEST = """{"name": "My OS", "short_name": "My OS", "start_url": "./", "scope": "./", "display": "standalone",
 "background_color": "#120e0a", "theme_color": "#120e0a",
 "icons": [{"src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
           {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png"}]}"""


def phone(page):
    """Phone CSS, links open outside the app, and the page itself stays transparent over the glass."""
    p = OUT / page
    s = p.read_text()
    s = s.replace("<head><meta charset=\"utf-8\">",
                  "<head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
                  "<base target=\"_blank\">", 1)
    s = s.replace("</style></head>", PHONE_CSS + "</style></head>", 1)
    p.write_text(s)


def phone_alerts():
    """Free phone pushes (ntfy, NTFY_TOPIC secret) for new paper trades, a close drawdown floor, signals with no
    paper record, big news near a trade window, and new war hotspots. Each alert is sent once; what was sent is
    kept in state/alerts.json on the live site so the next run knows."""
    sys.path.insert(0, str(HERE.parent / "agents"))
    from notify import send
    now = datetime.now(ZoneInfo("America/New_York"))
    today = now.strftime("%Y-%m-%d")
    prev = P.load_state("alerts", None)
    sent = set((prev or {}).get("sent", []))
    old_top = {n for n, _ in (prev or {}).get("war_top", [])}
    site = os.environ.get("MYOS_SITE_URL", "")
    out = []   # (key, title, message, priority, tags)
    for key, d in P.STATE.get("trading", {}).items():
        name = {"nasdaq": "Nasdaq", "gold": "Gold"}.get(key) or P.TRACKERS.get(key, {}).get("name", key)
        if key not in ("nasdaq", "gold"):   # trackers: only their trade results, no floor / news / signal alerts
            for day, net in d.get("paper", []):
                out.append((f"trade:{key}:{day}", f"{name} {P.money(net)}", f"{day}: {P.money(net)} on the TradingView tracker.", "low", "eyes"))
            continue
        for day, net in d.get("paper", []):
            out.append((f"trade:{key}:{day}", f"{name} paper trade {P.money(net)}", f"{day}: {P.money(net)} on the paper account.", "default", "chart_with_upwards_trend" if net >= 0 else "chart_with_downwards_trend"))
        if d.get("room", 9e9) < 750:
            out.append((f"floor:{key}:{today}", f"{name}: only {P.money(d['room'], False)} above the floor", "One more losing trade could end a Select 50K. Check the Trading page.", "high", "warning"))
        for day in d.get("amber", []):
            out.append((f"nopaper:{key}:{day}", f"{name} trade {day[5:]}: estimate in My OS", "From the MAMBA replay. The real paper fills come after the Mac fill check (then push in GitHub Desktop).", "default", "chart_with_upwards_trend"))
        for day in d.get("red", []):
            out.append((f"bad:{key}:{day}", f"{name} alert problem on {day[5:]}", "Script and paper trade don't match. Check TradersPost for an open position.", "urgent", "rotating_light"))
        for wday, start, t, title, impact in d.get("window_news", []):
            if wday == today and impact == "High":
                out.append((f"news:{key}:{wday}:{title}", f"{title} at {t} today", f"High-impact US news near your {name} window ({start} NY).", "high", "calendar"))
    for n, c in P.STATE.get("war_top", []):
        if c >= 5 and old_top and n not in old_top:
            out.append((f"war:{n}:{today}", f"New war hotspot: {n}", f"{c} conflict stories in the last 24 hours. Open My OS > World.", "default", "red_circle"))
    first = prev is None
    for key, title, msg, pri, tags in out:
        if key in sent:
            continue
        if not first and os.environ.get("GITHUB_ACTIONS"):
            send(title, msg, priority=pri, tags=tags, link=site or None)
            print("alert:", title)
        sent.add(key)
    P.save_state("alerts", {"sent": sorted(sent)[-400:], "war_top": P.STATE.get("war_top", []), "t": now.isoformat()})


def main():
    P.OUT.mkdir(parents=True, exist_ok=True)
    P.build_trading()
    P.build_crypto()
    P.build_metals()
    P.build_weather()
    P.build_learn()
    P.build_world()
    P.build_insights()
    try:
        P.build_earnings()
    except Exception as e:      # the rest of the app still updates if the earnings feeds are down
        print("earnings page", type(e).__name__, str(e)[:160])
        if not (OUT / "earnings.html").exists():
            (OUT / "earnings.html").write_text('<!DOCTYPE html><html><head><meta charset="utf-8"><style>' + P.BRIEF_CSS + '</style></head><body><section class="card"><h2>Earnings</h2>'
                                               '<div class="dim">The earnings feeds did not answer. This page tries again in 30 minutes.</div></section></body></html>')
    P.build_daily()
    P.build_brief()          # last, so "since you last looked" sees the other pages' numbers
    phone_alerts()
    phone("brief.html")
    phone("trading.html")
    phone("crypto.html")
    phone("metals.html")
    phone("weather.html")
    phone("learn.html")
    phone("world.html")
    phone("insights.html")
    phone("earnings.html")
    P.build_agents()
    phone("agents.html")
    P.build_journal()
    phone("journal.html")
    phone("daily.html")
    phone("business.html")
    P.build_links()
    phone("links.html")
    P.build_search()         # after every page: gives each card an id and writes search.html
    phone("search.html")
    shutil.copytree(HERE / "assets", OUT / "assets", dirs_exist_ok=True)
    v = datetime.now(ZoneInfo("America/New_York")).strftime("%Y%m%d%H%M")
    (OUT / "index.html").write_text(APP.replace("__V__", v))
    (OUT / "manifest.json").write_text(MANIFEST)
    (OUT / "version.json").write_text('{"v": "%s"}' % v)
    (OUT / ".nojekyll").write_text("")
    print(f"My OS web: built {OUT}")


if __name__ == "__main__":
    main()
