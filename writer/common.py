import html, json, re, urllib.request
from pathlib import Path
import feedparser

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "feeds.json").read_text())
UA = {"User-Agent": "Mozilla/5.0"}

def clean(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t or ""))
    return re.sub(r"\s+", " ", t).strip()

def get(url, timeout=25, headers=None):
    return urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=timeout).read()

def blocked(item):
    link = (item.get("url") or "").lower()
    src = (item.get("source") or "").strip().lower()
    if any(d in link for d in CFG["blocked_domains"]): return True
    names = [s.lower() for s in CFG["blocked_source_names"] + CFG.get("pending_owner_ok_source_names", [])]
    # substring match so "The Times of India", "ET Government", "The Hindu BusinessLine" all hit
    if any(n in src for n in names if len(n) > 4) or src in names: return True
    if src.startswith("et ") or " et " in src: return True  # Economic Times group (ET Government, ET Auto, ...)
    return False

def split_gn_title(title):
    # Google News titles end with " - Outlet"
    m = re.match(r"^(.*) - ([^-]{2,60})$", title)
    return (m.group(1), m.group(2)) if m else (title, "")

def gn_url(kind):
    base = "https://news.google.com/rss/" + kind
    return base + ("&" if "?" in kind else "?") + "hl=en-IN&gl=IN&ceid=IN:en"

def fetch_feed(spec, per_feed=8):
    out = []
    if "pib" in spec:
        h = get(spec["pib"], headers={"Cookie": "lang=1", "Accept-Language": "en-IN"}).decode("utf-8", "ignore")
        seen = set()
        for u, prid, t in re.findall(r'href=["\']([^"\']*PressRelease[^"\']*PRID=(\d+))["\'][^>]*>(.*?)</a>', h, re.S | re.I):
            t = clean(t)
            if prid in seen or len(t) < 15: continue
            seen.add(prid)
            out.append({"headline": t, "snippet": "", "url": "https://pib.gov.in/PressReleasePage.aspx?PRID=" + prid, "source": "PIB"})
        return out[:per_feed]
    url = spec.get("url") or gn_url(spec["gn"])
    d = feedparser.parse(get(url))
    for e in d.entries[:per_feed * 2]:
        title, src = clean(e.get("title")), ""
        if "gn" in spec:
            title, src = split_gn_title(title)
            src = clean((e.get("source") or {}).get("title") or src)
        else:
            src = clean(d.feed.get("title", ""))[:40]
        snip = clean(e.get("summary"))[:400]
        if "gn" in spec: snip = ""   # GN summary only repeats the headline and outlet
        out.append({"headline": title, "snippet": snip, "url": e.get("link"), "source": src, "label": spec.get("label"), "translate": spec.get("translate"), "published": e.get("published")})
    return out[:per_feed]

JUNK = re.compile(r"wordle|horoscope|rashifal|panchang today|live updates|live blog|sale|deal|discount|coupon|box office collection|nyt connections|quordle|gold rate today|stock market today|sensex today|\bgmail\b.*(?:alert)", re.I)

def candidates(topic, per_feed=8):
    cfg = CFG["topics"][topic]
    items = []
    for spec in cfg["feeds"]:
        try: items += fetch_feed(spec, per_feed)
        except Exception as ex: print(f"[warn] {topic}: {spec} -> {ex}")
    return [i for i in items if i["headline"] and not blocked(i) and not JUNK.search(i["headline"])]
