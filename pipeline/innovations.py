"""Discover Innovations (owner, 18 Dec 2026): one combined list of real new inventions, discoveries, breakthroughs,
product launches and developments with practical or investment potential, in business, tech, science and health.

Three lists, each Top 20: This Week (rebuilt every Monday), This Month (rebuilt on the 1st, last 30 days) and
This Year (rolling 12 months, rebuilt on the 1st). Between rebuilds the last list is kept (state/innovations.json),
so a failed Monday or 1st is caught up by the next daily run.

Sources: Google News RSS limited to reputable outlets, journals and official newsrooms; SearXNG news search when
SEARXNG_URL is set (it is a private server, so the hosted daily run uses Google News only); OpenAlex for
peer-reviewed papers in top journals. The AI judges every candidate once (cached): only real new developments pass;
negative news, scandals, politics, opinion, gossip and stories with nothing new are dropped. An editor pass then
merges the same story from several sources into one item and ranks by significance and credibility.
"""
from __future__ import annotations

from datetime import timedelta
from urllib.parse import quote, urlparse

import feedparser

from . import common

STATE = common.STATE / "innovations.json"
GNEWS = "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q="
N = 20
FIELDS = ["Business", "Tech", "Science", "Health"]

# reputable outlets, journals, science news services and official newsrooms (domain -> name, credibility 0-1)
SOURCES = {
    "reuters.com": ("Reuters", 1.0), "apnews.com": ("AP", 1.0), "bbc.com": ("BBC News", .95), "bbc.co.uk": ("BBC News", .95),
    "nature.com": ("Nature", 1.0), "science.org": ("Science", 1.0), "cell.com": ("Cell", 1.0), "nejm.org": ("NEJM", 1.0),
    "thelancet.com": ("The Lancet", 1.0), "nih.gov": ("NIH", 1.0), "fda.gov": ("FDA", 1.0), "nasa.gov": ("NASA", 1.0),
    "mit.edu": ("MIT", .95), "stanford.edu": ("Stanford", .95), "harvard.edu": ("Harvard", .95), "ox.ac.uk": ("Oxford", .95),
    "cam.ac.uk": ("Cambridge", .95), "caltech.edu": ("Caltech", .95), "berkeley.edu": ("UC Berkeley", .95),
    "eurekalert.org": ("EurekAlert", .85), "sciencedaily.com": ("ScienceDaily", .8), "phys.org": ("Phys.org", .8),
    "medicalxpress.com": ("Medical Xpress", .8), "newscientist.com": ("New Scientist", .9), "scientificamerican.com": ("Scientific American", .9),
    "technologyreview.com": ("MIT Technology Review", .9), "statnews.com": ("STAT", .9), "cnbc.com": ("CNBC", .85),
    "ft.com": ("Financial Times", .95), "wsj.com": ("WSJ", .95), "bloomberg.com": ("Bloomberg", .95), "theguardian.com": ("The Guardian", .85),
    "nytimes.com": ("The New York Times", .9), "arstechnica.com": ("Ars Technica", .85), "theverge.com": ("The Verge", .8),
    "techcrunch.com": ("TechCrunch", .8), "wired.com": ("Wired", .8), "ieee.org": ("IEEE Spectrum", .9), "fiercebiotech.com": ("Fierce Biotech", .8),
    "businesswire.com": ("Business Wire (company release)", .7), "prnewswire.com": ("PR Newswire (company release)", .65),
    "blog.google": ("Google (official)", .8), "openai.com": ("OpenAI (official)", .8), "nvidia.com": ("NVIDIA (official)", .8),
    "apple.com": ("Apple (official)", .8), "microsoft.com": ("Microsoft (official)", .8),
}
SITE_GROUPS = [
    "site:reuters.com OR site:apnews.com OR site:bbc.com OR site:cnbc.com OR site:ft.com OR site:bloomberg.com",
    "site:nature.com OR site:science.org OR site:newscientist.com OR site:scientificamerican.com OR site:sciencedaily.com OR site:phys.org OR site:eurekalert.org",
    "site:technologyreview.com OR site:arstechnica.com OR site:theverge.com OR site:techcrunch.com OR site:wired.com OR site:spectrum.ieee.org",
    "site:statnews.com OR site:nih.gov OR site:fda.gov OR site:medicalxpress.com OR site:fiercebiotech.com OR site:nejm.org",
]
QUERIES = {
    "Tech": "(breakthrough OR unveils OR launches OR invented OR \"new chip\" OR prototype OR \"first ever\")",
    "Science": "(discovery OR discovered OR breakthrough OR \"scientists develop\" OR \"researchers develop\" OR \"new material\")",
    "Health": "(\"FDA approves\" OR \"new treatment\" OR \"new drug\" OR vaccine OR \"clinical trial results\" OR \"gene therapy\")",
    "Business": "(\"new product\" OR launches OR unveils OR \"first commercial\" OR \"new technology\" OR startup)",
}
# OpenAlex: peer-reviewed papers in top journals (ISSN-L): Nature, Science, Cell, NEJM, Lancet, Nature Medicine,
# Nature Biotechnology, Nature Energy, Nature Materials, Nature Electronics, Science Advances
JOURNALS = "0028-0836|0036-8075|0092-8674|0028-4793|0140-6736|1078-8956|1087-0156|2058-7546|1476-1122|2520-1131|2375-2548"

