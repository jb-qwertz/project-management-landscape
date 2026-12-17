#!/usr/bin/env python3
"""Build the segment views from data/segments.yaml and data/matrix.csv.

Usage: python3 scripts/build_segments.py
Writes:
  data/segment_matrix.csv       share of members with Yes per segment and capability
  analysis/segment-heatmap.svg  segments (columns) x capabilities (rows, in peer groups), JBG
                                colours, with a legend of segment members on the right
  analysis/segments.md          generated tables: members, strengths, gaps per segment
The EU-hosting view is a filter (eu_hosting == yes), shown as an extra column.
"""
import csv
from html import escape
from pathlib import Path

import yaml

from build_heatmap import (DARK, DISCLAIMER, INK, LABELS, LIGHT, TEAL, WHITE, grouped_caps, load,
                           logo_svg, row_layout)

ROOT = Path(__file__).resolve().parent.parent
SEGMENTS = ROOT / "data" / "segments.yaml"
OUT_CSV = ROOT / "data" / "segment_matrix.csv"
OUT_SVG = ROOT / "analysis" / "segment-heatmap.svg"
OUT_MD = ROOT / "analysis" / "segments.md"
STRONG, WEAK = 0.75, 0.25  # share of members with Yes


def slug_to_vendor():
    names = {}
    for path in (ROOT / "vendors").glob("*.md"):
        meta = yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])
        names[meta["slug"]] = meta["vendor"]
    return names


