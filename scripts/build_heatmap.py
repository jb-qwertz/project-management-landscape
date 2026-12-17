#!/usr/bin/env python3
"""Render data/matrix.csv as a capability heatmap (SVG) in JBG brand colours.

Usage: python3 scripts/build_heatmap.py
Writes two versions (both maintained):
  analysis/capability-heatmap.svg          rows sorted by coverage (table stakes on top)
  analysis/capability-heatmap-grouped.svg  rows clustered in peer groups (CAPABILITY_GROUPS)
Columns = vendors, sorted by breadth. Each cell carries a glyph as well as a colour,
so the chart does not rely on colour alone.
Adapted from the monitoring-landscaping repo (read-only reference).
"""
import base64
import csv
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "matrix.csv"
OUT = ROOT / "analysis" / "capability-heatmap.svg"
OUT_GROUPED = ROOT / "analysis" / "capability-heatmap-grouped.svg"
LOGO = ROOT / "design" / "logo" / "jbg-advisory-logo.png"  # 2354 x 588 px
META_COLS = ("vendor", "scope_basis", "labels", "last_verified")
DISCLAIMER = ("The information is being updated as public vendor information evolves. "
              "If you are a vendor on this list and you wish an update on your appearance, "
              "please reach out directly.")

# JBG brand: #141D1E ink, #FFFFFF, #0B3C41 dark, #F2EFEA light bg, #188D90 signal, #BB2F78 highlight
INK, WHITE, DARK, LIGHT, TEAL, MAGENTA = "#141D1E", "#FFFFFF", "#0B3C41", "#F2EFEA", "#188D90", "#BB2F78"
STYLE = {  # value: (fill, glyph, glyph colour, label)
    "yes": (TEAL, "✓", WHITE, "Yes"),
    "partial": ("#8CC6C7", "half", DARK, "Partial"),
    "partial_diy": ("#D9ECEC", "diy", DARK, "Partial (DIY: built by the user)"),
    "no": (MAGENTA, "✕", WHITE, "No (explicitly stated)"),
    "not_stated": (LIGHT, "", INK, "Not stated"),
}
LABELS = {
    "segment_scale": "Company size focus", "ui_languages": "UI languages",
    "reference_customers": "Reference customers", "free_plan": "Free plan",
    "pricing_public": "Public pricing", "task_management": "Task management",
    "gantt_timeline": "Gantt / timeline", "kanban": "Kanban board", "agile_scrum": "Agile / Scrum",
    "dependencies": "Dependencies / critical path", "milestones": "Milestones",
    "resource_capacity": "Resource and capacity planning", "time_tracking": "Time tracking",
    "budget_costs": "Budgets and costs", "invoicing": "Invoicing",
    "portfolio_program": "Portfolio / program", "dashboards": "Dashboards",
    "progress_assessment": "Progress assessment", "data_analysis": "Data analysis / reports",
    "comments_chat": "Comments / chat", "file_sharing": "File sharing",
    "guest_access": "Guest / client access", "custom_views": "Custom views",
    "custom_fields": "Custom fields", "feature_arrangement": "Feature arrangement (modules)",
    "navigation_custom": "Navigation / sidebar customization", "automation": "Automation",
    "ai_features": "AI features", "ai_use": "Use of AI", "ai_chat_agents": "AI chat / agents",
    "web_saas": "Web / SaaS", "self_hosting": "Self-hosting / on-prem", "mobile_app": "Mobile app",
    "desktop_app": "Desktop app", "api": "API", "mcp": "MCP server", "integrations": "Integrations",
    "eu_hosting": "EU data hosting", "gdpr": "GDPR", "certifications": "Certifications (ISO, SOC 2, C5)",
    "sso": "SSO",
}
# Peer groups of related capabilities (Johannes, 2026-12-17). Inside a group, capabilities are
# sorted by coverage. Groups are ranked by their most prominent capability (highest Yes count),
# so e.g. "Self-hosting / on-prem" sits in the top group because "Web / SaaS" leads it.
CAPABILITY_GROUPS = [
    ("Planning", ["task_management", "gantt_timeline", "kanban", "dependencies", "milestones",
                  "agile_scrum"]),
    ("Hosting, security and compliance", ["web_saas", "sso", "certifications", "eu_hosting", "gdpr",
                                          "self_hosting"]),
    ("Interfaces and apps", ["api", "integrations", "mcp", "mobile_app", "desktop_app"]),
    ("Resources and money", ["resource_capacity", "time_tracking", "budget_costs", "invoicing"]),
    ("Portfolio and reporting", ["portfolio_program", "dashboards", "progress_assessment",
                                 "data_analysis"]),
    ("Collaboration", ["comments_chat", "file_sharing", "guest_access"]),
    ("Customization and automation", ["custom_fields", "custom_views", "automation",
                                      "feature_arrangement", "navigation_custom"]),
    ("AI", ["ai_features", "ai_use", "ai_chat_agents"]),
    ("Market and pricing", ["reference_customers", "pricing_public", "segment_scale",
                            "ui_languages", "free_plan"]),
]
# DIY counts less than native "partial" (agreed rating rule: DIY must not look capable).
SCORE = {"yes": 1.0, "partial": 0.5, "partial_diy": 0.25, "no": 0.0, "not_stated": 0.0}


