"""Shared helpers for the finance-helper scanners.

All free-tier, no API key required: prices come from yfinance (~15-min
delayed / end-of-day). Every scanner imports from here so the data logic
lives in one place.
"""
from pathlib import Path
import warnings

import pandas as pd
import yaml
import yfinance as yf

warnings.simplefilter("ignore")  # silence yfinance/pandas chatter

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# --- shared universe (mirrors daily_brief_data.py; keep in sync) ---
# The default book — the set of names every "analyze the brief" engine runs on. Edit freely.
TRADED = ["TSLA", "INTC", "MU", "NVDA", "MRVL", "AMD", "DELL", "ORCL", "PLTR", "AAPL"]

# Which sector/thematic ETF ("basket") drives each stock's tide.
BASKETS = {
    "SMH": ["NVDA", "AVGO", "AMD", "ASML", "MU", "ARM", "MRVL", "SMCI", "TSM", "INTC"],
    "XLK": ["AAPL", "MSFT", "DELL", "ORCL"],
    "IGV": ["PLTR", "CRWD", "NOW", "NET"],
    "XLY": ["TSLA", "AMZN", "HD", "MCD", "NKE", "SBUX", "CMG", "LULU"],
    "XLP": ["PG", "WMT", "COST"],
    "XLE": ["XOM", "CVX", "COP", "EOG", "SLB", "OXY", "DVN", "FANG", "MPC"],
    "ITA": ["LMT", "RTX", "NOC", "GD", "LHX", "HWM", "AXON", "KTOS"],
    "XLF": ["JPM", "V", "MA", "GS", "MS", "BAC", "SOFI", "COIN", "HOOD"],
    "XLV": ["UNH", "JNJ", "LLY", "ABBV", "MRK", "ISRG", "VRTX", "REGN", "MRNA"],
    "XLU": ["CEG", "VST", "NRG", "TLN"],
    "XLI": ["ETN", "VRT", "GEV", "POWL"],
    "XLC": ["GOOGL", "META", "NFLX", "DIS"],
}
BASKET_OF = {t: b for b, lst in BASKETS.items() for t in lst}


def basket_of(ticker, default="SPY"):
    """The sector/thematic ETF that drives a ticker's tide (falls back to SPY)."""
    return BASKET_OF.get(ticker.upper(), default)


def load_yaml(name):
    with open(DATA / name) as f:
        return yaml.safe_load(f)


BOOK = DATA / "trading-log.xlsx"


def load_book():
    """Account value + open positions from the Excel book (single source of truth).

    Reads data/trading-log.xlsx: "Account"!B1 and the "Open Positions" sheet
    (Ticker/Shares/Entry/Stop in cols A-D; formula/date/note cols ignored).
    Falls back to the legacy data/portfolio.yaml if the workbook is missing.
    """
    if not BOOK.exists():
        return load_yaml("portfolio.yaml")
    from openpyxl import load_workbook
    wb = load_workbook(BOOK, data_only=True)
    acct = float(wb["Account"]["B1"].value)
    positions = []
    for row in wb["Open Positions"].iter_rows(min_row=2, values_only=True):
        if not row or row[0] in (None, ""):
            continue
        stop = row[3]
        positions.append(dict(
            ticker=str(row[0]).upper(), shares=float(row[1]), entry=float(row[2]),
            stop=float(stop) if stop not in (None, "") else None))
    return dict(account_value=acct, positions=positions)


def fetch_ohlcv(ticker, period="1y", interval="1d"):
    """Clean single-index OHLCV DataFrame for ONE ticker, or None if no data."""
    df = yf.download(ticker, period=period, interval=interval,
                     auto_adjust=True, progress=False)
    if df is None or df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def fetch_close(tickers, period="6mo", interval="1d"):
    """Return a DataFrame of adjusted close prices, one column per ticker."""
    if isinstance(tickers, str):
        tickers = [tickers]
    tickers = list(dict.fromkeys(tickers))  # dedupe, keep order
    raw = yf.download(
        tickers, period=period, interval=interval,
        auto_adjust=True, progress=False, threads=True,
    )
    # Multi-ticker -> column MultiIndex with a 'Close' level; single -> flat.
    if isinstance(raw.columns, pd.MultiIndex):
        close = raw["Close"] if "Close" in raw.columns.get_level_values(0) else raw
    else:
        close = raw[["Close"]] if "Close" in raw.columns else raw
        if len(tickers) == 1:
            close.columns = tickers
    return close.dropna(how="all")


def ret_over(close, days):
    """Pct return over the last `days` trading rows, per column."""
    out = {}
    for col in close.columns:
        s = close[col].dropna()
        n = min(days, len(s) - 1)
        out[col] = (s.iloc[-1] / s.iloc[-1 - n] - 1) * 100 if n > 0 else float("nan")
    return out


def rsi(close, period=14):
    """Wilder-style RSI; returns the latest value per column."""
    out = {}
    for col in close.columns:
        s = close[col].dropna()
        if len(s) <= period:
            out[col] = float("nan"); continue
        delta = s.diff()
        up = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
        dn = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
        rs = up / dn.replace(0, pd.NA)
        out[col] = float((100 - 100 / (1 + rs)).iloc[-1])
    return out


def ann_vol(close, window=20):
    """Annualized realized volatility (%) over the last `window` rows."""
    out = {}
    rets = close.pct_change()
    for col in close.columns:
        s = rets[col].dropna().tail(window)
        out[col] = float(s.std() * (252 ** 0.5) * 100) if len(s) > 2 else float("nan")
    return out


def fnum(x, w=7, dp=1, pct=True):
    """Format a number for a fixed-width table cell; blanks on NaN."""
    if x is None or (isinstance(x, float) and x != x):
        return " " * (w - 1) + "-"
    s = f"{x:+.{dp}f}" if pct else f"{x:.{dp}f}"
    return s.rjust(w)
