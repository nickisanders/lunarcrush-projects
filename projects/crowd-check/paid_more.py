#!/usr/bin/env python3
"""The more people an airdrop pays, the smaller the share of them that stays.

Each dot is one token: how many addresses it ever paid against how many of
them still hold a balance. Crowd size is on a log axis because the field
runs from four figures to seven, and on a linear one every token under a
hundred thousand recipients would stack into a single column while a few
giants decided the slope.

The bars are the median of each decade of crowd size, which is the claim in
a form that survives the scatter. The scatter is left in rather than drawn
over, because r = -0.39 is a tendency and a chart of four medians alone
would read as a law.

Three alternatives are tested on the figure rather than waved at. Age,
since the biggest drops are also the oldest and the two run together at
0.38. Immobility, since a wallet that cannot pay gas cannot leave and a
token nobody can sell keeps its crowd by default. Strictness, since
retention counts any balance above zero at all.

Only the first two can be settled here. The strict measure exists for 51
tokens spanning 2.13 decades of crowd size against the full field's 3.72,
and a correlation measured across a narrower field is not comparable, so
the footer reports that rather than claiming the finding either way.

Reads out/size-retention.json.

Usage: python3 paid_more.py
"""

import json
import math
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path.home() / "proof-of-crowd-tools" / "out"
SHARP = Path.home() / "lunarcrush-projects/projects/crowd-size/node_modules/sharp"
FONT = "Charter, Georgia, serif"
MONO = "Menlo, ui-monospace, monospace"
GROUND, INK, SUB, RULE = "#ffffff", "#15171c", "#6e6a60", "#ded8cd"
TRACK, BRAND, HOT = "#f2efe8", "#1b3a6b", "#a33228"

W = 1240
L, R = 60, 1180


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# Per-character widths read back off a render: Charter sets at about 0.415 of
# its point size and 0.53 bold. A line that will not fit says so at render
# time instead of being drawn clipped.
def fits(x, size, s, weight=400, rt=None):
    rt = R if rt is None else rt
    width = len(str(s)) * size * (0.53 if weight >= 700 else 0.415)
    if width > rt - x:
        over = int((width - (rt - x)) / (size * 0.415))
        print(f"  WARNING: {size}px line runs ~{over} characters past the "
              f"margin: {str(s)[:60]}...", flush=True)


def txt(x, y, size, fill, s, weight=400, anchor="start", font=None, rt=None):
    if anchor == "start" and font is None:
        fits(x, size, s, weight, rt)
    return (f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}" '
            f'font-weight="{weight}" text-anchor="{anchor}" '
            f'font-family="{font or FONT}">{esc(s)}</text>')


def render(name, w, h, body, scale=2):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="{GROUND}"/>'
           f'{body}</svg>')
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / f"{name}.svg").write_text(svg)
    subprocess.run(["node", "-e",
        f"const s=require('{SHARP}');s('{HERE}/out/{name}.svg',{{density:144}})"
        f".resize({w*scale},{h*scale}).png().toFile('{HERE}/out/{name}.png')"
        f".then(i=>console.log('  {name}.png',i.width+'x'+i.height));"], check=True)


doc = json.loads((ROOT / "size-retention.json").read_text())
rows = doc["per_token"]
drawn = [b for b in doc["bands"] if b["drawn"]]

# Named by rule, so the labels cannot be a selection: the largest crowd, the
# best retention among crowds of a hundred thousand or more, the worst of
# those, and the top of the whole field.
big = [r for r in rows if r["n"] >= 1e5]
biggest = max(rows, key=lambda r: r["n"])
best_big = max(big, key=lambda r: r["raw"])
worst_big = min(big, key=lambda r: r["raw"])
top = max(rows, key=lambda r: r["raw"])
NAMED = {r["sym"]: r for r in (biggest, best_big, worst_big, top)}

X0, X1 = 3.0, math.log10(max(r["n"] for r in rows)) + 0.15
PX, PW = L + 76, R - (L + 76) - 10
PY, PH = 274, 330


def px(n):
    return PX + (math.log10(n) - X0) / (X1 - X0) * PW


def py(v):
    return PY + PH - v * PH


b = [txt(L, 58, 37, INK, "Every extra person an airdrop pays is a", 700),
     txt(L, 98, 37, INK, "person less likely to still be there.", 700),
     txt(L, 138, 20, SUB,
         f"{doc['tokens']} tokens. Addresses the airdrop paid, against the "
         f"share of them still holding a balance."),
     txt(L, 166, 20, SUB,
         f"Crowd size runs across {doc['strict']['decades_all']:.1f} decades, "
         f"so it is drawn on a log axis. Each bar is a decade's median."),
     txt(L, 194, 20, SUB,
         f"r = {doc['r']:.2f} across the field, and {doc['r_partial_age']:.2f} "
         f"with age held constant.")]

for v in (0.0, 0.25, 0.5, 0.75, 1.0):
    b.append(f'<line x1="{PX}" y1="{py(v):.0f}" x2="{R}" y2="{py(v):.0f}" '
             f'stroke="{RULE if v else INK}" stroke-width="{1 if v else 2}"/>')
    b.append(txt(PX - 14, py(v) + 6, 17, SUB, f"{v*100:.0f}%", 400, "end",
                 MONO))

for d in range(3, int(X1) + 1):
    x = px(10 ** d)
    if x > R:
        continue
    b.append(f'<line x1="{x:.0f}" y1="{PY+PH}" x2="{x:.0f}" y2="{PY+PH+7}" '
             f'stroke="{SUB}" stroke-width="1"/>')
    lab = {3: "1,000", 4: "10,000", 5: "100,000",
           6: "1 million", 7: "10 million"}[d]
    b.append(txt(x, PY + PH + 30, 17, SUB, lab, 400, "middle", MONO))