def glyph_svg(cx, cy, glyph, color, size):
    """A centred glyph. "half" = half-filled circle; "diy" = small open circle with a dot."""
    r = size * 0.36
    if glyph == "half":
        return (f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='{color}' stroke-width='1.5'/>"
                f"<path d='M{cx} {cy - r} A{r} {r} 0 0 0 {cx} {cy + r} Z' fill='{color}'/>")
    if glyph == "diy":
        return (f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='{color}' stroke-width='1.5' "
                f"stroke-dasharray='2 2'/><circle cx='{cx}' cy='{cy}' r='{r * 0.3}' fill='{color}'/>")
    return (f"<text x='{cx}' y='{cy + size * 0.36}' font-size='{size}' text-anchor='middle' "
            f"fill='{color}'>{glyph}</text>")


def logo_svg(width):
    logo_h = 34
    logo_w = round(logo_h * 2354 / 588)
    uri = "data:image/png;base64," + base64.b64encode(LOGO.read_bytes()).decode("ascii")
    return (f"<image x='{width - 16 - logo_w}' y='12' width='{logo_w}' height='{logo_h}' "
            f"href='{uri}'><title>JBG advisory</title></image>")


def load():
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    caps = [c for c in rows[0] if c not in META_COLS]
    return rows, caps


def coverage_key(rows, c):
    """Sort key: most Yes first, then most Partial."""
    return (-sum(r[c] == "yes" for r in rows), -sum(r[c] == "partial" for r in rows))


def grouped_caps(rows, caps):
    """Peer groups in rank order: [(group name, [capabilities sorted by coverage])]."""
    grouped = [c for _, members in CAPABILITY_GROUPS for c in members]
    if sorted(grouped) != sorted(caps):
        raise SystemExit(f"CAPABILITY_GROUPS out of sync with matrix: "
                         f"{sorted(set(grouped) ^ set(caps))}")
    groups = [(name, sorted(members, key=lambda c: coverage_key(rows, c)))
              for name, members in CAPABILITY_GROUPS]
    return sorted(groups, key=lambda g: coverage_key(rows, g[1][0]))


def row_layout(groups, top, pitch, header):
    """Y positions: [(kind, y, payload)] with kind "group" (label) or "cap"; returns rows, end y."""
    out, y = [], top
    for name, members in groups:
        out.append(("group", y, name))
        y += header
        for c in members:
            out.append(("cap", y, c))
            y += pitch
        y += 6
    return out, y


def main():
    rows, caps = load()
    caps.sort(key=lambda c: coverage_key(rows, c))
    rows.sort(key=lambda r: (-sum(SCORE[r[c]] for c in caps), r["vendor"].lower()))
    render(rows, [(None, caps)], OUT,
           "Rows sorted by coverage (table stakes on top). Columns sorted by breadth. Not stated is not No.")
    render(rows, grouped_caps(rows, caps), OUT_GROUPED,
           "Rows clustered in peer groups; groups ranked by their most common capability. "
           "Columns sorted by breadth. Not stated is not No.")


