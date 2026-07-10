# Market-Flow Desk

A personal **quantitative research desk** built as 23 Python engines wrapped in
18 Claude Code agent skills. It models where capital is rotating — across
sectors, down thematic value chains, and inside individual names — and turns
that into decision support for swing trading.

> ⚠️ **Decision support, not trading signals.** The desk researches and
> explains using real data. It never places trades or moves money, and nothing
> it outputs is financial advice.

## The idea

Most retail tooling answers *"is this stock good?"* This desk answers a better
question: ***"where is the money going, and is this name in its path?"*** —
then, only after that: *"what does the chart, the options market, and the
filing record say?"*

It's organized as three tiers, each narrowing the previous one:

```
 SCAN  ──────────────►  ANALYZE  ─────────────►  BOOK
 where is money         is this specific         what does it mean for
 flowing?               name worth a look?       MY actual positions?

 · sector rotation      · RSI/MACD divergence    · $-beta exposure by basket
 · thematic value       · ADX/DMI trend strength · open-position R-multiples
   chains (AI capex,    · rel. strength vs own   · structural stop levels
   defense, energy…)      basket ETF             · macro event $ scenarios
 · profitable-only      · earnings-gap history   · options-implied move
   watchlist scoring    · money-flow (MFI)       · R-multiple trade journal
                        · SEC EDGAR filings         (expectancy, payoff)
                          radar + catalysts
```

## Two layers: engines + skills

**Engines** (`scripts/`, 23 modules) are deterministic Python — every number
is computed, never estimated. They share one data layer (`_common.py`,
yfinance-based, free tier) and each prints a self-contained terminal report.

**Skills** (`.claude/skills/`, 18 of them) make the desk conversational: each
wraps engines with the judgment layer — when to run it, how to read the
output, what it must *not* claim. Running Claude Code in this folder, you ask
in plain English and the right engine fires:

| You ask… | Skill | Engine(s) |
|---|---|---|
| "what's hot today?" | market-pulse | `rotation.py` + `macro.py` |
| "where does money go if AI capex accelerates?" | thematic-flow | `thematic.py` |
| "is this rally real or thin?" | money-flow | `mfi.py` |
| "is anything about to turn?" | divergence-scan | `divergence.py` |
| "how strong is the trend in NVDA?" | trend-strength | `trend_strength.py` |
| "is NVDA actually leading its peers?" | relative-strength | `rel_strength.py` |
| "what's priced in for earnings?" | implied-move + earnings-gap-risk | `implied_move.py`, `earnings_gap.py` |
| "any insider buying in my names?" | filings-radar | `edgar.py` |
| "where should my stop go?" | structural-levels | `levels.py` |
| "what if CPI comes in hot?" | event-scenarios | `event_scenarios.py` |
| "how exposed am I to semis?" | book-exposure | `exposure.py` + `beta.py` |
| "grade my trading" | trade-journal | `journal.py` |

## Design decisions that matter

- **Paired indicators, on purpose.** MFI is always printed next to plain RSI
  (volume-backed vs thin moves); implied move is always paired with historical
  earnings gaps (what's priced *now* vs what the stock *has done*). Single
  indicators lie; pairs argue.
- **Structure over multiples.** Stops anchor to swing pivots, unfilled gaps,
  and moving averages the market actually respected — not naked ATR multiples.
- **Primary sources.** The filings radar reads SEC EDGAR directly: 8-Ks
  decoded by item, Form 4s parsed into open-market buys/sells vs routine
  compensation, 13D/G stakes. Filings often front-run headlines by a day.
- **Scenario maps, not forecasts.** Fed/CPI/jobs days get hot/inline/cool
  branches translated into dollar impact via portfolio betas — a standing
  playbook, not a prediction.
- **The journal grades the desk.** An R-multiple trade journal computes
  expectancy and payoff ratio, because a research desk that never audits its
  own calls is just a newsletter.
- **Free-tier data, deliberately.** Everything runs on yfinance (delayed/EOD)
  — the desk targets swing horizons where 15 minutes of latency is noise.

## Run it

```bash
pip install -r requirements.txt        # yfinance, pandas, pyyaml — no API keys

python3 scripts/rotation.py            # sector rotation table (11 GICS sectors vs SPY)
python3 scripts/macro.py               # macro backdrop (rates, VIX, dollar, oil, gold)
python3 scripts/thematic.py ai_capex   # value-chain momentum for a theme
python3 scripts/curate.py              # re-score the tiered watchlist
python3 scripts/divergence.py NVDA     # RSI/MACD divergence check
python3 scripts/edgar.py NVDA          # EDGAR filings radar
```

Or open the folder in Claude Code and just ask — the skills route for you.

**Config is data, not code:** `data/universe.yaml` defines sectors, thematic
baskets, and value chains; `data/watchlist.yaml` holds a 3-tier watchlist
(anchor / core / satellite) with one hard rule — *every name must be
profitable; no pure speculation* — which `curate.py` re-verifies on live data.

*(The desk also generates a daily emailed "Morning Stock Brief" Word doc —
`daily_brief_data.py` + `send_stock_brief.py`; set `BRIEF_EMAIL` and
`GMAIL_APP_PASSWORD_FILE` env vars. The private book of record — an Excel
trading log — is intentionally not part of this repo.)*

## Related work

- [stock-analyzer](https://github.com/blaze10011/stock-analyzer) — the
  intraday sibling: a 7-layer confluence engine for single-ticker decisions.
- [agentic-job-pipeline](https://github.com/blaze10011/agentic-job-pipeline)
  — same philosophy (deterministic engines + agent orchestration) applied to
  a completely different domain.
