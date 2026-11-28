"""'How I work' route map: the tech stack drawn as a transit map.

Two lines meet at one terminal: the business line (question -> requirements
-> validation -> reporting) and the data line (ingest -> store -> model ->
analyze -> visualize), both ending at DECIDE. A dashed branch covers
automation. Trains ride each line on page load and stations light up as
they pass. Writes assets/map-dark.svg and assets/map-light.svg.

Edit STATIONS to change what's on the map.
"""
from __future__ import annotations

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 850, 500
PAD = 24
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

Y_BIZ, Y_DATA, Y_AUTO = 128, 268, 392
X = [100, 236, 372, 508, 644]
X_END = 785

# (line, x, y, name, tools, detail, label side)
STATIONS = [
    ("biz", X[0], Y_BIZ, "ASK", "business question", "kpis · scope", "up"),
    ("biz", X[1], Y_BIZ, "REQUIREMENTS", "user stories · jira", "agile sprints", "up"),
    ("biz", X[2], Y_BIZ, "VALIDATE", "uat · documentation", "data quality checks", "up"),
    ("biz", X[3], Y_BIZ, "REPORT", "recurring reporting", "kpi tracking", "up"),
    ("data", X[0], Y_DATA, "INGEST", "python · apis", "csv · json · excel", "up"),
    ("data", X[1], Y_DATA, "STORE", "postgres · bigquery", "sql server (t-sql)", "up"),
    ("data", X[2], Y_DATA, "MODEL", "sql · dbt", "ctes · window fns", "up"),
    ("data", X[3], Y_DATA, "ANALYZE", "pandas · scipy", "scikit-learn · excel", "up"),
    ("data", X[4], Y_DATA, "VISUALIZE", "tableau · power bi", "dax · power query", "up"),
    ("end", X_END, Y_DATA, "DECIDE", "memo · powerpoint", "plain-english recs", "down"),
    ("auto", X[3], Y_AUTO, "AUTOMATE", "github actions", "scheduled pipelines", "down"),
    ("auto", X[4], Y_AUTO, "AI ASSIST", "claude api · fastapi", "prompt iteration", "down"),
]

THEMES = {
    "dark":  dict(bg="#0d1117", fg="#e6edf3", mid="#9aa2ad", dim="#5f6670", stn="#0d1117",
                  biz="#e3b341", data="#3fb950", auto="#a371f7", train="#ffffff"),
    "light": dict(bg="#ffffff", fg="#1f2328", mid="#57606a", dim="#8a929b", stn="#ffffff",
                  biz="#bf8700", data="#1a7f37", auto="#8250df", train="#1f2328"),
}

TRAIN_DUR = 3.6   # seconds for a train to ride its line
T0 = 0.3


def paths():
    r = 22  # corner radius for the business line's drop into DECIDE
    biz = (f"M{X[0]} {Y_BIZ} H{X_END - r} Q{X_END} {Y_BIZ} {X_END} {Y_BIZ + r} V{Y_DATA}")
    data = f"M{X[0]} {Y_DATA} H{X_END}"
    auto = (f"M{X[2]} {Y_DATA} V{Y_AUTO - r} Q{X[2]} {Y_AUTO} {X[2] + r} {Y_AUTO} H{X[4] + 46}")
    return {"biz": biz, "data": data, "auto": auto}


def arrival(line: str, x: float, y: float) -> float:
    """Rough time the train reaches a station (for lighting it up)."""
    if line == "biz":
        total = (X_END - X[0]) + (Y_DATA - Y_BIZ)
        return T0 + TRAIN_DUR * (x - X[0]) / total
    if line in ("data", "end"):
        return T0 + TRAIN_DUR * (x - X[0]) / (X_END - X[0])
    total = (Y_AUTO - Y_DATA) + (X[4] + 46 - X[2])
    return T0 + 1.2 + TRAIN_DUR * 0.8 * ((Y_AUTO - Y_DATA) + (x - X[2])) / total


def txt(x, y, s, fill, size=11, anchor="middle", weight=None, spacing=None):
    w = f' font-weight="{weight}"' if weight else ""
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x:g}" y="{y:g}" font-family="{MONO}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{w}{ls}>{escape(s)}</text>')


def fade(begin):
    return f'<animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur=".45s" fill="freeze"/>'


