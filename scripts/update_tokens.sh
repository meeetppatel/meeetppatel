#!/bin/bash
# Run on your Mac from anywhere: counts Claude Code tokens (daily totals only)
# and pushes data/tokens.json; GitHub Actions then redraws the panel.
set -euo pipefail
cd "$(dirname "$0")/.."
git pull -q --rebase
python3 scripts/token_spend.py
git add data/tokens.json
git diff --cached --quiet && { echo "no change"; exit 0; }
git commit -q -m "chore: update AI usage totals"
git push -q
echo "pushed; the panel re-renders on GitHub in about a minute"
