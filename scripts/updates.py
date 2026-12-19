"""Quarterly vendor-update pipeline for the newsletter "Project Management Software" (docs/quarterly-update.md).

Adapted from the monitoring-landscaping repo's monthly pipeline (scripts/updates.py there). Differences: editions are
quarters, tags are Segment + Type instead of Asset + Type, vendor email newsletters are paused, and there is no digest
email (the HubSpot draft is the output).

Ledger: data/updates.jsonl, one detected item per line (website article, LinkedIn post, or an item added by hand).
Statuses: new (not reviewed) | highlight | minor | skip | baseline (existed before tracking started).

  python3 scripts/updates.py window --quarter 2026-Q4      # research window of this run, stored in newsletters/runs.json
  python3 scripts/updates.py fetch --since 2026-10-01       # websites + LinkedIn -> ledger, data/fetch-report.json
  python3 scripts/updates.py manual                         # single-page release notes to read by hand (sources.yaml manual)
  python3 scripts/updates.py add --vendor notion --source manual --date 2026-12-16 --title "..." --url ...
  python3 scripts/updates.py list [--status new] [--quarter 2026-Q4]   # items to review (in that run's window)
  python3 scripts/updates.py review decisions.json          # {"<id>": {"status": "highlight", "summary": "...", ...}}
  python3 scripts/updates.py apply-specs --quarter 2026-Q4  # highlights -> vendor "recent updates" + sources + CHANGELOG
  python3 scripts/updates.py candidates --quarter 2026-Q4   # ranks and filters: 50-item shortlist for Johannes's review
                                                            # (newsletters/2026-Q4.candidates.json) and the rest as
                                                            # newsletters/2026-Q4.backup.md; closes the window
                                                            # (--preview: print only, window stays open)
  python3 scripts/updates.py picks --quarter 2026-Q4        # newsletters/2026-Q4.picks.json: suggested 12 of the 50
  python3 scripts/updates.py milestone --quarter 2026-Q4    # per vendor and channel: span checked so far (resume point)
  python3 scripts/updates.py resume --quarter 2026-Q4       # where the next session starts

--quarter is the edition key: the quarter COVERED (YYYY-Qn). The research run is on the first day of the next quarter
(2027-01-01 for 2026-Q4) and the issue goes out in that month ("Project Management Software: January 2027").
Continuous flow: each run covers everything since the previous run, with one day of overlap (the previous run's end is
the first day of the new window). The first edition starts on the first day of its quarter.

Review keys in decisions.json (docs/quarterly-update.md, step 4):
  "status": highlight | minor | skip; "summary": max. 20 words, English, our own words;
  "line": max. 10 words, our own words (back-up file); "user_facing": true | false, the hard filter: does the change or
    news affect customers and users directly? (not thought leadership, not internal operational shifts);
  "event_date": YYYY-MM-DD for webinars (only webinars on or after the issue date reach the shortlist);
  "type": software | service | company | webinar | case-study | others (chosen by what the update is about;
    "others" = events, articles, awards, hiring and anything else the content rules keep out of the newsletter:
    blog article only);
  "segments": 1-2 of the segment ids in data/segments.yaml (main one first), chosen by what the update is about;
  "headline": max. 8 words, no vendor name; "blurb": one or two sentences, max. 45 words, our own words
    (defaults to "summary"); "top": true = suggested for Highlights (up to 3);
  "impact": 3 = new product, major release or big market move; 2 = feature, integration, partnership; 1 = small.

Ranking (Johannes, 2026-12-19): hard filter (user_facing, a newsletter category, upcoming webinars), then a score of
0-100 (impact 50/30/0, official vendor source 15, suggested highlight 15, vendor not in the previous issue 10, last four
weeks of the window 10), then a shortlist of 50 by category quota: product (software, service) 25, company 15,
webinar 5, case study 5; max. 3 per vendor; a category with fewer items leaves its slots to the best of the rest.
"""
import argparse
import concurrent.futures
import datetime as dt
import difflib
import hashlib
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from urllib.parse import urljoin, urlparse

import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
LEDGER = ROOT / "data" / "updates.jsonl"
RUNS = ROOT / "newsletters" / "runs.json"
REPORT = ROOT / "data" / "fetch-report.json"
BLOG_POSTS = "https://api.hubapi.com/cms/v3/blogs/posts"
BLOG_GROUP = "366690064573"  # HubSpot blog "Bring your data to life" (EN), where each issue is published as an article
ISSUE_NAME = "Project Management Software"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
MAX_ARTICLES_PER_LISTING = 20
REVIEWED = ("highlight", "minor", "skip")
TYPES = ("software", "service", "company", "webinar", "case-study", "others")  # "Type" tag; others = blog only
REVIEW_KEYS = ("status", "summary", "line", "date", "event_date", "user_facing", "headline", "blurb", "top", "segments", "type", "impact")
SOURCES = ("web", "linkedin", "manual", "newsletter")
FORCE_BASELINE = False  # --baseline-undated: treat undated links as old (after changing a listing's source settings)

MONTHS = {m: i for i, m in enumerate(["", "january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"]) if m}
MONTHS.update({m[:3]: i for m, i in list(MONTHS.items())})
MONTHS.update({"januar": 1, "februar": 2, "märz": 3, "maerz": 3, "mai": 5, "juni": 6, "juli": 7, "oktober": 10, "dezember": 12, "sept": 9})


# ---------- ledger ----------

def load_ledger():
    if not LEDGER.exists():
        return []
    return [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]


def save_ledger(rows):
    rows.sort(key=lambda r: (r["vendor"], r["source"], r.get("date") or "", r["id"]))
    LEDGER.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def item_id(key):
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def vendors():
    register = yaml.safe_load((ROOT / "data" / "vendors.yaml").read_text(encoding="utf-8"))
    sources = yaml.safe_load((ROOT / "data" / "sources.yaml").read_text(encoding="utf-8"))
    return [dict(v, **(sources.get(v["slug"]) or {})) for v in register]


