---
name: trend-strength
description: ADX/DMI trend-strength engine — tells you whether a trend is strong enough to ride or just chop. Use when the user asks "is this a real trend?", "should I trend-follow or fade this?", "how strong is the move in <ticker>?", "is it trending or range-bound?", or as part of analyzing the daily brief. Complements RSI (momentum) and MACD (direction) by measuring trend STRENGTH — the missing third leg.
---

# Trend Strength — ADX / DMI

RSI tells you momentum, MACD tells you direction; ADX tells you whether a trend
is strong enough to trade. This decides short-vs-long conviction:
strong+rising ADX → trust the 14–20d lean; weak ADX → 1–3d range trade at best.

## Steps
1. Run from project root:
   `python3 scripts/trend_strength.py [TICKERS...]`   (no args = all 10 traded names)
2. Interpret **only** what it prints:
   - ADX <20 = NO trend (range-bound) → fade extremes, don't trend-follow; RSI/MACD signals are noisier here.
   - 20–25 = building; >25 = TRENDING (ride it); >40 = very strong but watch for exhaustion.
   - Direction from +DI vs −DI: +DI on top = bullish trend, −DI on top = bearish.
   - "rising/falling" = is the trend gaining or losing strength (ADX slope over ~1 week).
3. Deliver a one-line read per name: regime + direction + what it means for holding horizon. A high ADX with −DI on top is a strong DOWNtrend — don't buy the oversold RSI blindly.

Pairs with divergence-scan (ADX confirms whether a divergence is worth acting on). Decision support, NOT advice. Data ~15-min delayed.
