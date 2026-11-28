"""Render data/tokens.json as the 'AI usage, analyzed' dot panel (dark + light).

Big dot-matrix count of FRESH tokens (cache re-reads shown separately, not
counted), a year of daily usage as a dot calendar, and three stats.
Writes assets/tokens-dark.svg and assets/tokens-light.svg.
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W = 850
PAD = 24
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
WAR_AND_PEACE = 783_000   # ≈ 587k words / 0.75 words per token

THEMES = {
    "dark":  dict(bg="#0d1117", fg="#e6edf3", mid="#9aa2ad", dim="#5f6670", ring="#30363d",
                  lv=["#0e4429", "#006d32", "#26a641", "#39d353"], accent="#3fb950"),
    "light": dict(bg="#ffffff", fg="#1f2328", mid="#57606a", dim="#8a929b", ring="#d0d7de",
                  lv=["#9be9a8", "#40c463", "#30a14e", "#216e39"], accent="#1a7f37"),
}

GLYPHS = {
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
    ".": ["..", "..", "..", "..", "..", "..", "#."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
}


def human(n: float) -> str:
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            v = n / div
            return f"{v:.1f}{suf}" if v < 100 else f"{v:.0f}{suf}"
    return str(int(n))


def dot_text(s, x, y, cell, r, fill, begin=0.0):
    out, cx = [], 0
    for ch in s:
        g = GLYPHS[ch]
        for ri, row in enumerate(g):
            for ci, v in enumerate(row):
                if v == "#":
                    out.append(f'<circle cx="{x + (cx + ci) * cell + cell / 2:.1f}" cy="{y + ri * cell + cell / 2:.1f}" r="{r}" fill="{fill}"/>')
        cx += len(g[0]) + 1
    return "".join(out), (cx - 1) * cell


def txt(x, y, s, t, fill="mid", size=12, anchor="start", spacing=None):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:g}" y="{y:g}" font-family="{MONO}" font-size="{size}" fill="{t.get(fill, fill)}"{a}{ls}>{s}</text>'


def render(theme: str, d: dict) -> str:
    t = THEMES[theme]
    days = {date.fromisoformat(k): v for k, v in d["days"].items()}
    updated = datetime.fromisoformat(d["updated"].replace("Z", "+00:00"))
    since = date.fromisoformat(d["since"])
    p: list[str] = []

    p.append(txt(PAD, 30, f'AI USAGE  <tspan fill="{t["dim"]}" letter-spacing="0">·  {" + ".join(d.get("tools", {"claude code": 0}))}, analyzed</tspan>',
                 t, fill="fg", spacing="1.5"))
    p.append(txt(W - PAD, 30, f'updated {updated:%b} {updated.day}'.lower(), t, anchor="end"))
    p.append(f'<line x1="{PAD}" x2="{W - PAD}" y1="44.5" y2="44.5" stroke="{t["ring"]}" stroke-dasharray="2 4"/>')

    # headline number
    num, nw = dot_text(human(d["fresh"]), PAD, 64, 8, 2.9, t["fg"])
    p.append(num)
    tx = PAD + nw + 28
    p.append(txt(tx, 80, f'fresh tokens since {since:%b} {since.day}, {since.year}'.lower(), t, fill="fg", size=13))
    p.append(txt(tx, 100, f'+ {human(d["cached"])} cached re-reads, shown but not counted', t, size=12))
    wp = d["fresh"] / WAR_AND_PEACE
    p.append(f'<rect x="{tx}" y="112" width="7" height="7" fill="{t["accent"]}"/>')
    p.append(txt(tx + 14, 119, f'≈ {wp:,.0f}× the length of war and peace', t, fill="accent", size=12))

    # dot calendar: last 52 weeks, columns = weeks (Sun-Sat rows)
    end = updated.date()
    start = end - timedelta(days=end.weekday() + 1 + 51 * 7)  # a Sunday ~52 weeks back
    vals = [v["fresh"] for v in days.values() if v["fresh"] > 0]
    qs = sorted(vals)
    cuts = [qs[int(len(qs) * f)] for f in (.25, .5, .75)] if qs else [1, 2, 3]
    cal_x, cal_y, step = PAD + 26, 168, 14.4
    month_seen = set()
    for w in range(53):
        for dow in range(7):
            day = start + timedelta(days=w * 7 + dow)
            if day > end:
                continue
            cx, cy = cal_x + w * step, cal_y + dow * step
            if day.day <= 7 and dow == 0 and (day.year, day.month) not in month_seen:
                month_seen.add((day.year, day.month))
                p.append(txt(cx - 4, cal_y - 10, f"{day:%b}".lower(), t, fill="dim", size=10))
            f = days.get(day, {}).get("fresh", 0)
            if f <= 0:
                p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2" fill="none" stroke="{t["ring"]}"/>')
            else:
                lv = sum(f > c for c in cuts)
                r = 3.0 + lv * 0.9
                p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{t["lv"][lv]}" opacity="0">'
                         f'<animate attributeName="opacity" from="0" to="1" begin="{0.2 + w * 0.028:.2f}s" dur=".3s" fill="freeze"/></circle>')
    for dow, lab in ((1, "mon"), (3, "wed"), (5, "fri")):
        p.append(txt(PAD, cal_y + dow * step + 3.5, lab, t, fill="dim", size=10))

    # stats
    sy = cal_y + 7 * step + 30
    active = [k for k, v in days.items() if v["fresh"] > 0]
    busiest = max(days.items(), key=lambda kv: kv[1]["fresh"]) if days else None
    share = d["cached"] / (d["cached"] + d["fresh"]) * 100 if d["fresh"] + d["cached"] else 0
    stats = [("active days", f"{len(active):,}"),
             ("busiest day", f'{busiest[0]:%b}'.lower() + f' {busiest[0].day} · {human(busiest[1]["fresh"])}' if busiest else "—"),
             ("avg per active day", human(d["fresh"] / max(1, len(active)))),
             ("cache share", f"{share:.0f}%")]
    tools = d.get("tools", {})
    if len(tools) > 1:
        tf = sum(v["fresh"] for v in tools.values()) or 1
        stats.append(("split (fresh)", " · ".join(f'{k.split()[0]} {v["fresh"] / tf * 100:.0f}%' for k, v in tools.items())))
    weights = [.15, .21, .23, .16, .25][:len(stats)]
    xs, acc = [], PAD
    for wgt in weights:
        xs.append(acc)
        acc += wgt / sum(weights) * (W - 2 * PAD)
    for i, (k, v) in enumerate(stats):
        x = xs[i]
        p.append(txt(x, sy, k.upper(), t, fill="dim", size=10, spacing="1.5"))
        p.append(txt(x, sy + 20, escape(v), t, fill="fg", size=14))

    fy = sy + 50
    lx = PAD
    p.append(txt(lx, fy, "less", t, fill="dim", size=10))
    p.append(f'<circle cx="{lx + 38}" cy="{fy - 3.5}" r="2" fill="none" stroke="{t["ring"]}"/>')
    for i, c in enumerate(t["lv"]):
        p.append(f'<circle cx="{lx + 54 + i * 15}" cy="{fy - 3.5}" r="{3 + i * .9:.1f}" fill="{c}"/>')
    p.append(txt(lx + 54 + 4 * 15 + 2, fy, "more", t, fill="dim", size=10))
    p.append(txt(W - PAD, fy, f'source: local {" + ".join(tools) or "claude code"} logs · daily totals only, no content', t, fill="dim", size=10.5, anchor="end"))
    H = fy + 18
    if d.get("sample"):
        p.append(f'<text x="{W / 2}" y="{H / 2 + 14}" font-family="{MONO}" font-size="44" font-weight="700" '
                 f'fill="{t["accent"]}" fill-opacity=".85" text-anchor="middle" transform="rotate(-8 {W / 2} {H / 2})">SAMPLE DATA</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="AI usage: {human(d["fresh"])} fresh Claude Code tokens since {since:%B} {since.year}">'
            f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>' + "".join(p) + "</svg>")


def main():
    f = ROOT / "data/tokens.json"
    if not f.exists():
        print("no data/tokens.json yet: run scripts/update_tokens.sh on your Mac first")
        return
    d = json.loads(f.read_text())
    for th in THEMES:
        (ROOT / f"assets/tokens-{th}.svg").write_text(render(th, d), encoding="utf-8")
    print("wrote assets/tokens-dark.svg, assets/tokens-light.svg" + ("  (SAMPLE DATA)" if d.get("sample") else ""))


if __name__ == "__main__":
    main()
