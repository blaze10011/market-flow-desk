#!/usr/bin/env python3
"""
Daily brief DATA engine — gathers the facts the 7PM stock brief is built on.

Scans your traded names + watchlist, maps each to its BASKET (sector ETF),
flags which are "in play" today, and prints full technicals + beta-to-basket
+ fresh headlines for the names that matter. The routine reads this and writes
the interpretation (how it affects you / short- & long-term trade).

Usage:  python3 scripts/daily_brief_data.py
"""
import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import yfinance as yf

TRADED = ["TSLA", "INTC", "MU", "NVDA", "MRVL", "AMD", "DELL", "ORCL", "PLTR", "AAPL"]

# sector basket map (ticker -> ETF that drives it)
BASKETS = {
    "SMH": ["NVDA","AVGO","AMD","ASML","MU","ARM","MRVL","SMCI","TSM","INTC"],
    "XLK": ["AAPL","MSFT","DELL","ORCL"],
    "IGV": ["PLTR","CRWD","NOW","NET"],
    "XLY": ["TSLA","AMZN","HD","MCD","NKE","SBUX","CMG","LULU"],
    "XLP": ["PG","WMT","COST"],
    "XLE": ["XOM","CVX","COP","EOG","SLB","OXY","DVN","FANG","MPC"],
    "ITA": ["LMT","RTX","NOC","GD","LHX","HWM","AXON","KTOS"],
    "XLF": ["JPM","V","MA","GS","MS","BAC","SOFI","COIN","HOOD"],
    "XLV": ["UNH","JNJ","LLY","ABBV","MRK","ISRG","VRTX","REGN","MRNA"],
    "XLU": ["CEG","VST","NRG","TLN"],
    "XLI": ["ETN","VRT","GEV","POWL"],
    "GOOGL_GRP": ["GOOGL","META"],   # comm services
}
T2B = {t: b for b, lst in BASKETS.items() for t in lst}
T2B["GOOGL"] = "XLC"; T2B["META"] = "XLC"
BENCH_ETFS = ["SMH","XLK","IGV","XLY","XLP","XLE","ITA","XLF","XLV","XLU","XLI","XLC","SPY"]

WATCH = sorted(set(T2B) | set(TRADED) | {"GOOGL","META"})
MOVE_FLAG = 3.0  # % daily move that marks a watchlist name "in play"


def rsi(c, n=14):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return (100 - 100/(1 + up/dn.replace(0, np.nan)))


def beta(stock_ret, bench_ret):
    df = stock_ret.to_frame("s").join(bench_ret.rename("b"), how="inner").dropna()
    if len(df) < 30: return np.nan
    return np.cov(df["s"], df["b"])[0, 1] / np.var(df["b"])


def news(t, k=3):
    try:
        out = []
        for a in yf.Ticker(t).news[:k]:
            c = a.get("content", a)
            ti = c.get("title") or a.get("title", "")
            if ti: out.append(ti)
        return out
    except Exception:
        return []


def main():
    allsyms = sorted(set(WATCH) | set(BENCH_ETFS))
    data = yf.download(allsyms, period="1y", interval="1d",
                       auto_adjust=True, progress=False)["Close"]
    rets = data.pct_change()

    def day_chg(t):
        s = data[t].dropna()
        return (s.iloc[-1]/s.iloc[-2]-1)*100 if len(s) > 1 else np.nan

    print("="*70)
    print("  DAILY BRIEF DATA  —  yfinance ~15-min delayed / EOD")
    print("="*70)

    # ---- basket tape ----
    print("\n## BASKET TAPE (sector tides today)")
    for etf in BENCH_ETFS:
        if etf in data:
            print(f"  {etf:5} {day_chg(etf):+5.1f}%   RSI {float(rsi(data[etf]).iloc[-1]):4.0f}")

    # ---- who is in play ----
    movers = []
    for t in WATCH:
        if t in BENCH_ETFS or t not in data: continue
        dc = day_chg(t)
        if t in TRADED or abs(dc) >= MOVE_FLAG:
            movers.append(t)

    print(f"\n## DETAIL SET ({len(movers)}): your 10 positions + watchlist movers >|{MOVE_FLAG}%|")
    for t in sorted(movers, key=lambda x: (x not in TRADED, x)):
        c = data[t].dropna()
        if len(c) < 60: continue
        px = float(c.iloc[-1]); dc = day_chg(t)
        sma50 = float(c.rolling(50).mean().iloc[-1])
        sma200 = float(c.rolling(200).mean().iloc[-1]) if len(c) >= 200 else np.nan
        r = float(rsi(c).iloc[-1])
        macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        sig = macd.ewm(span=9, adjust=False).mean()
        mac = "bull" if (macd - sig).iloc[-1] > 0 else "bear"
        atr = float((c.diff().abs()).rolling(14).mean().iloc[-1]) / px * 100
        bk = T2B.get(t, "SPY")
        bdc = day_chg(bk) if bk in data else np.nan
        bt = beta(rets[t], rets[bk]) if bk in data else np.nan
        trend = ("UP" if (not np.isnan(sma200) and px > sma50 > sma200) else
                 "DOWN" if (not np.isnan(sma200) and px < sma50 < sma200) else "mixed")
        tag = "POSITION" if t in TRADED else "mover"
        print(f"\n  [{tag}] {t}  ${px:,.2f}  {dc:+.1f}%   basket {bk} {bdc:+.1f}%  beta~{bt:.2f}")
        print(f"     trend {trend} | RSI {r:.0f} | MACD {mac} | ATR {atr:.1f}%/day | 50DMA ${sma50:,.0f}")
        hl = news(t, 3)
        for h in hl:
            print(f"     news: {h}")
        if not hl:
            print("     news: (none fresh)")
    print("\n" + "="*70)


if __name__ == "__main__":
    main()
