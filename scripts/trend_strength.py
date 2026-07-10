#!/usr/bin/env python3
"""
Trend Strength — ADX / DMI (Wilder), the "is this trend real?" engine.

RSI = momentum, MACD = direction. Neither tells you whether a trend is
STRONG enough to ride or just chop. ADX fills that hole:
  ADX < 20  → no real trend (range-bound; fade extremes, don't trend-follow)
  20–25     → trend building
  > 25      → real trend in force (ride it)
  > 40      → very strong (but watch for exhaustion)
Direction comes from +DI vs -DI (+DI on top = bullish trend, -DI on top = bearish).

This informs short-vs-long: strong+rising ADX → trust the 14–20d
lean; weak ADX → treat it as a 1–3d range trade at best.

Usage:
  python3 scripts/trend_strength.py               # all 10 traded names
  python3 scripts/trend_strength.py INTC MRVL     # specific tickers
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, fetch_ohlcv


def _wilder(s, period):
    """Wilder's smoothing (RMA) == ewm(alpha=1/period) — matches their RSI/ATR."""
    return s.ewm(alpha=1 / period, adjust=False).mean()


def adx_dmi(df, period=14):
    h, l, c = df["High"], df["Low"], df["Close"]
    up = h.diff()
    dn = -l.diff()
    plus_dm = np.where((up > dn) & (up > 0), up, 0.0)
    minus_dm = np.where((dn > up) & (dn > 0), dn, 0.0)
    plus_dm = pd.Series(plus_dm, index=df.index)
    minus_dm = pd.Series(minus_dm, index=df.index)

    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    atr = _wilder(tr, period)

    plus_di = 100 * _wilder(plus_dm, period) / atr.replace(0, np.nan)
    minus_di = 100 * _wilder(minus_dm, period) / atr.replace(0, np.nan)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = _wilder(dx, period)
    return adx, plus_di, minus_di


def _regime(a):
    if a != a:
        return "n/a"
    if a < 20:
        return "NO TREND (range-bound / chop)"
    if a < 25:
        return "trend building"
    if a < 40:
        return "TRENDING (ride it)"
    return "VERY STRONG (watch for exhaustion)"


def analyze(ticker):
    df = fetch_ohlcv(ticker, period="1y")
    if df is None or len(df) < 60:
        print(f"\n  {ticker}: not enough data"); return
    adx, pdi, mdi = adx_dmi(df)
    a = float(adx.iloc[-1])
    a_prev = float(adx.iloc[-6]) if len(adx) > 6 else a       # ~1 week ago
    slope = "rising" if a > a_prev + 0.5 else "falling" if a < a_prev - 0.5 else "flat"
    p, m = float(pdi.iloc[-1]), float(mdi.iloc[-1])
    direction = "bullish (+DI on top)" if p >= m else "bearish (-DI on top)"

    lean = ""
    if a >= 25 and p >= m:
        lean = "→ uptrend has force; trust the longer lean"
    elif a >= 25 and p < m:
        lean = "→ downtrend has force; don't catch the knife"
    elif a < 20:
        lean = "→ no trend to ride; range trade / wait for direction"
    else:
        lean = "→ trend forming; confirmation not there yet"

    print(f"\n  {ticker:5s}  ADX {a:4.1f} ({slope})   +DI {p:4.1f}  -DI {m:4.1f}")
    print(f"        {_regime(a)} · {direction}")
    print(f"        {lean}")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    print("=" * 66)
    print("  TREND STRENGTH — ADX / DMI (Wilder). Is the trend real or chop?")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 66)
    for t in tickers:
        analyze(t)
    print()
