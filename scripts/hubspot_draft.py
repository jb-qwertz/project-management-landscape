"""Build the quarterly newsletter draft and the matching blog article draft in HubSpot from the picks.

Adapted from the monitoring-landscaping repo's scripts/hubspot_draft.py (read-only reference). Copies the master
"Newsletter EN: PM template" (email 541508562152; Johannes edits it in HubSpot, so it is only read, never changed),
fills in the date, subject and the picked items, and leaves the copy as a draft without recipients. Nothing is sent or
published: Johannes checks both drafts in HubSpot, publishes the article and presses Send.

  python3 scripts/hubspot_draft.py --quarter 2026-Q4 --picks newsletters/2026-Q4.picks.json [--dry-run]

--quarter is the edition key (the quarter covered); the issue is dated the 1st of the following month
(2026-Q4 -> Friday, 1 January 2027; subject "Project Management Software: January 2027").
--picks: {"picked": {"<id>": {"top": bool, "segments": [...], "type": ...}}, "dropped": ["<id>", ...]}
(scripts/updates.py picks writes a suggestion from the shortlist; Johannes changes it after his review). segments and type in a pick override the candidate's tags.
Items come from newsletters/<quarter>.candidates.json (scripts/updates.py candidates).

Email layout (as the master): tagline "Your quarterly update: Project Management Software" with the tag legend under
it (kept from the master), then "Highlights" (picks marked top) and "Updates" (all other picks, sorted by segment, then
type). Each item: Segment chips in brand teal, Type chip in dark teal, "<Vendor>: <headline>", blurb, source link.

Blog article (docs/newsletter.md, 2026-12-17): one draft post per issue in the blog "Bring your data to life" (EN),
named "Project Management Software Q<n> YYYY" (quarter covered). It lists the reviewed shortlist of up to 50 items
(Johannes, 2026-12-19; shortlist items listed under "dropped" in the picks file are left out): Highlights first, then
one section per segment. Everything else is kept in newsletters/<quarter>.backup.md only. Featured image: the current analysis/capability-heatmap-grouped.png, uploaded to the HubSpot file manager.
The email's website icon links to the article. --no-blog skips it.

Record: the draft ids go to newsletters/<quarter>.drafts.json. A rerun builds fresh drafts and renames the earlier
ones, if still unpublished drafts, to "REPLACED <name>" (nothing is deleted; Johannes deletes them in HubSpot).

Auth: requests to api.hubapi.com get the service key from the cloud environment's network secret (proxy). Outside the
cloud environment, set HUBSPOT_SERVICE_KEY instead.
"""
import argparse
import copy
import datetime as dt
import html
import json
import pathlib
import re
import sys
import uuid

import yaml

from hubspot_master import API, FONTS, ROOT, SEGMENT_BG, TYPE_BG, call, chip, session

BLOG_API = "https://api.hubapi.com/cms/v3/blogs/posts"
BLOG = {"contentGroupId": "366690064573", "blogAuthorId": "366747004130", "language": "en"}  # "Bring your data to life" EN, author Johannes
BLOG_SLUG = "en/bring-your-data-to-life/project-management-software-q{n}-{y}"
SITE = "https://www.jbgai.com"
SIGNUP = "/join-our-curated-newsletters-stay-informed-monthly"  # newsletter sign-up page of jbgai.com (all newsletters)
HEATMAP = ROOT / "analysis" / "capability-heatmap-grouped.png"
FOLDER = "/project-management"
RUNS = ROOT / "newsletters" / "runs.json"
MASTER_ID = "541508562152"  # "Newsletter EN: PM template" (never PATCH it)
TITLE = "Project Management Software"
TAGLINE = "Your quarterly update"
SECTIONS = {"Highlights": "top", "Updates": "updates"}
# Short segment labels, as in the master's legend (scripts/hubspot_master.py SEGMENTS), keyed by data/segments.yaml ids
SEGMENT_LABELS = {"work-management": "Work management", "enterprise-ppm": "Enterprise PPM", "agencies-services": "Agencies",
                  "construction": "Construction", "software-development": "Software development", "dach-secure": "DACH secure"}
TYPES = {"software": "Software", "service": "Service", "company": "Company", "webinar": "Webinar", "case-study": "Case study"}
BLOG_TYPES = {**TYPES, "others": "Others"}  # the blog also lists what the content rules keep out of the newsletter


def parse_quarter(q):
    m = re.fullmatch(r"(20\d\d)-Q([1-4])", q or "")
    if not m:
        sys.exit(f"--quarter must look like 2026-Q4, got {q!r}")
    return int(m[1]), int(m[2])


