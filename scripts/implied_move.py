#!/usr/bin/env python3
"""
Implied Move — what the OPTIONS market is pricing, not what history did.

earnings_gap.py is backward-looking (how violent past prints were). This is
the forward-looking half: the at-the-money straddle says how big a move the
market is paying for TODAY. Priced through the first expiry after the next
earnings date when one is known (the event straddle), else the nearest expiry.

  implied move % = (ATM call + ATM put) / spot

Printed next to a realized-vol baseline (daily σ × √days) so you can see
whether options are pricing MORE than normal drift — the event premium.

Options data via yfinance is flaky; each name retries once and then is
skipped with a note. ~15-min delayed.

Usage:
  python3 scripts/implied_move.py              # all 10 traded names
  python3 scripts/implied_move.py TSLA INTC    # specific tickers
"""
import sys
import warnings
from datetime import date, datetime
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import TRADED, fetch_ohlcv


def _next_earnings(tk):
    """Next earnings date via the calendar endpoint, or None."""
    try:
        cal = tk.calendar
        dates = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if dates:
            ds = [d for d in dates if isinstance(d, date) and d >= date.today()]
            return min(ds) if ds else None
    except Exception:
        pass
    return None


def _mid(row):
    bid, ask, last = float(row["bid"]), float(row["ask"]), float(row["lastPrice"])
    if bid > 0 and ask > 0:
        return (bid + ask) / 2
    return last if last > 0 else float("nan")


def analyze(ticker):
    df = fetch_ohlcv(ticker, period="3mo")
    if df is None or len(df) < 20:
        print(f"\n  {ticker}: no price data"); return
    spot = float(df["Close"].iloc[-1])
    daily_sigma = float(df["Close"].pct_change().dropna().std())

    tk = yf.Ticker(ticker)
    earn = _next_earnings(tk)

    for attempt in (1, 2):
        try:
            expiries = [datetime.strptime(e, "%Y-%m-%d").date() for e in tk.options]
            if not expiries:
                raise ValueError("no expiries")
            future = [e for e in expiries if e >= date.today()]
            if earn:
                after = [e for e in future if e >= earn]
                expiry = min(after) if after else max(future)
            else:
                expiry = min(future)

            chain = tk.option_chain(expiry.strftime("%Y-%m-%d"))
            calls, puts = chain.calls, chain.puts
            strike = float(calls.iloc[(calls["strike"] - spot).abs().argsort().iloc[0]]["strike"])
            c = _mid(calls[calls["strike"] == strike].iloc[0])
            p = _mid(puts[puts["strike"] == strike].iloc[0])
            straddle = c + p
            if not straddle == straddle or straddle <= 0:
                raise ValueError("no usable straddle quotes")

            dte = max(1, (expiry - date.today()).days)
            implied = straddle / spot * 100
            baseline = daily_sigma * np.sqrt(dte * 5 / 7) * 100   # trading-day approx

            print(f"\n  {ticker:5s}  ${spot:,.2f}   ATM straddle ${straddle:,.2f} "
                  f"(strike {strike:g}, exp {expiry}, {dte}d)")
            tag = f"covers earnings {earn}" if earn and expiry >= earn else "no earnings inside this expiry"
            print(f"        options pricing ±{implied:.1f}% through {expiry}  ({tag})")
            print(f"        realized-vol baseline for same horizon: ±{baseline:.1f}%"
                  + (f"   → event premium ≈ {implied - baseline:+.1f} pts" if earn and expiry >= earn else ""))
            return
        except Exception as e:
            if attempt == 2:
                print(f"\n  {ticker:5s}  options data unavailable ({type(e).__name__}) — skipped")


if __name__ == "__main__":
    tickers = [a.upper() for a in sys.argv[1:]] or TRADED
    print("=" * 70)
    print("  IMPLIED MOVE — ATM straddle: the move the options market is paying for")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 70)
    for t in tickers:
        analyze(t)
    print()
