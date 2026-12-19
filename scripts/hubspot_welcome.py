"""Build the HubSpot welcome email "Newsletter EN: PM welcome" for form sign-ups (Johannes, 2026-12-18).

Copies the master "Newsletter EN: PM template" (email 541508562152; read only, never changed) and fills it:
- header: "Welcome" line instead of the date, tagline and tag legend unchanged, short welcome text;
- the small capability heatmap (analysis/capability-heatmap-email.png) right above "Highlights";
- 3 highlights and 7 updates (ITEMS below), no links in the items. Sources are kept here, not in the email.
Nothing is sent or published: the result is a draft. Johannes connects it to the sign-up form in HubSpot.

  python3 scripts/build_email_heatmap.py
  node scripts/render_svg_png.cjs analysis/capability-heatmap-email.svg analysis/capability-heatmap-email.png 2
  python3 scripts/hubspot_welcome.py [--dry-run]

Each run uploads the heatmap again and creates a new draft (nothing is renamed or deleted).

Quarterly refresh (Johannes, 2026-12-19): once the issue content is decided, the welcome email becomes the same email as
the issue (same Highlights and Updates, with source links), plus the welcome header and the heatmap above Highlights.
It updates the live welcome email WELCOME_ID in place (its draft version, so the form keeps sending it), and goes live
only with --publish:

  python3 scripts/hubspot_welcome.py --quarter 2026-Q4 --picks newsletters/2026-Q4.picks.json [--dry-run] [--publish]
Auth: as scripts/hubspot_master.py (service key injected by the cloud environment, or HUBSPOT_SERVICE_KEY).
"""
import argparse
import copy
import io
import json
import re
import sys

from PIL import Image

from hubspot_master import API, FONTS, ROOT, SEGMENT_BG, TYPE_BG, call, chip, session

WELCOME_ID = "542113315031"  # "Newsletter EN: PM welcome", the form's follow-up email (live since 2026-12-18)
MASTER_ID = "541508562152"  # "Newsletter EN: PM template" (Johannes edits it in HubSpot; never PATCH it)
NAME = "Newsletter EN: PM welcome"
SUBJECT = "Welcome to Project Management Software"
PREVIEW = "What 30 project management tools cover, plus 10 vendor updates from Q4 2026"
HEATMAP = ROOT / "analysis" / "capability-heatmap-email.png"  # 1200 px wide, shown at 600
FOLDER = "/project-management"
HEATMAP_ALT = ("Capability heatmap: 30 project management tools scored in nine capability groups, "
               "based on public vendor information")
WELCOME_LINE = "Welcome!"
WELCOME_TEXT = ("Thank you for signing up. Every quarter, this newsletter sums up what changed at the "
                "project management vendors we track. To start, here is how 30 tools compare across nine "
                "capability groups, followed by a selection of vendor updates from October to December 2026.")

