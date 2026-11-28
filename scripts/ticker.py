"""LED news-ticker footer: live NYC weather, subway summary, 311 headline,
and profile links, scrolling like the Times Square ticker.

Weather: National Weather Service, Central Park station (KNYC), no key.
Also reads data/subway.json and data/nyc311.json if present.
Writes assets/ticker-dark.svg and assets/ticker-light.svg.
"""
from __future__ import annotations

import json
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NWS = "https://api.weather.gov/stations/KNYC/observations/latest"

W, H = 850, 92
PX, PY, PW, PH = 24, 14, 802, 50      # LED panel
FS = 26                               # font size; LED grid = 4px
SPEED = 75                            # px per second
SEP = "  ◆  "
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"

THEMES = {
    "dark":  dict(bg="#0d1117", panel="#07090c", off="#1b1710", lit="#ffb22e", rim="#21262d", cap="#5f6670"),
    "light": dict(bg="#ffffff", panel="#0b0d10", off="#1d1a12", lit="#ffb22e", rim="#d0d7de", cap="#8a929b"),
}


def weather() -> str | None:
    try:
        req = urllib.request.Request(NWS, headers={"User-Agent": "github-profile-readme-ticker"})
        with urllib.request.urlopen(req, timeout=30) as r:
            p = json.load(r)["properties"]
        c = p["temperature"]["value"]
        desc = (p.get("textDescription") or "").upper()
        if c is None:
            return f"NYC NOW: {desc}" if desc else None
        return f"NYC NOW {round(c * 9 / 5 + 32)}°F {desc}".strip()
    except Exception:
        return None  # ticker still renders without weather


def subway() -> str | None:
    f = ROOT / "data/subway.json"
    if not f.exists():
        return None
    rows = json.loads(f.read_text())["rows"]
    good = sum(1 for r in rows if r["rank"] == 0)
    worst = max(rows, key=lambda r: r["rank"])
    if worst["rank"] >= 4:
        where = ", ".join((worst["note"] or worst["lines"]).split())
        return f"SUBWAY: {worst['status']} ({where}) · {good} OF {len(rows)} LINE GROUPS GOOD SERVICE"
    return f"SUBWAY: {good} OF {len(rows)} LINE GROUPS GOOD SERVICE"


def three11() -> str | None:
    f = ROOT / "data/nyc311.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    pool = [c for c in d["categories"] if c["name"] != "everything else" and c["avg"] >= 200]
    if not pool:
        return f"311: {d['total']:,} REQUESTS YESTERDAY"
    c = max(pool, key=lambda c: abs(c["n"] - c["avg"]) / c["avg"])
    r = c["n"] / c["avg"]
    move = f"{r:.1f}× NORMAL" if r >= 1.5 else f"{abs(r - 1) * 100:.0f}% {'ABOVE' if r > 1 else 'BELOW'} NORMAL"
    return f"311: {c['name'].upper()} COMPLAINTS {move}"


def message() -> str:
    parts = ["MEET PATEL · DATA & BUSINESS ANALYST", "OPEN TO WORK",
             weather(), subway(), three11(),
             "PORTFOLIO: MEEETPPATEL.GITHUB.IO", "LINKEDIN.COM/IN/MEEETPPATEL"]
    return SEP.join(p for p in parts if p) + SEP


def render(theme: str, msg: str) -> str:
    t = THEMES[theme]
    L = round(len(msg) * FS * 0.6)          # textLength pins the width on every font
    dur = L / SPEED
    ty = PY + PH / 2 + FS * 0.36
    line = (f'font-family="{MONO}" font-size="{FS}" font-weight="700" textLength="{L}" '
            f'lengthAdjust="spacingAndGlyphs" fill="{t["lit"]}"')
    copies = (f'<text x="{PX + 8}" y="{ty:.1f}" {line}>{escape(msg)}</text>'
              f'<text x="{PX + 8 + L}" y="{ty:.1f}" {line}>{escape(msg)}</text>')
    scroll = (f'<animateTransform attributeName="transform" type="translate" from="0 0" to="-{L} 0" '
              f'dur="{dur:.2f}s" repeatCount="indefinite"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="Scrolling ticker: {escape(msg)}">'
        f'<defs>'
        f'<pattern id="on" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.5" fill="#fff"/></pattern>'
        f'<pattern id="off" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.3" fill="{t["off"]}"/></pattern>'
        f'<mask id="dots"><rect width="{W}" height="{H}" fill="url(#on)"/></mask>'
        f'<clipPath id="win"><rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="4"/></clipPath>'
        f'<filter id="glow" x="-5%" y="-50%" width="110%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>'
        f'<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{t["panel"]}"/>'
        f'<stop offset=".04" stop-color="{t["panel"]}" stop-opacity="0"/><stop offset=".96" stop-color="{t["panel"]}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{t["panel"]}"/></linearGradient>'
        f'</defs>'
        f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
        f'<rect x="{PX - 1}" y="{PY - 1}" width="{PW + 2}" height="{PH + 2}" rx="5" fill="{t["rim"]}"/>'
        f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="4" fill="{t["panel"]}"/>'
        f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="4" fill="url(#off)"/>'
        f'<g clip-path="url(#win)">'
        f'<g opacity=".55" filter="url(#glow)"><g>{scroll}{copies}</g></g>'
        f'<g mask="url(#dots)"><g>{scroll}{copies}</g></g>'
        f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" fill="url(#fade)"/>'
        f'</g>'
        f'<text x="{PX}" y="{H - 8}" font-family="{MONO}" font-size="10.5" fill="{t["cap"]}">'
        f'live: weather · nws central park  |  subway · mta  |  311 · nyc open data</text>'
        f'</svg>'
    )


def main() -> None:
    msg = message()
    (ROOT / "assets").mkdir(exist_ok=True)
    for th in THEMES:
        (ROOT / f"assets/ticker-{th}.svg").write_text(render(th, msg), encoding="utf-8")
    print(msg)


if __name__ == "__main__":
    main()