b.append(txt(PX, PY + PH + 60, 18, SUB, "addresses the airdrop paid"))

# Band medians behind the dots, so a token never disappears under one.
for bd in drawn:
    x0, x1 = px(bd["lo"]), min(px(bd["hi"]), R)
    y = py(bd["median"])
    b.append(f'<rect x="{x0:.0f}" y="{y:.0f}" width="{x1-x0:.0f}" '
             f'height="{PY+PH-y:.0f}" fill="{TRACK}"/>')
    b.append(f'<line x1="{x0:.0f}" y1="{y:.0f}" x2="{x1:.0f}" y2="{y:.0f}" '
             f'stroke="{HOT}" stroke-width="3"/>')
    # The dots are dense enough here that a bare label lands on one, so
    # each sits on a patch of the page rather than over the scatter.
    cx, lab = (x0 + x1) / 2, f"{bd['median']*100:.1f}%"
    bw = max(len(lab) * 21 * 0.53, len(f"{bd['tokens']} tokens") * 17 * 0.415)
    b.append(f'<rect x="{cx - bw/2 - 8:.0f}" y="{y - 56:.0f}" '
             f'width="{bw + 16:.0f}" height="50" fill="{GROUND}"/>')
    b.append(txt(cx, y - 14, 21, HOT, lab, 700, "middle"))
    b.append(txt(cx, y - 38, 17, SUB,
                 f"{bd['tokens']} tokens", 400, "middle"))

for r in rows:
    named = r["sym"] in NAMED
    b.append(f'<circle cx="{px(r["n"]):.1f}" cy="{py(r["raw"]):.1f}" '
             f'r="{6 if named else 4.5}" fill="{HOT if named else BRAND}" '
             f'fill-opacity="{1 if named else 0.5}"/>')
for r in NAMED.values():
    x, y = px(r["n"]), py(r["raw"])
    left = x > PX + PW * 0.72
    b.append(txt(x + (-12 if left else 12), y + 6, 19, INK,
                 f"${r['sym']}", 700, "end" if left else "start"))

y = PY + PH + 104
m = doc["mobility"]
call = [
    f"Big drops are the old ones, running together at r = "
    f"{doc['r_size_age']:.2f}. Holding age constant takes the gradient "
    f"from {doc['r']:.2f} to {doc['r_partial_age']:.2f},",
    f"and it reads {doc['halves']['older']['r']:.2f} inside each half of "
    f"the field on its own.",
    f"Big drops also hold more wallets that cannot pay gas "
    f"(r = {m['r_size_immobile']:.2f}), which props their retention up "
    f"rather than down.",
    f"Counting only the wallets that could have left reads "
    f"{m['r_mobile_only']:.2f}.",
    f"Jackknife [{doc['jackknife'][0]:.2f}, {doc['jackknife'][1]:.2f}], so "
    f"no single token carries it. Spearman {doc['spearman']:.2f}.",
]
BH = 52 + len(call) * 28 + 22
b.append(f'<rect x="{L}" y="{y}" width="{R-L}" height="{BH}" fill="#fbf7ef"/>')
b.append(f'<rect x="{L}" y="{y}" width="5" height="{BH}" fill="{HOT}"/>')
b.append(txt(L + 26, y + 40, 24, INK,
             "The two obvious objections make the gradient steeper.", 700,
             rt=R - 26))
for i, line in enumerate(call):
    b.append(txt(L + 26, y + 76 + i * 28, 20, SUB, line, rt=R - 26))

y += BH + 36
b.append(f'<line x1="{L}" y1="{y}" x2="{R}" y2="{y}" stroke="{RULE}" stroke-width="2"/>')
s_ = doc["strict"]
notes = [
    f"${biggest['sym']} paid {biggest['n']:,} addresses and kept "
    f"{biggest['raw']*100:.1f}% of them. ${top['sym']} paid {top['n']:,} "
    f"and kept {top['raw']*100:.1f}%.",
    f"Size is a tendency and not a rule. ${best_big['sym']} holds "
    f"{best_big['raw']*100:.1f}% across {best_big['n']:,} recipients, "
    f"${worst_big['sym']} {worst_big['raw']*100:.1f}% across "
    f"{worst_big['n']:,}.",
    f"Retention counts any balance above zero. On the {s_['tokens']} tokens "
    f"with a stricter read, still holding most of the receipt, it is "
    f"{s_['r_strict']:.2f}.",
    f"That sample spans {s_['decades']:.1f} decades of crowd size against "
    f"{s_['decades_all']:.1f} here and drops the small tokens, where raw on "
    f"the same {s_['tokens']} reads {s_['r_raw_same_tokens']:.2f}.",
    f"No bar runs past a million because only "
    f"{sum(bd['tokens'] for bd in doc['bands'] if not bd['drawn'])} tokens "
    f"are up there, which is too few for a median to mean anything. Their "
    f"dots are drawn.",
]
for i, n in enumerate(notes):
    b.append(txt(L, y + 32 + i * 26, 19, SUB, n))
b.append(txt(R, y + 32 + len(notes) * 26, 19, SUB,
             f"measured {doc['measured']}  \u00b7  @nickisanders", 400, "end"))

H = y + 64 + len(notes) * 26
render("paid_more", W, H, "".join(b))
print(f"  {doc['tokens']} tokens, r={doc['r']:+.2f}, bands "
      + ", ".join(f"{bd['median']*100:.1f}%" for bd in drawn))