SYSTEM = (
    "You curate 'Discover Innovations': real NEW inventions, discoveries, breakthroughs, product launches and "
    "developments with practical or investment potential, in business, technology, science or health. "
    "keep=true ONLY when the item reports a concrete new development (something invented, discovered, launched, "
    "approved, demonstrated or achieved). keep=false for: negative news, disasters, crime, scandals, lawsuits, "
    "controversy, gossip, politics or policy fights, layoffs, earnings or stock moves alone, opinion, analysis, "
    "explainers, reviews, lists, rumors, and anything with no new development. Judge only from the given text; never invent facts. "
    "summary: one plain-English sentence (max 30 words) a non-expert understands, saying what is new and why it matters. "
    "field: Business, Tech, Science or Health. significance 1-10: 10 = field-changing breakthrough with clear real-world "
    "use; 5 = solid new development; 1 = trivial. credibility 1-10: 10 = peer-reviewed or official announcement confirmed "
    "by major outlets; low for unverified claims or hype. tickers: S&P 500 tickers of companies directly involved or "
    "clearly affected (e.g. NVDA), [] if none -- only ones you are sure are S&P 500. story: 3-8 word name of the "
    "underlying development, the same for every article about it."
)
SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "keep": {"type": "boolean"}, "summary": {"type": "string"},
    "field": {"type": "string", "enum": FIELDS}, "significance": {"type": "integer"}, "credibility": {"type": "integer"},
    "tickers": {"type": "array", "items": {"type": "string"}}, "story": {"type": "string"}},
    "required": ["id", "keep", "summary", "field", "significance", "credibility", "tickers", "story"],
    "additionalProperties": False}}}, "required": ["items"], "additionalProperties": False}
EDIT_SYSTEM = (
    "You are the editor of a Top 20 list of new innovations and discoveries. Candidates are listed best-first by score. "
    "Pick up to 20 DISTINCT developments, most significant and credible first. Several candidates about the same "
    "development count as ONE: pick the best one and list the others in its 'same'. Never pick two items about the "
    "same development. Prefer a balanced mix of fields only when significance is similar."
)
EDIT_SCHEMA = {"type": "object", "properties": {"picks": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "same": {"type": "array", "items": {"type": "string"}}}, "required": ["id", "same"], "additionalProperties": False}}},
    "required": ["picks"], "additionalProperties": False}


def _source(url: str, href: str = "") -> tuple[str, float] | None:
    host = urlparse(href or url).netloc.lower()
    for dom, val in SOURCES.items():
        if host == dom or host.endswith("." + dom):
            return val
    return None


def _feed(url: str) -> list[dict]:
    try:
        parsed = feedparser.parse(common.get(url, as_json=False))
    except common.FetchError as exc:
        common.log(f"innovations feed failed: {exc}")
        return []
    out = []
    for e in parsed.entries:
        src = _source(e.get("link", ""), (e.get("source") or {}).get("href", ""))
        published = common.parse_time(e.get("published_parsed") or e.get("published"))
        title = common.strip_html(e.get("title", "")).rsplit(" - ", 1)[0]
        if src and published and title and e.get("link"):
            out.append({"title": title, "text": "", "url": e["link"], "source": src[0], "cred": src[1], "date": published})
    return out


