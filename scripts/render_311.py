"""Render data/nyc311.json as the "Today in NYC" dot panel (dark + light).

Same visual language as the hero: everything is dots. Each row is a
complaint category, one dot per N requests; dots count in on page load.
Writes assets/nyc-dark.svg and assets/nyc-light.svg.
"""
from __future__ import annotations

import json
import math
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = 850
PAD = 24
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark":  dict(bg="#0d1117", fg="#ededed", mid="#8a8a8a", dim="#4f4f4f", line="#262626", ghost="#1c1c1c", accent="#3fb950"),
    "light": dict(bg="#ffffff", fg="#111111", mid="#6b6b6b", dim="#a8a8a8", line="#e2e2e2", ghost="#efefef", accent="#1a7f37"),
}

DIGITS = {
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ",": ["..", "..", "..", "..", "..", ".#", "#."],
}

MAX_DOTS = 60            # widest row
DOT_GAP = 8.4
DOT_R = 2.9
UNITS = [10, 20, 25, 50, 75, 100, 200, 250, 500]


def dot_number(text: str, x: float, y: float, cell: float, r: float, fill: str) -> tuple[str, float]:
    out, cx = [], 0
    for ch in text:
        g = DIGITS[ch]
        for ri, row in enumerate(g):
            for ci, v in enumerate(row):
                if v == "#":
                    out.append(f'<circle cx="{x + (cx + ci) * cell + cell / 2:.1f}" cy="{y + ri * cell + cell / 2:.1f}" r="{r}" fill="{fill}"/>')
        cx += len(g[0]) + 1
    return "".join(out), (cx - 1) * cell


def txt(x, y, s, t, size=12, fill="mid", anchor="start", spacing=None, weight=None):
    extra = (f' text-anchor="{anchor}"' if anchor != "start" else "") + \
            (f' letter-spacing="{spacing}"' if spacing else "") + \
            (f' font-weight="{weight}"' if weight else "")
    return f'<text x="{x:g}" y="{y:g}" font-family="{MONO}" font-size="{size}" fill="{t.get(fill, fill)}"{extra}>{s}</text>'


def pct(n: float, avg: float) -> float:
    return (n - avg) / avg * 100 if avg else 0.0


def insight(cats) -> str:
    """One plain-English line about the day's biggest mover."""
    pool = [c for c in cats if c["name"] != "everything else" and c["avg"] >= 200]
    if not pool:
        return ""
    c = max(pool, key=lambda c: abs(pct(c["n"], c["avg"])))
    p = pct(c["n"], c["avg"])
    if abs(p) < 10:
        return "a pretty normal day: every category within 10% of its 28-day average"
    if p >= 90:
        return f'{c["name"]} complaints ran {c["n"] / c["avg"]:.1f}× their 28-day average'
    word = "above" if p > 0 else "below"
    return f'{c["name"]} complaints ran {abs(p):.0f}% {word} their 28-day average'