# (section, segment, type, vendor, headline, blurb, sources). Blurbs are our own words.
ITEMS = [
    ("Highlights", "Work management", "Software", "Wrike", "Outside AI agents join the team",
     "At its Collaborate conference in October, Wrike introduced \"Bring your own agents\": companies can add "
     "their own AI agents to Wrike as team members, with permissions, audit trails and human approval steps. "
     "An extended MCP server lets external AI assistants read and write Wrike data, and a new strategic "
     "portfolio management offer, built on Shibumi, links strategy with day-to-day delivery.",
     ["https://www.wrike.com/newsroom/wrike-expands-work-delivery-capabilities-with-agentic-ai-integration/"]),
    ("Highlights", "Construction", "Software", "Procore", "AI for the jobsite and for owners' budgets",
     "At Groundbreak in late October, Procore announced Capital Management, a portfolio view of planned, "
     "committed and forecast capital for owners. Its voice-first mobile app Procore AI Go entered open beta, "
     "and Procore AI MCP plus an agent marketplace open the platform to external AI tools and third-party agents.",
     ["https://www.procore.com/blog/groundbreak-2026-putting-the-future-of-construction-to-work"]),
    ("Highlights", "Enterprise PPM", "Software", "Planisware", "AI agent Prisma enters beta",
     "Planisware started the beta of Prisma, an AI agent for portfolio and resource management that automates "
     "tasks and supports decisions. A commercial release is planned by the end of Q1 2027. In the same update, "
     "Planisware reported Q3 2026 revenue of €57.4 million, up 15.6%, with 90% of it recurring.",
     ["https://planisware.com/resources/corporate-news/strong-growth-driven-accelerating-recurring-revenue-growth-and-sustained"]),
    ("Updates", "Work management", "Software", "Smartsheet", "Agents and native integrations",
     "At ENGAGE in November, Smartsheet released agentic workflows that turn plain-language requests into "
     "recurring tasks, plus agents that build projects from a goal and flag data quality issues. New native "
     "integrations cover ServiceNow, Microsoft Dynamics 365, HubSpot and Workday, and Smartsheet gained "
     "ISO/IEC 42001 certification for AI management.",
     ["https://www.smartsheet.com/content-center/news/smartsheet-adds-new-ai-agents-integrations-and-security-advancements-engage"]),
    ("Updates", "Work management", "Company", "monday.com", "Revenue up 19% as AI products grow",
     "For Q3 2026, monday.com reported revenue of $377.5 million, up 19% year on year. Its AI products "
     "(AI credits, agents and vibe) reached $36 million in annual recurring revenue, and monday agents passed "
     "6 million interactions.",
     ["https://www.sec.gov/Archives/edgar/data/0001845338/000117891326005085/exhibit_99-1.htm"]),
    ("Updates", "Agencies", "Software", "awork", "New mobile app and AI file access",
     "In November, awork launched a new mobile app with project and task overviews, AI chat with dictation and "
     "document editing. AI threads can now read, create and edit files in connected folders, and a prompt "
     "library lets teams save and share their prompts.",
     ["https://support.awork.com/en/articles/release-history-IqPGQJsPQFeC"]),
    ("Updates", "Work management", "Software", "ClickUp", "Custom apps on workspace data",
     "ClickUp introduced Live Artifacts: custom apps that read data from a ClickUp workspace and write approved "
     "changes back. The same November release added Workflows for repeatable AI processes and new tools for "
     "video and creative work.",
     ["https://clickup.com/news"]),
    ("Updates", "Work management", "Software", "Microsoft Planner", "Timeline, capacity view and custom fields",
     "Between October and December, Microsoft added a timeline (Gantt) view, a capacity view by assignee, "
     "connected plans, up to 10 custom fields per plan and task history to Planner. AI-generated status reports "
     "from the Planner Agent in Copilot are rolling out.",
     ["https://support.microsoft.com/planner/whats-new-in-microsoft-planner"]),
    ("Updates", "Work management", "Company", "Asana", "AI Teammates in every paid plan",
     "With its Q3 fiscal 2027 results in December, Asana reported revenue of $219.3 million, up 9%. AI Teammates "
     "and AI Studio are now part of every paid plan, and Asana Client Management and Asana Service Management "
     "became generally available.",
     ["https://finviz.com/news/428805/asana-announces-third-quarter-fiscal-2027-results"]),
    ("Updates", "Work management", "Software", "Notion", "Custom Blocks in beta",
     "Notion users can now build their own blocks, database views or full-page tools on top of their Notion data, "
     "using Notion Agent or a coding agent of their choice. The feature is in beta since mid-December.",
     ["https://www.notion.com/releases/2026-12-16"]),
]


def item_html(segment, type_, vendor, headline, blurb):
    tags = chip(segment, SEGMENT_BG) + "&nbsp;" + chip(type_, TYPE_BG)
    return f"<p>{tags}</p>\n<h2>{vendor}: {headline}</h2>\n<p>{blurb}</p>{FONTS}"


def upload_heatmap(s):
    """Upload the heatmap (palette PNG, about 100 KB) and return its public URL."""
    im = Image.open(HEATMAP).convert("RGB").quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    opts = {"access": "PUBLIC_NOT_INDEXABLE", "overwrite": False, "duplicateValidationStrategy": "NONE"}
    s2 = copy.copy(s)
    s2.headers = {k: v for k, v in s.headers.items() if k.lower() != "content-type"}
    r = s2.post("https://api.hubapi.com/files/v3/files", timeout=120,
                files={"file": ("capability-heatmap-email.png", buf.getvalue(), "image/png")},
                data={"folderPath": FOLDER, "options": json.dumps(opts)})
    if r.status_code >= 400:
        sys.exit(f"upload -> {r.status_code}: {r.text[:500]}")
    j = r.json()
    return j.get("url") or j["defaultHostingUrl"], Image.open(HEATMAP).size