def _searxng(base: str, query: str, time_range: str) -> list[dict]:
    try:
        j = common.get(base.rstrip("/") + "/search", params={"q": query, "categories": "news", "format": "json",
                                                             "time_range": time_range, "language": "en"}, tries=2)
    except common.FetchError as exc:
        common.log(f"innovations searxng failed: {exc}")
        return []
    out = []
    for r in j.get("results", []):
        src = _source(r.get("url", ""))
        published = common.parse_time(r.get("publishedDate"))
        if src and published and r.get("title"):
            out.append({"title": common.strip_html(r["title"]), "text": common.strip_html(r.get("content", ""))[:400],
                        "url": r["url"], "source": src[0], "cred": src[1], "date": published})
    return out


def _openalex(since, until) -> list[dict]:
    try:
        j = common.get("https://api.openalex.org/works", params={
            "filter": f"from_publication_date:{since},to_publication_date:{until},type:article,primary_location.source.issn:{JOURNALS}",
            "sort": "cited_by_count:desc", "per_page": 50, "mailto": "discover-bot@example.com"})
    except common.FetchError as exc:
        common.log(f"innovations openalex failed: {exc}")
        return []
    out = []
    for w in j.get("results", []):
        loc = w.get("primary_location") or {}
        inv = w.get("abstract_inverted_index") or {}
        words = sorted(((p, word) for word, ps in inv.items() for p in ps))
        published = common.parse_time(w.get("publication_date"))
        url = loc.get("landing_page_url") or w.get("doi") or w.get("id")
        if w.get("title") and published and url:
            out.append({"title": common.strip_html(w["title"]), "text": " ".join(x for _, x in words[:80]), "url": url,
                        "source": f"{(loc.get('source') or {}).get('display_name', 'Journal')} (peer-reviewed)", "cred": 1.0,
                        "date": published, "citations": w.get("cited_by_count", 0)})
    return out


def _collect(days: int, now) -> list[dict]:
    today = now.date()
    if days <= 7:
        slices = ["when:7d"]
    else:   # Google News returns at most 100 per search: one search per week (month) or per month (year)
        step = 7 if days <= 31 else 30
        slices = [f"after:{today - timedelta(days=k + step)} before:{today - timedelta(days=k)}" for k in range(0, days, step)]
    items = []
    for when in slices:
        for field, q in QUERIES.items():
            for sites in SITE_GROUPS:
                items += _feed(GNEWS + quote(f"({sites}) {q} {when}"))
    base = common.env("SEARXNG_URL")
    if base:
        rng = "week" if days <= 7 else "month" if days <= 31 else "year"
        for q in QUERIES.values():
            items += _searxng(base, q.replace("(", "").replace(")", ""), rng)
    items += _openalex(today - timedelta(days=days), today)
    cutoff = now - timedelta(days=days)
    seen, out = set(), []
    for i in sorted(items, key=lambda x: -x["cred"]):
        key = common.norm(i["title"])[:80]
        if i["date"] >= cutoff and key not in seen:
            seen.add(key)
            i["id"] = common.fingerprint(i["url"], i["title"])
            out.append(i)
    out = out[:800]   # most credible first; keeps AI cost bounded on the yearly rebuild
    common.log(f"innovations: {len(out)} candidates for {days} days ({len(items)} fetched, searxng={'on' if base else 'off'})")
    return out


def _judge(items: list[dict], ai) -> None:
    todo = [i for i in items if ("innov1:" + i["id"]) not in ai.cache]
    for k in range(0, len(todo), 25):
        batch = todo[k:k + 25]
        user = "\n".join(f"id={i['id']} | {i['source']} | {i['date'].date()} | {i['title']}" + (f" | {i['text'][:300]}" if i["text"] else "")
                         for i in batch)
        res = ai.json_call("innov-batch:" + common.fingerprint(*(i["id"] for i in batch)), SYSTEM, user, SCHEMA, max_tokens=6000)
        if not res:
            break   # AI unavailable / over budget: unjudged items are simply left out
        for r in res.get("items", []):
            ai.cache["innov1:" + r["id"]] = r
    for i in items:
        i["ai"] = ai.cache.get("innov1:" + i["id"])