def issue_date(q):
    y, n = parse_quarter(q)
    return dt.date(y + (n == 4), 1 if n == 4 else 3 * n + 1, 1)


def grouped(q, picks_path):
    assert list(SEGMENT_LABELS) == [s["id"] for s in yaml.safe_load((ROOT / "data" / "segments.yaml").read_text())["segments"]], \
        "SEGMENT_LABELS out of step with data/segments.yaml"
    cands = json.loads((ROOT / "newsletters" / f"{q}.candidates.json").read_text())["items"]
    doc = json.loads(pathlib.Path(picks_path).read_text())
    doc = doc.get("data", doc)
    picked, dropped = doc.get("picked", {}), set(doc.get("dropped", []))
    groups = {"top": [], "updates": [], "all": []}  # all = the reviewed shortlist (minus dropped), for the blog article
    bad = []
    for it in cands:
        p = picked.get(it["id"])
        if p:
            it = {**it, **{k: p[k] for k in ("segments", "type") if p.get(k)}, "highlight": bool(p.get("top"))}
            if not (it.get("segments") and set(it["segments"]) <= set(SEGMENT_LABELS) and len(it["segments"]) <= 2
                    and it.get("type") in TYPES):
                bad.append(it["id"])
            groups["top" if p.get("top") else "updates"].append(it)
        if not (it.get("shortlist") or p) or it["id"] in dropped:
            continue  # not in the reviewed top 50: back-up file only (newsletters/<quarter>.backup.md)
        if it.get("segments") and set(it["segments"]) <= set(SEGMENT_LABELS) and it.get("type") in BLOG_TYPES:
            groups["all"].append(it)
        else:
            print(f"warning: {it['id']} has no valid tags and is left out of the blog article", file=sys.stderr)
    missing = set(picked) - {it["id"] for it in cands}
    if missing:
        sys.exit(f"picks not in candidates: {sorted(missing)}")
    if bad:
        sys.exit(f"picks need 1-2 segments and a newsletter type (not Others): {bad}")
    segs, types = list(SEGMENT_LABELS), list(BLOG_TYPES)
    for g in ("updates", "all"):
        groups[g].sort(key=lambda it: (segs.index(it["segments"][0]), types.index(it["type"]), it["vendor"].lower()))
    return groups


def tags_html(it):
    return "&nbsp;".join([chip(SEGMENT_LABELS[s], SEGMENT_BG) for s in it["segments"]] + [chip(BLOG_TYPES[it["type"]], TYPE_BG)])


def legend_html(types=BLOG_TYPES):
    seg = "&nbsp;".join(chip(v, SEGMENT_BG, 12) for v in SEGMENT_LABELS.values())
    typ = "&nbsp;".join(chip(v, TYPE_BG, 12) for v in types.values())
    return f'<p style="font-size: 12px; line-height: 2;">Segment:&nbsp;{seg} &nbsp;·&nbsp; Type:&nbsp;{typ}</p>'


def source_link(it, blank=False):
    src = f"Source: {html.escape(it['source'], False)}"
    if it.get("url"):
        extra = ' target="_blank" rel="noopener"' if blank else ""
        src = f'<a href="{html.escape(it["url"])}"{extra}>{src}</a>'
    return src


def item_html(it):
    return (f"<p>{tags_html(it)}</p>\n<h2>{html.escape(it['vendor'], False)}: {html.escape(it['headline'], False)}</h2>\n"
            f"<p>{html.escape(it['blurb'], False)} {source_link(it)}&nbsp;</p>{FONTS}")


def blog_item(it):
    return (f"<p>{tags_html(it)}</p>\n<h4>{html.escape(it['vendor'], False)}: {html.escape(it['headline'], False)}</h4>\n"
            f"<p>{html.escape(it['blurb'], False)} {source_link(it, True)}</p>\n")


def research_period(q):
    """'between 1 October and 31 December 2026' from the run's window in newsletters/runs.json."""
    runs = json.loads(RUNS.read_text()).get("runs", []) if RUNS.exists() else []
    w = next((r for r in runs if r["edition"] == q), None)
    if not w:
        y, n = parse_quarter(q)
        return f"in Q{n} {y}"
    a, b = (dt.date.fromisoformat(w[k]) for k in ("from", "to"))
    return f"between {a.day} {a:%B}{'' if a.year == b.year else f' {a.year}'} and {b.day} {b:%B %Y}"


