---
name: divergence-scan
description: RSI/MACD divergence detector — the early-turn radar. Use when the user asks "is anything about to turn?", "any divergences?", "is this move running out of steam?", "check momentum vs price on <ticker>", or as part of analyzing the daily brief. Flags when price makes a higher high but RSI/MACD makes a lower high (bearish exhaustion) or price makes a lower low but momentum makes a higher low (bullish exhaustion) — often BEFORE the trend line breaks.
---

# Divergence Scan — early-turn radar

Divergence is the earliest read on a reversal: price and momentum disagreeing.
Bearish = price higher-high but RSI/MACD lower-high (buyers exhausting).
Bullish = price lower-low but RSI/MACD higher-low (sellers exhausting).
Uses the same Wilder RSI + 12/26/9 MACD as the brief, so it agrees with the other tools.

## Steps
1. Run from project root:
   `python3 scripts/divergence.py [TICKERS...]`   (no args = all 10 traded names)
2. Interpret **only** what it prints (never invent levels). For each name:
   - "no divergence" = momentum confirms the move; nothing to flag.
   - BEARISH divergence = the up-move is losing fuel; tighten stops / don't add / consider trimming into strength. Strongest when ⚡FRESH (newest swing within ~2 weeks) and on BOTH RSI and MACD.
   - BULLISH divergence = selling is exhausting; a bounce/turn is more likely — but pair with trend before acting (a bullish divergence inside a strong downtrend can still fail).
3. Deliver a one-line read per flagged name: kind (bull/bear), which oscillator(s), fresh or not, and what it implies for a 1–3d vs 14–20d lean.

Divergence is a WARNING, not a trigger — always confirm with trend-strength (ADX) and a price level before acting. Decision support, NOT advice. Data ~15-min delayed.