def _score(i: dict, now, days: int) -> float:
    a = i["ai"]
    age = (now - i["date"]).total_seconds() / 86400
    return (0.55 * min(a["significance"], 10) / 10 + 0.30 * min(a["credibility"], 10) / 10 + 0.10 * i["cred"]
            + 0.05 * max(0.0, 1 - age / days))


def _build_list(days: int, label: str, ai, now) -> list[dict]:
    items = _collect(days, now)
    _judge(items, ai)
    kept = [i for i in items if i.get("ai") and i["ai"].get("keep") and i["ai"].get("field") in FIELDS]
    kept.sort(key=lambda i: _score(i, now, days), reverse=True)
    # same story from several sources = one item (story name or headline match), keeping the best-scored one
    groups: list[dict] = []
    for i in kept:
        g = next((g for g in groups if common.similarity(g["lead"]["ai"]["story"], i["ai"]["story"]) >= 0.6
                  or common.similarity(g["lead"]["title"], i["title"]) >= 0.6), None)
        if g:
            g["more"].append(i)
        else:
            groups.append({"lead": i, "more": []})
    pool = groups[:45]
    if len(pool) > N:
        user = "\n".join(f"id={g['lead']['id']} | {g['lead']['ai']['field']} | sig {g['lead']['ai']['significance']} cred "
                         f"{g['lead']['ai']['credibility']} | {g['lead']['ai']['story']} | {g['lead']['ai']['summary']}" for g in pool)
        res = ai.json_call(f"innov-edit:{label}:" + common.fingerprint(user), EDIT_SYSTEM, user, EDIT_SCHEMA, max_tokens=3000)
        if res:
            by = {g["lead"]["id"]: g for g in pool}
            picked, used = [], set()
            for p in res.get("picks", []):
                g = by.get(p["id"])
                if g and p["id"] not in used:
                    used |= {p["id"], *p.get("same", [])}
                    g["more"] += [by[s]["lead"] for s in p.get("same", []) if s in by and s != p["id"]]
                    picked.append(g)
            pool = picked
    out = []
    for g in pool[:N]:
        i, a = g["lead"], g["lead"]["ai"]
        links = [{"name": i["source"], "url": i["url"]}] + [{"name": m["source"], "url": m["url"]} for m in g["more"]
                                                             if m["source"] != i["source"]][:3]
        out.append({"id": i["id"], "headline": i["title"], "summary": a["summary"], "field": a["field"],
                    "date": common.iso(i["date"]), "source": i["source"], "url": i["url"], "links": links,
                    "tickers": sorted({t.upper().strip() for t in a.get("tickers", []) if t and len(t) <= 6})[:5],
                    "significance": a["significance"], "credibility": a["credibility"],
                    "score": round(_score(i, now, days), 3)})
    return out


def build(ai) -> dict:
    """Returns the three lists; rebuilds only the lists that are due (or empty)."""
    now = common.now_utc()
    kuwait = (now + timedelta(hours=3)).date()
    st = common.load_json(STATE, {})
    due = {"week": str(kuwait - timedelta(days=kuwait.weekday())),     # the most recent Monday
           "month": kuwait.strftime("%Y-%m"), "year": kuwait.strftime("%Y-%m")}
    days = {"week": 7, "month": 30, "year": 365}
    if not (ai and ai.available):
        common.log("innovations: AI unavailable, keeping the last lists")
    for k in ("week", "month", "year"):
        cur = st.get(k) or {}
        if cur.get("built_for") == due[k] and cur.get("items"):
            continue
        if not (ai and ai.available):
            continue
        try:
            items = _build_list(days[k], k, ai, now)
        except Exception as exc:  # one list failing keeps its last version
            common.log(f"innovations {k} failed: {exc}")
            continue
        if len(items) >= 5 or not cur.get("items"):
            st[k] = {"built_for": due[k], "built_at": common.iso(now), "from": common.iso(now - timedelta(days=days[k])),
                     "items": items}
            common.log(f"innovations {k}: {len(items)} items")
    common.save_json(STATE, st)
    return {"name": "Discover Innovations", **{k: (st.get(k) or {}).get("items", []) for k in ("week", "month", "year")},
            "built": {k: {"at": (st.get(k) or {}).get("built_at"), "from": (st.get(k) or {}).get("from")} for k in ("week", "month", "year")}}
