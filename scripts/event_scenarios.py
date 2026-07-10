#!/usr/bin/env python3
"""
Event Scenario Mapper — hot / inline / cool branches for macro event days.

The calendar says "jobs report Thursday"; this says what each BRANCH of the
print typically does to a high-beta tech book, and sizes the mechanical impact
through your actual portfolio betas. The branch descriptions are a standing
playbook (how these releases usually transmit through rates into risk assets),
NOT a prediction — the numbers are pure beta arithmetic on a stated shock.

Usage:
  python3 scripts/event_scenarios.py            # events within 7 days
  python3 scripts/event_scenarios.py --days 14
"""
import sys
import warnings
from datetime import date
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import fetch_close, load_book, load_yaml

# Standing transmission playbook per event type. Shocks are the assumed
# SPY move for the two tail branches (stated in the output, adjustable here).
PLAYBOOK = {
    "JOBS": dict(shock=1.0, branches=[
        ("HOT  (payrolls/wages well above consensus)",
         "yields ↑, rate-cut odds ↓ → long-duration tech & high-beta semis pressured; "
         "financials hold up best", -1),
        ("INLINE (near consensus)",
         "event premium bleeds off → tape goes back to trading its own trend within hours", 0),
        ("COOL (soft, but not recession-scary)",
         "cut odds ↑ → relief in growth/high-beta. CAREFUL: a VERY weak print flips to "
         "growth-scare and takes everything down", +1),
    ]),
    "CPI": dict(shock=1.2, branches=[
        ("HOT  (above consensus, esp. core)",
         "yields ↑ → tech/semis hit hardest, high-beta worst; the branch your book is most exposed to", -1),
        ("INLINE (at consensus)",
         "usually a non-event by the close; positioning unwinds matter more than the print", 0),
        ("COOL (below consensus)",
         "disinflation trade: long-duration tech rallies, high-beta leads — your book's best branch", +1),
    ]),
    "FED": dict(shock=1.2, branches=[
        ("HAWKISH (fewer cuts signaled / hot dots or presser)",
         "yields ↑, risk off → high-beta tech sold; moves often reverse day-after, don't chase the spike", -1),
        ("AS-EXPECTED (no surprise vs futures pricing)",
         "knee-jerk both ways during the presser, then back to trend; avoid trading the first hour", 0),
        ("DOVISH (more cuts / softer language)",
         "risk on, high-beta leads — but verify the MOVE holds into the close before trusting it", +1),
    ]),
}


def _classify(name):
    n = name.lower()
    if "job" in n or "employment" in n or "payroll" in n:
        return "JOBS"
    if "cpi" in n or "inflation" in n or "pce" in n:
        return "CPI"
    if "fomc" in n or "fed" in n or "rate decision" in n:
        return "FED"
    return None


def _book_betas():
    """(invested $, beta to SPY, beta to SMH) from the trading log, or None."""
    try:
        cfg = load_book()
    except FileNotFoundError:
        return None
    pos = cfg["positions"]
    if not pos:
        return None
    tickers = [p["ticker"].upper() for p in pos]
    close = fetch_close(tickers + ["SPY", "SMH"], period="1y")
    rets = close.pct_change()

    def beta(t, bench):
        df = rets[t].to_frame("s").join(rets[bench].rename("b"), how="inner").dropna()
        return float(np.cov(df["s"], df["b"])[0, 1] / np.var(df["b"])) if len(df) >= 30 else float("nan")

    vals = {p["ticker"].upper(): float(p["shares"]) * float(close[p["ticker"].upper()].dropna().iloc[-1])
            for p in pos}
    invested = sum(vals.values())
    b_spy = sum(vals[t] * beta(t, "SPY") for t in tickers) / invested
    b_smh = sum(vals[t] * beta(t, "SMH") for t in tickers) / invested
    return invested, b_spy, b_smh, float(cfg["account_value"])


def main():
    days = 7
    if "--days" in sys.argv:
        days = int(sys.argv[sys.argv.index("--days") + 1])

    today = date.today()
    events = [(e["date"], e["name"]) for e in load_yaml("macro_events.yaml")["events"]
              if 0 <= (e["date"] - today).days <= days]

    print("=" * 72)
    print(f"  EVENT SCENARIO MAP — macro branches, next {days} days   today {today}")
    print("  Branches = standing playbook, NOT a forecast. $ figures = pure beta")
    print("  arithmetic on the stated shock. Decision support, NOT advice.")
    print("=" * 72)

    if not events:
        print(f"\n  No macro events inside {days} days (per data/macro_events.yaml —")
        print("  refresh it if it looks stale).")
        print("=" * 72)
        return

    book = _book_betas()

    for d, name in sorted(events):
        kind = _classify(name)
        print(f"\n  📅 {d}  ({(d - today).days} day(s) away)  —  {name}")
        if kind is None:
            print("     (no standing playbook for this event type — treat as generic vol)")
            continue
        pb = PLAYBOOK[kind]
        for label, story, sign in pb["branches"]:
            print(f"\n     {label}")
            print(f"       {story}")
            if book and sign != 0:
                invested, b_spy, b_smh, acct = book
                mv = sign * pb["shock"]
                impact = invested * b_spy * mv / 100
                print(f"       your book (β_SPY {b_spy:.2f}, β_SMH {b_smh:.2f}): a {mv:+.1f}% SPY "
                      f"day ≈ {impact:+,.0f}$ ({impact/acct*100:+.1f}% of account)")
        print("\n     INTO THE EVENT: know your heat (portfolio_risk.py). If open risk is "
              ">6% of account,\n     trim BEFORE the print — the gap doesn't honor stops.")

    print("=" * 72)


if __name__ == "__main__":
    main()
