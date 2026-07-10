---
name: filings-radar
description: SEC EDGAR filings radar — official primary-source filings for the user's names: 8-Ks annotated by item, Form 4 insider trades parsed into open-market BUY/SALE vs routine comp, Form 144 sale notices, 13D/G stakes. Use when the user asks "any filings from my names?", "any insider buying/selling in X?", "did the company file anything?", "check EDGAR", "why is X down — any filing?", or when a stock moves hard with no headline cause (filings often front-run the news by a day).
---

# Filings Radar — SEC EDGAR, the primary source

News outlets write ABOUT filings; this reads the filings themselves, free and
near-real-time from the SEC's official API.

## Steps
1. Run from project root:
   `python3 scripts/edgar.py [TICKERS...] [--days N]`   (no args = all 10 traded names, last 3 days)
2. Interpret **only** what it prints, weighted like a professional would:
   - **Open-market BUY (Form 4, code P)** — the strongest insider signal; insiders buy for one reason. Always surface it.
   - **Clustered open-market SALEs**, especially C-suite (CEO/CFO/President), or a stack of Form 144s — worth flagging, but note many are 10b5-1 scheduled sales; frame as "worth knowing", not proof of trouble.
   - **8-K items:** 2.02 earnings/results · 5.02 officer departure/appointment · 4.02 restatement (serious) · 1.05 cyber incident (serious) · 2.05/2.06 restructuring/impairment. 5.07 shareholder votes and 9.01 exhibits are routine.
   - **13D** = activist stake (big deal) vs **13G** = passive stake (mild positive).
   - "routine comp activity" Form 4s (grants/withholding/exercises) are noise — mention only if he asks.
3. Cross-reference price action: a filing the day before an outsized move is a likely cause — say so and link the two.

Form-4 detail parsing has a per-run budget; rerun with a single ticker for full detail. Decision support, NOT advice.
