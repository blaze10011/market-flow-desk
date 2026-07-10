---
name: portfolio-risk
description: Book-level risk view of the user's open positions (the "#3 Bridgewater" skill). Use when the user asks "how risky is my portfolio", "check/review my risk", "am I too concentrated", "how diversified am I", "what's my portfolio heat", "stress test my book", "if I add <ticker> what happens to my risk", or wants the whole-book risk picture rather than a single-trade plan.
---

# Portfolio Risk Manager (#3 — Bridgewater)

Show the user the risk a single-trade plan can't: total exposure, hidden sector concentration, how correlated their holdings really are, total open risk, and a sector-shock stress test. The goal is to stop them thinking trade-by-trade and start thinking book-level.

## Steps

1. The positions live in `data/trading-log.xlsx` — “Open Positions” sheet (ticker, shares, entry, stop) with account value on the “Account” sheet. If the user just changed holdings, update the workbook first. Then run from the project root:
   `python3 scripts/portfolio_risk.py`
   It prints: per-position weight / beta / ATR% / unrealized P&L / risk-to-stop; basket concentration; average pairwise correlation + **effective independent bets**; **portfolio beta** to SMH; total **heat** (loss if all stops hit); and a sector-shock **stress test**.

2. Interpret **only** the printed numbers (never invent). Translate the four things that matter:
   - **Concentration:** if one basket is >30% of the book, say plainly "this is one bet, not many — it all moves together."
   - **Effective bets:** the headline insight — "you hold N names but only ~X *independent* bets" (high correlation collapses diversification).
   - **Heat:** total open risk as % of account. Above ~6% is a lot of simultaneous risk.
   - **Stress test:** what a normal bad sector day does to the whole account.

3. Deliver a short read + **concrete actions**, e.g.:
   - To diversify: the next position should be in a *different* basket (XLF/XLV/XLE), not another semis name.
   - To cut heat: if adding a trade pushes total heat over ~6%, size it down or skip it.
   - To cap single-name risk: keep any one name under ~20–25% of the book.

4. Use it **before adding a position** too: have the user add the prospective trade to the Open Positions sheet (or reason it through) and show whether it concentrates or diversifies the book.

Pairs with the technical skill: #6 sizes ONE trade; this sizes the WHOLE book. Decision support, not advice. Prices ~15-min delayed.
