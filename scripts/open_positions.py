#!/usr/bin/env python3
"""
Open-Position Discipline Tracker — where is each trade in R, RIGHT NOW.

Built against the classic retail failure mode — high win rate, tiny payoff: cutting winners early
and lets losers run. This engine reads data/trading-log.xlsx (entry + stop per
position) and grades every OPEN trade in R-multiples so the brief can talk to
his actual trades, not abstract levels:

  R now = (price - entry) / (entry - stop)     1R = the risk he chose at entry

  ≥ +2R  → AT/PAST the 2:1 target — the exact spot he historically cuts too
           early or round-trips; take it or trail the stop, decide NOW.
  +1..2R → winner working; stop should be at breakeven or better.
  -0.5R↓ → approaching the stop — the stop IS the plan, do not widen it.

Usage:  python3 scripts/open_positions.py     # reads data/trading-log.xlsx
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import fetch_close, load_book


def flag(r_now, price, stop):
    if price <= stop:
        return "🛑 STOP BREACHED — this should already be closed; honor it"
    if r_now >= 2:
        return ("🎯 AT/PAST 2:1 TARGET — take it or trail the stop to lock ≥+1R; "
                "do NOT round-trip a winner")
    if r_now >= 1:
        return "✅ winner working — stop belongs at breakeven or better now"
    if r_now <= -0.5:
        return "⚠ approaching stop — the stop is the plan; do not widen it"
    return "· in the trade — let the plan play out"


def main():
    cfg = load_book()
    acct = float(cfg["account_value"])
    pos = cfg["positions"]
    if not pos:
        print("=" * 74)
        print(f"  OPEN POSITIONS — book is FLAT (100% cash, ${acct:,.0f}). Nothing to manage.")
        print("=" * 74)
        return
    tickers = [p["ticker"].upper() for p in pos]
    close = fetch_close(tickers, period="3mo")

    print("=" * 74)
    print(f"  OPEN POSITIONS in R — entry vs stop vs NOW  |  account ${acct:,.0f}")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 74)

    total_upl, total_risk = 0.0, 0.0
    for p in pos:
        t = p["ticker"].upper()
        price = float(close[t].dropna().iloc[-1])
        entry, shares = float(p["entry"]), float(p["shares"])
        stop = p.get("stop")
        upl = (price - entry) * shares
        total_upl += upl

        if stop is None or float(stop) >= entry:
            print(f"\n  {t:5s}  ${price:,.2f}   entry ${entry:,.2f}   "
                  f"uP&L {upl:+,.0f}$ ({(price/entry-1)*100:+.1f}%)")
            print("        ⚠ no valid stop below entry in the trading log — "
                  "R can't be computed; set one (no stop = no plan)")
            continue

        stop = float(stop)
        one_r = entry - stop
        r_now = (price - entry) / one_r
        target = entry + 2 * one_r
        total_risk += max(0.0, price - stop) * shares

        print(f"\n  {t:5s}  ${price:,.2f}   entry ${entry:,.2f}   stop ${stop:,.2f}"
              f"   2:1 target ${target:,.2f}")
        print(f"        R now {r_now:+.2f}   uP&L {upl:+,.0f}$ ({(price/entry-1)*100:+.1f}%)"
              f"   stop {abs(price/stop-1)*100:.1f}% below   "
              f"target {abs(target/price-1)*100:.1f}% "
              f"{'above' if target > price else 'BELOW (already past it)'}")
        print(f"        {flag(r_now, price, stop)}")

    print("\n  " + "-" * 70)
    print(f"  BOOK: open P&L {total_upl:+,.0f}$ ({total_upl/acct*100:+.1f}% of account)   "
          f"risk if every stop hits: -${total_risk:,.0f} ({total_risk/acct*100:.1f}%)")
    if total_risk / acct > 0.06:
        print("  ⚠ Open heat above 6% of account — trim somewhere before adding anything.")
    print("=" * 74)


if __name__ == "__main__":
    main()
