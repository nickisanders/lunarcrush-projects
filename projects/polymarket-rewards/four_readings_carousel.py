#!/usr/bin/env python3
"""Instagram carousel: one reward board, four summaries, three directions.

Reads out/four-readings.json, so the slides cannot drift from the chart.
Layout, wrapping and the overflow guard come from the crowd-check carousel
rather than being copied, since duplicating them is how the text started
overlapping the first time.

The wide chart draws two diverging lines and lets a reader watch them come
apart. A deck argues better from the four numbers themselves, so it opens
on the headline, shows what turnover does to it, and gives the repairs a
slide each before landing on the quiet reading.

Usage: python3 four_readings_carousel.py
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "lunarcrush-projects/projects/crowd-check"))
from carousel import (  # noqa: E402
    W, H, M, BG, TEXT, SUB, TRACK, RED, FONT, Flow, txt,
)

HERE = Path(__file__).resolve().parent
OUT = HERE / "out" / "instagram"
SHARP = Path.home() / "lunarcrush-projects/projects/crowd-size/node_modules/sharp"
TOTAL, STEM = 5, "readings"
BLUE = "#388bfd"


def frame(n: int, body: str, footer: str = "") -> str:
    dots = "".join(
        f'<circle cx="{W/2 + (i - (TOTAL-1)/2) * 36}" cy="{H-60}" r="7" '
        f'fill="{TEXT if i == n-1 else TRACK}"/>' for i in range(TOTAL))
    f = txt(M, H - 112, 27, SUB, footer) if footer else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}" font-family="{FONT}">'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>'
            f'{txt(M, 102, 29, SUB, f"pick a number · {n}/{TOTAL}")}'
            f'{body}{f}{dots}</svg>')


def load():
    return json.loads((HERE / "out" / "four-readings.json").read_text())


def slide1(d) -> str:
    h = d["headline"]
    f = Flow(300)
    f.say(58, TEXT, "Polymarket pays makers", 700, gap=6)
    f.say(58, TEXT, "to post liquidity.", 700, gap=50)
    f.say(42, SUB, f"Adding up what the whole board advertises, every day for "
                   f"{d['snapshots']} days:", gap=56)
    f.raw(txt(M, f.y + 96, 120, RED, f"{h['change']:+.0%}", 700))
    f.y += 164
    f.say(38, SUB, f"{h['first']:,.0f}/day on {d['first']} to "
                   f"{h['last']:,.0f}/day on {d['last']}.", gap=0)
    return frame(1, f.svg(), "swipe")


def slide2(d) -> str:
    m, t = d["markets"], d["turnover"]
    f = Flow(286)
    f.say(48, TEXT, "That total counts a", 700, gap=6)
    f.say(48, TEXT, "different board each day", 700, gap=44)
    f.say(34, SUB, f"{m['first']} markets were paid at the start and "
                   f"{m['last']} at the end.", gap=44)
    f.say(34, SUB, f"Of the {t['absent']} that vanished, "
                   f"{t['ended_share']:.0%} had an end date behind them. The "
                   f"midterms resolved and took their markets with them.",
          gap=44)
    f.say(34, SUB, f"A further {t['still_listed_unpaid']} are still listed "
                   f"and no longer paid anything.", gap=46)
    f.say(36, BLUE, "So you repair it. Both repairs break.", 700, gap=0)
    return frame(2, f.svg())


def slide3(d) -> str:
    """The textbook fix, which is the worst number on the page."""
    c = d["chained"]
    f = Flow(286)
    f.say(46, TEXT, "Repair one: chain it", 700, gap=20)
    f.say(32, SUB, f"Compare only the markets present on both of any two "
                   f"consecutive days, then multiply the {c['links']} daily "
                   f"ratios together.", gap=52)
    f.raw(txt(M, f.y + 92, 112, RED, f"{c['change']:+.0%}", 700))
    f.y += 158
    f.say(32, SUB, "A market ramps its rate before its event, the index banks "
                   "the rise, then the market resolves away and the index "
                   "never sees it fall.", gap=0)
    return frame(3, f.svg())


def slide4(d) -> str:
    """The fix with no chaining, which lands on three markets."""
    b = d["basket"]
    f = Flow(286)
    f.say(46, TEXT, "Repair two: fix the basket", 700, gap=20)
    f.say(32, SUB, f"Take only the {b['markets']} markets present at both "
                   f"ends and ignore everything that came or went.", gap=52)
    f.raw(txt(M, f.y + 92, 112, BLUE, f"{b['change']:+.0%}", 700))
    f.y += 158
    f.say(32, SUB, f"Nothing to drift, and three markets account for "
                   f"{b['top3_share']:.0%} of the net change. Two of them ask "
                   f"who becomes the next prime minister of Israel.", gap=0)
    return frame(4, f.svg())


def slide5(d) -> str:
    m, b = d["median"], d["basket"]
    f = Flow(276)
    f.say(46, TEXT, "The quiet reading", 700, gap=20)
    f.say(32, SUB, f"The median of those same {b['markets']} markets:",
          gap=44)
    f.raw(txt(M, f.y + 80, 104, TEXT, f"{m['change']:+.0%}", 700))
    f.y += 142
    f.say(32, SUB, f"{m['unchanged']:.0%} are sitting on exactly the rate "
                   f"they carried in October. {m['rose']:.0%} raised it.",
          gap=40)
    f.say(32, SUB, "Four summaries of one dataset, pointing in three "
                   "directions, none of them wrong. The last is the only one "
                   "a single market cannot move.", gap=0)
    return frame(5, f.svg(),
                 f"measured {d['last']} · "
                 f"github.com/nickisanders/lunarcrush-projects")


def main() -> None:
    d = load()
    # Every slide asserts the readings disagree. If they ever stop
    # disagreeing the deck has no argument left to make.
    vals = {"headline": d["headline"]["change"],
            "chained": d["chained"]["change"],
            "basket": d["basket"]["change"]}
    if not (vals["headline"] < 0 < vals["basket"] < vals["chained"]):
        raise SystemExit(f"  the readings no longer point three ways: "
                         f"{ {k: f'{v:+.0%}' for k, v in vals.items()} }")
    if abs(d["median"]["change"]) > 0.05:
        raise SystemExit(f"  the median market moved "
                         f"{d['median']['change']:+.0%}; slide five calls it "
                         f"the quiet reading")
    if d["basket"]["top3_share"] < 0.5:
        raise SystemExit(f"  three markets are only "
                         f"{d['basket']['top3_share']:.0%} of the net change; "
                         f"slide four says they carry it")
    if d["turnover"]["ended_share"] < 0.6:
        raise SystemExit(f"  only {d['turnover']['ended_share']:.0%} of the "
                         f"departures had ended; slide two blames the "
                         f"calendar")
    OUT.mkdir(parents=True, exist_ok=True)
    for i, fn in enumerate((slide1, slide2, slide3, slide4, slide5), 1):
        p = OUT / f"{STEM}-{i}.svg"
        p.write_text(fn(d))
        subprocess.run(["node", "-e",
            f"const s=require('{SHARP}');s('{p}',{{density:144}})"
            f".resize({W*2},{H*2}).png().toFile('{OUT}/{STEM}-{i}.png')"
            f".then(r=>console.log('  slide {i}  '+r.width+'x'+r.height));"], check=True)


if __name__ == "__main__":
    main()
