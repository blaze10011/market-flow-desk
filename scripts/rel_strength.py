#!/usr/bin/env python3
"""
Relative Strength vs Basket — your mental model, quantified per name.

Your model: a move = sector tide (basket ETF) × beta, plus stock-specific
residual. rotation.py tracks the SECTORS vs SPY. This tracks each STOCK vs
its OWN basket over time — the residual. It answers: is MU a *persistent*
laggard to SMH or was today a one-off? Is INTC a genuine leader or just
high-beta noise?

RS ratio = stock / basket, indexed to 100. Rising = outperforming the tide
(leader / real alpha); falling = lagging (the tide is carrying it, or it's
bleeding). Also reports relative return over 5 / 21 / 63 trading days
(stock_return − basket_return), same method as rotation.py.

Usage:
  python3 scripts/rel_strength.py             # all 10 traded names
  python3 scripts/rel_strength.py MU INTC     # specific tickers
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, basket_of, fetch_close


def _ret(s, days):
    s = s.dropna()
    n = min(days, len(s) - 1)
    return (s.iloc[-1] / s.iloc[-1 - n] - 1) * 100 if n > 0 else np.nan


def analyze(ticker, cache):
    bk = basket_of(ticker)
    s = cache.get(ticker)
    b = cache.get(bk)
    if s is None or b is None or len(s.dropna()) < 65 or len(b.dropna()) < 65:
        print(f"\n  {ticker:5s} (vs {bk})  not enough data"); return

    # relative return = stock% − basket% over each horizon
    r5 = _ret(s, 5) - _ret(b, 5)
    r21 = _ret(s, 21) - _ret(b, 21)
    r63 = _ret(s, 63) - _ret(b, 63)

    # RS line: stock/basket ratio, indexed to 100 at the start of the window
    joined = s.to_frame("s").join(b.rename("b"), how="inner").dropna()
    ratio = (joined["s"] / joined["b"])
    rs = ratio / ratio.iloc[-63] * 100          # ~3 months of RS line
    cur = float(rs.iloc[-1])
    hi = float(rs.tail(63).max())
    lo = float(rs.tail(63).min())
    pos = (cur - lo) / (hi - lo) * 100 if hi > lo else 50

    if r21 > 1.5 and pos > 66:
        verdict = "LEADER — outperforming its basket, RS near highs"
    elif r21 < -1.5 and pos < 34:
        verdict = "LAGGARD — underperforming its basket, RS near lows"
    elif abs(r21) <= 1.5:
        verdict = "IN-LINE — moving with its basket (pure tide, little residual)"
    else:
        verdict = "MIXED — residual and RS-line trend disagree; watch it"

    print(f"\n  {ticker:5s} vs {bk}   rel-return  5d {r5:+5.1f}%  21d {r21:+5.1f}%  63d {r63:+5.1f}%")
    print(f"        RS line {pos:3.0f}% up its 3-mo range   →  {verdict}")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    baskets = sorted({basket_of(t) for t in tickers})
    close = fetch_close(list(dict.fromkeys(tickers + baskets)), period="6mo")
    cache = {col: close[col] for col in close.columns}

    print("=" * 66)
    print("  RELATIVE STRENGTH vs BASKET — stock's residual over its sector tide")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 66)
    for t in tickers:
        analyze(t, cache)
    print()
