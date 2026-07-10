#!/usr/bin/env python3
"""
Beta — how much more (or less) a stock swings than its benchmark.

beta = covariance(stock daily returns, benchmark daily returns)
       -------------------------------------------------------
                 variance(benchmark daily returns)

beta 1.0 = moves with the benchmark; 2.0 = swings twice as hard;
0.5 = half as much. R-squared = how much of the move the benchmark explains.

Usage:  python3 scripts/beta.py MRVL NVDA MU TSM            (vs SMH)
        python3 scripts/beta.py MRVL --bench SPY            (vs the S&P 500)
"""
import sys
import warnings

warnings.filterwarnings("ignore")
import numpy as np
import yfinance as yf


def daily_returns(close):
    return close.pct_change().dropna()


def beta_stats(stock_ret, bench_ret):
    df = stock_ret.to_frame("s").join(bench_ret.rename("b"), how="inner").dropna()
    s, b = df["s"].values, df["b"].values
    var_b = np.var(b)
    beta = np.cov(s, b)[0, 1] / var_b
    corr = np.corrcoef(s, b)[0, 1]
    return beta, corr, corr ** 2, df


if __name__ == "__main__":
    args = sys.argv[1:]
    bench = "SMH"
    if "--bench" in args:
        i = args.index("--bench")
        bench = args[i + 1].upper()
        args = args[:i] + args[i + 2:]
    tickers = [a.upper() for a in args] or ["MRVL", "NVDA", "MU", "TSM"]

    print(f"\nBeta vs {bench}  (daily returns; yfinance, ~15-min delayed / EOD)")
    print("=" * 66)
    for period, label in (("1y", "1-year"), ("3mo", "3-month")):
        data = yf.download([bench] + tickers, period=period, interval="1d",
                           auto_adjust=True, progress=False)["Close"]
        bret = daily_returns(data[bench])
        print(f"\n  {label} window")
        print(f"  {'TICKER':8}{'BETA':>8}{'CORREL':>9}{'R^2':>8}   reads as")
        print("  " + "-" * 60)
        for t in tickers:
            if t not in data:
                print(f"  {t:8}  no data")
                continue
            beta, corr, r2, _ = beta_stats(daily_returns(data[t]), bret)
            amp = ("swings ~{:.0f}% as hard".format(beta * 100) if beta < 1
                   else "swings ~{:.1f}x as hard".format(beta))
            print(f"  {t:8}{beta:8.2f}{corr:9.2f}{r2:8.2f}   {amp}")
    print("\n  Beta>1 = more volatile than the group; R^2 near 1 = the group")
    print("  explains almost all the move. Beta drifts, so check both windows.")
    print("=" * 66)