def segment_ids():
    return [s["id"] for s in yaml.safe_load((ROOT / "data" / "segments.yaml").read_text(encoding="utf-8"))["segments"]]


def name_map():
    return {v["slug"]: v["name"] for v in vendors()}


# ---------- fetching ----------

def get(url, render=False):
    if render:
        env = dict(os.environ, NODE_PATH="/opt/node-tools/node_modules")
        env.setdefault("CHROMIUM_PATH", "/opt/pw-browsers/chromium")
        out = subprocess.run(["node", str(ROOT / "scripts" / "render_page.cjs"), url], capture_output=True, text=True, timeout=90, env=env)
        if out.returncode:
            raise RuntimeError(out.stderr.strip()[:200])
        return 200, out.stdout
    r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "en,de;q=0.8"}, timeout=30)
    if r.status_code == 403:  # some bot filters (e.g. TWAICE) let curl through but not requests
        out = subprocess.run(["curl", "-sS", "-L", "-m", "30", "-A", UA, "-w", "\n%{http_code}", url], capture_output=True, text=True)
        body, _, code = out.stdout.rpartition("\n")
        if code == "200":
            return 200, body
    return r.status_code, r.text


def strip_chrome(page):
    page = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", page)
    return re.sub(r"(?is)<(nav|footer)\b.*?</\1>", " ", page)  # not <header>: article cards often use one for the title


def text_of(fragment):
    return html.unescape(" ".join(re.sub(r"(?s)<[^>]+>", " ", fragment).split()))


def parse_date(s):
    """First date found in s, as YYYY-MM-DD, or None."""
    if not s:
        return None
    s = s.strip()
    patterns = [
        (r"(20\d\d)-(\d\d)-(\d\d)", lambda m: (m[1], m[2], m[3])),
        (r"\b(\d{1,2})\.\s?(\d{1,2})\.\s?(20\d\d)\b", lambda m: (m[3], m[2], m[1])),
        (r"\b(\d{1,2})\.?\s+([A-Za-zä]{3,9})\.?,?\s+(20\d\d)\b", lambda m: (m[3], MONTHS.get(m[2].lower()), m[1])),
        (r"\b([A-Za-zä]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)\b", lambda m: (m[3], MONTHS.get(m[1].lower()), m[2])),
        (r"\b(\d{1,2})/(\d{1,2})/(\d\d)\b", lambda m: ("20" + m[3], m[1], m[2])),
    ]
    found = []
    for pat, fn in patterns:
        m = re.search(pat, s)
        if m:
            y, mo, d = fn(m)
            try:
                found.append((m.start(), dt.date(int(y), int(mo), int(d)).isoformat()))
            except (TypeError, ValueError):
                pass
    return min(found)[1] if found else None


def meta(page, *names):
    for n in names:
        m = re.search(rf'<meta[^>]+(?:property|name|itemprop)=["\']{re.escape(n)}["\'][^>]*content=["\']([^"\']*)', page, re.I) or re.search(
            rf'<meta[^>]+content=["\']([^"\']*)["\'][^>]*(?:property|name|itemprop)=["\']{re.escape(n)}["\']', page, re.I)
        if m and m[1].strip():
            return html.unescape(m[1].strip())
    return None


def article_info(url, render=False):
    try:
        status, page = get(url, render)
    except Exception:  # one slow or broken article must not stop the run
        status, page = 0, ""
    if status != 200:
        return {"title": None, "date": None, "excerpt": None}
    date = parse_date(meta(page, "article:published_time", "datePublished", "date", "publish-date", "pubdate", "DC.date"))
    if not date:
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', page)
        date = parse_date(m[1]) if m else None
    if not date:
        m = re.search(r'<time[^>]+datetime=["\']([^"\']+)', page)
        date = parse_date(m[1]) if m else None
    if not date:
        body = re.search(r"(?is)<(article|main)\b.*?</\1>", strip_chrome(page))
        date = parse_date(text_of(body[0])[:600]) if body else None
    title = meta(page, "og:title") or text_of((re.search(r"(?is)<title>(.*?)</title>", page) or [None, ""])[1])
    excerpt = meta(page, "og:description", "description")
    return {"title": title, "date": date, "excerpt": (excerpt or "")[:300] or None}


def listing_links(listing_url, page, pattern=None):
    host = urlparse(listing_url).netloc.removeprefix("www.")
    links = {}
    for href, inner in re.findall(r'(?is)<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', strip_chrome(page)):
        url = urljoin(listing_url, html.unescape(href)).split("?")[0]
        p = urlparse(url)
        slug = p.path.rstrip("/").rsplit("/", 1)[-1]
        if p.netloc.removeprefix("www.") != host or url.rstrip("/") == listing_url.rstrip("/"):
            continue
        if re.search(r"/(tag|tags|category|categories|page|author|search|feed)(/|$)", p.path) or re.search(r"\.(pdf|jpe?g|png|zip)$", p.path, re.I):
            continue
        label = text_of(inner)
        if pattern:
            if not re.search(pattern, p.path):
                continue
        elif slug.count("-") < 3 and len(label) < 20:
            continue
        if url not in links or len(label) > len(links[url]):
            links[url] = label
    return links


