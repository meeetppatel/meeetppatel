"""Count your AI coding-assistant tokens from local logs. RUN THIS ON YOUR MAC.

Sources (whichever exist):
  Claude Code  ~/.claude/projects/**/*.jsonl        per-message usage
  Codex        ~/.codex/{sessions,archived_sessions}/**/*.jsonl
               running per-session totals -> converted to per-event deltas

Keeps ONLY dates and token counts (no prompts, responses or file names) and
writes daily totals to data/tokens.json:

    fresh  = new work: input + output (+ cache creation for Claude)
    cached = context re-sent and read back from cache

Usage (from the repo folder):
    python3 scripts/token_spend.py            # write data/tokens.json
    python3 scripts/token_spend.py --print    # just show totals
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = os.path.expanduser("~")


def _lines(path: str, needle: str):
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if needle in line:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def scan_claude(home: str = HOME) -> dict[str, dict[str, int]]:
    days: dict[str, dict[str, int]] = defaultdict(lambda: {"fresh": 0, "cached": 0})
    seen: set[tuple] = set()
    for path in glob.glob(os.path.join(home, ".claude/projects/**/*.jsonl"), recursive=True):
        for o in _lines(path, '"usage"'):
            m = o.get("message")
            u = m.get("usage") if isinstance(m, dict) else None
            ts = o.get("timestamp")
            if not u or not ts:
                continue
            key = (m.get("id"), o.get("requestId"))
            if key != (None, None):
                if key in seen:              # the same response is logged more than once
                    continue
                seen.add(key)
            d = days[ts[:10]]
            d["fresh"] += int(u.get("input_tokens") or 0) + int(u.get("output_tokens") or 0) \
                + int(u.get("cache_creation_input_tokens") or 0)
            d["cached"] += int(u.get("cache_read_input_tokens") or 0)
    return dict(days)


def scan_codex(home: str = HOME) -> dict[str, dict[str, int]]:
    """Codex logs a cumulative total per session; attribute each increase to its day."""
    days: dict[str, dict[str, int]] = defaultdict(lambda: {"fresh": 0, "cached": 0})
    seen_files: set[str] = set()
    for sub in ("sessions", "archived_sessions"):
        for path in sorted(glob.glob(os.path.join(home, ".codex", sub, "**/*.jsonl"), recursive=True)):
            name = os.path.basename(path)    # survives the move to archived_sessions/
            if name in seen_files:
                continue
            seen_files.add(name)
            prev_total = prev_cached = None
            for o in _lines(path, "total_token_usage"):
                info = (o.get("payload") or {}).get("info") or {}
                tot = info.get("total_token_usage")
                ts = o.get("timestamp")
                if not tot or not ts:
                    continue
                total = int(tot.get("total_tokens") or 0)
                cached = int(tot.get("cached_input_tokens") or 0)
                if prev_total is None:       # first event: count only its own turn
                    last = info.get("last_token_usage") or {}
                    d_total, d_cached = int(last.get("total_tokens") or total), int(last.get("cached_input_tokens") or cached)
                else:
                    d_total, d_cached = total - prev_total, cached - prev_cached
                prev_total, prev_cached = total, cached
                if d_total <= 0:             # repeated snapshot, nothing new
                    continue
                d = days[ts[:10]]
                d["cached"] += max(0, d_cached)
                d["fresh"] += max(0, d_total - d_cached)
    return dict(days)


def combine(*sources: dict) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(lambda: {"fresh": 0, "cached": 0})
    for src in sources:
        for day, v in src.items():
            out[day]["fresh"] += v["fresh"]
            out[day]["cached"] += v["cached"]
    return dict(sorted(out.items()))


def main() -> None:
    claude, codex = scan_claude(), scan_codex()
    days = combine(claude, codex)
    if not days:
        sys.exit("No Claude Code or Codex usage found on this machine.")
    tools = {}
    for name, src in (("claude code", claude), ("codex", codex)):
        if src:
            tools[name] = {"fresh": sum(v["fresh"] for v in src.values()),
                           "cached": sum(v["cached"] for v in src.values())}
            print(f"{name:12} {len(src):4} days  {tools[name]['fresh']:>16,} fresh  {tools[name]['cached']:>16,} cached")
    out = {"sample": False, "since": next(iter(days)), "tools": tools,
           "fresh": sum(t["fresh"] for t in tools.values()),
           "cached": sum(t["cached"] for t in tools.values()),
           "days": days, "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")}
    print(f"{'combined':12} {len(days):4} days  {out['fresh']:>16,} fresh  {out['cached']:>16,} cached")
    if "--print" not in sys.argv:
        (ROOT / "data").mkdir(exist_ok=True)
        (ROOT / "data/tokens.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        print("wrote data/tokens.json (daily totals only)")


if __name__ == "__main__":
    main()
