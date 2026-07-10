#!/usr/bin/env python3
"""
Book Exposure Aggregator — per-BASKET dollar-beta view of the whole book.

portfolio_risk.py answers "how risky is the book vs SMH overall".
This answers the finer question the daily brief needs: WHICH basket tides
actually drive your P&L, and by how much. Each position's beta is measured
against its OWN basket (SMH for chips, XLK for AAPL/DELL/ORCL, ...), then
aggregated into dollar-beta per basket:

  a 1% move in basket B  →  Σ (position value × beta-to-B)  of book P&L

So a -5% SMH day stops being a surprise and becomes a number you knew.

Usage:  python3 scripts/exposure.py          # reads data/trading-log.xlsx
"""
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import basket_of, fetch_close, load_book


def _beta(stock_ret, bench_ret):
    df = stock_ret.to_frame("s").join(bench_ret.rename("b"), how="inner").dropna()
    if len(df) < 30:
        return float("nan")
    return float(np.cov(df["s"], df["b"])[0, 1] / np.var(df["b"]))


def main():
    cfg = load_book()
    acct = float(cfg["account_value"])
    pos = cfg["positions"]
    if not pos:
        print("=" * 70)
        print(f"  BOOK EXPOSURE — book is FLAT (100% cash, ${acct:,.0f}). Zero market exposure.")
        print("=" * 70)
        return
    tickers = [p["ticker"].upper() for p in pos]
    baskets = sorted({basket_of(t) for t in tickers})

    close = fetch_close(tickers + baskets + ["SPY"], period="1y")
    rets = close.pct_change()

    rows = []
    for p in pos:
        t = p["ticker"].upper()
        price = float(close[t].dropna().iloc[-1])
        value = float(p["shares"]) * price
        b = basket_of(t)
        rows.append(dict(t=t, value=value, basket=b,
                         beta_own=_beta(rets[t], rets[b]),
                         beta_spy=_beta(rets[t], rets["SPY"])))

    invested = sum(r["value"] for r in rows)

    print("=" * 70)
    print(f"  BOOK EXPOSURE — dollar-beta per basket  |  account ${acct:,.0f}")
    print("  yfinance ~15-min delayed / EOD. Decision support, NOT advice.")
    print("=" * 70)

    print(f"\n  {'TICKER':7}{'VALUE':>9}{'WT':>6}{'BASKET':>8}{'β(own)':>8}{'β(SPY)':>8}"
          f"{'  $ per 1% basket':>18}")
    print("  " + "-" * 64)
    for r in sorted(rows, key=lambda x: -x["value"]):
        dollar_beta = r["value"] * r["beta_own"] / 100
        print(f"  {r['t']:7}{r['value']:>9,.0f}{r['value']/invested*100:>5.0f}%"
              f"{r['basket']:>8}{r['beta_own']:>8.2f}{r['beta_spy']:>8.2f}"
              f"{dollar_beta:>+14,.0f}")

    # ---- aggregate per basket ----
    agg = {}
    for r in rows:
        a = agg.setdefault(r["basket"], dict(value=0.0, dbeta=0.0, names=[]))
        a["value"] += r["value"]
        a["dbeta"] += r["value"] * r["beta_own"]
        a["names"].append(r["t"])

    print("\n  BASKET EXPOSURE (what actually drives your P&L)")
    print(f"  {'BASKET':8}{'$ EXPOSED':>11}{'% BOOK':>8}{'wavg β':>8}"
          f"{'1% move →':>12}{'-5% day →':>12}   NAMES")
    print("  " + "-" * 78)
    for b, a in sorted(agg.items(), key=lambda x: -abs(x[1]["dbeta"])):
        wavg = a["dbeta"] / a["value"] if a["value"] else float("nan")
        one = a["dbeta"] / 100
        five = -5 * one
        print(f"  {b:8}{a['value']:>11,.0f}{a['value']/invested*100:>7.0f}%"
              f"{wavg:>8.2f}{one:>+10,.0f}$ {five:>+10,.0f}$   {' '.join(a['names'])}")

    book_beta_spy = sum(r["value"] * r["beta_spy"] for r in rows) / invested
    top_b, top_a = max(agg.items(), key=lambda x: abs(x[1]["dbeta"]))
    top_share = abs(top_a["dbeta"]) / sum(abs(a["dbeta"]) for a in agg.values())

    print("\n  BOTTOM LINE")
    print(f"   Book beta to SPY: {book_beta_spy:.2f}  → a ±1% SPY day ≈ "
          f"±${invested * book_beta_spy / 100:,.0f} "
          f"({invested * book_beta_spy / 100 / acct * 100:.1f}% of account)")
    print(f"   {top_b} drives {top_share*100:.0f}% of your total dollar-beta — "
          f"a -5% {top_b} day ≈ -${-(-5 * top_a['dbeta'] / 100):,.0f} "
          f"({-(-5 * top_a['dbeta'] / 100) / acct * 100:.1f}% of account)")
    if top_share > 0.5:
        print(f"   ⚠ Over half your risk is ONE tide ({top_b}). Your book is "
              f"effectively one trade — size new adds accordingly.")
    print("=" * 70)


if __name__ == "__main__":
    main()
