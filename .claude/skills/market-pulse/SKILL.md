---
name: market-pulse
description: Daily market-flow read. Use when the user asks "what's hot today", "which sector is on the run / in play", "where is money rotating", "what's volatile right now", or wants a read on sector rotation and the macro backdrop before making a trade or watchlist decision.
---

# Market Pulse

Tell the user which sectors money is rotating **into** vs **out of** right now, what is volatile (in play), and the macro regime behind it.

## Steps

1. Run both scanners from the project root:
   - `python3 scripts/rotation.py` — sector + thematic relative strength vs SPY, volatility, RSI.
   - `python3 scripts/macro.py` — yields, VIX, dollar, oil, gold backdrop.
2. Interpret **only what the scripts printed** (never invent numbers):
   - Top of the rotation table = leaders, money flowing IN. Bottom = laggards, flowing OUT.
   - `inPLAY` = above-median volatility + positive score → where the action is.
   - `RSI > 75` = extended (pullback risk); `< 30` = oversold (possible bounce).
   - Use the macro backdrop as the *why* (e.g. yields + oil up + VIX up → risk-off, energy/defense lead, long-duration tech lags).
3. Deliver a short ranked read:
   - **IN:** … **OUT:** … **In play (volatile):** … **Backdrop:** …
   - Then suggest the natural next step: Thematic Flow (to map *why* a theme is moving) or a single-stock deep dive.

Data is ~15-min delayed / EOD (free tier) — fine for flow and swing reads, not intraday scalping. This is decision support, not a buy/sell signal.
