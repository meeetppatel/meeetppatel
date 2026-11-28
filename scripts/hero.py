""""Signal from noise" hero SVG for a GitHub profile README.

A noisy scatter plot appears, then every point glides into place and spells
the name. Pure SVG + SMIL (no JavaScript), so it animates on GitHub.

Usage:
    python hero.py                 # writes hero-dark.svg / hero-light.svg
    python hero.py --frames out/   # also writes static frames for a preview GIF
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

NAME = "MEET PATEL"
TAGLINE = "data & business analyst  ·  new york"
NOTE = "{s} of {n} points were signal"

W, H = 850, 270
CELL = 12          # pixel-font cell size -> letter height = 7 * CELL
R = 4.2            # dot radius
NOISE_DOTS = 140   # extra points that stay as faint background noise
SEED = 7
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark":  dict(bg="#0d1117", fg="#ededed", mid="#8a8a8a", dim="#4a4a4a", axis="#2e2e2e", accent="#3fb950"),
    "light": dict(bg="#ffffff", fg="#111111", mid="#6b6b6b", dim="#b0b0b0", axis="#dddddd", accent="#1a7f37"),
}

FONT = {
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    " ": ["...", "...", "...", "...", "...", "...", "..."],
}

# timeline (seconds)
T_APPEAR = 0.0      # points pop in over ~0.7s
T_MOVE = 1.3        # flight starts (staggered left -> right)
FLIGHT = 1.5
T_TYPE = 3.7        # tagline types out
T_NOTE = 5.0        # annotation fades in
SPLINE = ".65 0 .2 1"


def ease(t: float) -> float:
    """Approximates the SPLINE curve for preview frames."""
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3 if t > 0.5 else 4 * t ** 3


def letter_targets() -> list[tuple[float, float]]:
    cols = sum(len(FONT[c][0]) + 1 for c in NAME) - 1
    x0 = (W - cols * CELL) / 2 + CELL / 2
    y0 = 52 + CELL / 2
    pts, cx = [], 0
    for ch in NAME:
        g = FONT[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "#":
                    pts.append((x0 + (cx + c) * CELL, y0 + r * CELL))
        cx += len(g[0]) + 1
    return pts


def scatter_point(rng: random.Random) -> tuple[float, float]:
    """A point from a noisy positive trend inside the plot area."""
    x = rng.uniform(70, 800)
    trend = 215 - (x - 70) / 730 * 160
    y = trend + rng.gauss(0, 30)
    return x, max(28, min(222, y))


def build_dots():
    rng = random.Random(SEED)
    targets = letter_targets()
    dots = []
    for tx, ty in targets:
        sx, sy = scatter_point(rng)
        delay = T_MOVE + (tx - 80) / 690 * 0.7 + rng.uniform(0, 0.25)
        dots.append(dict(sx=sx, sy=sy, tx=tx, ty=ty, appear=T_APPEAR + rng.uniform(0, 0.7),
                         move=delay, signal=True))
    for _ in range(NOISE_DOTS):
        sx, sy = scatter_point(rng)
        # noise drifts a little and fades back
        dots.append(dict(sx=sx, sy=sy, tx=sx + rng.uniform(-14, 14), ty=sy + rng.uniform(-10, 10),
                         appear=T_APPEAR + rng.uniform(0, 0.7), move=T_MOVE + rng.uniform(0, 0.9),
                         signal=False))
    return dots


# --- animated SVG -------------------------------------------------------------
def anim(attr, frm, to, begin, dur, spline=True):
    s = (f' calcMode="spline" keyTimes="0;1" keySplines="{SPLINE}"' if spline else "")
    return (f'<animate attributeName="{attr}" from="{frm}" to="{to}" begin="{begin:.2f}s" '
            f'dur="{dur:.2f}s" fill="freeze"{s}/>')


def axes(t, opacity_anim=True):
    ticks = "".join(
        f'<line x1="{x}" x2="{x}" y1="228" y2="233" stroke="{t["axis"]}"/>' for x in range(110, 800, 90)
    ) + "".join(
        f'<line x1="57" x2="62" y1="{y}" y2="{y}" stroke="{t["axis"]}"/>' for y in range(45, 225, 45)
    )
    grid = "".join(
        f'<line x1="62" x2="805" y1="{y}" y2="{y}" stroke="{t["axis"]}" stroke-dasharray="2 6"/>'
        for y in range(45, 225, 45)
    )
    body = (f'<line x1="62" x2="805" y1="228.5" y2="228.5" stroke="{t["axis"]}"/>'
            f'<line x1="62.5" x2="62.5" y1="22" y2="228" stroke="{t["axis"]}"/>{grid}{ticks}'
            f'<text x="805" y="248" font-family="{MONO}" font-size="11" fill="{t["dim"]}" text-anchor="end">x</text>'
            f'<text x="44" y="30" font-family="{MONO}" font-size="11" fill="{t["dim"]}">y</text>')
    fade = (f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.18;.45;1" dur="{T_MOVE + 1.6:.2f}s" fill="freeze"/>'
            if opacity_anim else "")
    return f'<g opacity="0">{fade}{body}</g>' if opacity_anim else f'<g>{body}</g>'


def svg_animated(theme: str, dots) -> str:
    t = THEMES[theme]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="Meet Patel, data and business analyst, New York">',
           f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>', axes(t)]
    for d in dots:
        if d["signal"]:
            color_shift = (f'<animate attributeName="fill" from="{t["mid"]}" to="{t["fg"]}" '
                           f'begin="{d["move"] + FLIGHT * .6:.2f}s" dur=".5s" fill="freeze"/>')
            end_op = 1
        else:
            color_shift = (f'<animate attributeName="fill-opacity" from="1" to=".09" '
                           f'begin="{d["move"]:.2f}s" dur="1s" fill="freeze"/>')
            end_op = None
        out.append(
            f'<circle cx="{d["sx"]:.1f}" cy="{d["sy"]:.1f}" r="{R}" fill="{t["mid"]}" opacity="0">'
            f'<animate attributeName="opacity" from="0" to="1" begin="{d["appear"]:.2f}s" dur=".25s" fill="freeze"/>'
            + anim("cx", f'{d["sx"]:.1f}', f'{d["tx"]:.1f}', d["move"], FLIGHT)
            + anim("cy", f'{d["sy"]:.1f}', f'{d["ty"]:.1f}', d["move"], FLIGHT)
            + color_shift + "</circle>"
        )
    # tagline types out (stepped clip reveal)
    tw = len(TAGLINE) * 8.4 + 10
    steps = len(TAGLINE)
    vals = ";".join(f"{tw * i / steps:.1f}" for i in range(steps + 1))
    out.append(f'<clipPath id="tc"><rect x="{(W - tw) / 2:.1f}" y="175" width="0" height="26">'
               f'<animate attributeName="width" values="{vals}" calcMode="discrete" begin="{T_TYPE}s" '
               f'dur="{steps * 0.045:.2f}s" fill="freeze"/></rect></clipPath>')
    out.append(f'<text x="{W / 2}" y="194" font-family="{MONO}" font-size="14" fill="{t["mid"]}" '
               f'text-anchor="middle" clip-path="url(#tc)">{TAGLINE.replace("&", "&amp;")}</text>')
    n = len(dots)
    out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{T_NOTE}s" dur=".8s" fill="freeze"/>'
               f'<rect x="{W - 24 - 7}" y="{H - 30}" width="7" height="7" fill="{t["accent"]}"/>'
               f'<text x="{W - 24 - 14}" y="{H - 23}" font-family="{MONO}" font-size="11" fill="{t["dim"]}" '
               f'text-anchor="end">{NOTE.format(s=n - NOISE_DOTS, n=n)}</text></g>')
    out.append("</svg>")
    return "".join(out)


# --- static frames for previews --------------------------------------------------
def svg_frame(theme: str, dots, time: float) -> str:
    t = THEMES[theme]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
           f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>']
    ax_end = T_MOVE + 1.6
    p = time / ax_end
    ax_op = 0 if p >= 1 else (p / .18 if p < .18 else 1 if p < .45 else 1 - (p - .45) / .55)
    if ax_op > 0:
        out.append(f'<g opacity="{ax_op:.2f}">{axes(t, opacity_anim=False)[3:-4]}</g>')
    for d in dots:
        op = max(0.0, min(1.0, (time - d["appear"]) / .25))
        k = ease((time - d["move"]) / FLIGHT)
        x = d["sx"] + (d["tx"] - d["sx"]) * k
        y = d["sy"] + (d["ty"] - d["sy"]) * k
        if d["signal"]:
            fill = t["fg"] if time > d["move"] + FLIGHT * .6 + .25 else t["mid"]
            fo = 1
        else:
            fill = t["mid"]
            fo = 1 - .91 * max(0.0, min(1.0, (time - d["move"]) / 1))
        if op > 0:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" fill="{fill}" opacity="{op:.2f}" fill-opacity="{fo:.2f}"/>')
    if time > T_TYPE:
        k = min(len(TAGLINE), int((time - T_TYPE) / 0.045))
        out.append(f'<text x="{W / 2}" y="194" font-family="{MONO}" font-size="14" fill="{t["mid"]}" '
                   f'text-anchor="middle" xml:space="preserve">'
                   f'{TAGLINE[:k].ljust(len(TAGLINE)).replace("&", "&amp;").replace(" ", "&#160;")}</text>')
    if time > T_NOTE:
        o = min(1, (time - T_NOTE) / .8)
        out.append(f'<g opacity="{o:.2f}"><rect x="{W - 31}" y="{H - 30}" width="7" height="7" fill="{t["accent"]}"/>'
                   f'<text x="{W - 38}" y="{H - 23}" font-family="{MONO}" font-size="11" fill="{t["dim"]}" '
                   f'text-anchor="end">{NOTE.format(s=len(dots) - NOISE_DOTS, n=len(dots))}</text></g>')
    out.append("</svg>")
    return "".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".")
    ap.add_argument("--frames")
    a = ap.parse_args()
    dots = build_dots()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        (out / f"hero-{theme}.svg").write_text(svg_animated(theme, dots), encoding="utf-8")
    print(f"{len(dots)} points ({len(dots) - NOISE_DOTS} signal, {NOISE_DOTS} noise)")
    if a.frames:
        fd = Path(a.frames)
        fd.mkdir(parents=True, exist_ok=True)
        fps, total = 20, 6.6
        for i in range(int(fps * total)):
            (fd / f"f{i:03d}.svg").write_text(svg_frame("dark", dots, i / fps), encoding="utf-8")


if __name__ == "__main__":
    main()
