"""Build the HubSpot email master "Newsletter EN: PM template" from the RE Ops master (docs/newsletter.md, 2026-12-17).

Copies "Newsletter EN: RE Ops template" (never edits it) and changes only the content, not the design:
- name, subject, date line and tagline ("Your quarterly update: Project Management Software");
- tag legend: Segment (the six segments of data/segments.yaml, short labels) and Type (Software, Service, Company,
  Webinar, Case study), same chip styles as the RE Ops legend;
- the sample items of the RE Ops issue: each section keeps ONE neutral placeholder item (same widgets), so the master
  shows the layout without renewable-energy content. The quarterly issue script replaces them with the picks;
- subscription type "Project Management" (id 4460044235). No recipients; nothing is sent or published.

  python3 scripts/hubspot_master.py [--dry-run]

Built 2026-12-17: HubSpot email id 541508562152. Running it again creates a second copy (nothing is renamed or deleted).

Auth: requests to api.hubapi.com get the service key from the cloud environment's network secret.
Outside the cloud environment, set HUBSPOT_SERVICE_KEY instead.
"""
import argparse
import json
import os
import pathlib
import re
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.hubapi.com/marketing/v3/emails"
SOURCE_ID = "505349735663"  # "Newsletter EN: RE Ops template" (monitoring newsletter master, read-only for us)
NAME = "Newsletter EN: PM template"
TITLE = "Project Management Software"
TAGLINE = f"Your quarterly update: {TITLE}"
SUBJECT = f"{TITLE}: January 2027"  # first issue; each issue sets its own subject
DATE_LINE = "Friday, 1&nbsp;January 2027"
PREVIEW = "Quarterly vendor updates on project management software"
SUBSCRIPTION_ID = "4460044235"  # "Project Management"
SEGMENTS = ["Work management", "Enterprise PPM", "Agencies", "Construction", "Software development", "DACH secure"]
TYPES = ["Software", "Service", "Company", "Webinar", "Case study"]
SEGMENT_BG, TYPE_BG = "#188d90", "#0b3c41"
FONTS = '{{ include_custom_fonts({"Oxygen":["Bold","Light","Regular"]}) }}'
SECTION_HEADINGS = {"Highlights", "Updates", "Product updates", "Company updates", "Company news"}
PLACEHOLDER = {"segment": "Work management", "type": "Software", "vendor": "Vendor",
               "headline": "Headline of the update",
               "blurb": "One or two sentences in our own words on what changed and why it matters."}


def session():
    s = requests.Session()
    s.headers["Content-Type"] = "application/json"
    if os.environ.get("HUBSPOT_SERVICE_KEY"):
        s.headers["Authorization"] = "Bearer " + os.environ["HUBSPOT_SERVICE_KEY"]
    return s


def call(s, method, url, **kw):
    r = s.request(method, url, timeout=60, **kw)
    if r.status_code >= 400:
        sys.exit(f"HubSpot {method} {url} -> {r.status_code}: {r.text[:500]}")
    return r.json() if r.text else {}


def chip(label, bg, size=None):
    style = f"background-color: {bg}; color: #ffffff;" + (f" font-size: {size}px;" if size else "")
    return f'<span style="{style}">&nbsp;{label}&nbsp;</span>'


def legend_html():
    seg = "&nbsp;".join(chip(v, SEGMENT_BG, 12) for v in SEGMENTS)
    typ = "&nbsp;".join(chip(v, TYPE_BG, 12) for v in TYPES)
    return (f'<p style="text-align: center; font-size: 12px; line-height: 2;">Segment:&nbsp;{seg}'
            f' &nbsp;·&nbsp; Type:&nbsp;{typ}</p>')


def placeholder_html(p=PLACEHOLDER):
    tags = chip(p["segment"], SEGMENT_BG) + "&nbsp;" + chip(p["type"], TYPE_BG)
    return (f"<p>{tags}</p>\n<h2>{p['vendor']}: {p['headline']}</h2>\n"
            f'<p>{p["blurb"]} <a href="https://www.jbgai.com">Source: Website</a>&nbsp;</p>{FONTS}')


def heading(widget):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", widget.get("body", {}).get("html", "") or "", re.S)
    return re.sub(r"<[^>]+>|&nbsp;", "", m.group(1)).strip() if m else None


def rewrite(content):
    widgets = content["widgets"]
    # Sections: heading, accent bar, item, divider, ..., item, last divider -> heading, accent bar, item, last divider
    for sec in content["flexAreas"]["main"]["sections"]:
        col = sec["columns"][0]
        ids = col["widgets"]
        hi = next((i for i, w in enumerate(ids) if heading(widgets[w]) in SECTION_HEADINGS), None)
        if hi is None:
            continue
        head, rest = ids[:hi + 2], ids[hi + 2:]
        if len(rest) < 2:
            continue
        item, last_div = rest[0], rest[-1]
        for w in rest[1:-1]:
            widgets.pop(w)
        widgets[item]["body"]["html"] = placeholder_html()
        col["widgets"] = head + [item, last_div]
    # Date line, tagline and legend
    hits = 0
    for w in widgets.values():
        h = w.get("body", {}).get("html", "") or ""
        if "Your monthly update" not in h:
            continue
        hits += 1
        h = re.sub(r"(<p[^>]*>).*?(</p>)", rf"\g<1>{DATE_LINE}\g<2>", h, count=1, flags=re.S)
        h = re.sub(r"Your monthly update: [^<]*", TAGLINE, h, count=1)
        h = re.sub(r'<p[^>]*>\s*Asset:.*?</p>', lambda m: legend_html(), h, count=1, flags=re.S)
        w["body"]["html"] = h
    if hits != 1:
        sys.exit(f"expected one tagline module, found {hits}")
    if "preview_text" in widgets:
        widgets["preview_text"]["body"]["value"] = PREVIEW
    leftovers = [k for k in ("Renewable", "Solar", "BESS", "Asset:", "monthly") if k in json.dumps(content)]
    if leftovers:
        sys.exit(f"RE Ops text left in the copy: {leftovers}")
    return content


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="write build/hubspot-master.json, create nothing")
    a = ap.parse_args()
    s = session()
    src = call(s, "GET", f"{API}/{SOURCE_ID}")
    content = rewrite(src["content"])
    patch = {"name": NAME, "subject": SUBJECT, "content": content,
             "subscriptionDetails": {**(src.get("subscriptionDetails") or {}), "subscriptionId": SUBSCRIPTION_ID}}
    patch["subscriptionDetails"].pop("subscriptionName", None)
    patch["to"] = src["to"]  # no recipients, same graymail setting as the source (a clone resets it)
    if a.dry_run:
        out = ROOT / "build" / "hubspot-master.json"
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(patch, indent=1))
        print("dry run:", out)
        return
    clone = call(s, "POST", f"{API}/clone", json={"id": SOURCE_ID, "cloneName": NAME})
    call(s, "PATCH", f"{API}/{clone['id']}", json=patch)
    done = call(s, "GET", f"{API}/{clone['id']}")
    print(json.dumps({"id": done["id"], "name": done["name"], "subject": done["subject"], "state": done["state"],
                      "subscription": done.get("subscriptionDetails", {}).get("subscriptionName"),
                      "edit": f"https://app-eu1.hubspot.com/email/147458920/edit/{done['id']}/content"}))


if __name__ == "__main__":
    main()
