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
.bg::after { content: ""; position: absolute; inset: 0; background: linear-gradient(rgba(0,0,0,.25), rgba(0,0,0,.45)); }
.top { position: fixed; left: 0; right: 0; top: 0; z-index: 3; padding: calc(env(safe-area-inset-top) + 8px) 18px 8px;
  display: flex; justify-content: space-between; align-items: baseline; }
.brand { font: 700 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif; letter-spacing: .18em; color: #f9b862; }
.clock { font: 400 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif; color: rgba(255,255,255,.75); font-variant-numeric: tabular-nums; }
.glass { position: fixed; z-index: 2; left: 10px; right: 10px; top: calc(env(safe-area-inset-top) + 38px); bottom: 0;
  border-radius: 22px 22px 0 0; overflow: hidden; border: 1px solid rgba(255,255,255,.16); border-bottom: 0;
  background: rgba(20,16,12,.38); -webkit-backdrop-filter: blur(22px) saturate(1.2); backdrop-filter: blur(22px) saturate(1.2); }
iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; background: transparent; display: none; }
iframe.on { display: block; }
nav { position: fixed; z-index: 4; left: 50%; transform: translateX(-50%); bottom: calc(env(safe-area-inset-bottom) + 14px);
  display: flex; gap: 4px; padding: 5px; border-radius: 999px; border: 1px solid rgba(255,255,255,.18);
  background: rgba(20,16,12,.55); -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); }
nav button { all: unset; cursor: pointer; padding: 9px 16px; border-radius: 999px; font: 600 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif;
  color: rgba(255,255,255,.7); white-space: nowrap; }
nav button.on { background: rgba(249,184,98,.95); color: #1b130b; }
nav a { padding: 9px 14px; border-radius: 999px; font: 600 13px -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif; color: rgba(255,255,255,.7); text-decoration: none; white-space: nowrap; }
</style></head><body>
<div class="bg"></div>
<div class="top"><span class="brand">MY OS</span><span class="clock" id="clock"></span></div>
<div class="glass">
  <iframe id="brief" src="brief.html?v=__V__" class="on" title="Daily brief"></iframe>
  <iframe id="trading" src="trading.html?v=__V__" title="Trading"></iframe>
  <iframe id="links" src="links.html?v=__V__" title="Links"></iframe>
</div>
<nav>
  <button data-p="brief" class="on">Brief</button>
  <button data-p="trading">Trading</button>
  <button data-p="links">Links</button>
</nav>
<script>
const tabs = document.querySelectorAll('nav button');
function show(p) {
  tabs.forEach(b => b.classList.toggle('on', b.dataset.p === p));
  document.querySelectorAll('iframe').forEach(f => f.classList.toggle('on', f.id === p));
  try { localStorage.setItem('myos-tab', p); } catch (e) {}
}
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
</script></body></html>"""

# The Links tab: shortcuts to everything used day to day. No account ids, keys or webhook URLs (public site).
REPO_URL = "https://github.com/jayryd7-gif/ai-trading-agent"
LINKS = [
    ("Trading", [
        ("📓", "Trading Journal", "Nasdaq + gold", f"{REPO_URL}/blob/main/AUTOMATED-TRADING-JOURNAL.md"),
        ("📈", "TradingView chart", "MAMBA scripts", "https://www.tradingview.com/chart/RNccOxP2/"),
        ("🔔", "TradingView alerts", "check they're on", "https://www.tradingview.com/chart/RNccOxP2/#alerts"),
        ("🔁", "TradersPost", "paper accounts + fills", "https://app.traderspost.io/app/dashboard"),
        ("🏦", "Tradeify", "prop account", "https://tradeify.co/"),
        ("📅", "Economic calendar", "Forex Factory", "https://www.forexfactory.com/calendar"),
        ("🥇", "Gold chart", "MGC 5-minute", "https://www.tradingview.com/chart/?symbol=COMEX_MINI%3AMGC1%21&interval=5"),
        ("📊", "Main dashboard", "all agents", f"{REPO_URL}/blob/main/DASHBOARD.md"),
    ]),
    ("Claude + code", [
        ("✳️", "Claude", "chat", "https://claude.ai/new"),
        ("💻", "Claude Code", "on the web", "https://claude.ai/code"),
        ("⚙️", "GitHub Actions", "is everything running?", f"{REPO_URL}/actions"),
        ("🗂️", "My GitHub", "all repos", "https://github.com/jayryd7-gif?tab=repositories"),
        ("🟣", "Obsidian", "notes vault", "obsidian://open?vault=Obsidian%20Vault"),
    ]),
    ("Business", [
        ("▶️", "YouTube Studio", "channels + views", "https://studio.youtube.com/"),
        ("📚", "Amazon KDP", "books", "https://kdp.amazon.com/en_US/bookshelf"),
        ("🧾", "Seller Central", "cancel the subscription!", "https://sellercentral.amazon.com/"),
        ("🛍️", "Etsy shop", "shop manager", "https://www.etsy.com/your/shops/me/dashboard"),
    ]),
]

LINKS_CSS = """
* { box-sizing: border-box; }
body { margin: 0; padding: 14px 12px calc(96px + env(safe-area-inset-bottom)); color: #f3efe7;
       font: 13px/1.35 -apple-system, BlinkMacSystemFont, sans-serif; background: transparent; }
h1 { margin: 2px 4px 2px; font: 400 22px/1.1 Georgia, serif; color: #fff; }
.kicker { margin: 0 4px; font-size: 10px; font-weight: 800; letter-spacing: .16em; color: #f9b862; }
h2 { margin: 18px 4px 8px; font-size: 11px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
     color: rgba(255,255,255,.6); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; }
a { display: flex; gap: 10px; align-items: center; padding: 12px; border-radius: 14px; text-decoration: none;
    color: #fff; background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.14); }
a:active { background: rgba(249,184,98,.3); }
.i { font-size: 22px; width: 28px; text-align: center; }
.t { font-weight: 650; font-size: 13.5px; }
.s { font-size: 11px; color: rgba(255,255,255,.6); }
@media (max-width: 360px) { .grid { grid-template-columns: 1fr; } }
"""


def build_links():
    secs = "".join(
        f'<h2>{P.esc(name)}</h2><div class="grid">' + "".join(
            f'<a href="{P.esc(url)}"><span class="i">{icon}</span><span><div class="t">{P.esc(title)}</div>'
            f'<div class="s">{P.esc(sub)}</div></span></a>' for icon, title, sub, url in items) + "</div>"
        for name, items in LINKS)
    (OUT / "links.html").write_text(
        '<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, '
        f'initial-scale=1"><base target="_blank"><style>{LINKS_CSS}</style></head><body>'
        f'<div class="kicker">SHORTCUTS</div><h1>Everything in one tap</h1>{secs}</body></html>')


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


def main():
    P.OUT.mkdir(parents=True, exist_ok=True)
    P.build_brief()
    P.build_trading()
    phone("brief.html")
    phone("trading.html")
    build_links()
    shutil.copytree(HERE / "assets", OUT / "assets", dirs_exist_ok=True)
    v = datetime.now(ZoneInfo("America/New_York")).strftime("%Y%m%d%H%M")
    (OUT / "index.html").write_text(APP.replace("__V__", v))
    (OUT / "manifest.json").write_text(MANIFEST)
    (OUT / "version.json").write_text('{"v": "%s"}' % v)
    (OUT / ".nojekyll").write_text("")
    print(f"My OS web: built {OUT}")


if __name__ == "__main__":
    main()
