#!/usr/bin/env python3
"""One reward board, four honest summaries, pointing in three directions.

Polymarket advertises a daily maker-reward rate per market. The board is
snapshotted once a day, so the obvious series is the total of those rates,
and it falls by most of itself across these weeks.

That total is an aggregate over a population that turns over, which is the
thing it cannot be read as. The usual repairs each break in their own way
and the chart draws all of them rather than picking the flattering one.

Chaining day to day on the markets common to each consecutive pair is the
textbook fix and it is the worst reading here. It banks every rise a market
makes and never sees the fall, because a market that ramps its rate before
an event resolves away afterwards and leaves the index holding the gain.
Fifty-four links of that compound into a number the board never did.

A fixed basket of the markets present at both ends has no chaining to
drift, and it answers a question about survivors rather than about the
board. It also lands on a handful of markets: three of them account for
more than the whole net change.

The median surviving market is the reading that says the quiet thing. Most
rates did not move at all.

Composition here is real turnover rather than an artefact of the paging
cap: of the paid markets that left the board, the overwhelming share had an
end date behind them, and the ones that could be truncation carried close
to nothing.

Writes out/four-readings.json and renders out/four_readings.png.

Usage: python3 four_readings.py
"""

import datetime as dt
import json
import statistics
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
HIST = HERE / "out" / "history"
OUT = HERE / "out" / "four-readings.json"
SHARP = Path.home() / "lunarcrush-projects/projects/crowd-size/node_modules/sharp"
FONT = "Charter, Georgia, serif"
MONO = "Menlo, ui-monospace, monospace"
GROUND, INK, SUB, RULE = "#ffffff", "#15171c", "#6e6a60", "#ded8cd"
TRACK, BRAND, HOT = "#f2efe8", "#1b3a6b", "#a33228"

W = 1240
L, R = 60, 1180


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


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


# ---- read the board -------------------------------------------------------
raw = {}
for p in sorted(HIST.glob("markets-live-*.json")):
    d = json.loads(p.read_text())
    m = d.get("markets") or {}
    # A run that came back with nothing is a failed collection, not an empty
    # board. It is kept as a known gap so the line breaks there instead of
    # diving to zero, which would be the steepest move in the series.
    raw[d["captured"][:10]] = {k: v["daily_rate"] for k, v in m.items()
                               if v.get("paid") and v.get("daily_rate")}
meta = {}
for p in sorted(HIST.glob("markets-live-*.json")):
    d = json.loads(p.read_text())
    meta[d["captured"][:10]] = d.get("markets") or {}

days = sorted(raw)
live = [d for d in days if raw[d]]
if len(live) < 30:
    raise SystemExit(f"  only {len(live)} usable snapshots; this is a series")
first, last = live[0], live[-1]

# ---- reading one: the headline total --------------------------------------
head = {d: sum(raw[d].values()) for d in live}

# ---- reading two: chained on consecutive common markets -------------------
chain, idx, prev = {}, 100.0, None
links = []
for d in live:
    if prev is None:
        chain[d] = idx
    else:
        common = set(raw[d]) & set(raw[prev])
        a = sum(raw[prev][k] for k in common)
        b = sum(raw[d][k] for k in common)
        if a:
            idx *= b / a
            links.append({"day": d, "from": prev, "ratio": b / a,
                          "common": len(common)})
        chain[d] = idx
    prev = d

# ---- reading three: a fixed basket of the survivors -----------------------
basket = sorted(set(raw[first]) & set(raw[last]))
b_a = sum(raw[first][k] for k in basket)
b_b = sum(raw[last][k] for k in basket)
deltas = sorted(((raw[last][k] - raw[first][k]), k) for k in basket)
net = b_b - b_a
top3 = sum(x for x, _ in deltas[-3:])

# ---- reading four: the median market in that basket -----------------------
ch = [raw[last][k] / raw[first][k] for k in basket if raw[first][k] > 0]
med = statistics.median(ch)
flat = sum(1 for x in ch if x == 1) / len(ch)
rose = sum(1 for x in ch if x > 1) / len(ch)

