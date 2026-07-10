---
name: watchlist-curator
description: Builds and maintains a tiered watchlist (~10 per sector, safest to riskiest but profitable). Use when the user asks to "build my watchlist", "update the watchlist", "add <ticker or sector>", "re-score my list", "which of my names are safest", or wants the curated safe-to-risky-but-profitable list re-evaluated on fresh data.
---

# Watchlist Curator

Maintain `data/watchlist.yaml`: per sector, ~10 names in 3 risk tiers, sorted safest → riskiest, every name profitable.

## Tiering rule
- `tier_1_anchor` — safest: mega-cap, profitable, low debt, wide moat.
- `tier_2_core` — large-cap growth, strong but pricier.
- `tier_3_satellite` — high-beta / volatile but **still profitable** (positive earnings or FCF). This is the "unsafe but profitable" bucket — never pure speculation.

## Steps

1. Run `python3 scripts/curate.py` (or `python3 scripts/curate.py <sector>` for one) to pull fundamentals + safety scores.
2. Interpret the output:
   - Confirm scores descend anchor → core → satellite. If a satellite scores higher than an anchor, propose moving it up (and vice-versa).
   - Surface any **RULE BREAKERS** (negative margin/FCF) the script flagged → propose demoting or removing them.
3. To add/remove names or whole sectors, edit `data/watchlist.yaml`, then re-run `curate.py` to re-score.
4. Deliver a clean per-sector tiered table with the safety score and a one-line reason per tier.

Keep ~10 names per sector across both GICS sectors and thematic baskets (defense, AI-infrastructure, etc.). Fundamentals are point-in-time from yfinance — re-run periodically to keep scores fresh.
