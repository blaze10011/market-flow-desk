---
name: money-flow
description: Money Flow Index (volume-weighted RSI) — the conviction check. Use when the user asks "does this move have volume behind it?", "is this rally real or thin?", "MFI on <ticker>", "is there accumulation/distribution?", or as part of analyzing the daily brief to separate volume-backed moves from thin drifts. MFI is RSI that also weighs volume; printed side-by-side with plain RSI to expose moves that price alone makes look stronger than they are.
---

# Money Flow Index — volume-weighted RSI

RSI only sees price; MFI weighs volume too. Comparing the two separates a
conviction move from a thin one — exactly the SOFI case in the brief (RSI fine,
but volume 0.1× average → no real buying).

## Steps
1. Run from project root:
   `python3 scripts/mfi.py [TICKERS...]`   (no args = all 10 traded names)
2. Interpret **only** what it prints (MFI, RSI, and the gap between them):
   - aligned (|gap| ≤ 8) → the move has volume conviction; trust it more.
   - MFI well BELOW RSI → price rose on thin volume; weak/suspect, easy to reverse — don't chase.
   - MFI well ABOVE RSI → heavy accumulation the price hasn't fully reflected; constructive.
   - >80 overbought / <20 oversold, same scale as RSI.
3. Deliver a one-line read per name: is today's move backed by volume or not, and what that does to the lean's confidence.

Use it to grade the CONVICTION of a signal from the other tools, not as a standalone trigger. Decision support, NOT advice. Data ~15-min delayed.
