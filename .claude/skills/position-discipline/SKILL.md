---
name: position-discipline
description: Open-position R-multiple tracker — where each live trade sits vs its entry, stop, and 2:1 target, with discipline flags. Use when the user asks "how are my positions doing?", "should I take profit on X?", "am I near my stop?", "check my open trades", or as part of analyzing the daily brief so leans speak to the user's actual entries instead of abstract levels. Includes discipline flags for the classic failure mode: cutting winners early and letting losers run.
---

# Position Discipline — open trades graded in R

1R = the risk he chose at entry (entry − stop). This engine marks every open
position to market in R so the conversation is about HIS trade plan, not
generic levels: at/past +2R is where he historically cuts early or
round-trips; approaching −1R is where he historically widens stops.

## Steps
1. Run from project root:
   `python3 scripts/open_positions.py`   (reads data/trading-log.xlsx)
2. Interpret **only** what it prints per position — R now, uP&L, distance to stop, 2:1 target:
   - 🎯 AT/PAST 2:1 TARGET → this is THE moment the user's system exists for: take it or trail the stop to lock ≥+1R. Never let it round-trip. Push him to decide now, not "watch it".
   - ✅ +1R..2R → winner working; stop belongs at breakeven or better.
   - ⚠ approaching stop → the stop is the plan; do not widen it, do not average down.
   - 🛑 stop breached → should already be closed; say it bluntly.
   - "no valid stop" warning → get a stop set immediately (no stop = no plan).
3. Close with the book line: total open P&L and heat (risk if every stop hits); flag heat >6% of account.

He executes everything himself — never place trades. If the trading log still holds the seeded example book, say so. Decision support, NOT advice. Data ~15-min delayed.
