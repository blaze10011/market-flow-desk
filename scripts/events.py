#!/usr/bin/env python3
"""
Event / Earnings Calendar — the scheduled-risk radar.

Pulls each stock's NEXT earnings date (yfinance) and flags any that fall inside
your hold window — the overnight gap risk your stop can't protect against.
Adds market-wide events (Fed / CPI / jobs) from data/macro_events.yaml.

Usage:
  python3 scripts/events.py                 # your positions + traded names
  python3 scripts/events.py NVDA MU TSLA     # specific tickers
  python3 scripts/events.py --window 14      # change the "inside hold window" days
"""
import os
import sys
import warnings
from datetime import date
warnings.filterwarnings("ignore")
import yaml
import yfinance as yf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRADED = ["TSLA", "INTC", "MU", "NVDA", "MRVL", "AMD", "DELL", "ORCL", "PLTR", "AAPL"]


def next_earnings(ticker):
    """Return (date, days_away) for the next earnings, or (None, None)."""
    try:
        cal = yf.Ticker(ticker).calendar
        ed = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if not ed:
            return None, None
        d = ed[0]
        if hasattr(d, "date"):
            d = d.date()
        return d, (d - date.today()).days
    except Exception:
        return None, None


def _portfolio_tickers():
    try:
        import sys
        sys.path.insert(0, os.path.join(HERE, "scripts"))
        from _common import load_book
        cfg = load_book()
        return [p["ticker"].upper() for p in cfg.get("positions", [])]
    except Exception:
        return []


def _macro(within=21):
    out = []
    try:
        ev = yaml.safe_load(open(os.path.join(HERE, "data", "macro_events.yaml")))
        for e in ev.get("events", []):
            d = e["date"]
            if hasattr(d, "date"):
                d = d.date()
            days = (d - date.today()).days
            if -1 <= days <= within:
                out.append((d, days, e["name"]))
    except Exception:
        pass
    return sorted(out)


def main():
    args = sys.argv[1:]
    window = 20
    if "--window" in args:
        i = args.index("--window"); window = int(args[i + 1]); args = args[:i] + args[i + 2:]
    tickers = [a.upper() for a in args] or sorted(set(_portfolio_tickers() + TRADED))
    held = set(_portfolio_tickers())

    print("=" * 64)
    print(f"  EVENT / EARNINGS CALENDAR  —  today {date.today().isoformat()}")
    print(f"  (hold window = {window} days; ⚠ = earnings inside it)")
    print("=" * 64)

    rows = []
    for t in tickers:
        d, days = next_earnings(t)
        if d is not None:
            rows.append((days, d, t))
    rows.sort()

    print("\n  📅 UPCOMING EARNINGS")
    if not rows:
        print("   (none found)")
    for days, d, t in rows:
        flag = "⚠ INSIDE hold window" if 0 <= days <= window else ""
        pos = "·held" if t in held else ""
        print(f"   {t:6}{pos:6} {d.isoformat()}  ({days:+d} days)  {flag}")

    macro = _macro(within=max(window, 14))
    print("\n  🌍 MARKET-WIDE EVENTS (move everything)")
    if not macro:
        print("   (none in range — refresh data/macro_events.yaml)")
    for d, days, name in macro:
        print(f"   {d.isoformat()}  ({days:+d} days)  {name}")

    flagged = [t for days, d, t in rows if 0 <= days <= window]
    print("\n  " + "-" * 60)
    if flagged:
        print(f"  ⚠ Earnings inside your hold window: {', '.join(flagged)}")
        print("    For each: decide BEFORE the date — trim, hold through, or step aside.")
    else:
        print("  ✓ No earnings inside your hold window right now.")
    print("=" * 64)


if __name__ == "__main__":
    main()
