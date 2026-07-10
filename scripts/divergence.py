#!/usr/bin/env python3
"""
Divergence Detector — the early-warning engine.

RSI and MACD tell you today's momentum. This finds DIVERGENCE: when price
makes a higher high but momentum makes a LOWER high (bearish — the move is
running out of fuel), or price makes a lower low but momentum makes a HIGHER
low (bullish — selling is exhausting). Divergence often shows up BEFORE the
trend line breaks, so it's the earliest read a swing trader gets on a turn.

Uses the SAME Wilder RSI + 12/26/9 MACD math as technical.py / the brief.

Usage:
  python3 scripts/divergence.py                # all 10 traded names
  python3 scripts/divergence.py MRVL TSLA MU   # specific tickers
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, fetch_ohlcv

SWING_K = 3        # a swing = local extreme with K bars lower/higher on each side
LOOKBACK = 60      # only consider swings within the last N trading bars
FRESH = 10         # flag divergence as "fresh" if newest swing is within N bars


def _rsi(close, period=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _macd_hist(close):
    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    signal = macd.ewm(span=9, adjust=False).mean()
    return macd - signal


def _swings(v, k=SWING_K):
    """Return (highs, lows) as lists of integer positions of local extremes."""
    highs, lows = [], []
    for i in range(k, len(v) - k):
        win = v[i - k:i + k + 1]
        if v[i] == win.max() and win.argmax() == k:
            highs.append(i)
        if v[i] == win.min() and win.argmin() == k:
            lows.append(i)
    return highs, lows


def analyze(ticker):
    df = fetch_ohlcv(ticker, period="1y")
    if df is None or len(df) < 80:
        print(f"\n  {ticker}: not enough data"); return
    c = df["Close"]
    rsi = _rsi(c)
    hist = _macd_hist(c)
    price = float(c.iloc[-1])
    cv = c.values

    n = len(cv)
    lo_bound = n - LOOKBACK
    highs, lows = _swings(cv)
    highs = [i for i in highs if i >= lo_bound]
    lows = [i for i in lows if i >= lo_bound]

    findings = []
    # --- bearish: two most recent swing HIGHS, price up but momentum down ---
    if len(highs) >= 2:
        a, b = highs[-2], highs[-1]
        if cv[b] > cv[a]:
            if rsi.iloc[b] < rsi.iloc[a]:
                findings.append(("BEARISH", "RSI", a, b, rsi.iloc[a], rsi.iloc[b]))
            if hist.iloc[b] < hist.iloc[a]:
                findings.append(("BEARISH", "MACD", a, b, hist.iloc[a], hist.iloc[b]))
    # --- bullish: two most recent swing LOWS, price down but momentum up ---
    if len(lows) >= 2:
        a, b = lows[-2], lows[-1]
        if cv[b] < cv[a]:
            if rsi.iloc[b] > rsi.iloc[a]:
                findings.append(("BULLISH", "RSI", a, b, rsi.iloc[a], rsi.iloc[b]))
            if hist.iloc[b] > hist.iloc[a]:
                findings.append(("BULLISH", "MACD", a, b, hist.iloc[a], hist.iloc[b]))

    print(f"\n  {ticker:5s} ${price:,.2f}   RSI {float(rsi.iloc[-1]):.0f}   "
          f"MACD hist {float(hist.iloc[-1]):+.2f}")
    if not findings:
        print("        no RSI/MACD divergence on recent swings — momentum agrees with price")
        return
    dates = df.index
    for kind, osc, a, b, va, vb in findings:
        newest = max(a, b)
        fresh = " ⚡FRESH" if newest >= n - FRESH else ""
        d1, d2 = dates[a].date(), dates[b].date()
        arrow = "price ↑ / " + osc + " ↓" if kind == "BEARISH" else "price ↓ / " + osc + " ↑"
        print(f"        {kind} {osc} divergence  ({arrow}){fresh}")
        print(f"           {d1}: {va:+.1f}   →   {d2}: {vb:+.1f}")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    print("=" * 66)
    print("  DIVERGENCE DETECTOR — RSI & MACD vs price swings (early-turn radar)")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 66)
    for t in tickers:
        analyze(t)
    print()
