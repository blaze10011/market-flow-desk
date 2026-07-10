#!/usr/bin/env python3
"""
Money Flow Index — volume-weighted RSI (the conviction check).

RSI only looks at price. MFI is RSI that also weighs VOLUME, so it separates
a real, volume-backed move from a thin drift. Printed next to plain RSI:
  - MFI and RSI aligned        → the move has conviction behind it
  - MFI well BELOW RSI         → price rose without volume (weak / suspect)
  - MFI well ABOVE RSI         → heavy accumulation the price hasn't caught up to
  >80 overbought · <20 oversold (same scale as RSI).

This is exactly the SOFI situation from the brief: RSI looked fine but volume
was 0.1× average — MFI catches that in one number.

Usage:
  python3 scripts/mfi.py               # all 10 traded names
  python3 scripts/mfi.py SOFI TSLA     # specific tickers
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, fetch_ohlcv


def _rsi(close, period=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def _mfi(df, period=14):
    tp = (df["High"] + df["Low"] + df["Close"]) / 3.0
    rmf = tp * df["Volume"]
    up = tp.diff() > 0
    dn = tp.diff() < 0
    pos = rmf.where(up, 0.0).rolling(period).sum()
    neg = rmf.where(dn, 0.0).rolling(period).sum()
    ratio = pos / neg.replace(0, np.nan)
    return 100 - 100 / (1 + ratio)


def _zone(x):
    return "OVERBOUGHT" if x > 80 else "oversold" if x < 20 else "neutral"


def analyze(ticker):
    df = fetch_ohlcv(ticker, period="1y")
    if df is None or len(df) < 40:
        print(f"\n  {ticker}: not enough data"); return
    mfi = float(_mfi(df).iloc[-1])
    rsi = float(_rsi(df["Close"]).iloc[-1])
    gap = mfi - rsi

    if abs(gap) <= 8:
        read = "aligned with RSI → move has volume conviction"
    elif gap < -8:
        read = "well below RSI → price rose on thin volume (weak / suspect)"
    else:
        read = "well above RSI → volume accumulating under the price"

    print(f"\n  {ticker:5s}  MFI {mfi:4.0f} ({_zone(mfi)})   RSI {rsi:4.0f}   "
          f"gap {gap:+.0f}")
    print(f"        {read}")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    print("=" * 66)
    print("  MONEY FLOW INDEX — volume-weighted RSI (does the move have conviction?)")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 66)
    for t in tickers:
        analyze(t)
    print()