def render(rows, groups, out_path, subtitle):
    caps = [c for _, members in groups for c in members]

    last_update = max(r["last_verified"] for r in rows)  # ISO dates sort as text
    cell, gap, left, top = 22, 2, 230, 190
    header = 22 if groups[0][0] else 0
    layout, end_y = (row_layout(groups, top, cell + gap, header) if header
                     else ([("cap", top + i * (cell + gap), c) for i, c in enumerate(caps)],
                           top + len(caps) * (cell + gap)))
    width = left + len(rows) * (cell + gap) + 60
    height = end_y + 100
    font = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
           f"viewBox='0 0 {width} {height}' {font}>",
           f"<title>Capability heatmap: {len(rows)} vendors x {len(caps)} capabilities</title>",
           f"<rect width='100%' height='100%' fill='{WHITE}'/>",
           f"<text x='16' y='26' font-size='16' font-weight='600' fill='{DARK}'>"
           f"Project management software: capability coverage, {len(rows)} vendors</text>",
           logo_svg(width),
           f"<text x='16' y='44' font-size='11' fill='{INK}'>{escape(subtitle)}</text>",
           f"<text x='16' y='62' font-size='11' fill='{INK}'>Source: research with public "
           f"information. Last update: {last_update}.</text>"]
    for j, r in enumerate(rows):
        x = left + j * (cell + gap) + cell / 2
        out.append(f"<text x='{x}' y='{top - 8}' font-size='11' fill='{INK}' "
                   f"transform='rotate(-55 {x} {top - 8})'>{escape(r['vendor'])}</text>")
    for kind, y, c in layout:
        if kind == "group":
            out.append(f"<text x='16' y='{y + 15}' font-size='11' font-weight='700' fill='{TEAL}' "
                       f"letter-spacing='0.5'>{escape(c.upper())}</text>"
                       f"<line x1='16' x2='{left + len(rows) * (cell + gap) - gap}' y1='{y + 19}' "
                       f"y2='{y + 19}' stroke='{TEAL}' stroke-width='0.75'/>")
            continue
        n_yes = sum(r[c] == "yes" for r in rows)
        out.append(f"<text x='{left - 8}' y='{y + cell / 2 + 4}' font-size='11' text-anchor='end' "
                   f"fill='{INK}'>{escape(LABELS.get(c, c))} ({n_yes})</text>")
        for j, r in enumerate(rows):
            fill, glyph, gcol, label = STYLE[r[c]]
            x = left + j * (cell + gap)
            out.append(f"<g><title>{escape(r['vendor'])} · {escape(LABELS.get(c, c))}: {label}</title>"
                       f"<rect x='{x}' y='{y}' width='{cell}' height='{cell}' rx='4' fill='{fill}'/>")
            if glyph:
                out.append(glyph_svg(x + cell / 2, y + cell / 2, glyph, gcol, 13))
            out.append("</g>")
    ly = end_y + 24
    lx = 16
    for fill, glyph, gcol, label in STYLE.values():
        out.append(f"<rect x='{lx}' y='{ly}' width='18' height='18' rx='4' fill='{fill}' "
                   f"stroke='{DARK}' stroke-width='0.5'/>")
        if glyph:
            out.append(glyph_svg(lx + 9, ly + 9, glyph, gcol, 12))
        out.append(f"<text x='{lx + 24}' y='{ly + 14}' font-size='11' fill='{INK}'>{label}</text>")
        lx += 40 + len(label) * 6
    out.append(f"<text x='16' y='{ly + 38}' font-size='11' fill='{INK}'>(n) = vendors with Yes. "
               "Breadth score: Yes 1, Partial 0.5, Partial (DIY) 0.25.</text>")
    out.append(f"<text x='16' y='{ly + 60}' font-size='11' font-style='italic' fill='{INK}'>"
               f"{escape(DISCLAIMER)}</text>")
    out.append("</svg>")
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Wrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