# ---- is the turnover real, or is it the paging cap? -----------------------
# Two different departures, and only one of them is what the paging cap
# could fake. A market absent from the later snapshot either resolved or
# was truncated out of view. A market still listed but no longer carrying a
# rate is the board deciding to stop paying it, which is not an artefact of
# anything and is counted on its own.
absent = [k for k in raw[first] if k not in meta[last]]
unpaid = [k for k in raw[first] if k in meta[last] and k not in raw[last]]
end_cut = dt.date.fromisoformat(last)
ended = truncatable = undated = 0
trunc_rate = 0.0
for k in absent:
    e = (meta[first].get(k) or {}).get("end")
    try:
        done = dt.date.fromisoformat(str(e)[:10]) <= end_cut
    except Exception:
        undated += 1
        continue
    if done:
        ended += 1
    else:
        truncatable += 1
        trunc_rate += raw[first][k]
gone_rate = sum(raw[first][k] for k in absent)
capped = sum(1 for d in live if len(meta[d]) >= 2100)

doc = {
    "first": first, "last": last, "snapshots": len(live),
    "failed_days": [d for d in days if not raw[d]],
    "capped_snapshots": capped, "cap": 2100,
    "headline": {"first": head[first], "last": head[last],
                 "change": head[last] / head[first] - 1,
                 "peak_day": max(head, key=head.get),
                 "peak": max(head.values()),
                 "from_peak": head[last] / max(head.values()) - 1},
    "markets": {"first": len(raw[first]), "last": len(raw[last]),
                "change": len(raw[last]) / len(raw[first]) - 1},
    "chained": {"end": chain[last], "change": chain[last] / 100 - 1,
                "links": len(links),
                "biggest": max(links, key=lambda x: x["ratio"])},
    "basket": {"markets": len(basket), "first": b_a, "last": b_b,
               "change": b_b / b_a - 1, "net": net,
               "top3": top3, "top3_share": top3 / net if net else None},
    "median": {"change": med - 1, "unchanged": flat, "rose": rose},
    "turnover": {"absent": len(absent), "rate_absent": gone_rate,
                 "ended": ended, "ended_share": ended / len(absent),
                 "undated": undated,
                 "truncatable": truncatable, "truncatable_rate": trunc_rate,
                 "still_listed_unpaid": len(unpaid),
                 "rate_unpaid": sum(raw[first][k] for k in unpaid)},
    "series": [{"day": d, "headline": head[d], "chained": chain[d]}
               for d in live],
}
OUT.write_text(json.dumps(doc, indent=1, sort_keys=True))

# ---- chart ----------------------------------------------------------------
import math

base = head[first]
pts = [(d, head[d] / base * 100, chain[d]) for d in live]
vals = [v for _, a, c in pts for v in (a, c)]
LO, HI = 10 ** math.floor(math.log10(min(vals))), \
    10 ** math.ceil(math.log10(max(vals)))
PX, PW = L + 76, R - (L + 76) - 10
PY, PH = 268, 326
ALLD = sorted(days)


def px(day):
    return PX + ALLD.index(day) / (len(ALLD) - 1) * PW


def py(v):
    return PY + PH - (math.log10(v) - math.log10(LO)) / \
        (math.log10(HI) - math.log10(LO)) * PH


b = [txt(L, 58, 37, INK, "The same board, down 62%, up 26% and", 700),
     txt(L, 98, 37, INK, "unchanged, all at the same time.", 700),
     txt(L, 138, 20, SUB,
         f"Polymarket's advertised maker-reward spend, {first} to {last}, "
         f"rebased so both lines start at 100."),
     txt(L, 166, 20, SUB,
         f"The board paid {doc['markets']['first']} markets at the start and "
         f"{doc['markets']['last']} at the end, so the population turns over "
         f"underneath the total."),
     txt(L, 194, 20, SUB,
         "Log scale, because the two readings end a factor of thirteen "
         "apart.")]

v = LO
while v <= HI + 1e-9:
    b.append(f'<line x1="{PX}" y1="{py(v):.0f}" x2="{R}" y2="{py(v):.0f}" '
             f'stroke="{RULE}" stroke-width="1"/>')
    b.append(txt(PX - 14, py(v) + 6, 17, SUB, f"{v:,.0f}", 400, "end", MONO))
    v *= 10
b.append(f'<line x1="{PX}" y1="{py(100):.0f}" x2="{R}" y2="{py(100):.0f}" '
         f'stroke="{INK}" stroke-width="2"/>')

for i, d in enumerate(ALLD):
    if i % 7 and i != len(ALLD) - 1:
        continue
    if 0 < len(ALLD) - 1 - i < 5:
        continue
    b.append(txt(px(d), PY + PH + 30, 17, SUB,
                 dt.date.fromisoformat(d).strftime("%b %-d"), 400,
                 "end" if i == len(ALLD) - 1 else "middle", MONO))