def build(content, heatmap_url, heatmap_size):
    widgets, sections = content["widgets"], content["flexAreas"]["main"]["sections"]
    # Header: welcome line instead of the date, then a short welcome text after the legend.
    head = next(w for w in widgets.values() if "Your quarterly update" in (w.get("body", {}).get("html") or ""))
    h = head["body"]["html"]
    h = re.sub(r"(<p[^>]*>).*?(</p>)", rf"\g<1>{WELCOME_LINE}\g<2>", h, count=1, flags=re.S)
    h = h.replace(FONTS, f'<p style="text-align: center;">{WELCOME_TEXT}</p>{FONTS}')
    head["body"]["html"] = h
    widgets["preview_text"]["body"]["value"] = PREVIEW
    # Heatmap image right above "Highlights" (same module as the logo).
    logo = next(w for w in widgets.values() if w.get("body", {}).get("path") == "@hubspot/image_email")
    img = copy.deepcopy(logo)
    img["name"] = img["id"] = "module_welcome_heatmap"
    w, h_ = heatmap_size
    img["body"]["img"] = {"alt": HEATMAP_ALT, "src": heatmap_url, "width": 600, "height": round(600 * h_ / w)}
    img["body"].pop("link", None)
    img["body"]["hs_wrapper_css"] = {"padding-bottom": "10px", "padding-left": "0px",
                                     "padding-right": "0px", "padding-top": "10px"}
    widgets[img["id"]] = img
    # Sections: heading, accent bar, item, divider -> heading, accent bar, (item, divider) x n
    for sec in sections:
        col = sec["columns"][0]
        ids = col["widgets"]
        hi = next((i for i, wid in enumerate(ids)
                   if re.search(r"<h1>(Highlights|Updates)</h1>", widgets[wid]["body"].get("html") or "")), None)
        if hi is None:
            continue
        name = re.search(r"<h1>(\w+)</h1>", widgets[ids[hi]]["body"]["html"]).group(1)
        items = [it for it in ITEMS if it[0] == name]
        item_tpl, div_tpl = widgets.pop(ids[hi + 2]), widgets[ids[hi + 3]]
        new = []
        for n, (_, seg, typ, vendor, headline, blurb, _src) in enumerate(items):
            iw = copy.deepcopy(item_tpl)
            iw["name"] = iw["id"] = f"module_welcome_{name.lower()}_{n}"
            iw["body"]["html"] = item_html(seg, typ, vendor, headline, blurb)
            widgets[iw["id"]] = iw
            new.append(iw["id"])
            if n < len(items) - 1:
                dw = copy.deepcopy(div_tpl)
                dw["name"] = dw["id"] = f"module_welcome_{name.lower()}_div{n}"
                widgets[dw["id"]] = dw
                new.append(dw["id"])
            else:
                new.append(ids[hi + 3])
        before = ids[:hi]
        if name == "Highlights":
            before = before + [img["id"]]
        col["widgets"] = before + ids[hi:hi + 2] + new + ids[hi + 4:]
    counts = {n: sum(it[0] == n for it in ITEMS) for n in ("Highlights", "Updates")}
    if counts != {"Highlights": 3, "Updates": 7}:
        sys.exit(f"expected 3 highlights and 7 updates, got {counts}")
    for sec in sections:
        for col in sec["columns"]:
            for wid in col["widgets"]:
                html = widgets[wid].get("body", {}).get("html") or ""
                if wid.startswith("module_welcome_") and "<a " in html:
                    sys.exit(f"link left in {wid}")
    return content


def welcome_text(period):
    return ("Thank you for signing up. Every quarter, this newsletter sums up what changed at the project management "
            "vendors we track. To start, here is how the tools compare across nine capability groups, followed by our "
            f"latest issue: a selection of vendor updates {period}.")


def decorate(content, heatmap_url, heatmap_size, text):
    """Welcome header (welcome line instead of the date, text after the legend) and the heatmap above Highlights."""
    widgets, sections = content["widgets"], content["flexAreas"]["main"]["sections"]
    head = next(w for w in widgets.values() if "Your quarterly update" in (w.get("body", {}).get("html") or ""))
    h = head["body"]["html"]
    h = re.sub(r"(<p[^>]*>).*?(</p>)", rf"\g<1>{WELCOME_LINE}\g<2>", h, count=1, flags=re.S)
    head["body"]["html"] = h.replace(FONTS, f'<p style="text-align: center;">{text}</p>{FONTS}', 1)
    logo = next(w for w in widgets.values() if w.get("body", {}).get("path") == "@hubspot/image_email")
    img = copy.deepcopy(logo)
    img["name"] = img["id"] = "module_welcome_heatmap"
    w, h_ = heatmap_size
    img["body"]["img"] = {"alt": HEATMAP_ALT, "src": heatmap_url, "width": 600, "height": round(600 * h_ / w)}
    img["body"].pop("link", None)
    img["body"]["hs_wrapper_css"] = {"padding-bottom": "10px", "padding-left": "0px", "padding-right": "0px", "padding-top": "10px"}
    widgets[img["id"]] = img
    for sec in sections:
        ids = sec["columns"][0]["widgets"]
        hi = next((i for i, wid in enumerate(ids) if re.search(r"<h1>Highlights</h1>", widgets[wid].get("body", {}).get("html") or "")), None)
        if hi is not None:
            ids.insert(hi, img["id"])
            return content
    sys.exit("no Highlights section in the issue content")