def render(theme: str, d: dict) -> str:
    t = THEMES[theme]
    cats = [c for c in d["categories"] if c["name"] != "everything else"] + \
           [c for c in d["categories"] if c["name"] == "everything else"]
    unit = next(u for u in UNITS if math.ceil(max(max(c["n"], c["avg"]) for c in cats) / u) <= MAX_DOTS)
    day = date.fromisoformat(d["day"])
    p: list[str] = []

    # header
    p.append(txt(PAD, 30, f'NYC IN DOTS<tspan fill="{t["dim"]}" letter-spacing="0">  ·  311 service requests, latest full day</tspan>',
                 t, fill="fg", spacing="1.5"))
    p.append(txt(W - PAD, 30, f'{day:%a, %b} {day.day}'.lower(), t, anchor="end"))
    p.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="44.5" y2="44.5" stroke="{t["line"]}" stroke-dasharray="2 4"/>')

    # big dot-matrix total + caption
    num, nw = dot_number(f'{d["total"]:,}', PAD, 66, 8, 2.9, t["fg"])
    p.append(num)
    vs = pct(d["total"], d["avg_total"])
    p.append(txt(PAD + nw + 26, 84, "requests to 311 in one day", t, size=13, fill="fg"))
    cmp = (f'in line with the 28-day average of {d["avg_total"]:,.0f}' if abs(vs) < 2 else
           f'{"+" if vs > 0 else "−"}{abs(vs):.0f}% vs. the 28-day average of {d["avg_total"]:,.0f}')
    p.append(txt(PAD + nw + 26, 104, cmp, t, size=12))
    line = insight(cats)
    if line:
        p.append(f'<rect x="{PAD + nw + 26}" y="{116}" width="7" height="7" fill="{t["accent"]}"/>')
        p.append(txt(PAD + nw + 40, 123, escape(line), t, size=12, fill="accent"))

    # rows
    y0, row_h = 166, 30
    dots_x = PAD + 172
    for i, c in enumerate(cats):
        y = y0 + i * row_h
        k = math.ceil(c["n"] / unit)
        avg_k = math.ceil(c["avg"] / unit)
        p.append(txt(PAD, y + 4, escape(c["name"]), t, size=12, fill="fg" if c["name"] != "everything else" else "mid"))
        # ghost dots = the 28-day average, so the gap is visible at a glance
        for j in range(max(k, avg_k)):
            cx = dots_x + j * DOT_GAP
            if j < k:
                fill = t["accent"] if j >= avg_k else t["fg"]
                begin = 0.15 + i * 0.12 + j * 0.018
                p.append(f'<circle cx="{cx:.1f}" cy="{y:.1f}" r="{DOT_R}" fill="{fill}" opacity="0">'
                         f'<animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur=".2s" fill="freeze"/></circle>')
            else:
                p.append(f'<circle cx="{cx:.1f}" cy="{y:.1f}" r="{DOT_R}" fill="none" stroke="{t["dim"]}" stroke-width="1"/>')
        p.append(txt(W - PAD - 70, y + 4, f'{c["n"]:,}', t, size=12, fill="fg", anchor="end"))
        cp = pct(c["n"], c["avg"])
        arrow = "▲" if cp > 0 else "▼"
        col = "accent" if cp >= 25 else ("fg" if cp <= -25 else "mid")
        p.append(txt(W - PAD, y + 4, f'{arrow} {abs(cp):.0f}%', t, size=11, fill=col, anchor="end"))

    # legend / footer
    fy = y0 + len(cats) * row_h + 14
    p.append(f'<circle cx="{PAD + 4}" cy="{fy - 4}" r="{DOT_R}" fill="{t["fg"]}"/>')
    p.append(txt(PAD + 14, fy, f"= {unit} requests", t, size=11))
    p.append(f'<circle cx="{PAD + 134}" cy="{fy - 4}" r="{DOT_R}" fill="none" stroke="{t["dim"]}"/>')
    p.append(txt(PAD + 144, fy, "= below 28-day avg", t, size=11))
    p.append(f'<circle cx="{PAD + 300}" cy="{fy - 4}" r="{DOT_R}" fill="{t["accent"]}"/>')
    p.append(txt(PAD + 310, fy, "= above it", t, size=11))
    p.append(txt(W - PAD, fy, f'source: nyc open data · refreshed {d["fetched_utc"]} utc', t, size=11, fill="dim", anchor="end"))
    H = fy + 22

    if d.get("sample"):
        p.append(txt(W / 2, H / 2, "SAMPLE DATA", t, size=40, fill="accent", anchor="middle", weight="700"))

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="NYC 311 service requests on {day:%B} {day.day}, {day.year}: {d["total"]:,} total">'
            f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>' + "".join(p) + "</svg>")


def main() -> None:
    d = json.loads((ROOT / "data/nyc311.json").read_text(encoding="utf-8"))
    (ROOT / "assets").mkdir(exist_ok=True)
    for theme in THEMES:
        (ROOT / f"assets/nyc-{theme}.svg").write_text(render(theme, d), encoding="utf-8")
    print("wrote assets/nyc-dark.svg, assets/nyc-light.svg")


if __name__ == "__main__":
    main()
