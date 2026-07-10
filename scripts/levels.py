#!/usr/bin/env python3
"""
Structural Levels — supports/resistances the market actually made.

ATR-multiple stops are formulas; real traders anchor to structure. This engine
finds, per name, the levels price itself created over the past year:
  - swing pivots  — local highs/lows (5-bar fractals), the market's turn points
  - unfilled gaps — gap zones price never traded back through (magnets/defense)
  - key MAs       — 20/50/200-DMA, the levels everyone else watches

Levels within 1% of each other are merged (a level touched twice is stronger).
Output: the nearest 3 supports below and 3 resistances above the last close,
each with distance in % and in ATRs — so a stop can sit BEHIND structure
instead of at a naked ATR multiple.

Usage:
  python3 scripts/levels.py              # all 10 traded names
  python3 scripts/levels.py MU INTC      # specific tickers
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, fetch_ohlcv

PIVOT_K = 3          # bars each side for a fractal pivot
MERGE_PCT = 0.01     # merge levels within 1%
SHOW = 3             # levels printed per side


def _atr(df, period=14):
    pc = df["Close"].shift()
    tr = np.maximum(df["High"] - df["Low"],
                    np.maximum((df["High"] - pc).abs(), (df["Low"] - pc).abs()))
    return float(tr.rolling(period).mean().iloc[-1])


def _pivots(df, k=PIVOT_K):
    """(price, kind, date) for local swing highs/lows on a ±k window."""
    hi, lo = df["High"].values, df["Low"].values
    idx = df.index
    out = []
    for i in range(k, len(df) - k):
        if hi[i] == hi[i - k:i + k + 1].max():
            out.append((float(hi[i]), "swing high", idx[i].date()))
        if lo[i] == lo[i - k:i + k + 1].min():
            out.append((float(lo[i]), "swing low", idx[i].date()))
    return out


def _unfilled_gaps(df, lookback=126):
    """Edges of gap zones price hasn't fully traded back through."""
    d = df.tail(lookback)
    hi, lo = d["High"].values, d["Low"].values
    idx = d.index
    out = []
    for i in range(1, len(d)):
        if lo[i] > hi[i - 1]:                      # gap up: zone (hi[i-1], lo[i])
            if lo[i:].min() > hi[i - 1]:           # never fully filled
                out.append((float(lo[i]), "gap-up support edge", idx[i].date()))
        elif hi[i] < lo[i - 1]:                    # gap down: zone (hi[i], lo[i-1])
            if hi[i:].max() < lo[i - 1]:
                out.append((float(hi[i]), "gap-down resistance edge", idx[i].date()))
    return out


def _merge(levels):
    """Cluster levels within MERGE_PCT; keep mean price, count touches."""
    if not levels:
        return []
    levels = sorted(levels, key=lambda x: x[0])
    merged, group = [], [levels[0]]
    for lv in levels[1:]:
        if lv[0] / group[-1][0] - 1 <= MERGE_PCT:
            group.append(lv)
        else:
            merged.append(group); group = [lv]
    merged.append(group)
    out = []
    for g in merged:
        price = float(np.mean([x[0] for x in g]))
        labels = sorted({x[1] for x in g})
        latest = max(x[2] for x in g if x[2] is not None) if any(x[2] for x in g) else None
        out.append((price, " + ".join(labels), latest, len(g)))
    return out


def analyze(ticker):
    df = fetch_ohlcv(ticker, period="1y")
    if df is None or len(df) < 60:
        print(f"\n  {ticker}: not enough data"); return
    px = float(df["Close"].iloc[-1])
    atr = _atr(df)

    cands = _pivots(df) + _unfilled_gaps(df)
    for ma, name in ((20, "20-DMA"), (50, "50-DMA"), (200, "200-DMA")):
        if len(df) >= ma:
            cands.append((float(df["Close"].rolling(ma).mean().iloc[-1]), name, None))

    merged = _merge(cands)
    sups = [l for l in merged if l[0] < px][-SHOW:][::-1]      # nearest first
    ress = [l for l in merged if l[0] > px][:SHOW]

    print(f"\n  {ticker:5s}  ${px:,.2f}   ATR ${atr:,.2f} ({atr/px*100:.1f}%/day)")
    print("        RESISTANCE above:")
    for p, lab, dt, n in ress or []:
        touch = f" ×{n}" if n > 1 else ""
        when = f", {dt}" if dt else ""
        print(f"          ${p:>10,.2f}  +{(p/px-1)*100:4.1f}%  {(p-px)/atr:4.1f} ATR   {lab}{touch}{when}")
    if not ress:
        print("          (none in the last year — price is at highs)")
    print("        SUPPORT below:")
    for p, lab, dt, n in sups or []:
        touch = f" ×{n}" if n > 1 else ""
        when = f", {dt}" if dt else ""
        print(f"          ${p:>10,.2f}  {(p/px-1)*100:5.1f}%  {(px-p)/atr:4.1f} ATR   {lab}{touch}{when}")
    if not sups:
        print("          (none in the last year — price is at lows)")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    print("=" * 70)
    print("  STRUCTURAL LEVELS — swing pivots, unfilled gaps, key MAs")
    print("  Put stops BEHIND structure, not at naked ATR multiples.")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 70)
    for t in tickers:
        analyze(t)
    print()
