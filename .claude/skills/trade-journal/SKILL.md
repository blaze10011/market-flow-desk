---
name: trade-journal
description: Log closed trades and grade HOW the user is trading over time (the feedback-loop skill). Use when the user says "log this trade", "I sold/closed <ticker>", "journal this", "I just exited X at Y", "how am I trading", "review my trades", "what's my win rate / payoff ratio / expectancy", "am I improving", or wants their trading performance and habits checked.
---

# Trade Journal (feedback loop)

Make the user better over time by grading every trade in R-multiples and catching their known leak (cutting winners early / letting losers run) before it costs them. This is the layer that compounds skill, not just places trades.

## Logging a trade
When the user closes a trade (e.g. "I sold MRVL at 320, I was in at 250 with a stop at 226, 5 shares"), append it via:
  `python3 scripts/journal.py add <TICKER> <ENTRY> <EXIT> <STOP> [SHARES] [SETUP] [followed yes/no] [NOTES...]`
Ask for the stop if they didn't give one — without it there's no R-multiple, which is the whole point. "followed" = did they stick to the plan (held to target / honored stop). Trades are stored in the “Closed Trades” sheet of `data/trading-log.xlsx` (the Excel book — he can also open and edit it directly).

## Reviewing performance
Run `python3 scripts/journal.py` and interpret ONLY what it prints. Highlight, in order:
1. **Expectancy (R per trade)** — the headline. Positive = a real edge. This matters more than win rate.
2. **Payoff ratio** — avg win vs avg loss. Their baseline year was 0.33 (winners a third of losers); the goal is >1.5.
3. **Behavior check** — the script flags "cutting winners early" and "letting losers run". Call these out plainly and tie them to the fix (hold to the 2:1 target; honor the stop).
4. **Vs baseline** — are they beating their old 88%-win / 0.33-payoff self? Say it straight.

## Rules
- Win rate is vanity; **expectancy and payoff ratio are what matter** — keep the user focused there.
- Be honest, not flattering: if they cut a winner early or moved a stop, name it.
- Encourage logging EVERY closed trade — the journal is only as useful as it is complete.
- Decision support and self-review, not advice.
