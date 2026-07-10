"""Macro backdrop snapshot — the regime behind the rotation.

Keyless: uses yfinance proxies for rates, fear, the dollar, oil, gold.
Run: python3 scripts/macro.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import fetch_close, ret_over

# label -> (ticker, what a RISE tends to mean)
GAUGES = {
    "10Y Treasury yield": ("^TNX", "rising = pressure on growth/tech, helps banks"),
    "VIX (fear)":         ("^VIX", "rising = risk-off, defensives over growth"),
    "US Dollar (DXY)":    ("DX-Y.NYB", "rising = headwind for multinationals/EM/commodities"),
    "Crude oil (WTI)":    ("CL=F", "rising = tailwind energy, headwind consumer"),
    "Gold":               ("GC=F", "rising = safe-haven / inflation hedge bid"),
}


def main():
    tickers = [v[0] for v in GAUGES.values()]
    close = fetch_close(tickers, period="3mo")
    chg5 = ret_over(close, 5)
    chg21 = ret_over(close, 21)

    print("=" * 70)
    print("  MACRO BACKDROP  (yfinance proxies, ~15-min delayed / EOD)")
    print("=" * 70)
    print(f"  {'GAUGE':<22}{'LAST':>9}{'5d':>8}{'1m':>8}   meaning if rising")
    print("  " + "-" * 66)
    for label, (tk, meaning) in GAUGES.items():
        if tk not in close.columns:
            print(f"  {label:<22}{'  n/a':>9}   (no data)")
            continue
        last = close[tk].dropna().iloc[-1]
        print(f"  {label:<22}{last:>9.2f}{chg5.get(tk,float('nan')):>+7.1f}%"
              f"{chg21.get(tk,float('nan')):>+7.1f}%   {meaning}")
    print("  " + "-" * 66)
    print("  Use this as the WHY behind rotation: e.g. yields+oil up + VIX up")
    print("  => risk-off, energy/defense lead, long-duration tech lags.")
    print("=" * 70)


if __name__ == "__main__":
    main()
