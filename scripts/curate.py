"""Watchlist Curator engine: pull fundamentals for every name in
data/watchlist.yaml, compute a safety score, and flag anything that
breaks the 'must be profitable' rule.

Run: python3 scripts/curate.py            # whole watchlist
     python3 scripts/curate.py energy     # one sector
"""
import sys
from pathlib import Path

import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_yaml


def fundamentals(tk):
    try:
        info = yf.Ticker(tk).info
    except Exception:
        info = {}
    return {
        "name": info.get("shortName") or tk,
        "pe": info.get("trailingPE"),
        "margin": info.get("profitMargins"),       # fraction, e.g. 0.25
        "de": info.get("debtToEquity"),            # percent, e.g. 45.6
        "beta": info.get("beta"),
        "fcf": info.get("freeCashflow"),
        "mcap": info.get("marketCap"),
    }


def safety_score(f):
    """0-10, higher = safer. Mirrors the tiering logic."""
    s = 5.0
    m = f["margin"]
    if m is not None:
        s += 2 if m > 0.15 else (1 if m > 0 else -3)
    if f["de"] is not None:
        s += 1 if f["de"] < 50 else (-1.5 if f["de"] > 150 else 0)
    if f["mcap"]:
        s += 1.5 if f["mcap"] > 2e11 else (0.5 if f["mcap"] > 1e10 else -0.5)
    if f["beta"] is not None:
        s += 1 if f["beta"] < 1 else (-1.5 if f["beta"] > 1.6 else 0)
    if f["fcf"] is not None:
        s += 1 if f["fcf"] > 0 else -2
    return max(0, min(10, round(s, 1)))


def fmt_pct(x):
    return f"{x*100:5.1f}%" if isinstance(x, (int, float)) else "   -  "


def main():
    wl = load_yaml("watchlist.yaml")
    only = sys.argv[1].lower() if len(sys.argv) > 1 else None
    flags = []

    print("=" * 74)
    print("  WATCHLIST CURATOR — safety re-score (fundamentals via yfinance)")
    print("=" * 74)

    for sector, tiers in wl.items():
        if only and only != sector:
            continue
        print(f"\n  ## {sector.upper().replace('_',' ')}")
        print(f"  {'TIER':<10}{'TICKER':<7}{'SCORE':>6}{'MARGIN':>8}{'D/E':>7}"
              f"{'BETA':>6}  COMPANY")
        for tier, tickers in tiers.items():
            label = tier.replace("tier_1_", "").replace("tier_2_", "") \
                        .replace("tier_3_", "")
            for tk in tickers:
                f = fundamentals(tk)
                sc = safety_score(f)
                de = f"{f['de']:.0f}" if f["de"] is not None else "-"
                beta = f"{f['beta']:.2f}" if f["beta"] is not None else "-"
                warn = ""
                if (f["margin"] is not None and f["margin"] <= 0) or \
                   (f["fcf"] is not None and f["fcf"] <= 0):
                    warn = "  <-- UNPROFITABLE: review tier"
                    flags.append(f"{tk} ({sector})")
                print(f"  {label:<10}{tk:<7}{sc:>6}{fmt_pct(f['margin']):>8}"
                      f"{de:>7}{beta:>6}  {f['name']}{warn}")

    print("\n  " + "-" * 70)
    print("  Score 0-10 (higher=safer). Tiers should run anchor>core>satellite.")
    if flags:
        print(f"  RULE BREAKERS (no positive earnings/FCF): {', '.join(flags)}")
        print("  -> consider demoting or removing; the list is 'profitable only'.")
    else:
        print("  All names currently profitable. No rule-breakers.")
    print("=" * 74)


if __name__ == "__main__":
    main()