def blog_post(groups, q):
    """Blog article: every finding of the research window, Highlights first, then one section per segment."""
    y, n = parse_quarter(q)
    period = research_period(q)
    rest = [it for it in groups["all"] if not it.get("highlight")]
    vendors = len({it["vendor"] for it in groups["all"]})
    body = [f"<p>The {len(groups['all'])} most relevant updates for users that we tracked {period} from public sources of "
            f"the project management software vendors in our landscape. <br>A short selection goes out as our quarterly newsletter. "
            f'You can sign up for it on our <a href="{SIGNUP}" rel="noopener" target="_blank">website</a>.</p>\n<!--more-->\n',
            legend_html() + "\n"]
    if groups["top"]:
        body.append("<h2>Highlights</h2>\n" + "".join(blog_item(it) for it in groups["top"]))
    for key, label in SEGMENT_LABELS.items():
        items = [it for it in rest if it["segments"][0] == key]
        if items:
            gap = "<h2>&nbsp;</h2>\n" if len(body) > 2 else ""
            body.append(f"{gap}<h2>{label}</h2>\n" + "".join(blog_item(it) for it in items))
    name = f"{TITLE} Q{n} {y}"
    return {**BLOG, "name": name, "htmlTitle": name, "slug": BLOG_SLUG.format(n=n, y=y), "useFeaturedImage": False,
            "metaDescription": f"{len(groups['all'])} updates from {vendors} project management software vendors {period}, "
                               f"tagged by segment and type.",
            "postBody": "".join(body)}


def upload_heatmap(s):
    """Upload the current grouped capability heatmap; returns its public URL, or None if the upload fails."""
    if not HEATMAP.exists():
        print(f"warning: {HEATMAP.relative_to(ROOT)} missing (render it, see docs/quarterly-update.md); "
              "article created without featured image", file=sys.stderr)
        return None
    s2 = copy.copy(s)
    s2.headers = {k: v for k, v in s.headers.items() if k.lower() != "content-type"}
    r = s2.post("https://api.hubapi.com/files/v3/files", timeout=120,
                files={"file": (HEATMAP.name, HEATMAP.read_bytes(), "image/png")},
                data={"folderPath": FOLDER, "fileName": f"capability-heatmap-grouped-{dt.date.today():%Y-%m-%d}",
                      "options": json.dumps({"access": "PUBLIC_INDEXABLE", "overwrite": True})})
    if r.status_code >= 400:
        print(f"warning: heatmap not uploaded ({r.status_code}: {r.text[:200]}); article created without featured image",
              file=sys.stderr)
        return None
    j = r.json()
    return j.get("url") or j.get("defaultHostingUrl")


def link_website_icon(content, url):
    """Point the website icon of the social links module at the blog article."""
    for w in content["widgets"].values():
        for net in w.get("body", {}).get("social", []) or []:
            if net.get("network") == "website":
                net["url"] = url


def heading(widget):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", widget.get("body", {}).get("html", "") or "", re.S)
    return re.sub(r"<[^>]+>|&nbsp;", "", m.group(1)).strip() if m else None


def fill(content, groups, date):
    """Rewrite the content of the copied draft. Each section column reads:
    [anything before] heading, accent bar, item, divider, ..., item, last divider."""
    widgets = content["widgets"]
    keep, found = [], set()
    for sec in content["flexAreas"]["main"]["sections"]:
        col = sec["columns"][0]
        ids = col["widgets"]
        hi = next((i for i, w in enumerate(ids) if heading(widgets[w]) in SECTIONS), None)
        if hi is None:
            keep.append(sec)
            continue
        title = heading(widgets[ids[hi]])
        found.add(title)
        items = groups[SECTIONS[title]]
        head, rest = ids[:hi + 2], ids[hi + 2:]  # up to and including the accent bar
        if len(rest) < 2:
            sys.exit(f"section {title}: expected item and divider after the accent bar")
        proto_item, proto_div, last_div = widgets[rest[0]], widgets[rest[1]], widgets[rest[-1]]
        for w in rest:
            widgets.pop(w)
        if not items:  # nothing picked for this section: drop heading and bar (and the section if nothing else is in it)
            for w in head[hi:]:
                widgets.pop(w)
            if hi:
                col["widgets"] = head[:hi]
                keep.append(sec)
            continue
        new = []
        for n, it in enumerate(items):
            for proto, body in ((proto_item, item_html(it)), (last_div if n == len(items) - 1 else proto_div, None)):
                w = copy.deepcopy(proto)
                w["id"] = w["name"] = "module_nl_" + uuid.uuid4().hex[:12]
                if body is not None:
                    w["body"]["html"] = body
                widgets[w["id"]] = w
                new.append(w["id"])
        col["widgets"] = head + new
        keep.append(sec)
    if found != set(SECTIONS):
        sys.exit(f"master sections changed: found {sorted(found)}, expected {sorted(SECTIONS)}")
    content["flexAreas"]["main"]["sections"] = keep

    day = f"{date:%A}, {date.day}&nbsp;{date:%B %Y}"
    hits = 0
    for w in widgets.values():
        h = w.get("body", {}).get("html", "") or ""
        if TAGLINE in h:
            hits += 1
            w["body"]["html"] = re.sub(r"(<p[^>]*>).*?(</p>)", rf"\g<1>{day}\g<2>", h, count=1, flags=re.S)
    if hits != 1:
        sys.exit(f"expected one module with the tagline '{TAGLINE}', found {hits}")
    tops = groups["top"] or groups["updates"]
    if "preview_text" in widgets:
        widgets["preview_text"]["body"]["value"] = "; ".join(f"{it['vendor']}: {it['headline']}" for it in tops[:3])
    return content


