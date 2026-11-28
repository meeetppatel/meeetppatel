"""Live NYC subway status as a split-flap departure board (dark + light SVG).

Data: MTA GTFS-realtime service alerts (JSON), public, no API key.
Each line group shows its worst *currently active* alert. On page load
every character flips through random letters before settling, like an
old station board.

Usage:
    python scripts/subway.py            # fetch + render
    python scripts/subway.py --offline  # re-render from data/subway.json
Writes data/subway.json, assets/subway-dark.svg, assets/subway-light.svg
"""
from __future__ import annotations

import json
import random
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
FEED = "https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2Fsubway-alerts.json"
NY = ZoneInfo("America/New_York")

GROUPS = [
    ("1 2 3", ["1", "2", "3"]),
    ("4 5 6", ["4", "5", "6", "6X"]),
    ("7", ["7", "7X"]),
    ("A C E", ["A", "C", "E", "H"]),
    ("B D F M", ["B", "D", "F", "FX", "M"]),
    ("G", ["G"]),
    ("J Z", ["J", "Z"]),
    ("L", ["L"]),
    ("N Q R W", ["N", "Q", "R", "W"]),
    ("S", ["GS", "FS"]),
    ("SIR", ["SI"]),
]

# alert_type -> (rank, board label). Higher rank wins.
SEVERITY = {
    "Suspended": (6, "SUSPENDED"), "Planned - Suspended": (6, "SUSPENDED"),
    "Part Suspended": (5, "PART SUSPENDED"), "Planned - Part Suspended": (5, "PART SUSPENDED"),
    "Delays": (4, "DELAYS"), "Expect Delays": (4, "DELAYS"), "Severe Delays": (4, "DELAYS"),
    "Reduced Service": (3, "REDUCED SERVICE"),
    "Planned - Reroute": (2, "PLANNED WORK"), "Planned - Stops Skipped": (2, "PLANNED WORK"),
    "Planned - Express to Local": (2, "PLANNED WORK"), "Planned - Local to Express": (2, "PLANNED WORK"),
    "Planned - Trains Rerouted": (2, "PLANNED WORK"), "Stops Skipped": (2, "SERVICE CHANGE"),
    "Reroute": (2, "SERVICE CHANGE"), "Express to Local": (2, "SERVICE CHANGE"),
}
GOOD = (0, "GOOD SERVICE")


# --- data ----------------------------------------------------------------------
def fetch() -> dict:
    with urllib.request.urlopen(FEED, timeout=60) as r:
        feed = json.load(r)
    now = time.time()
    worst: dict[str, tuple[int, str]] = {}
    hit: dict[str, set[str]] = {}
    for ent in feed.get("entity", []):
        a = ent.get("alert", {})
        periods = a.get("active_period", [])
        if periods and not any(int(p.get("start", 0)) <= now <= int(p.get("end", 4e9)) for p in periods):
            continue
        sev = SEVERITY.get(a.get("transit_realtime.mercury_alert", {}).get("alert_type", ""))
        if not sev:
            continue
        for ie in a.get("informed_entity", []):
            rid = ie.get("route_id")
            if not rid:
                continue
            for label, routes in GROUPS:
                if rid in routes:
                    if sev[0] > worst.get(label, GOOD)[0]:
                        worst[label] = sev
                    hit.setdefault(label, set()).add(rid.rstrip("X").replace("GS", "S").replace("FS", "S").replace("SI", "SIR").replace("H", "S"))
    rows = []
    for label, routes in GROUPS:
        rank, status = worst.get(label, GOOD)
        lines = sorted(hit.get(label, set()))
        note = " ".join(lines) if rank and len(label.split()) > 1 else ""
        rows.append({"lines": label, "status": status, "rank": rank, "note": note})
    data = {"as_of": datetime.now(NY).strftime("%Y-%m-%dT%H:%M"), "rows": rows}
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/subway.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


# --- render --------------------------------------------------------------------
W = 850
PAD = 24
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
CW, CH, GAP = 21, 28, 3          # flap cell size
FIELDS = [("LINE", 7), ("STATUS", 15), ("AFFECTED", 7)]
FIELD_GAP = 16
ROW_H = CH + 7
FLIPS = 5                         # random letters before settling
FLIP_DT = 0.055
CHARSET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

THEMES = {
    "dark": dict(bg="#0d1117", board="#11161d", cell="#070a0e", seam="#0d1117", glyph="#ededed",
                 dim="#5f6670", mid="#9aa2ad", note="#9aa2ad", ok="#3fb950", warn="#e3b341", bad="#f85149", plan="#79a6dc"),
    "light": dict(bg="#ffffff", board="#f3f4f6", cell="#1b1f24", seam="#33393f", glyph="#f4f4f4",
                  dim="#8a929b", mid="#57606a", note="#c9ced4", ok="#4ac26b", warn="#e3b341", bad="#ff6b61", plan="#8fb8e8"),
}


def status_color(t, rank):
    return {0: t["ok"], 2: t["plan"], 3: t["warn"], 4: t["warn"], 5: t["bad"], 6: t["bad"]}.get(rank, t["glyph"])


