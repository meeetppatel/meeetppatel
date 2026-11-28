"""Pull the latest complete day of NYC 311 service requests, grouped into
categories, plus each category's 28-day daily average for comparison.

Source: NYC Open Data, "311 Service Requests from 2010 to Present" (erm2-nwe9).
No API key needed. Writes data/nyc311.json.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
AVG_DAYS = 28


def soql(**params) -> list[dict]:
    q = urllib.parse.urlencode({f"${k}": v for k, v in params.items()})
    with urllib.request.urlopen(f"{API}?{q}", timeout=90) as r:
        return json.load(r)


def category(t: str) -> str:
    """Collapse ~200 raw complaint types into a few readable buckets."""
    low = t.lower()
    if t == "HEAT/HOT WATER":
        return "heat & hot water"
    if low.startswith("noise"):
        return "noise"
    if any(k in low for k in ("parking", "driveway", "vehicle")):
        return "parking & cars"
    if t.isupper():  # HPD housing-maintenance types are published in capitals
        return "apartment repairs"
    if any(k in low for k in ("street", "sidewalk", "traffic", "sewer", "dirty", "collection",
                              "litter", "graffiti", "tree", "water", "sanitation", "snow")):
        return "streets & sanitation"
    return "everything else"


def counts(start: date, end: date) -> dict[str, int]:
    rows = soql(select="complaint_type, count(*) as n",
                where=f"created_date >= '{start}T00:00:00' and created_date < '{end}T00:00:00'",
                group="complaint_type", limit=5000)
    out: dict[str, int] = defaultdict(int)
    for r in rows:
        out[category(r.get("complaint_type", ""))] += int(r["n"])
    return dict(out)


def main() -> None:
    latest = soql(select="max(created_date) as m")[0]["m"]
    day = datetime.fromisoformat(latest).date() - timedelta(days=1)  # last *complete* day
    today = counts(day, day + timedelta(days=1))
    window = counts(day - timedelta(days=AVG_DAYS), day)
    avg = {k: v / AVG_DAYS for k, v in window.items()}
    out = {
        "sample": False,
        "day": day.isoformat(),
        "total": sum(today.values()),
        "avg_total": round(sum(avg.values()), 1),
        "categories": [
            {"name": k, "n": today.get(k, 0), "avg": round(avg.get(k, 0.0), 1)}
            for k in sorted(set(today) | set(avg), key=lambda k: -today.get(k, 0))
        ],
        "fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
    }
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/nyc311.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"{day}: {out['total']:,} requests (28-day avg {out['avg_total']:,.0f})")


if __name__ == "__main__":
    main()