def mark_replaced(s, q):
    """Renames the drafts of an earlier build of this edition, if they are still drafts."""
    rec = ROOT / "newsletters" / f"{q}.drafts.json"
    if not rec.exists():
        return
    old = json.loads(rec.read_text(encoding="utf-8"))
    for key, url in (("email_id", API), ("blog_id", BLOG_API)):
        oid = old.get(key)
        if not oid:
            continue
        if str(oid) == MASTER_ID:
            sys.exit("drafts.json names the master; refusing to touch it")
        r = s.get(f"{url}/{oid}", timeout=60)
        if r.status_code >= 400:
            print(f"warning: earlier draft {oid} not found ({r.status_code}); left as is", file=sys.stderr)
            continue
        cur = r.json()
        if "DRAFT" not in str(cur.get("state", "")).upper() or cur.get("name", "").startswith("REPLACED "):
            print(f"note: earlier {key} {oid} is {cur.get('state')}; left as is", file=sys.stderr)
            continue
        call(s, "PATCH", f"{url}/{oid}", json={"name": "REPLACED " + cur.get("name", "")})
        print(json.dumps({"replaced": key, "id": oid}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quarter", required=True)
    ap.add_argument("--picks", required=True)
    ap.add_argument("--dry-run", action="store_true", help="write build/hubspot-<quarter>.json and build/blog-<quarter>.html, create nothing")
    ap.add_argument("--no-blog", action="store_true", help="skip the blog article draft")
    a = ap.parse_args()

    groups = grouped(a.quarter, a.picks)
    date = issue_date(a.quarter)
    name = f"Newsletter EN: PM {date:%Y-%m}"
    subject = f"{TITLE}: {date:%B %Y}"
    s = session()
    master = call(s, "GET", f"{API}/{MASTER_ID}")
    content = fill(copy.deepcopy(master["content"]), groups, date)
    post = None if a.no_blog else blog_post(groups, a.quarter)
    if post:
        link_website_icon(content, f"{SITE}/{post['slug']}")
    patch = {"name": name, "subject": subject, "content": content,
             "subscriptionDetails": {k: v for k, v in (master.get("subscriptionDetails") or {}).items() if k != "subscriptionName"},
             "to": master["to"]}  # no recipients, same graymail setting as the master (a clone resets it)
    if a.dry_run:
        out = ROOT / "build" / f"hubspot-{a.quarter}.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps({**patch, "blog": post}, indent=1))
        (ROOT / "build" / f"blog-{a.quarter}.html").write_text(post["postBody"] if post else "", encoding="utf-8")
        print("dry run:", out, {k: len(v) for k, v in groups.items()})
        return
    mark_replaced(s, a.quarter)
    record = {"quarter": a.quarter, "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    if post:
        img = upload_heatmap(s)
        if img:
            post.update(featuredImage=img, useFeaturedImage=True,
                        featuredImageAltText="Project management software: capability heatmap of the vendors we track")
        created = call(s, "POST", BLOG_API, json=post)
        record["blog_id"] = created["id"]
        print(json.dumps({"blog_id": created["id"], "name": created["name"], "url": created.get("url"),
                          "edit": f"https://app-eu1.hubspot.com/blog/147458920/editor/{created['id']}/content"}))
    clone = call(s, "POST", f"{API}/clone", json={"id": MASTER_ID, "cloneName": name})
    if str(clone["id"]) == MASTER_ID:
        sys.exit("clone returned the master id; refusing to PATCH the master")
    call(s, "PATCH", f"{API}/{clone['id']}", json=patch)
    record["email_id"] = clone["id"]
    (ROOT / "newsletters" / f"{a.quarter}.drafts.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"id": clone["id"], "name": name, "subject": subject, "items": {k: len(v) for k, v in groups.items()},
                      "edit": f"https://app-eu1.hubspot.com/email/147458920/edit/{clone['id']}/content"}))


if __name__ == "__main__":
    main()