# A break rather than a join across the day that collected nothing.
for key, color, lab in ((1, BRAND, "headline total"),
                        (2, HOT, "chained same-market index")):
    runs, cur = [], []
    for d, a, c in pts:
        if cur and ALLD.index(d) - ALLD.index(cur[-1][0]) > 1:
            runs.append(cur)
            cur = []
        cur.append((d, a if key == 1 else c))
    runs.append(cur)
    for run in runs:
        pl = " ".join(f"{px(d):.1f},{py(v):.1f}" for d, v in run)
        b.append(f'<polyline points="{pl}" fill="none" stroke="{color}" '
                 f'stroke-width="2.5" stroke-linejoin="round"/>')
    endv = runs[-1][-1][1]
    b.append(txt(R, py(endv) + (-16 if key == 2 else 26), 19, color,
                 f"{lab}  {endv:,.0f}", 700, "end"))

y = PY + PH + 76
rows = [
    ("the headline total", f"{doc['headline']['change']:+.0%}",
     f"{doc['headline']['first']:,.0f}/day to "
     f"{doc['headline']['last']:,.0f}/day, and "
     f"{doc['headline']['from_peak']:+.0%} from the "
     f"{doc['headline']['peak_day']} peak"),
    ("chained on common markets", f"{doc['chained']['change']:+.0%}",
     f"{doc['chained']['links']} daily links, each banking a rise that "
     f"resolves away before it can fall"),
    (f"a fixed basket of the {doc['basket']['markets']} survivors",
     f"{doc['basket']['change']:+.0%}",
     f"three markets account for "
     f"{doc['basket']['top3_share']:.0%} of the net change"),
    ("the median surviving market", f"{doc['median']['change']:+.0%}",
     f"{doc['median']['unchanged']:.0%} did not change their rate at all, "
     f"{doc['median']['rose']:.0%} raised it"),
]
BH = 52 + len(rows) * 36 + 16
b.append(f'<rect x="{L}" y="{y}" width="{R-L}" height="{BH}" fill="#fbf7ef"/>')
b.append(f'<rect x="{L}" y="{y}" width="5" height="{BH}" fill="{HOT}"/>')
b.append(txt(L + 26, y + 40, 24, INK,
             "Four ways to summarize one board, none of them wrong.", 700,
             rt=R - 26))
for i, (lab, num, note) in enumerate(rows):
    yy = y + 78 + i * 36
    b.append(txt(L + 26, yy, 20, SUB, lab))
    b.append(txt(L + 470, yy, 21, HOT, num, 700, "end"))
    b.append(txt(L + 494, yy, 19, SUB, note, rt=R - 26))

y += BH + 36
b.append(f'<line x1="{L}" y1="{y}" x2="{R}" y2="{y}" stroke="{RULE}" stroke-width="2"/>')
t = doc["turnover"]
notes = [
    f"The turnover is real rather than a paging artefact. Of the "
    f"{t['absent']} paid markets gone from the later snapshot, "
    f"{t['ended_share']:.0%} had an end date behind them.",
    f"The {t['truncatable']} that could be truncation carried "
    f"{t['truncatable_rate']:,.0f}/day of the {t['rate_absent']:,.0f}/day "
    f"that left with them.",
    f"A further {t['still_listed_unpaid']} markets are still listed and no "
    f"longer paid anything, which is the board choosing rather than the "
    f"calendar: {t['rate_unpaid']:,.0f}/day.",
    f"Gamma refuses an offset past 2,000, so {doc['capped_snapshots']} of "
    f"{doc['snapshots']} snapshots are the first {doc['cap']:,} open markets "
    f"it serves, a lower bound and not a census.",
    f"{', '.join(doc['failed_days'])} collected nothing and is drawn as a "
    f"break. A failed run plotted as a zero would be the steepest move here.",
]
for i, n in enumerate(notes):
    b.append(txt(L, y + 32 + i * 26, 19, SUB, n))
b.append(txt(R, y + 32 + len(notes) * 26, 19, SUB,
             f"measured {last}  ·  @nickisanders", 400, "end"))

H = y + 64 + len(notes) * 26
render("four_readings", W, H, "".join(b))
print(f"  {len(live)} snapshots, {first} to {last}")
print(f"  headline {doc['headline']['change']:+.0%}, chained "
      f"{doc['chained']['change']:+.0%}, basket "
      f"{doc['basket']['change']:+.0%}, median "
      f"{doc['median']['change']:+.0%}")