def refresh_from_issue(a):
    """Welcome email = the quarter's issue + welcome header + heatmap, written into the live welcome email's draft."""
    from hubspot_draft import fill, grouped, issue_date, research_period
    s = session()
    master = call(s, "GET", f"{API}/{MASTER_ID}")
    groups = grouped(a.quarter, a.picks)
    content = fill(copy.deepcopy(master["content"]), groups, issue_date(a.quarter))
    url, size = ("https://example.invalid/heatmap.png", Image.open(HEATMAP).size) if a.dry_run else upload_heatmap(s)
    content = decorate(content, url, size, welcome_text(research_period(a.quarter)))
    n = len(groups["top"]) + len(groups["updates"])
    content["widgets"]["preview_text"]["body"]["value"] = f"How project management tools compare, plus {n} vendor updates from our latest issue"
    patch = {"subject": SUBJECT, "content": content}
    if a.dry_run:
        out = ROOT / "build" / "hubspot-welcome.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(patch, indent=1))
        print("dry run:", out, {k: len(v) for k, v in groups.items()})
        return
    cur = call(s, "GET", f"{API}/{WELCOME_ID}")
    if cur.get("name") != NAME:
        sys.exit(f"email {WELCOME_ID} is {cur.get('name')!r}, not {NAME!r}; refusing to change it")
    call(s, "PATCH", f"{API}/{WELCOME_ID}/draft", json=patch)
    if a.publish:
        call(s, "POST", f"{API}/{WELCOME_ID}/draft/push-live")
    done = call(s, "GET", f"{API}/{WELCOME_ID}/draft")
    print(json.dumps({"id": WELCOME_ID, "items": n, "published": bool(a.publish), "heatmap": url,
                      "edit": f"https://app-eu1.hubspot.com/email/147458920/edit/{WELCOME_ID}/content",
                      "draft_updated": done.get("updatedAt")}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="write build/hubspot-welcome.json, change nothing")
    ap.add_argument("--quarter", help="refresh the live welcome email from this edition's issue (needs --picks)")
    ap.add_argument("--picks")
    ap.add_argument("--publish", action="store_true", help="with --quarter: push the updated draft live")
    a = ap.parse_args()
    if a.quarter:
        if not a.picks:
            sys.exit("--quarter needs --picks")
        return refresh_from_issue(a)
    s = session()
    master = call(s, "GET", f"{API}/{MASTER_ID}")
    if a.dry_run:
        url, size = "https://example.invalid/heatmap.png", Image.open(HEATMAP).size
    else:
        url, size = upload_heatmap(s)
    content = build(copy.deepcopy(master["content"]), url, size)
    patch = {"name": NAME, "subject": SUBJECT, "content": content,
             "subscriptionDetails": {k: v for k, v in (master.get("subscriptionDetails") or {}).items()
                                     if k != "subscriptionName"},
             "to": master["to"]}
    if a.dry_run:
        out = ROOT / "build" / "hubspot-welcome.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(patch, indent=1))
        print("dry run:", out)
        return
    clone = call(s, "POST", f"{API}/clone", json={"id": MASTER_ID, "cloneName": NAME})
    if clone["id"] == MASTER_ID:
        sys.exit("clone returned the master id; refusing to PATCH the master")
    call(s, "PATCH", f"{API}/{clone['id']}", json=patch)
    done = call(s, "GET", f"{API}/{clone['id']}")
    print(json.dumps({"id": done["id"], "name": done["name"], "subject": done["subject"], "state": done["state"],
                      "heatmap": url, "edit": f"https://app-eu1.hubspot.com/email/147458920/edit/{done['id']}/content"}))


if __name__ == "__main__":
    main()
