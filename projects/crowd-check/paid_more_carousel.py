#!/usr/bin/env python3
"""Instagram carousel: reach and retention pull against each other.

Reads size-retention.json at render time. No number is typed in and no
token is named in the source: the deck takes the largest crowd, the top of
the field, and the two tokens that bracket the exception case.

The wide chart draws 96 dots and lets a reader see how loose the
relationship is. A deck cannot argue from a scatter, so it leads with the
ladder of medians, which is the same claim in three numbers, and spends two
slides on the objections that would otherwise sink it.

Usage: python3 paid_more_carousel.py
"""

import json
import subprocess
from pathlib import Path

from carousel import (  # noqa: E402
    W, H, M, BG, TEXT, SUB, TRACK, RED, FONT, Flow, txt,
)

HERE = Path(__file__).resolve().parent
ROOT = Path.home() / "proof-of-crowd-tools" / "out"
OUT = HERE / "out" / "instagram"
SHARP = Path.home() / "lunarcrush-projects/projects/crowd-size/node_modules/sharp"
TOTAL, STEM = 5, "paidmore"
BLUE = "#388bfd"


def human(n: float) -> str:
    if n >= 1e6:
        return f"{n/1e6:.0f}m"
    if n >= 1e3:
        return f"{n/1e3:.0f}k"
    return f"{n:,.0f}"


def frame(n: int, body: str, footer: str = "") -> str:
    dots = "".join(
        f'<circle cx="{W/2 + (i - (TOTAL-1)/2) * 36}" cy="{H-60}" r="7" '
        f'fill="{TEXT if i == n-1 else TRACK}"/>' for i in range(TOTAL))
    f = txt(M, H - 112, 27, SUB, footer) if footer else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}" font-family="{FONT}">'
            f'<rect width="{W}" height="{H}" fill="{BG}"/>'
            f'{txt(M, 102, 29, SUB, f"reach costs you · {n}/{TOTAL}")}'
            f'{body}{f}{dots}</svg>')


def load():
    doc = json.loads((ROOT / "size-retention.json").read_text())
    rows = doc["per_token"]
    big = [r for r in rows if r["n"] >= 1e5]
    return {"doc": doc, "rows": rows,
            "bands": [b for b in doc["bands"] if b["drawn"]],
            "biggest": max(rows, key=lambda r: r["n"]),
            "top": max(rows, key=lambda r: r["raw"]),
            "best_big": max(big, key=lambda r: r["raw"]),
            "worst_big": min(big, key=lambda r: r["raw"])}


def slide1(d) -> str:
    big, top = d["biggest"], d["top"]
    f = Flow(300)
    f.say(58, TEXT, "An airdrop is judged", 700, gap=6)
    f.say(58, TEXT, "on how many it reaches.", 700, gap=54)
    f.say(44, SUB, f"${big['sym']} paid {big['n']:,} addresses. "
                   f"{big['raw']*100:.1f}% of them still hold anything.",
          gap=44)
    f.say(44, SUB, f"${top['sym']} paid {top['n']:,}. "
                   f"{top['raw']*100:.1f}% still hold.", gap=58)
    f.say(42, BLUE, "Across 96 tokens that is not a coincidence.", 700,
          gap=0)
    return frame(1, f.svg(), "swipe")


def slide2(d) -> str:
    f = Flow(276)
    f.say(48, TEXT, "Pay more, keep fewer", 700, gap=18)
    f.say(32, SUB, "Median share of recipients still holding a balance, by "
                   "how many addresses the airdrop paid.", gap=46)
    peak = max(b["median"] for b in d["bands"])
    BW, RH = W - 2 * M - 300 - 120, 108
    for b in d["bands"]:
        y = f.y
        f.raw(f'<rect x="{M + 260}" y="{y}" width="{BW}" height="34" '
              f'fill="{TRACK}"/>')
        f.raw(f'<rect x="{M + 260}" y="{y}" '
              f'width="{BW * b["median"] / peak:.1f}" height="34" '
              f'fill="{BLUE}"/>')
        f.raw(txt(M, y + 27, 28, SUB,
                  f"{human(b['lo'])} to {human(b['hi'])}"))
        f.raw(txt(M + 260 + BW + 16, y + 27, 30, TEXT,
                  f"{b['median']*100:.1f}%", 700))
        f.y += RH
    f.gap(14)
    f.say(32, SUB, f"{d['doc']['tokens']} tokens, each with 1,000 recipients "
                   f"or more. The correlation is "
                   f"{d['doc']['r']:.2f} and no single token carries it.",
          gap=0)
    return frame(2, f.svg())


