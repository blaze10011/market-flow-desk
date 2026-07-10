#!/usr/bin/env python3
"""
Trade Journal — the feedback loop that keeps you honest.

Logs each closed trade and grades HOW you traded in R-multiples
(R = reward earned per unit of risk taken). Flags your known leak —
cutting winners early / letting losers run — and compares you to your
baseline year (88% win rate but 0.33 payoff ratio).

Usage:
  python3 scripts/journal.py                         # show the report
  python3 scripts/journal.py add NVDA 178 192 168 12 breakout yes "held to target"
       add <TICKER> <ENTRY> <EXIT> <STOP> [SHARES] [SETUP] [followed yes/no] [NOTES...]
"""
import os
import sys
import csv
from datetime import date
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(HERE, "data", "trading-log.xlsx")   # single source of truth
CSV = os.path.join(HERE, "data", "trades.csv")          # legacy fallback only
COLS = ["date","ticker","shares","entry","exit","stop","target","setup","followed","notes"]
# baseline from his Investments.xlsx (the year to beat)
BASE = dict(win=88, payoff=0.33, avg_win=33, avg_loss=101)


def add(a):
    tkr, entry, exit_, stop = a[0].upper(), float(a[1]), float(a[2]), float(a[3])
    shares = float(a[4]) if len(a) > 4 else 1
    setup = a[5] if len(a) > 5 else ""
    followed = a[6] if len(a) > 6 else ""
    notes = " ".join(a[7:]) if len(a) > 7 else ""
    target = entry + 2 * (entry - stop)
    if os.path.exists(BOOK):
        from openpyxl import load_workbook
        wb = load_workbook(BOOK)                        # keep formulas intact
        ws = wb["Closed Trades"]
        r = ws.max_row + 1
        # A Date · B Stock · C Shares · D Buy · E Sell · F Invested · G Profit ·
        # H Loss · I Stop · J Target · K R · L Setup · M Followed? · N Notes
        ws.cell(r, 1, date.today().isoformat()); ws.cell(r, 2, tkr)
        ws.cell(r, 3, shares); ws.cell(r, 4, entry); ws.cell(r, 5, exit_)
        ws.cell(r, 6, f"=C{r}*D{r}")
        ws.cell(r, 7, f'=IF(E{r}>D{r},(E{r}-D{r})*C{r},"")')
        ws.cell(r, 8, f'=IF(E{r}<D{r},(D{r}-E{r})*C{r},"")')
        ws.cell(r, 9, stop); ws.cell(r, 10, round(target, 2))
        ws.cell(r, 11, f"=(E{r}-D{r})/(D{r}-I{r})")
        ws.cell(r, 12, setup); ws.cell(r, 13, followed); ws.cell(r, 14, notes)
        wb.save(BOOK)
    else:
        new = not os.path.exists(CSV)
        with open(CSV, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(COLS)
            w.writerow([date.today().isoformat(), tkr, shares, entry, exit_, stop,
                        round(target, 2), setup, followed, notes])
    print(f"Logged {tkr}: entry {entry} exit {exit_} stop {stop}  "
          f"P&L ${(exit_-entry)*shares:,.0f}  R {(exit_-entry)/(entry-stop):+.2f}")


def report():
    if os.path.exists(BOOK):
        df = pd.read_excel(BOOK, sheet_name="Closed Trades")
        df = df.rename(columns={"Date": "date", "Stock": "ticker", "Shares": "shares",
                                "Buy Price": "entry", "Sell Price": "exit", "Stop": "stop",
                                "Target": "target", "Setup": "setup", "Followed?": "followed",
                                "Notes": "notes"})
        df = df.dropna(subset=["ticker"])
        if not df.empty:
            df["date"] = df["date"].astype(str)
    elif os.path.exists(CSV):
        df = pd.read_csv(CSV)
    else:
        print("No trades yet. Log one:  python3 scripts/journal.py add ...")
        return
    if df.empty:
        print("No trades logged yet."); return
    df["pnl"] = (df["exit"] - df["entry"]) * df["shares"]
    df["R"] = (df["exit"] - df["entry"]) / (df["entry"] - df["stop"])
    w = df[df["pnl"] > 0]; l = df[df["pnl"] < 0]
    n = len(df); winrate = len(w) / n * 100
    pf = w["pnl"].sum() / -l["pnl"].sum() if len(l) and l["pnl"].sum() != 0 else float("inf")
    aw, al = (w["pnl"].mean() if len(w) else 0), (l["pnl"].mean() if len(l) else 0)
    awR, alR = (w["R"].mean() if len(w) else 0), (l["R"].mean() if len(l) else 0)
    payoff = aw / -al if al else float("inf")
    expectancy = df["R"].mean()

    print("=" * 64)
    print(f"  TRADE JOURNAL — {n} trades since {df['date'].min()}")
    print("=" * 64)
    print("\n  SCORECARD")
    print(f"   Win rate        {winrate:.0f}%   ({len(w)}W / {len(l)}L)")
    print(f"   Net P&L         ${df['pnl'].sum():,.0f}    Profit factor {pf:.2f}")
    print(f"   Avg win/loss    ${aw:,.0f} / ${al:,.0f}    payoff {payoff:.2f}")
    print(f"   Avg R  win/loss {awR:+.2f}R / {alR:+.2f}R")
    print(f"   ► EXPECTANCY    {expectancy:+.2f}R per trade   "
          f"({'an edge' if expectancy > 0 else 'no edge yet'})")

    foll = df["followed"].astype(str).str.lower().eq("yes").mean() * 100
    print("\n  PLAN DISCIPLINE")
    print(f"   Followed the plan: {foll:.0f}% of trades")

    print("\n  BEHAVIOR CHECK (your known leak)")
    early = w[(w["followed"].astype(str).str.lower() == "no") | (w["R"] < 1.0)]
    if len(early):
        print(f"   ⚠ Cutting winners early: {len(early)} of {len(w)} winners "
              f"closed below +1R / before target.")
    else:
        print("   ✓ Winners held — no early-exit pattern.")
    runners = l[l["R"] < -1.05]
    if len(runners):
        print(f"   ⚠ Letting losers run: {len(runners)} loss(es) worse than -1R "
              "(stop not honored).")
    else:
        print("   ✓ Losers cut at/inside the stop — discipline holding.")

    print("\n  VS YOUR BASELINE YEAR (the habit to beat)")
    print(f"   Then: {BASE['win']}% win, payoff {BASE['payoff']} "
          f"(${BASE['avg_win']} wins / ${BASE['avg_loss']} losses)")
    verdict = "IMPROVING ✅" if payoff > BASE["payoff"] else "still the old pattern ⚠"
    print(f"   Now:  {winrate:.0f}% win, payoff {payoff:.2f}, expectancy {expectancy:+.2f}R  → {verdict}")

    print("\n  BY TICKER")
    for t, g in df.groupby("ticker"):
        print(f"   {t:6} net ${g['pnl'].sum():>7,.0f}  ({len(g)} trades, avg {g['R'].mean():+.2f}R)")

    print("\n  RECENT (last 5)")
    for _, r in df.tail(5).iterrows():
        print(f"   {r['date']}  {r['ticker']:5} {r['R']:+.2f}R  ${r['pnl']:>+7,.0f}  "
              f"{r['setup']}  [{r['notes']}]")
    print("=" * 64)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "add":
        add(sys.argv[2:])
    else:
        report()
