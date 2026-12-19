"""
myos_news.py - writes the news stories for My OS (the Mac app and the phone app).

It reads free news feeds that carry a written summary for each story (CNBC, BBC, MarketWatch,
Cointelegraph), then Claude Haiku (the cheapest model, no web search) writes:
  - "Today in one paragraph": the day's big picture
  - for each section, the 3 stories that matter most: what happened, why it matters for your
    money, what could happen next
using ONLY the feed text, so nothing is made up. Saved to reports/myos/news.json, which
My OS reads (myos-web/panels.py and my-os/panels/build_panels.py).

About $0.003 a run, 3 runs a day (.github/workflows/myos-news.yml). The monthly AI cap in
research_tools.check_budget() is checked first.
"""
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MODEL = "claude-haiku-5-5"
PRICE_IN, PRICE_OUT = 0.10 / 1e6, 0.50 / 1e6      # dollars per token, Claude Haiku 5.5
OUT = os.path.join("reports", "myos", "news.json")
PER_FEED = 10                                       # newest stories read from each feed

SECTIONS = [  # (section, [(source, feed url)])
    ("World", [("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml")]),
    ("Economy & the Fed", [("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html")]),
    ("Stocks", [("CNBC", "https://www.cnbc.com/id/15839069/device/rss/rss.html"),
                ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories")]),
    ("Business", [("CNBC", "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
                  ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml")]),
    ("Crypto", [("Cointelegraph", "https://cointelegraph.com/rss")]),
    ("Tech & AI", [("CNBC", "https://www.cnbc.com/id/19854910/device/rss/rss.html")]),
]

PROMPT = """You write the news part of a personal daily dashboard for one reader: a retail trader
of Nasdaq and gold futures who also holds some crypto and watches the economy. Plain English,
short sentences, no hype, no investment advice (never tell the reader to buy or sell).

Below are today's news stories, each with an id, a source, a headline and the publisher's own
summary. Use ONLY these facts. Do not add numbers, names or events that are not in the text.
If a story's text is too thin to explain, pick another story.

Return ONLY a JSON object, no other text:
{{
  "overview": "3-4 sentences: the day's big picture across all sections, and what it means for markets",
  "sections": [
    {{"name": "<section name exactly as given>",
      "stories": [
        {{"id": <id>, "headline": "<short, clear headline, max 12 words>",
          "what": "<1-2 sentences: what happened>",
          "why": "<1 sentence: why it matters for your money or markets>",
          "next": "<1 sentence: what could happen next, or what to watch>",
          "mood": "up" | "down" | "neutral"}}
      ]}}
  ]
}}
Pick the 3 stories that matter most in every section (fewer only if a section has fewer good ones).
"mood" = is this good (up), bad (down) or neutral news for markets.

STORIES:
{stories}"""


def _ssl():
    """python.org Python on a Mac has no root certificates; use certifi or macOS's own file."""
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        if os.path.exists("/etc/ssl/cert.pem"):
            return ssl.create_default_context(cafile="/etc/ssl/cert.pem")
        return ssl.create_default_context()


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 MyOS-news/0.1"})
    with urllib.request.urlopen(req, timeout=15, context=_ssl()) as r:
        return r.read()


def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def gather():
    """{section: [story, ...]} newest first, with ids that are unique across sections."""
    out, n = {}, 0
    for name, feeds in SECTIONS:
        items, seen = [], set()
        for source, url in feeds:
            try:
                root = ET.fromstring(fetch(url))
            except Exception as e:
                print(f"  feed failed ({source} {name}): {e}")
                continue
            for it in list(root.iter("item"))[:PER_FEED]:
                title, desc = clean(it.findtext("title")), clean(it.findtext("description"))
                if not title or len(desc) < 40 or title.lower()[:50] in seen:
                    continue
                seen.add(title.lower()[:50])
                try:
                    when = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).isoformat()
                except Exception:
                    when = None
                items.append({"title": title, "desc": desc[:400], "source": source,
                              "link": (it.findtext("link") or "").strip(), "when": when})
        items.sort(key=lambda i: i["when"] or "", reverse=True)
        for i in items:
            n += 1
            i["id"] = n
        out[name] = items
    return out


def main():
    from research_tools import check_budget, log_cost
    stories = gather()
    if sum(len(v) for v in stories.values()) < 6:
        print("Too few stories came in from the feeds; keeping the last news.json.")
        return
    check_budget("My OS news")
    text = "\n\n".join(
        f"## {name}\n" + "\n".join(f"[{s['id']}] ({s['source']}) {s['title']} — {s['desc']}" for s in items)
        for name, items in stories.items())
    import anthropic
    client = anthropic.Anthropic()
    resp = client.messages.create(model=MODEL, max_tokens=3000,
                                  messages=[{"role": "user", "content": PROMPT.format(stories=text)}])
    cost = log_cost("myos-news", resp.usage.input_tokens, resp.usage.output_tokens, 0, PRICE_IN, PRICE_OUT)
    raw = "".join(b.text for b in resp.content if b.type == "text")
    m = re.search(r"\{.*\}", raw, re.S)
    data = json.loads(m.group(0))
    by_id = {s["id"]: s for items in stories.values() for s in items}
    sections = []
    for sec in data.get("sections", []):
        keep = []
        for st in sec.get("stories", []):
            src = by_id.get(st.get("id"))
            if not src:
                continue                       # an id the feeds never had: drop it
            keep.append({"headline": st.get("headline") or src["title"], "what": st.get("what", ""),
                         "why": st.get("why", ""), "next": st.get("next", ""),
                         "mood": st.get("mood", "neutral"), "source": src["source"],
                         "link": src["link"], "when": src["when"], "original": src["title"]})
        if keep:
            sections.append({"name": sec.get("name", ""), "stories": keep})
    result = {"written_utc": datetime.now(timezone.utc).isoformat(timespec="minutes"),
              "model": MODEL, "overview": data.get("overview", ""), "sections": sections}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(result, f, indent=1)
    print(f"My OS news: {sum(len(s['stories']) for s in sections)} stories in {len(sections)} sections, "
          f"${cost:.4f}")


if __name__ == "__main__":
    main()
