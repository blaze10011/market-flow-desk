#!/usr/bin/env python3
"""
Single-stock technical read (the #6 "Citadel" skill, data layer).

Pulls 1y of real OHLCV (yfinance, ~15-min delayed / EOD) and prints a
report card per ticker: trend vs 50/100/200 MAs, RSI, MACD, Bollinger,
support/resistance, ATR (for stop sizing) and volume vs average.

Usage:  python3 scripts/technical.py MU MRVL TSLA
"""
import sys
import warnings

warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import yfinance as yf


def _ema(s, span):
    return s.ewm(span=span, adjust=False).mean()


def _rsi(close, period=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def _atr(h, l, c, period=14):
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


def _pos(price, ma):
    if pd.isna(ma):
        return "  n/a "
    return f"{'above' if price >= ma else 'below'} {(price/ma-1)*100:+.1f}%"


def _beta(stock_close, bench_close):
    if bench_close is None:
        return float("nan")
    s = stock_close.pct_change()
    b = bench_close.pct_change()
    df = s.to_frame("s").join(b.rename("b"), how="inner").dropna()
    if len(df) < 30:
        return float("nan")
    return np.cov(df["s"], df["b"])[0, 1] / np.var(df["b"])


def analyze(ticker, smh_close=None, account=20000.0, risk_pct=1.0):
    df = yf.download(ticker, period="1y", interval="1d",
                     auto_adjust=True, progress=False)
    if df.empty or len(df) < 60:
        print(f"\n{ticker}: not enough data\n")
        return
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    price = float(c.iloc[-1])
    prev = float(c.iloc[-2])
    chg = (price / prev - 1) * 100

    sma50 = float(c.rolling(50).mean().iloc[-1])
    sma100 = float(c.rolling(100).mean().iloc[-1])
    sma200 = float(c.rolling(200).mean().iloc[-1]) if len(c) >= 200 else np.nan

    rsi = float(_rsi(c).iloc[-1])
    macd = _ema(c, 12) - _ema(c, 26)
    signal = _ema(macd, 9)
    hist = float((macd - signal).iloc[-1])
    macd_state = "bullish" if hist > 0 else "bearish"
    cross = ""
    h_prev = float((macd - signal).iloc[-2])
    if h_prev <= 0 < hist:
        cross = " (fresh bullish cross)"
    elif h_prev >= 0 > hist:
        cross = " (fresh bearish cross)"

    mid = c.rolling(20).mean()
    sd = c.rolling(20).std()
    upper = float((mid + 2 * sd).iloc[-1])
    lower = float((mid - 2 * sd).iloc[-1])
    pctb = (price - lower) / (upper - lower) * 100 if upper > lower else 50

    atr = float(_atr(h, l, c).iloc[-1])
    sup20 = float(l.rolling(20).min().iloc[-1])
    res20 = float(h.rolling(20).max().iloc[-1])
    sup50 = float(l.rolling(50).min().iloc[-1])
    hi52 = float(h.max())
    lo52 = float(l.min())

    vol20 = float(v.rolling(20).mean().iloc[-1])
    vol_today = float(v.iloc[-1])
    vol_ratio = vol_today / vol20 if vol20 else 1

    # trend verdict from MA stack
    if not np.isnan(sma200) and sma50 > sma100 > sma200 and price > sma50:
        trend = "UPTREND (MAs stacked bullishly, price leading)"
    elif not np.isnan(sma200) and sma50 < sma100 < sma200 and price < sma50:
        trend = "DOWNTREND (MAs stacked bearishly)"
    elif price > sma50 and price > sma200:
        trend = "Uptrend, choppy (above key MAs)"
    elif price < sma50 and price < sma200:
        trend = "Downtrend / under pressure (below key MAs)"
    else:
        trend = "Mixed / transitional (MAs tangled)"

    print(f"\n{'='*62}")
    print(f"  {ticker}   ${price:,.2f}   ({chg:+.1f}% last close)")
    print(f"{'='*62}")
    try:
        from events import next_earnings
        ed, edays = next_earnings(ticker)
        if ed is not None:
            warn = "  ⚠ INSIDE typical hold window — gap risk!" if 0 <= edays <= 21 else ""
            print(f"  📅 Earnings   {ed.isoformat()}  ({edays:+d} days){warn}")
    except Exception:
        pass
    print(f"  Trend        {trend}")
    print(f"  vs 50-DMA    {_pos(price, sma50)}   (${sma50:,.2f})")
    print(f"  vs 100-DMA   {_pos(price, sma100)}   (${sma100:,.2f})")
    print(f"  vs 200-DMA   {_pos(price, sma200)}   (${sma200:,.2f})")
    print(f"  RSI(14)      {rsi:5.1f}   "
          f"{'OVERBOUGHT' if rsi>70 else 'oversold' if rsi<30 else 'neutral'}")
    print(f"  MACD         {macd_state}{cross}  (hist {hist:+.2f})")
    print(f"  Bollinger    {pctb:4.0f}% of band  "
          f"({'upper/extended' if pctb>80 else 'lower/stretched' if pctb<20 else 'mid'})")
    print(f"  ATR(14)      ${atr:,.2f}  ({atr/price*100:.1f}% daily range)")
    print(f"  Volume       {vol_ratio:.1f}x 20-day avg "
          f"({'heavy' if vol_ratio>1.5 else 'light' if vol_ratio<0.7 else 'normal'})")
    print(f"  ---")
    print(f"  Support      ${sup20:,.2f} (20d)   ${sup50:,.2f} (50d)")
    print(f"  Resistance   ${res20:,.2f} (20d)   ${hi52:,.2f} (52w high)")
    print(f"  52w range    ${lo52:,.2f}  —  ${hi52:,.2f}   "
          f"(now {(price-lo52)/(hi52-lo52)*100:.0f}% up the range)")
    # ----- TRADE PLAN: volatility-based sizing (NOT advice) -----
    bt = _beta(c, smh_close)
    risk_per_share = 1.5 * atr               # stop distance = 1.5x ATR
    stop = price - risk_per_share
    target = price + 2 * risk_per_share       # reward = 2x risk -> R:R 2:1
    dollar_risk = account * risk_pct / 100.0
    shares = int(dollar_risk // risk_per_share) if risk_per_share > 0 else 0
    pos = shares * price
    cap = 0.30 * account                       # never let one name exceed 30% of account
    capped = pos > cap and price > 0
    if capped:
        shares = int(cap // price)
        pos = shares * price
    real_risk = shares * risk_per_share
    print(f"  --- TRADE PLAN  (risk {risk_pct:.1f}% of ${account:,.0f} | stop 1.5x ATR | target 2:1) ---")
    if not np.isnan(bt):
        print(f"  Beta to SMH  {bt:.2f}   -> moves ~{bt:.1f}x the chip sector")
    print(f"  Entry ${price:,.2f}  |  Stop ${stop:,.2f} (-{risk_per_share/price*100:.1f}%)  |  "
          f"Target ${target:,.2f} (+{2*risk_per_share/price*100:.1f}%)")
    print(f"  Size {shares} shares = ${pos:,.0f} position  ({'capped at 30% of acct; ' if capped else ''}"
          f"${real_risk:,.0f} at risk)")
    if not np.isnan(bt):
        print(f"  Sector-equivalent exposure ${pos*bt:,.0f}  (position x beta)")


if __name__ == "__main__":
    args = sys.argv[1:]
    account, risk = 20000.0, 1.0
    if "--account" in args:
        i = args.index("--account"); account = float(args[i + 1]); args = args[:i] + args[i + 2:]
    if "--risk" in args:
        i = args.index("--risk"); risk = float(args[i + 1]); args = args[:i] + args[i + 2:]
    tickers = [a.upper() for a in args] or ["MU", "MRVL", "TSLA"]

    smh = yf.download("SMH", period="1y", interval="1d", auto_adjust=True, progress=False)
    if isinstance(smh.columns, pd.MultiIndex):
        smh.columns = smh.columns.get_level_values(0)
    smh_close = smh["Close"]

    print(f"Technical read + trade plan — yfinance ~15-min delayed. "
          f"Account ${account:,.0f}, risk {risk:.1f}%/trade. Levels mechanical, NOT advice.")
    for t in tickers:
        analyze(t, smh_close, account, risk)