def render(theme: str) -> str:
    t = THEMES[theme]
    P = paths()
    out = [f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>']

    # header
    out.append(f'<text x="{PAD}" y="30" font-family="{MONO}" font-size="12" fill="{t["fg"]}" letter-spacing="1.5">'
               f'HOW I WORK  <tspan fill="{t["dim"]}" letter-spacing="0">·  route map of my stack</tspan></text>')
    out.append(txt(W - PAD, 30, f"3 lines · {len(STATIONS)} stations", t["mid"], 12, "end"))

    # tracks (draw in: stroke-dashoffset)
    styles = {"biz": ("biz", ""), "data": ("data", ""), "auto": ("auto", ' stroke-dasharray="10 7"')}
    for key, d in P.items():
        col = t[styles[key][0]]
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round" '
                   f'stroke-linejoin="round" opacity=".9"{styles[key][1]}/>')

    # line badges at the start of each line
    for key, label, x, y in (("biz", "B", X[0] - 36, Y_BIZ), ("data", "D", X[0] - 36, Y_DATA),
                              ("auto", "A", X[2] - 30, Y_AUTO)):
        if key == "auto":
            continue
        out.append(f'<circle cx="{x}" cy="{y}" r="10" fill="{t[key]}"/>')
        out.append(txt(x, y + 4, label, t["bg"], 11, weight="700"))

    # stations
    for line, x, y, name, tools, detail, side in STATIONS:
        col = t["data"] if line == "end" else t[line]
        a = arrival(line, x, y)
        if line == "end":
            out.append(f'<circle cx="{x}" cy="{y}" r="13" fill="{t["stn"]}" stroke="{t["biz"]}" stroke-width="4"/>')
            out.append(f'<circle cx="{x}" cy="{y}" r="6.5" fill="{t["stn"]}" stroke="{t["data"]}" stroke-width="3.5"/>')
        else:
            out.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{t["stn"]}" stroke="{col}" stroke-width="3.5"/>')
        # lit core when the train arrives
        out.append(f'<circle cx="{x}" cy="{y}" r="{3.6 if line != "end" else 3}" fill="{col}" opacity="0">{fade(a)}</circle>')
        # labels
        if side == "up":
            ys = (y - 56, y - 39, y - 24)
        else:
            ys = (y + 32, y + 49, y + 64)
        g = [txt(x, ys[0], name, t["fg"], 12, weight="700", spacing="1"),
             txt(x, ys[1], tools, t["mid"], 11),
             txt(x, ys[2], detail, t["dim"], 10.5)]
        out.append(f'<g opacity="0">{fade(a + 0.05)}' + "".join(g) + "</g>")

    # trains
    for key, delay, dur in (("biz", T0, TRAIN_DUR), ("data", T0, TRAIN_DUR), ("auto", T0 + 1.2, TRAIN_DUR * 0.8)):
        out.append(f'<circle r="5.5" fill="{t["train"]}" opacity="0">'
                   f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.05;.9;1" begin="{delay}s" dur="{dur}s" fill="freeze"/>'
                   f'<animateMotion path="{P[key]}" begin="{delay}s" dur="{dur}s" fill="freeze" '
                   f'calcMode="spline" keyTimes="0;1" keySplines=".45 0 .35 1"/></circle>')

    # legend
    ly = H - 22
    items = [("biz", "B  business line", ""), ("data", "D  data line", ""), ("auto", "A  automation branch", ' stroke-dasharray="6 4"')]
    lx = PAD
    for key, label, dash in items:
        out.append(f'<line x1="{lx}" x2="{lx + 26}" y1="{ly - 4}" y2="{ly - 4}" stroke="{t[key]}" stroke-width="5" stroke-linecap="round"{dash}/>')
        out.append(txt(lx + 36, ly, label, t["mid"], 11, "start"))
        lx += 36 + len(label) * 6.7 + 30
    out.append(txt(W - PAD, ly, "both lines terminate at DECIDE", t["dim"], 11, "end"))

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="Route map of how I work: a business line and a data line meeting at a decision, plus an automation branch">'
            + "".join(out) + "</svg>")


def main():
    (ROOT / "assets").mkdir(exist_ok=True)
    for th in THEMES:
        (ROOT / f"assets/map-{th}.svg").write_text(render(th), encoding="utf-8")
    print("wrote assets/map-dark.svg, assets/map-light.svg")


if __name__ == "__main__":
    main()
