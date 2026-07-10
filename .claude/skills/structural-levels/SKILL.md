---
name: structural-levels
description: Structural support/resistance — swing pivots, unfilled gaps, and key moving averages the market actually made, with distance in % and ATRs. Use when the user asks "where's support on X?", "where should my stop go?", "what's the next resistance?", "key levels for X", or as part of analyzing the daily brief so every lean's level is anchored to structure instead of a naked ATR multiple. Feeds the technical-analysis trade plan too.
---

# Structural Levels — where the market actually turned

ATR-multiple stops are formulas. Real levels are the prices where the market
itself turned (swing pivots), left a hole (unfilled gaps), or where everyone
else is watching (20/50/200-DMA). Stops belong BEHIND structure.

## Steps
1. Run from project root:
   `python3 scripts/levels.py [TICKERS...]`   (no args = all 10 traded names)
2. Interpret **only** what it prints:
   - Nearest 3 resistances above / 3 supports below, each with % distance and ATR distance.
   - "×2/×3" = merged cluster touched multiple times — stronger level.
   - A level <0.5 ATR away is effectively AT price — expect a reaction there first.
   - Old swing lows appearing as resistance (or highs as support) = broken level being retested; that's normal polarity flip, read it as such.
3. When giving a lean+level: put the invalidation just BEYOND the nearest structural support (long) or resistance (short), not at a round ATR multiple; quote the level the script printed.

Decision support, NOT advice. Data ~15-min delayed / EOD.