def fetch_listing(vendor, url, known, since, report):
    render = bool(vendor.get("render"))
    try:
        status, page = get(url, render)
    except Exception as e:  # network, TLS, browser
        report.append({"vendor": vendor["slug"], "source": "web", "url": url, "status": f"error: {e}"[:160], "found": 0, "new": 0})
        return []
    if status != 200:
        report.append({"vendor": vendor["slug"], "source": "web", "url": url, "status": f"http {status}", "found": 0, "new": 0})
        return []
    links = listing_links(url, page, vendor.get("article_pattern"))
    first_run = FORCE_BASELINE or not any(r["vendor"] == vendor["slug"] and r["source"] == "web" for r in known.values())
    todo = [(u, label) for u, label in links.items() if item_id(u) not in known][:MAX_ARTICLES_PER_LISTING]
    rows = []
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        infos = list(pool.map(lambda x: article_info(x[0], render), todo))
    for (u, label), info in zip(todo, infos):
        date = parse_date(label) or info["date"]
        fresh = (date and date >= since) or (not date and not first_run)
        rows.append({"id": item_id(u), "vendor": vendor["slug"], "source": "web", "date": date, "url": u,
                     "title": info["title"] or label[:150], "excerpt": info["excerpt"], "status": "new" if fresh else "baseline"})
    report.append({"vendor": vendor["slug"], "source": "web", "url": url, "status": "ok", "found": len(links),
                   "new": sum(r["status"] == "new" for r in rows)})
    return rows


def fetch_linkedin(vendor, known, since, report):
    url = f"https://www.linkedin.com/company/{vendor['linkedin']}/"
    status, page = 0, ""
    for attempt in range(3):
        try:
            status, page = get(url)
        except Exception as e:
            status, page = f"error: {e}"[:160], ""
        if status == 200:
            break
        time.sleep(15 * (attempt + 1))  # LinkedIn answers 999 when it rate-limits logged-out visitors
    if status != 200 or "main-feed-activity-card" not in page:
        report.append({"vendor": vendor["slug"], "source": "linkedin", "url": url,
                       "status": f"http {status}" if status != 200 else "no public posts", "found": 0, "new": 0})
        return []
    rows, dates = [], []
    cards = re.split(r"<article\b", page)[1:]
    for card in cards:
        urn = re.search(r'data-activity-urn="urn:li:activity:(\d+)"', card)
        if not urn:
            continue
        # LinkedIn activity ids carry their creation time in the top 41 bits (ms since epoch)
        date = dt.datetime.fromtimestamp((int(urn[1]) >> 22) / 1000, dt.timezone.utc).date().isoformat()
        dates.append(date)
        text = " ".join(text_of(t) for t in re.findall(r'(?s)<p[^>]*attributed-text-segment-list__content[^>]*>(.*?)</p>', card))
        actor = re.search(r'alt="View organization page for ([^"]+)"', card)
        iid = item_id("linkedin:" + urn[1])
        if iid in known or not text:
            continue
        rows.append({"id": iid, "vendor": vendor["slug"], "source": "linkedin", "date": date,
                     # built from the urn: the first /posts/ link inside a card belongs to the next card
                     "url": f"https://www.linkedin.com/feed/update/urn:li:activity:{urn[1]}/",
                     "title": text[:150], "excerpt": text[:300], "actor": html.unescape(actor[1]) if actor else None,
                     "status": "new" if date >= since else "baseline"})
    # oldest visible post: if it is newer than the start of the research, older posts in between were not visible
    report.append({"vendor": vendor["slug"], "source": "linkedin", "url": url, "status": "ok", "found": len(cards),
                   "new": sum(r["status"] == "new" for r in rows), "oldest": min(dates) if dates else None})
    return rows


