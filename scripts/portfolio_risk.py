#!/usr/bin/env python3
"""
Portfolio Risk Manager (the #3 "Bridgewater" skill).

Reads data/trading-log.xlsx (your open positions) and shows BOOK-LEVEL risk:
weight + beta per name, hidden sector concentration, how correlated your
holdings really are (effective independent bets), total open risk ("heat"),
and a sector-shock stress test. The view a single-trade plan can't give you.

Usage:  python3 scripts/portfolio_risk.py
"""
import os
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import yaml
import yfinance as yf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = "SMH"

BASKETS = {
    "SMH": ["NVDA","AVGO","AMD","ASML","MU","ARM","MRVL","SMCI","TSM","INTC"],
    "XLK": ["AAPL","MSFT","DELL","ORCL"],
    "IGV": ["PLTR","CRWD","NOW","NET"],
    "XLY": ["TSLA","AMZN","HD","MCD","NKE","SBUX","CMG","LULU"],
    "XLE": ["XOM","CVX","COP","EOG","SLB","OXY","DVN","FANG","MPC"],
    "ITA": ["LMT","RTX","NOC","GD","LHX","HWM","AXON","KTOS"],
    "XLF": ["JPM","V","MA","GS","MS","BAC","SOFI","COIN","HOOD"],
    "XLV": ["UNH","JNJ","LLY","ABBV","MRK","ISRG","VRTX","REGN","MRNA"],
    "XLU": ["CEG","VST","NRG","TLN"],
    "XLI": ["ETN","VRT","GEV","POWL"],
}
T2B = {t: b for b, lst in BASKETS.items() for t in lst}
T2B.update({"GOOGL": "XLC", "META": "XLC"})


def beta(s_ret, b_ret):
    df = s_ret.to_frame("s").join(b_ret.rename("b"), how="inner").dropna()
    if len(df) < 30:
        return np.nan
    return np.cov(df["s"], df["b"])[0, 1] / np.var(df["b"])


def main():
    import sys
    sys.path.insert(0, os.path.join(HERE, "scripts"))
    from _common import load_book
    cfg = load_book()
    acct = float(cfg["account_value"])
    pos = cfg["positions"]
    if not pos:
        print("=" * 72)
        print(f"  PORTFOLIO RISK — book is FLAT (100% cash, ${acct:,.0f}). No open risk.")
        print("=" * 72)
        return
    tickers = [p["ticker"].upper() for p in pos]

    data = yf.download(sorted(set(tickers + [BENCH])), period="1y",
                       interval="1d", auto_adjust=True, progress=False)["Close"]
    rets = data.pct_change()
    bret = rets[BENCH]

    rows = []
    for p in pos:
        t = p["ticker"].upper()
        c = data[t].dropna()
        price = float(c.iloc[-1])
        shares = float(p["shares"])
        entry = float(p.get("entry", price))
        value = shares * price
        atr = float(c.diff().abs().rolling(14).mean().iloc[-1])      # close-based ATR proxy
        stop = float(p["stop"]) if p.get("stop") is not None else price - 1.5 * atr
        risk = max(0.0, (price - stop)) * shares
        rows.append(dict(t=t, shares=shares, price=price, entry=entry, value=value,
                         basket=T2B.get(t, "SPY"), beta=beta(rets[t], bret),
                         atrp=atr / price * 100, upl=(price - entry) * shares,
                         stop=stop, risk=risk))

    invested = sum(r["value"] for r in rows)
    cash = acct - invested
    for r in rows:
        r["w"] = r["value"] / invested

    print("=" * 72)
    print(f"  PORTFOLIO RISK  —  account ${acct:,.0f}  |  prices ~15-min delayed")
    print("=" * 72)
    print(f"\n  {'TICKER':6}{'SH':>5}{'PRICE':>10}{'VALUE':>10}{'WT':>7}{'BKT':>6}"
          f"{'BETA':>6}{'ATR%':>6}{'uP&L':>9}{'RISK→STOP':>12}")
    print("  " + "-" * 70)
    for r in sorted(rows, key=lambda x: -x["w"]):
        print(f"  {r['t']:6}{r['shares']:>5.0f}{r['price']:>10,.0f}{r['value']:>10,.0f}"
              f"{r['w']*100:>6.0f}%{r['basket']:>6}{r['beta']:>6.2f}{r['atrp']:>5.0f}%"
              f"{r['upl']:>+9,.0f}{r['risk']:>9,.0f} ({r['risk']/acct*100:>3.1f}%)")
    print("  " + "-" * 70)
    print(f"  Invested ${invested:,.0f} ({invested/acct*100:.0f}% of account)   "
          f"Cash ${cash:,.0f} ({cash/acct*100:.0f}%)")

    # ---- concentration ----
    bw = {}
    for r in rows:
        bw[r["basket"]] = bw.get(r["basket"], 0) + r["w"]
    top_name = max(rows, key=lambda x: x["w"])
    print("\n  CONCENTRATION")
    print("   By basket: " + "  ".join(f"{b} {w*100:.0f}%" for b, w in
          sorted(bw.items(), key=lambda x: -x[1])))
    print(f"   Largest single name: {top_name['t']} at {top_name['w']*100:.0f}% of book")
    maxb, maxbw = max(bw.items(), key=lambda x: x[1])
    if maxbw > 0.30:
        print(f"   ⚠ {maxbw*100:.0f}% of your book is in ONE basket ({maxb}) — "
              f"it all moves together.")
    if top_name["w"] > 0.25:
        print(f"   ⚠ {top_name['t']} is {top_name['w']*100:.0f}% of the book — single-name risk.")

    # ---- correlation / diversification ----
    rmat = rets[tickers].dropna()
    cm = rmat.corr().values
    n = len(tickers)
    off = cm[np.triu_indices(n, 1)]
    avg_corr = float(np.nanmean(off)) if len(off) else 0.0
    eff_bets = n / (1 + (n - 1) * avg_corr) if n > 1 else 1
    port_beta = sum(r["w"] * r["beta"] for r in rows)
    print("\n  CORRELATION / DIVERSIFICATION")
    print(f"   Avg pairwise correlation: {avg_corr:.2f}  (1.0 = all the same trade)")
    print(f"   Effective independent bets: ~{eff_bets:.1f}   (you hold {n} names)")
    print(f"   Portfolio beta to {BENCH}: {port_beta:.2f}  → your whole book "
          f"moves ~{port_beta:.1f}x the chip sector")

    # ---- heat + stress ----
    heat = sum(r["risk"] for r in rows)
    print("\n  PORTFOLIO HEAT (open risk)")
    print(f"   If every stop hits at once: -${heat:,.0f}  ({heat/acct*100:.1f}% of account)")
    if heat / acct > 0.06:
        print(f"   ⚠ Heat above 6% — that's a lot of simultaneous risk.")
    print("\n  STRESS TEST (sector shock, via portfolio beta)")
    for shock in (5, 8):
        loss = port_beta * shock / 100 * invested
        print(f"   {BENCH} -{shock}% day → portfolio ≈ -${loss:,.0f} ({loss/acct*100:.1f}% of account)")
    print("=" * 72)


if __name__ == "__main__":
    main()