def cell(x, y, ch, final_fill, t, begin, rng, flip=True):
    out = [f'<rect x="{x}" y="{y}" width="{CW}" height="{CH}" rx="2.5" fill="{t["cell"]}"/>']
    cx, cy = x + CW / 2, y + CH / 2 + 6
    style = f'font-family="{MONO}" font-size="17" font-weight="700" text-anchor="middle"'
    if flip and ch != " ":
        for k in range(FLIPS):
            c = rng.choice(CHARSET)
            out.append(f'<text x="{cx}" y="{cy}" {style} fill="{t["glyph"]}" opacity="0">{c}'
                       f'<set attributeName="opacity" to="1" begin="{begin + k * FLIP_DT:.3f}s" dur="{FLIP_DT:.3f}s"/></text>')
        settle = begin + FLIPS * FLIP_DT
        out.append(f'<text x="{cx}" y="{cy}" {style} fill="{final_fill}" opacity="0">{ch}'
                   f'<set attributeName="opacity" to="1" begin="{settle:.3f}s" fill="freeze"/></text>')
    elif ch != " ":
        out.append(f'<text x="{cx}" y="{cy}" {style} fill="{final_fill}">{ch}</text>')
    # the split-flap seam
    out.append(f'<rect x="{x}" y="{y + CH / 2 - .6:.1f}" width="{CW}" height="1.2" fill="{t["seam"]}"/>')
    return "".join(out)


def render(theme: str, data: dict, animate: bool = True) -> str:
    t = THEMES[theme]
    rng = random.Random(42)
    as_of = datetime.fromisoformat(data["as_of"])
    p: list[str] = []
    p.append(f'<text x="{PAD}" y="30" font-family="{MONO}" font-size="12" fill="{t["glyph"] if theme == "dark" else "#111"}" '
             f'letter-spacing="1.5">NYC SUBWAY  <tspan fill="{t["dim"]}" letter-spacing="0">·  service status board</tspan></text>')
    p.append(f'<text x="{W - PAD}" y="30" font-family="{MONO}" font-size="12" fill="{t["mid"]}" text-anchor="end">'
             f'as of {as_of:%-I:%M %p}'.lower() + f' · {as_of:%a %b} {as_of.day}'.lower() + '</text>')

    board_w = sum(n for _, n in FIELDS) * (CW + GAP) - GAP + FIELD_GAP * (len(FIELDS) - 1) + 36
    bx = (W - board_w) / 2
    by = 48
    bh = 44 + len(data["rows"]) * ROW_H + 10
    p.append(f'<rect x="{bx}" y="{by}" width="{board_w}" height="{bh}" rx="8" fill="{t["board"]}"/>')
    # field headers
    fx = bx + 18
    starts = []
    for name, n in FIELDS:
        starts.append(fx)
        if name:
            p.append(f'<text x="{fx}" y="{by + 26}" font-family="{MONO}" font-size="10" fill="{t["dim"]}" letter-spacing="2">{name}</text>')
        fx += n * (CW + GAP) - GAP + FIELD_GAP

    for r, row in enumerate(data["rows"]):
        y = by + 38 + r * ROW_H
        texts = [row["lines"], row["status"], row["note"]]
        fills = [t["glyph"], status_color(t, row["rank"]), t["note"]]
        for f, (name, n) in enumerate(FIELDS):
            s = texts[f][:n].ljust(n)
            for c, ch in enumerate(s):
                x = starts[f] + c * (CW + GAP)
                begin = 0.2 + r * 0.07 + (f * 8 + c) * 0.035 + rng.uniform(0, 0.08)
                p.append(cell(x, y, ch, fills[f], t, begin, rng, flip=animate))

    ly = by + bh + 22
    legend = [("GOOD SERVICE", t["ok"]), ("PLANNED WORK", t["plan"]), ("DELAYS / REDUCED", t["warn"]), ("SUSPENDED", t["bad"])]
    lx = PAD
    for label, col in legend:
        p.append(f'<rect x="{lx}" y="{ly - 8}" width="8" height="8" fill="{col}"/>')
        p.append(f'<text x="{lx + 14}" y="{ly}" font-family="{MONO}" font-size="11" fill="{t["mid"]}">{label.lower()}</text>')
        lx += 14 + len(label) * 6.7 + 22
    p.append(f'<text x="{W - PAD}" y="{ly}" font-family="{MONO}" font-size="11" fill="{t["dim"]}" text-anchor="end">'
             f'source: mta service alerts</text>')
    H = ly + 16
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="NYC subway service status board">'
            f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>' + "".join(p) + "</svg>")


def main():
    data = (json.loads((ROOT / "data/subway.json").read_text()) if "--offline" in sys.argv else fetch())
    (ROOT / "assets").mkdir(exist_ok=True)
    for th in THEMES:
        (ROOT / f"assets/subway-{th}.svg").write_text(render(th, data), encoding="utf-8")
    bad = sum(1 for r in data["rows"] if r["rank"])
    print(f'as of {data["as_of"]}: {bad} of {len(data["rows"])} line groups with active alerts')


if __name__ == "__main__":
    main()
