#!/usr/bin/env python3
"""
Earnings Gap-Risk Profiler — puts a number on your #1 fear.

event-calendar tells you WHEN earnings hit. This tells you HOW VIOLENT they
tend to be for each name — the overnight gap your stop can't protect against.
For each of the last several reports it measures the earnings REACTION (the
biggest close-to-close lurch in the two sessions around the print) plus the
5-day drift after, then averages them.

Turns "TSLA reports 7/23, decide before then" into "TSLA has moved ±X% on
its last N prints — that's what you're actually risking through the event."

Usage:
  python3 scripts/earnings_gap.py             # all 10 traded names
  python3 scripts/earnings_gap.py TSLA INTC   # specific tickers
"""
import sys
import warnings
from datetime import date
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, fetch_ohlcv

try:
    from events import next_earnings
except Exception:
    def next_earnings(_):
        return None, None


def _past_earnings_dates(ticker, want=8):
    """List of past earnings dates (most recent first), best-effort via yfinance."""
    try:
        tk = yf.Ticker(ticker)
        ed = tk.get_earnings_dates(limit=max(24, want * 3))
    except Exception:
        ed = getattr(yf.Ticker(ticker), "earnings_dates", None)
    if ed is None or len(ed) == 0:
        return []
    today = pd.Timestamp.today().normalize()
    idx = ed.index
    past = [d for d in idx if pd.Timestamp(d).tz_localize(None) < today]
    past = sorted(past, reverse=True)
    return [pd.Timestamp(d).tz_localize(None).date() for d in past][:want]


def _reaction(px, d):
    """Biggest close-to-close move in the 2 sessions around earnings date d,
    plus the 5-day drift after that reaction bar. Returns (move%, drift%) or None."""
    dates = np.array([t.date() for t in px.index])
    before = np.where(dates < d)[0]
    after = np.where(dates >= d)[0]
    if len(before) == 0 or len(after) == 0:
        return None
    pre_close = float(px["Close"].iloc[before[-1]])
    if pre_close <= 0:
        return None
    # candidate reaction bars: earnings-date bar + next one (covers BMO vs AMC timing)
    cand = list(after[:2])
    best_i, best_move = cand[0], 0.0
    for i in cand:
        mv = float(px["Close"].iloc[i]) / pre_close - 1
        if abs(mv) >= abs(best_move):
            best_i, best_move = i, mv
    react_close = float(px["Close"].iloc[best_i])
    drift = np.nan
    if best_i + 5 < len(px):
        drift = float(px["Close"].iloc[best_i + 5]) / react_close - 1
    return best_move * 100, (drift * 100 if drift == drift else np.nan)


def analyze(ticker):
    nd, ndays = next_earnings(ticker)
    when = f"next {nd.isoformat()} ({ndays:+d}d)" if nd is not None else "next date unknown"
    dates = _past_earnings_dates(ticker)
    if not dates:
        print(f"\n  {ticker:5s}  {when}   — no past-earnings history available")
        return
    px = fetch_ohlcv(ticker, period="2y")
    if px is None or len(px) < 30:
        print(f"\n  {ticker:5s}  {when}   — not enough price history")
        return

    moves, drifts, recent = [], [], []
    for d in dates:
        r = _reaction(px, d)
        if r is None:
            continue
        mv, dr = r
        moves.append(mv)
        if dr == dr:
            drifts.append(dr)
        recent.append((d, mv))
    if not moves:
        print(f"\n  {ticker:5s}  {when}   — could not align earnings to prices")
        return

    avg_abs = np.mean([abs(m) for m in moves])
    biggest = max(moves, key=abs)
    print(f"\n  {ticker:5s}  earnings {when}")
    print(f"        avg reaction ±{avg_abs:.1f}%  (last {len(moves)} prints)   "
          f"biggest {biggest:+.1f}%")
    if drifts:
        print(f"        typical 5-day drift after the print: {np.mean(drifts):+.1f}%")
    tail = "   ".join(f"{d.isoformat()} {mv:+.1f}%" for d, mv in recent[:4])
    print(f"        recent: {tail}")
    if ndays is not None and 0 <= ndays <= 20:
        print(f"        ⚠ INSIDE your hold window — a ±{avg_abs:.0f}% gap is the risk your stop can't cover")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    print("=" * 66)
    print("  EARNINGS GAP-RISK PROFILER — how violent each print tends to be")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 66)
    for t in tickers:
        analyze(t)
    print()
