#!/usr/bin/env python3
"""Small, email-ready capability heatmap (welcome email, Johannes 2026-12-18).

The full heatmap (41 capabilities x 30 vendors) is unreadable at email width (600 px).
This version condenses it: rows = vendors (sorted by breadth), columns = the nine peer groups
of build_heatmap.CAPABILITY_GROUPS. Each cell shows the vendor's group score in percent
(Yes 1, Partial 0.5, Partial DIY 0.25, No and Not stated 0) as a number and a shade, so it
does not rely on colour alone.

Usage:
  python3 scripts/build_email_heatmap.py
  node scripts/render_svg_png.cjs analysis/capability-heatmap-email.svg analysis/capability-heatmap-email.png 2
Writes analysis/capability-heatmap-email.svg (600 px wide); the PNG is rendered at 2x (1200 px)
and shown at 600 px in the email.
"""
from html import escape

from build_heatmap import CAPABILITY_GROUPS, OUT, SCORE, load

OUT_EMAIL = OUT.with_name("capability-heatmap-email.svg")
INK, WHITE, DARK, LIGHT, TEAL = "#141D1E", "#FFFFFF", "#0B3C41", "#F2EFEA", "#188D90"
SHORT = {  # column labels, two lines each
    "Planning": ("Planning", ""),
    "Hosting, security and compliance": ("Hosting,", "security"),
    "Interfaces and apps": ("Interfaces", "and apps"),
    "Resources and money": ("Resources", "and money"),
    "Portfolio and reporting": ("Portfolio,", "reporting"),
    "Collaboration": ("Collabo-", "ration"),
    "Customization": ("Customi-", "zation"),
    "AI and automation": ("AI, auto-", "mation"),
    "Market and pricing": ("Market,", "pricing"),
}
BUCKETS = [  # (min score, fill, text colour, legend label)
    (0.75, TEAL, WHITE, "75 to 100"),
    (0.50, "#8CC6C7", DARK, "50 to 74"),
    (0.25, "#D9ECEC", DARK, "25 to 49"),
    (0.00, LIGHT, INK, "0 to 24"),
]
W, PAD, LABEL_W, ROW_H, HEAD_H = 600, 12, 128, 17, 40


def bucket(score):
    return next(b for b in BUCKETS if score >= b[0])


def main():
    rows, caps = load()
    groups = [(name, members) for name, members in CAPABILITY_GROUPS]
    grouped = [c for _, m in groups for c in m]
    if sorted(grouped) != sorted(caps):
        raise SystemExit("CAPABILITY_GROUPS out of sync with matrix")
    breadth = {r["vendor"]: sum(SCORE[r[c]] for c in caps) for r in rows}
    rows.sort(key=lambda r: (-breadth[r["vendor"]], r["vendor"].lower()))
    updated = max(r["last_verified"] for r in rows)

    col_w = (W - 2 * PAD - LABEL_W) / len(groups)
    top = 62
    grid_top = top + HEAD_H
    height = grid_top + ROW_H * len(rows) + 62
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{height}' "
           f"viewBox='0 0 {W} {height}' font-family='Segoe UI, Helvetica, Arial, sans-serif'>",
           f"<title>Capability coverage by group: {len(rows)} project management tools</title>",
           f"<rect width='100%' height='100%' fill='{WHITE}'/>",
           f"<text x='{PAD}' y='24' font-size='15' font-weight='600' fill='{DARK}'>"
           f"What {len(rows)} project management tools cover</text>",
           f"<text x='{PAD}' y='41' font-size='10' fill='{INK}'>Score per capability group in percent "
           "(Yes 1, Partial 0.5, Partial DIY 0.25). Not stated is not No.</text>",
           f"<text x='{PAD}' y='54' font-size='10' fill='{INK}'>Public vendor information, "
           f"last update {updated}. Tools sorted by overall breadth.</text>"]
    for j, (name, _) in enumerate(groups):
        cx = PAD + LABEL_W + col_w * j + col_w / 2
        l1, l2 = SHORT[name]
        out.append(f"<text x='{cx:.1f}' y='{grid_top - 20}' font-size='8.5' font-weight='600' "
                   f"text-anchor='middle' fill='{DARK}'>{escape(l1)}</text>")
        if l2:
            out.append(f"<text x='{cx:.1f}' y='{grid_top - 8}' font-size='8.5' font-weight='600' "
                       f"text-anchor='middle' fill='{DARK}'>{escape(l2)}</text>")
    for i, r in enumerate(rows):
        y = grid_top + ROW_H * i
        out.append(f"<text x='{PAD + LABEL_W - 6}' y='{y + 12}' font-size='10' text-anchor='end' "
                   f"fill='{INK}'>{escape(r['vendor'])}</text>")
        for j, (_, members) in enumerate(groups):
            score = sum(SCORE[r[c]] for c in members) / len(members)
            _, fill, fg, _ = bucket(score)
            x = PAD + LABEL_W + col_w * j
            out.append(f"<rect x='{x + 1:.1f}' y='{y + 1}' width='{col_w - 2:.1f}' height='{ROW_H - 2}' "
                       f"rx='2' fill='{fill}'/>")
            out.append(f"<text x='{x + col_w / 2:.1f}' y='{y + 12}' font-size='9' text-anchor='middle' "
                       f"fill='{fg}'>{round(score * 100)}</text>")
    ly = grid_top + ROW_H * len(rows) + 20
    x = PAD
    out.append(f"<text x='{x}' y='{ly + 9}' font-size='10' fill='{INK}'>Score:</text>")
    x += 38
    for _, fill, _, label in BUCKETS:
        out.append(f"<rect x='{x}' y='{ly}' width='12' height='12' rx='2' fill='{fill}' "
                   f"stroke='#C9D3D3' stroke-width='0.5'/>")
        out.append(f"<text x='{x + 16}' y='{ly + 10}' font-size='10' fill='{INK}'>{label}</text>")
        x += 22 + 6 * len(label)
    out.append(f"<text x='{PAD}' y='{ly + 32}' font-size='9' font-style='italic' fill='{INK}'>"
               "Updated as public vendor information evolves. Vendors who wish an update on their "
               "appearance, please reach out directly.</text>")
    out.append("</svg>")
    OUT_EMAIL.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {OUT_EMAIL.relative_to(OUT.parent.parent)}")


if __name__ == "__main__":
    main()