def mix(share):
    """Interpolate LIGHT -> TEAL by share (0..1)."""
    a = tuple(int(LIGHT[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(TEAL[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * share):02X}" for x, y in zip(a, b))


def main():
    rows, caps = load()
    by_vendor = {r["vendor"]: r for r in rows}
    names = slug_to_vendor()
    spec = yaml.safe_load(SEGMENTS.read_text(encoding="utf-8"))["segments"]
    groups = []
    for seg in spec:
        members = [names[m["slug"]] for m in seg["members"]]
        missing = [m for m in members if m not in by_vendor]
        if missing:
            raise SystemExit(f"{seg['id']}: not in matrix: {missing}")
        groups.append((seg["name"], members, seg))
    eu = [r["vendor"] for r in rows if r["eu_hosting"] == "yes"]
    groups.append(("EU hosting (filter)", eu, None))

    share = {}
    for name, members, _ in groups:
        for c in caps:
            share[name, c] = sum(by_vendor[m][c] == "yes" for m in members) / len(members)

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["capability"] + [f"{g[0]} (n={len(g[1])})" for g in groups])
        for c in caps:
            w.writerow([c] + [f"{share[g[0], c]:.2f}" for g in groups])

    caps_sorted = sorted(caps, key=lambda c: -sum(r[c] == "yes" for r in rows))
    last_update = max(r["last_verified"] for r in rows)
    cell_w, cell_h, gap, left, top = 104, 20, 2, 230, 170
    layout, end_y = row_layout(grouped_caps(rows, caps), top, cell_h + gap, 22)
    grid_right = left + len(groups) * (cell_w + gap) - gap
    legend_x, legend_w = grid_right + 28, 300
    width = legend_x + legend_w + 16
    font = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"

    # Legend: each segment with its vendors, wrapped to the legend width.
    legend, ly = [], top - 34
    legend.append(f"<text x='{legend_x}' y='{ly}' font-size='12' font-weight='700' fill='{DARK}'>"
                  "Segments and their vendors</text>")
    ly += 22
    for name, members, _ in groups:
        legend.append(f"<text x='{legend_x}' y='{ly}' font-size='11' font-weight='600' fill='{TEAL}'>"
                      f"{escape(name)} (n={len(members)})</text>")
        ly += 15
        line = ""
        for v in sorted(members, key=str.lower):
            part = f"{line}, {v}" if line else v
            if len(part) > 50 and line:
                legend.append(f"<text x='{legend_x}' y='{ly}' font-size='11' fill='{INK}'>"
                              f"{escape(line)},</text>")
                ly += 14
                line = v
            else:
                line = part
        legend.append(f"<text x='{legend_x}' y='{ly}' font-size='11' fill='{INK}'>{escape(line)}</text>")
        ly += 22
    height = max(end_y, ly) + 60

    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
           f"viewBox='0 0 {width} {height}' {font}>",
           f"<title>Segment heatmap: {len(groups)} views x {len(caps)} capabilities</title>",
           f"<rect width='100%' height='100%' fill='{WHITE}'/>",
           f"<text x='16' y='26' font-size='16' font-weight='600' fill='{DARK}'>"
           "Project management software: capability coverage by segment</text>",
           f"<text x='16' y='46' font-size='16' font-weight='600' fill='{DARK}'>"
           "This is what you can expect from each segment:</text>",
           logo_svg(width),
           f"<text x='16' y='66' font-size='11' fill='{INK}'>Cell = members with Yes / members. "
           "Rows clustered in peer groups. Vendors can sit in several segments. "
           "Not stated is not No.</text>",
           f"<text x='16' y='84' font-size='11' fill='{INK}'>Source: research with public "
           f"information. Last update: {last_update}.</text>"]
    for j, (name, members, _) in enumerate(groups):
        x = left + j * (cell_w + gap) + cell_w / 2
        words, line = [], ""
        for word in f"{name} (n={len(members)})".split():
            if len(line) + len(word) > 14 and line:
                words.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        words.append(line)
        for k, text in enumerate(words):
            y = top - 10 - (len(words) - 1 - k) * 13
            out.append(f"<text x='{x}' y='{y}' font-size='11' font-weight='600' text-anchor='middle' "
                       f"fill='{DARK}'>{escape(text)}</text>")
    for kind, y, c in layout:
        if kind == "group":
            out.append(f"<text x='16' y='{y + 15}' font-size='11' font-weight='700' fill='{TEAL}' "
                       f"letter-spacing='0.5'>{escape(c.upper())}</text>"
                       f"<line x1='16' x2='{grid_right}' y1='{y + 19}' y2='{y + 19}' "
                       f"stroke='{TEAL}' stroke-width='0.75'/>")
            continue
        out.append(f"<text x='{left - 8}' y='{y + cell_h / 2 + 4}' font-size='11' text-anchor='end' "
                   f"fill='{INK}'>{escape(LABELS.get(c, c))}</text>")
        for j, (name, members, _) in enumerate(groups):
            s = share[name, c]
            n = round(s * len(members))
            x = left + j * (cell_w + gap)
            txt = WHITE if s >= 0.5 else INK
            out.append(f"<g><title>{escape(name)} · {escape(LABELS.get(c, c))}: {n} of {len(members)} Yes"
                       f"</title><rect x='{x}' y='{y}' width='{cell_w}' height='{cell_h}' rx='3' "
                       f"fill='{mix(s)}'/><text x='{x + cell_w / 2}' y='{y + cell_h / 2 + 4}' "
                       f"font-size='11' text-anchor='middle' fill='{txt}'>{n}/{len(members)}</text></g>")
    out += legend
    out.append(f"<text x='16' y='{max(end_y, ly) + 26}' font-size='11' font-style='italic' "
               f"fill='{INK}'>{escape(DISCLAIMER)}</text>")
    out.append("</svg>")
    OUT_SVG.write_text("\n".join(out) + "\n", encoding="utf-8")

    md = ["# Segment views", "",
          f"Generated by `scripts/build_segments.py` from `data/segments.yaml` and `data/matrix.csv` "
          f"(last update {last_update}). Do not edit by hand.", "",
          "![Segment heatmap](segment-heatmap.svg)", "",
          f"**How to read this.** Strength = at least {STRONG:.0%} of members state Yes. "
          f"Gap = at most {WEAK:.0%} state Yes (often \"Not stated\", which is not \"No\"). "
          "Vendors can sit in several segments. Confidence: High (counted from the specs).", ""]
    for name, members, seg in groups:
        md += [f"## {name} ({len(members)} vendors)", ""]
        if seg:
            md += [f"**Rule:** {seg['rule']}", ""]
            extra = [m for m in seg["members"] if m["basis"] != "approved"]
            md += [f"**Members:** {', '.join(sorted(members, key=str.lower))}", ""]
            for m in extra:
                md += [f"- {names[m['slug']]} added: {m['basis']}"]
            if extra:
                md += [""]
        else:
            md += ["**Rule:** EU data hosting = Yes in the matrix (filter across all segments).", "",
                   f"**Members:** {', '.join(sorted(members, key=str.lower))}", ""]
        strong = [c for c in caps_sorted if share[name, c] >= STRONG]
        weak = [c for c in caps_sorted if share[name, c] <= WEAK]
        md += ["| Strengths (share Yes) | Gaps (share Yes) |", "|---|---|"]
        for k in range(max(len(strong), len(weak))):
            a = f"{LABELS[strong[k]]} ({share[name, strong[k]]:.0%})" if k < len(strong) else ""
            b = f"{LABELS[weak[k]]} ({share[name, weak[k]]:.0%})" if k < len(weak) else ""
            md.append(f"| {a} | {b} |")
        md.append("")
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}, {OUT_SVG.relative_to(ROOT)}, {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