def cmd_fetch(args):
    global FORCE_BASELINE
    FORCE_BASELINE = args.baseline_undated
    rows = load_ledger()
    known = {r["id"]: r for r in rows}
    today = dt.date.today().isoformat()
    only = set(args.vendors.split(",")) if args.vendors else None
    report, added = [], []
    for v in vendors():
        if only and v["slug"] not in only:
            continue
        for url in [] if args.no_web else v.get("news") or []:
            added += fetch_listing(v, url, known, args.since, report)
        if v.get("linkedin") and not args.no_linkedin:
            added += fetch_linkedin(v, known, args.since, report)
            time.sleep(4)
        if v.get("note") and not v.get("news") and not args.no_web:
            report.append({"vendor": v["slug"], "source": "web", "url": None, "status": "not tracked: " + v["note"], "found": 0, "new": 0})
        print(f"{v['slug']}: " + ", ".join(f"{r['source']} {r['status']} {r['new']} new" for r in report if r["vendor"] == v["slug"]), flush=True)
    for r in added:
        r["first_seen"] = today
        known[r["id"]] = r
    save_ledger(list(known.values()))
    if REPORT.exists():  # partial re-run: keep results of sources not checked this time
        checked = {(s["vendor"], s["source"]) for s in report}
        report = [s for s in json.loads(REPORT.read_text(encoding="utf-8"))["sources"] if (s["vendor"], s["source"]) not in checked] + report
    REPORT.write_text(json.dumps({"run": today, "since": args.since, "sources": report}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\n{sum(r['status'] == 'new' for r in added)} new items, {sum(r['status'] == 'baseline' for r in added)} baseline items added.")


def cmd_manual(args):
    """Single-page release notes (sources.yaml `manual`): read them by hand for the window and add items with `add`."""
    w = run_window(args.quarter, record=False) if args.quarter else None
    for v in vendors():
        for url in v.get("manual") or []:
            print(f"{v['slug']:26} {url}")
    if w:
        print(f"\nadd every update dated {w['from']} to {w['to']} with: python3 scripts/updates.py add --vendor <slug> "
              f"--source manual --date <YYYY-MM-DD> --title \"<headline>\" --url <page or anchor link>")


# ---------- review ----------

def cmd_add(args):
    rows = load_ledger()
    if args.vendor not in name_map():
        sys.exit(f"unknown vendor {args.vendor}")
    key = args.url if args.url and args.source != "manual" else f"{args.vendor}:{args.source}:{args.date}:{args.title}"
    if any(r["id"] == item_id(key) for r in rows):
        sys.exit("already in ledger")
    rows.append({"id": item_id(key), "vendor": args.vendor, "source": args.source, "date": args.date, "url": args.url,
                 "title": args.title, "excerpt": args.excerpt, "status": "new", "first_seen": dt.date.today().isoformat()})
    save_ledger(rows)
    print(item_id(key))


def cmd_list(args):
    w = run_window(args.quarter, record=False) if args.quarter else None
    for r in load_ledger():
        if r["status"] == args.status and (not w or in_window(r, w)):
            print(json.dumps({k: r.get(k) for k in ("id", "vendor", "source", "date", "title", "excerpt", "actor", "url")}, ensure_ascii=False))


def cmd_review(args):
    decisions = json.loads(pathlib.Path(args.file).read_text(encoding="utf-8"))
    segs = segment_ids()
    rows = load_ledger()
    for r in rows:
        d = decisions.pop(r["id"], None)
        if d:
            assert d.get("status", r["status"]) in REVIEWED, d
            assert set(d.get("segments", [])) <= set(segs) and len(d.get("segments", [])) <= 2, d
            assert d.get("type", "software") in TYPES, d
            assert d.get("impact", 2) in (1, 2, 3), d
            assert len((d.get("line") or "").split()) <= 10, d
            assert d.get("user_facing", True) in (True, False), d
            r.update({k: v for k, v in d.items() if k in REVIEW_KEYS})
    save_ledger(rows)
    if decisions:
        sys.exit(f"unknown ids: {', '.join(decisions)}")


# ---------- editions and research windows ----------

def parse_quarter(q):
    m = re.fullmatch(r"(20\d\d)-Q([1-4])", q or "")
    if not m:
        sys.exit(f"edition must look like 2026-Q4, got {q!r}")
    return int(m[1]), int(m[2])


def quarter_start(q):
    y, n = parse_quarter(q)
    return dt.date(y, 3 * n - 2, 1)


def issue_date(q):
    """The issue goes out in the month after the quarter covered: 2026-Q4 -> 2027-01-01."""
    y, n = parse_quarter(q)
    return dt.date(y + (n == 4), 1 if n == 4 else 3 * n + 1, 1)


def day_of(r):
    return (r.get("date") or r.get("first_seen") or "")[:10]


def load_runs():
    return json.loads(RUNS.read_text(encoding="utf-8"))["runs"] if RUNS.exists() else []


def save_runs(runs):
    RUNS.parent.mkdir(exist_ok=True)
    RUNS.write_text(json.dumps({"runs": sorted(runs, key=lambda r: r["edition"])}, indent=1) + "\n", encoding="utf-8")


def run_window(q, to=None, record=True):
    """Research window of edition <q>: from the previous run's end date (one day of overlap; the first edition: the
    first day of its quarter) to `to` (default today). Recorded in newsletters/runs.json on first use. While the
    edition is open, the end follows today; `candidates` closes it ("final": true); `to` moves the end of a closed one."""
    parse_quarter(q)
    runs = load_runs()
    rec = next((r for r in runs if r["edition"] == q), None)
    today = dt.date.today().isoformat()
    later = any(r["edition"] > q for r in runs)
    if rec and not to and (rec.get("final") or later or rec["to"] >= today):
        return rec
    prev = [r for r in runs if r["edition"] < q]
    start = max(prev, key=lambda r: r["edition"])["to"] if prev else quarter_start(q).isoformat()
    if rec and rec.get("from") and rec["from"] < start:  # a start set by hand in runs.json (e.g. wider overlap) is kept
        start = rec["from"]
    rec = {**(rec or {}), "edition": q, "from": start, "to": to or today}
    if record:
        save_runs([r for r in runs if r["edition"] != q] + [rec])
    return rec


def in_window(r, w):
    """Item date (or, if undated, first seen) within the run's window, both ends included."""
    return w["from"] <= day_of(r) <= w["to"]


def cmd_window(args):
    print(json.dumps(run_window(args.quarter, args.to)))


# ---------- milestones (resume a run where the last session stopped) ----------

CHANNELS = ("web", "linkedin", "manual")


def has_channel(v, ch):
    return bool(v.get({"web": "news", "linkedin": "linkedin", "manual": "manual"}[ch]))


def linkedin_oldest(report, vendor):
    s = next((x for x in report["sources"] if x["vendor"] == vendor and x["source"] == "linkedin"), None)
    return s.get("oldest") if s and s["status"] == "ok" else None


def merge_coverage(prev, new):
    """Keep coverage continuous: a new check that starts on or before the previous end extends the previous span."""
    if prev and prev.get("until") and new.get("from") and new["from"] <= prev["until"] and prev.get("from"):
        new["from"] = min(prev["from"], new["from"])
    elif prev and prev.get("until") and new.get("from") and new["from"] > prev["until"]:
        new["note"] = ((new.get("note") or "") + f" Not checked: {prev['until']} to {new['from']}.").strip()
    if new.get("status") == "failed" and prev and prev.get("until"):  # a failed check does not undo earlier coverage
        new.update({k: prev[k] for k in ("from", "until") if k in prev})
    return new


def cmd_milestone(args):
    """Record per vendor and channel which span is checked (runs.json, `coverage`) and write
    newsletters/<quarter>.progress.md, so the next session resumes there. Website and LinkedIn come from the last
    fetch (data/fetch-report.json); --manual-until is the day up to which the single-page release notes were read."""
    w = run_window(args.quarter)
    report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {"run": "", "since": "", "sources": []}
    runs = load_runs()
    rec = next(r for r in runs if r["edition"] == args.quarter)
    cov = rec.setdefault("coverage", {})
    if report["run"] < w["from"]:
        print(f"warning: no fetch report from this window; web and LinkedIn are not counted", file=sys.stderr)
    for v in vendors():
        c = cov.setdefault(v["slug"], {})
        for ch in CHANNELS:
            if not has_channel(v, ch):
                c[ch] = {"status": "none", **({"note": v["note"]} if v.get("note") and ch == "linkedin" else {})}
                continue
            if ch == "manual":
                if not args.manual_until:
                    continue
                new = {"from": w["from"], "until": args.manual_until, "status": "ok"}
            elif report["run"] < w["from"]:
                continue
            else:
                src = [x for x in report["sources"] if x["vendor"] == v["slug"] and x["source"] == ch]
                if not src:
                    continue
                bad = [x for x in src if x["status"] != "ok"]
                start = max(report["since"], w["from"])
                if len(bad) == len(src):
                    new = {"status": "failed", "note": "; ".join(f"{x['url']}: {x['status']}" for x in bad)}
                else:
                    new = {"from": start, "until": report["run"], "status": "partial" if bad else "ok"}
                    if bad:
                        new["note"] = "failed: " + "; ".join(f"{x['url']}: {x['status']}" for x in bad)
                    oldest = linkedin_oldest(report, v["slug"]) if ch == "linkedin" else None
                    if oldest and oldest > start:
                        new.update({"from": oldest, "status": "gap", "note": f"only posts from {oldest} on were visible; {start} to {oldest} check by hand"})
            c[ch] = merge_coverage(c.get(ch), new)
    rec.setdefault("milestones", []).append({k: val for k, val in {
        "date": dt.date.today().isoformat(), "from": w["from"], "to": w["to"], "test": args.test or None, "note": args.note}.items() if val})
    save_runs(runs)
    out = ROOT / "newsletters" / f"{args.quarter}.progress.md"
    out.write_text(progress_md(rec), encoding="utf-8")
    print(f"recorded milestone for {args.quarter} ({w['from']} to {w['to']}); wrote {out.relative_to(ROOT)}")


def resume_from(rec, v, ch):
    e = (rec.get("coverage") or {}).get(v["slug"], {}).get(ch)
    if e and e.get("until"):
        return e["until"], "continue" + (" (gap before: " + e["note"] + ")" if e.get("status") == "gap" else "")
    return rec["from"], "new vendor, whole window" if v["slug"] not in (rec.get("coverage") or {}) else "not covered yet"


def progress_md(rec):
    names = name_map()
    ms = rec.get("milestones") or []
    lines = [f"# Research progress, edition {rec['edition']}", "",
             f"Window: {rec['from']} to {rec['to']}" + (" (final)" if rec.get("final") else " (open: the end follows the run date)") + ".",
             "Milestones: " + (", ".join(f"{m['date']}" + (" (test)" if m.get("test") else "") for m in ms) or "none") + ".", "",
             "Each cell: span checked and status. `none` = no source on that channel. Generated by `scripts/updates.py milestone`;",
             f"`scripts/updates.py resume --quarter {rec['edition']}` prints where the next session starts.", "",
             "| Vendor | Website | LinkedIn | Release notes (by hand) |", "|---|---|---|---|"]

    def cell(e):
        if not e:
            return "not checked"
        if e["status"] == "none":
            return "none"
        span = f"{e['from']} to {e['until']}" if e.get("until") else ""
        return " ".join(x for x in (span, e["status"] if e["status"] != "ok" else "", f"({e['note']})" if e.get("note") else "") if x)
    for v in vendors():
        c = (rec.get("coverage") or {}).get(v["slug"], {})
        lines.append(f"| {names[v['slug']]} | " + " | ".join(cell(c.get(ch)).replace("|", "/") for ch in CHANNELS) + " |")
    return "\n".join(lines) + "\n"


def cmd_resume(args):
    rec = run_window(args.quarter, record=False)
    groups = {}
    print(f"edition {args.quarter}: window {rec['from']} to {rec['to']}" + (" (final)" if rec.get("final") else " (open)"))
    for v in vendors():
        for ch in CHANNELS:
            if not has_channel(v, ch):
                continue
            start, why = resume_from(rec, v, ch)
            print(f"{v['slug']:26} {ch:9} from {start}  {why}")
            if ch != "manual":
                groups.setdefault((start, ch), []).append(v["slug"])
    print("\nnext steps:")
    for (start, ch), slugs in sorted(groups.items()):
        flag = "--no-linkedin" if ch == "web" else "--no-web"
        print(f"  python3 scripts/updates.py fetch --since {start} {flag} --vendors {','.join(slugs)}")
    print(f"  python3 scripts/updates.py manual --quarter {args.quarter}   # release notes to read by hand")


# ---------- previous issue (dedupe) ----------

def norm_url(u):
    u = (u or "").strip().lower().split("#")[0].split("?")[0].rstrip("/")
    return re.sub(r"^https?://(www\.)?", "", u)


def previous_issue(before):
    """The latest published blog article of this newsletter ("Project Management Software Q<n> YYYY" in the blog
    "Bring your data to life"), published before <before>. Returns {"name", "url", "html"} or None."""
    headers = {"Authorization": "Bearer " + os.environ["HUBSPOT_SERVICE_KEY"]} if os.environ.get("HUBSPOT_SERVICE_KEY") else {}
    r = requests.get(BLOG_POSTS, headers=headers, timeout=30, params={
        "contentGroupId": BLOG_GROUP, "state": "PUBLISHED", "sort": "-publishDate", "limit": 20, "name__icontains": ISSUE_NAME})
    r.raise_for_status()
    for p in r.json().get("results", []):
        if (p.get("publishDate") or "")[:10] < before:
            return {"name": p["name"], "url": p.get("url"), "html": p.get("postBody") or ""}
    return None


def published_items(page_html):
    links = {norm_url(h) for h in re.findall(r'href="([^"]+)"', page_html)}
    heads = [html.unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in re.findall(r"<h[2-4][^>]*>(.*?)</h[2-4]>", page_html, re.S)]
    return links, [h for h in heads if ":" in h]


# ---------- outputs ----------

SOURCE_LABEL = {"web": "website", "linkedin": "LinkedIn", "manual": "release notes", "newsletter": "newsletter"}


def cmd_apply_specs(args):
    """Highlights of the window -> the vendor's "recent updates" section, with a numbered source, and CHANGELOG."""
    rows = load_ledger()
    names = name_map()
    changelog = []
    w = run_window(args.quarter)
    today = dt.date.today().isoformat()
    for slug in sorted({r["vendor"] for r in rows}):
        items = [r for r in rows if r["vendor"] == slug and r["status"] == "highlight" and in_window(r, w) and not r.get("in_spec")]
        if not items:
            continue
        missing = [r["id"] for r in items if not r.get("url")]
        if missing:
            sys.exit(f"highlights need a source link for the spec: {missing}")
        path = ROOT / "vendors" / f"{slug}.md"
        text = path.read_text(encoding="utf-8")
        nxt = max([int(n) for n in re.findall(r"^- \[S(\d+)\]", text, re.M)], default=0) + 1
        new_lines, new_sources = [], []
        for r in sorted(items, key=lambda r: r.get("date") or "", reverse=True):
            existing = re.search(rf"^- \[S(\d+)\] {re.escape(r['url'])}", text, re.M)
            if existing:
                ref = f" [S{existing[1]}]"
            else:
                ref = f" [S{nxt}]"
                dated = f"dated {r['date']}" if r.get("date") else "undated"
                new_sources.append(f"- [S{nxt}] {r['url']} ({SOURCE_LABEL[r['source']]}, {dated}, accessed {r.get('first_seen') or today})")
                nxt += 1
            new_lines.append(f"- {day_of(r)[:7]}: {r['summary']}{ref}")
            r["in_spec"] = True
        head = re.search(r"^## .*: recent updates\n\n(<!--.*?-->\n)?", text, re.M)
        if not head:
            sys.exit(f"{path.name}: no 'recent updates' section")
        text = text[:head.end()] + "\n".join(new_lines) + "\n" + text[head.end():]
        text = re.sub(r"^- (—|-) None yet\.\n", "", text, flags=re.M)
        text = text.rstrip("\n") + "\n" + "".join(s + "\n" for s in new_sources)
        text = re.sub(r"^last_verified: .*$", f"last_verified: {today}", text, count=1, flags=re.M)
        path.write_text(text, encoding="utf-8")
        changelog.append(f"- {today} · {slug} · Recent updates: {len(items)} item(s) from the {args.quarter} quarterly scan · "
                         + ", ".join(sorted({SOURCE_LABEL[r['source']] for r in items})))
        print(f"{names.get(slug, slug)}: {len(items)} update(s)")
    save_ledger(rows)
    if changelog:
        path = ROOT / "CHANGELOG.md"
        text = path.read_text(encoding="utf-8")
        heading = f"## {today[:7]}"
        if heading not in text:
            text = text.rstrip("\n") + f"\n\n{heading}\n"
        idx = text.index(heading)
        end = text.find("\n## ", idx + 1)
        end = len(text) if end == -1 else end
        text = text[:end].rstrip("\n") + "\n" + "\n".join(changelog) + "\n" + text[end:]
        path.write_text(text, encoding="utf-8")


# ---------- ranking and shortlist (Johannes, 2026-12-19) ----------

CATEGORY = {"software": "product", "service": "product", "company": "company", "webinar": "webinar", "case-study": "case-study"}
QUOTA = {"product": 25, "company": 15, "webinar": 5, "case-study": 5}  # 50 / 30 / 10 / 10 % of the shortlist
SHORTLIST = sum(QUOTA.values())  # Johannes reviews at most 50 headlines
VENDOR_CAP = 3  # items per vendor in the shortlist
PICK_MIX = {"product": 6, "company": 4, "webinar": 1, "case-study": 1}  # suggested newsletter selection (10-15 items)
PICK_VENDOR_CAP = 2


def category(r):
    return CATEGORY.get(r.get("type"))


def in_newsletter(r):
    return category(r) is not None


def tag_order(r):
    """Updates are sorted by segment (first tag), then type."""
    segs = segment_ids()
    s = (r.get("segments") or [None])[0]
    return (segs.index(s) if s in segs else len(segs), TYPES.index(r["type"]) if r.get("type") in TYPES else len(TYPES))


def impact_of(r):
    if r.get("impact") in (1, 2, 3):
        return r["impact"]
    if r.get("type") == "others":
        return 1
    return 3 if r.get("status") == "highlight" or r.get("top") else 2


def eligible(r, q):
    """Hard filter for the shortlist: a change or news item that affects customers and users directly (review key
    user_facing), in one of the four categories, and for webinars: taking place on or after the issue date."""
    if not r.get("user_facing"):
        return False, "not user-facing"
    if not category(r):
        return False, "type others"
    if r["type"] == "webinar" and (r.get("event_date") or "") < issue_date(q).isoformat():
        return False, "webinar before the issue date" if r.get("event_date") else "webinar without event_date"
    return True, ""


def score(r, w, prev_vendors):
    """Relevance 0-100 inside a category, with the reasons (adapted from the monitoring picks page)."""
    parts = [({3: 50, 2: 30}.get(impact_of(r), 0), f"impact {impact_of(r)}")]
    if r["source"] != "linkedin":
        parts.append((15, "official vendor source"))
    if r.get("top"):
        parts.append((15, "suggested highlight"))
    if r["vendor"] not in prev_vendors:
        parts.append((10, "vendor not in the previous issue"))
    if day_of(r) >= (dt.date.fromisoformat(w["to"]) - dt.timedelta(days=28)).isoformat():
        parts.append((10, "last four weeks of the window"))
    return sum(p for p, _ in parts), [why for p, why in parts if p]


def previous_issue_vendors(q):
    """Vendor slugs picked for the previous issue (latest earlier edition with a picks file)."""
    for f in sorted((ROOT / "newsletters").glob("*.picks.json"), reverse=True):
        ed = f.name.split(".")[0]
        if ed < q:
            return {p.get("slug") for p in json.loads(f.read_text(encoding="utf-8")).get("picked", {}).values()}
    return set()


def select_shortlist(rows):
    """Best items per category up to its quota, at most VENDOR_CAP per vendor; free slots of a short category go to
    the best remaining eligible items of any category. `rows` are eligible items with a `score`."""
    chosen, per_vendor = [], {}

    def take(r):
        chosen.append(r)
        per_vendor[r["vendor"]] = per_vendor.get(r["vendor"], 0) + 1

    ranked = sorted(rows, key=lambda r: (-r["score"], r.get("date") or ""))
    for cat, n in QUOTA.items():
        for r in [r for r in ranked if category(r) == cat]:
            if sum(category(c) == cat for c in chosen) >= n:
                break
            if per_vendor.get(r["vendor"], 0) < VENDOR_CAP:
                take(r)
    for r in ranked:
        if len(chosen) >= SHORTLIST:
            break
        if r not in chosen and per_vendor.get(r["vendor"], 0) < VENDOR_CAP:
            take(r)
    return chosen


def ten_words(r):
    """The back-up line: the review's `line` (max. 10 words)."""
    return r.get("line") or ""


def cmd_candidates(args):
    """Reviewed items of the window not offered in an earlier edition or in the previous issue's blog article, ranked:
    hard filter (user-facing, four categories, upcoming webinars), score, then the 50-item shortlist by category quota.
    Writes newsletters/<q>.candidates.json (shortlist first) and newsletters/<q>.backup.md (every other item in one
    line of max. 10 words with its source link)."""
    names = name_map()
    offered = {it["id"] for f in (ROOT / "newsletters").glob("*.candidates.json") if f.name < f"{args.quarter}.candidates.json"
               for it in json.loads(f.read_text(encoding="utf-8"))["items"]}
    w = run_window(args.quarter)
    rows = [dict(r) for r in load_ledger() if in_window(r, w) and r["status"] in ("highlight", "minor") and r["id"] not in offered]
    earlier = [r for r in load_runs() if r["edition"] < args.quarter]
    issue = None
    if earlier and not args.no_dedupe:
        issue = previous_issue(w["to"])
        if not issue:
            sys.exit("previous issue's blog article not found in HubSpot; check by hand, then rerun with --no-dedupe")
    if issue:
        links, heads = published_items(issue["html"])
        dupes = [r for r in rows if r.get("url") and norm_url(r["url"]) in links]
        rows = [r for r in rows if r not in dupes]
        for r in dupes:
            print(f"left out (already in {issue['name']}): {r['id']} {names[r['vendor']]}: {r.get('headline') or r['summary']}")
        for r in rows:
            mine = f"{names[r['vendor']]}: {r.get('headline') or r['summary']}".lower()
            for h in heads:
                if h.lower().startswith(names[r["vendor"]].lower() + ":") and difflib.SequenceMatcher(None, mine, h.lower()).ratio() > 0.5:
                    print(f"check (similar item in {issue['name']}): {r['id']} {mine!r} ~ {h!r}")
        w = {**w, "deduped_against": issue["url"], "left_out": [r["id"] for r in dupes]}
    segs = set(segment_ids())
    prev = previous_issue_vendors(args.quarter)
    bad = []
    for r in rows:
        r["eligible"], r["why_not"] = eligible(r, args.quarter)
        r["score"], r["reasons"] = score(r, w, prev)
        if r.get("type") not in TYPES or "user_facing" not in r or not r.get("url") or len(ten_words(r).split()) > 10:
            bad.append(r["id"])
        elif r["eligible"] and not (r.get("headline") and 1 <= len(r.get("segments") or []) <= 2 and set(r["segments"]) <= segs):
            bad.append(r["id"])
    if bad:
        sys.exit("review incomplete (type, user_facing, a 'line' of max. 10 words, source link; for user-facing items also "
                 f"headline and 1-2 segments): {', '.join(bad)}")
    short = select_shortlist([r for r in rows if r["eligible"]])
    ids = {r["id"] for r in short}
    for r in rows:
        r["shortlist"] = r["id"] in ids
    order = list(QUOTA)
    rows.sort(key=lambda r: (not r["shortlist"], order.index(category(r)) if category(r) else len(order), -r["score"], names[r["vendor"]].lower()))
    count = {c: sum(category(r) == c for r in short) for c in QUOTA}
    if args.preview:
        for r in short:
            print(f"{r['score']:3} [{category(r)}] {names[r['vendor']]}: {r.get('headline')}  ({r.get('date')}, {r['source']})")
        print(f"preview: shortlist {len(short)} of {len(rows)} ({count}); {sum(not r['eligible'] for r in rows)} filtered out")
        return
    save_runs([x for x in load_runs() if x["edition"] != args.quarter] + [{**w, "final": True}])  # closes the window
    out = ROOT / "newsletters" / f"{args.quarter}.candidates.json"
    src = {"web": "Website", "linkedin": "LinkedIn", "manual": "Release notes", "newsletter": "Newsletter"}
    out.write_text(json.dumps({"quarter": args.quarter, "quota": QUOTA, "items": [
        {"id": r["id"], "slug": r["vendor"], "vendor": names[r["vendor"]], "shortlist": r["shortlist"], "category": category(r),
         "score": r["score"], "reasons": r["reasons"], "filtered_out": r["why_not"] or None, "newsletter": r["shortlist"],
         "top": bool(r.get("top")), "segments": r.get("segments") or [], "type": r["type"], "impact": impact_of(r),
         "headline": r.get("headline") or r["summary"], "blurb": r.get("blurb") or r["summary"], "line": ten_words(r),
         "date": r.get("date"), "event_date": r.get("event_date"), "source": src[r["source"]], "url": r.get("url")}
        for r in rows]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_backup(args.quarter, w, [r for r in rows if not r["shortlist"]], names)
    print(f"wrote {out.relative_to(ROOT)}: shortlist {len(short)} ({', '.join(f'{n} {c}' for c, n in count.items())}), "
          f"{len(rows) - len(short)} in newsletters/{args.quarter}.backup.md")


def write_backup(q, w, rows, names):
    """Everything not in the shortlist, one line each (max. 10 words) with its source link: the back-up of the
    edition. The blog article shows only the reviewed shortlist."""
    y, n = parse_quarter(q)
    lines = [f"# Project Management Software Q{n} {y}: other updates", "",
             f"Research window {w['from']} to {w['to']}. Items found but not in the reviewed top {SHORTLIST} "
             "(blog article and newsletter), one line each with its source. Generated by `scripts/updates.py candidates`.", ""]
    for slug in sorted({r["vendor"] for r in rows}, key=lambda s: names[s].lower()):
        lines += [f"## {names[slug]}", ""]
        for r in sorted((r for r in rows if r["vendor"] == slug), key=lambda r: day_of(r)):
            note = f" ({r['why_not']})" if r.get("why_not") else ""
            lines.append(f"- {day_of(r)} · {ten_words(r)} · [source]({r['url']}){note}")
        lines.append("")
    (ROOT / "newsletters" / f"{q}.backup.md").write_text("\n".join(lines), encoding="utf-8")


def cmd_picks(args):
    """Suggested newsletter selection from the shortlist (PICK_MIX: 6 product, 4 company, 1 webinar, 1 case study;
    max. 2 per vendor; the 3 best product items from 3 vendors as Highlights). Johannes reviews the shortlist and
    changes the picks; `dropped` lists shortlist items he takes out of the blog article too."""
    cands = json.loads((ROOT / "newsletters" / f"{args.quarter}.candidates.json").read_text(encoding="utf-8"))["items"]
    short = [it for it in cands if it["shortlist"]]
    out = ROOT / "newsletters" / f"{args.quarter}.picks.json"
    if out.exists() and not args.force:
        sys.exit(f"{out.relative_to(ROOT)} exists (Johannes may have edited it); use --force to overwrite")
    chosen, per_vendor = [], {}
    for cat, n in PICK_MIX.items():
        for it in sorted((it for it in short if it["category"] == cat), key=lambda it: -it["score"]):
            if sum(c["category"] == cat for c in chosen) >= n:
                break
            if per_vendor.get(it["slug"], 0) < PICK_VENDOR_CAP:
                chosen.append(it)
                per_vendor[it["slug"]] = per_vendor.get(it["slug"], 0) + 1
    tops, seen = set(), set()
    for it in sorted((it for it in chosen if it["category"] == "product"), key=lambda it: -it["score"]):
        if it["slug"] not in seen and len(tops) < 3:
            tops.add(it["id"])
            seen.add(it["slug"])
    picked = {it["id"]: {"top": it["id"] in tops, "segments": it["segments"], "type": it["type"], "slug": it["slug"],
                         "vendor": it["vendor"], "headline": it["headline"], "score": it["score"]} for it in chosen}
    out.write_text(json.dumps({"quarter": args.quarter, "status": "draft", "picked": picked, "dropped": []},
                              ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}: {len(picked)} picks, {len(tops)} highlights")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--since", required=True, help="YYYY-MM-DD; older items are stored as baseline")
    f.add_argument("--vendors", help="comma-separated slugs")
    f.add_argument("--no-linkedin", action="store_true")
    f.add_argument("--no-web", action="store_true")
    f.add_argument("--baseline-undated", action="store_true", help="store new undated links as baseline, e.g. after adding a listing page")
    mn = sub.add_parser("manual", help="list the single-page release notes to read by hand")
    mn.add_argument("--quarter")
    a = sub.add_parser("add")
    a.add_argument("--vendor", required=True)
    a.add_argument("--source", default="manual", choices=SOURCES)
    a.add_argument("--date", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--url", required=True, help="public source link (every fact needs one)")
    a.add_argument("--excerpt")
    l = sub.add_parser("list")
    l.add_argument("--status", default="new")
    l.add_argument("--quarter")
    r = sub.add_parser("review")
    r.add_argument("file")
    s = sub.add_parser("apply-specs")
    s.add_argument("--quarter", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--quarter", required=True)
    c.add_argument("--no-dedupe", action="store_true", help="skip the check against the previous issue's blog article")
    c.add_argument("--preview", action="store_true", help="print the candidates so far; write nothing and keep the window open")
    pk = sub.add_parser("picks", help="write suggested picks from the candidates file")
    pk.add_argument("--quarter", required=True)
    pk.add_argument("--force", action="store_true")
    w = sub.add_parser("window", help="print (and on first use record) the research window of an edition")
    w.add_argument("--quarter", required=True)
    w.add_argument("--to", help="YYYY-MM-DD end of the window (default today)")
    m = sub.add_parser("milestone", help="record which span each vendor's channels are checked for (resume point)")
    m.add_argument("--quarter", required=True)
    m.add_argument("--manual-until", help="YYYY-MM-DD: the single-page release notes were read up to this day")
    m.add_argument("--test", action="store_true", help="mark the milestone as a test run")
    m.add_argument("--note")
    rs = sub.add_parser("resume", help="print where the next session starts, per vendor and channel")
    rs.add_argument("--quarter", required=True)
    args = p.parse_args()
    {"fetch": cmd_fetch, "manual": cmd_manual, "add": cmd_add, "list": cmd_list, "review": cmd_review,
     "apply-specs": cmd_apply_specs, "candidates": cmd_candidates, "picks": cmd_picks, "window": cmd_window,
     "milestone": cmd_milestone, "resume": cmd_resume}[args.cmd](args)


if __name__ == "__main__":
    main()