def slide3(d) -> str:
    """The objection that the gradient is really just age."""
    doc = d["doc"]
    f = Flow(300)
    f.say(48, TEXT, "Is it just that big drops", 700, gap=6)
    f.say(48, TEXT, "are the old drops?", 700, gap=40)
    f.say(32, SUB, f"They do run together, at r = {doc['r_size_age']:.2f}. "
                   f"Holding age constant should flatten the gradient if "
                   f"that is the whole story.", gap=56)
    f.raw(txt(M, f.y + 86, 112, BLUE, f"{doc['r_partial_age']:.2f}", 700))
    f.y += 148
    f.say(36, SUB, f"It steepens instead, from {doc['r']:.2f}. Inside each "
                   f"half of the field on its own it reads "
                   f"{doc['halves']['older']['r']:.2f}.", gap=0)
    return frame(3, f.svg())


def slide4(d) -> str:
    """The objection that runs backwards once it is measured."""
    m = d["doc"]["mobility"]
    f = Flow(286)
    f.say(48, TEXT, "Or that nobody can sell", 700, gap=6)
    f.say(48, TEXT, "a small token anyway?", 700, gap=40)
    f.say(32, SUB, "A wallet with no ETH that has never sent a transaction "
                   "cannot leave, and that would hold a small token's crowd "
                   "in place for free.", gap=44)
    f.say(32, SUB, f"The big drops are the ones carrying more of those "
                   f"wallets (r = {m['r_size_immobile']:.2f}), so it props "
                   f"their retention up rather than down.", gap=56)
    f.raw(txt(M, f.y + 76, 96, BLUE, f"{m['r_mobile_only']:.2f}", 700))
    f.y += 128
    f.say(34, SUB, "counting only the wallets that could have left", gap=0)
    return frame(4, f.svg())


def slide5(d) -> str:
    doc, s = d["doc"], d["doc"]["strict"]
    bb, wb = d["best_big"], d["worst_big"]
    f = Flow(276)
    f.say(46, TEXT, "What this does not say", 700, gap=32)
    f.say(32, SUB, f"Size is a tendency, not a rule. ${bb['sym']} holds "
                   f"{bb['raw']*100:.1f}% across {bb['n']:,} recipients and "
                   f"${wb['sym']} holds {wb['raw']*100:.1f}% across "
                   f"{wb['n']:,}.", gap=38)
    f.say(32, SUB, f"Retention counts any balance above zero. Asked strictly, "
                   f"whether a wallet still holds most of what it got, the "
                   f"relationship is {s['r_strict']:.2f} on the "
                   f"{s['tokens']} tokens I can ask it of.", gap=38)
    f.say(32, SUB, f"That sample spans {s['decades']:.1f} decades of crowd "
                   f"size against {s['decades_all']:.1f} here and drops the "
                   f"small tokens, so it is too narrow to answer either way.",
          gap=38)
    f.say(32, SUB, "Every Transfer event since each contract's first block. "
                   "Nothing here moves with price.", gap=0)
    return frame(5, f.svg(),
                 f"measured {doc['measured']} · "
                 f"github.com/nickisanders/lunarcrush-projects")


def main() -> None:
    d = load()
    doc = d["doc"]
    if len(d["bands"]) < 3:
        raise SystemExit(f"  {len(d['bands'])} bands have enough tokens to "
                         f"draw; slide two is a ladder")
    meds = [b["median"] for b in d["bands"]]
    if meds != sorted(meds, reverse=True):
        raise SystemExit(f"  the ladder is not monotone: "
                         f"{[f'{x*100:.1f}%' for x in meds]}; slide two says "
                         f"pay more and keep fewer")
    if doc["r"] >= 0:
        raise SystemExit(f"  size and retention read {doc['r']:+.2f}; the "
                         f"whole deck says they pull against each other")
    if doc["r_partial_age"] > doc["r"]:
        raise SystemExit(f"  holding age constant flattens the gradient "
                         f"({doc['r']:.2f} to {doc['r_partial_age']:.2f}); "
                         f"slide three says it steepens")
    m = doc["mobility"]
    if m["r_mobile_only"] > doc["r"]:
        raise SystemExit(f"  the mobility objection no longer runs backwards "
                         f"({doc['r']:.2f} to {m['r_mobile_only']:.2f}); "
                         f"slide four says it does")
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
