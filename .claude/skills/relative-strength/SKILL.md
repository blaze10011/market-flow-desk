---
name: relative-strength
description: Relative-strength-vs-basket engine — the user's core mental model (move = basket tide × beta + residual) quantified per name. Use when he asks "is <ticker> a leader or a laggard?", "is it outperforming its sector?", "was that a one-off or is it persistently lagging?", "which of my names have real alpha?", or as part of analyzing the daily brief. Tracks each STOCK vs its OWN basket ETF over time (rotation.py only does sectors vs SPY).
---

# Relative Strength vs Basket — the residual, per name

the user's whole model is: a move = sector tide (basket ETF) × beta + stock-specific
residual. This isolates that residual over time — is a name a genuine LEADER
(real alpha) or a LAGGARD (the tide is carrying it, or it's bleeding).

## Steps
1. Run from project root:
   `python3 scripts/rel_strength.py [TICKERS...]`   (no args = all 10 traded names)
2. Interpret **only** what it prints. For each name it shows relative return
   (stock% − basket%) over 5/21/63 days and where the RS line sits in its 3-mo range:
   - LEADER = outperforming its basket, RS near highs → strength is real, not just beta. Favor holding.
   - LAGGARD = underperforming, RS near lows → weakness is stock-specific, not just the tide. Extra caution / candidate to cut.
   - IN-LINE = pure tide, little residual → today's move was the sector, don't over-read the name.
   - MIXED = recent residual and the longer RS trend disagree → cooling after a run, watch it.
3. Deliver a one-line read per name tying it back to the brief's sector-vs-stock call — this is the tool that confirms whether a one-day divergence is persistent.

Decision support, NOT advice. Data ~15-min delayed.
