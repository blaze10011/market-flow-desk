---
name: thematic-flow
description: Maps a market catalyst or theme to the companies that benefit, down the value chain (1st/2nd/3rd order), then checks live momentum to see which links are actually moving. Use when the user asks "where does the money go if X happens", "who benefits from the AI capex boom", "war broke out, what surges", "downstream winners of <trend>", or wants the non-obvious beneficiaries of a macro narrative.
---

# Thematic Flow

Turn a catalyst into a value-chain map of winners, and confirm with live momentum which links are actually moving.

## Steps

1. List built-in themes: `python3 scripts/thematic.py`
2. If the user's catalyst matches a theme key, run `python3 scripts/thematic.py <key>` (e.g. `ai_capex`, `conflict`, `rate_cuts`, `reshoring`) to get the chain + momentum.
3. If it's a **new** catalyst not in `data/universe.yaml`:
   - Reason out the value chain yourself, **1st → 2nd → 3rd order** (direct beneficiary → suppliers → the non-obvious enablers).
   - Offer to add it under `themes:` in `data/universe.yaml` so it becomes reusable and momentum-checkable.
4. Interpret the output:
   - `moving` links = money already flowing (narrative confirming).
   - `early/flat` links = not yet priced in — **this is the edge** (the non-obvious 2nd/3rd-order names the crowd hasn't bid up).
   - Always separate the **reasoning** (why the chain makes sense) from the **data** (what's actually moving).

A theme is a thesis, not a guarantee. State the bear case too, and remind the user to verify before acting. This is research, not a signal.
