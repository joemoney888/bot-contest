# Stage 2A: evidence foundation (paper research only)

Branch `ami-stage2-evidence-foundation`. No broker, provider, credential, data refresh, schedule or workflow was touched.

## What was added
- `ledger.py`: append-only, hash-chained JSONL ledger at `research/out/ledger/ledger.jsonl` (persisted by the existing `git add research/data research/out`). Record types: observation, decision, trade_entry, trade_exit, risk_assessment, trial, freshness_check, note. Refuses duplicates, future-dated records, a backwards clock, entries without a decision or features, exits without an entry, and `data_end` exits; refuses to append if the chain fails verification. `python3 ledger.py` verifies and summarises.
- `features.py`: strictly causal features (EMA20/50, Wilder ATR14/RSI14, efficiency ratio 24, trailing-250-median V/T states, direction state). Truncation test proves no look-ahead.
- `trade_records.py`: idempotent decision -> entry -> exit rows for paper (forward) trades, with features at the signal bar, freshness, spread block, cost model, `knowable_at_ms` and a `late`/retroactive flag. Each decision says `authorisation: none`.
- `freshness.py`: shared gate over the Stage 1 `analysis_skills` rules (fresh / stale / unknown / unavailable). Non-fresh instruments are skipped by the ledger hook and listed in the leaderboard and doctor report. Calendar is inferred, not broker-verified; an instrument needs several weeks of history to be classed at all.
- `spreadinfo.py`: see below.
- `backtest.simulate(detail=...)`: optional per-trade detail; returned trades are unchanged (equivalence test against a verbatim copy of the old function).
- `paper.py` and `doctor.py`: additive, wrapped so a failure cannot break the loop. `forward_trades.csv` format unchanged. Doctor verdict "TRADE-WORTHY CANDIDATE EXISTS" replaced by "NO PROVEN EDGE: ... screening flags are not evidence" with tested count, required |t|, forward trades vs 30 and gross-edge templates. FLAT wording unchanged.

## Spread data: what exists
- ONE bid/ask snapshot: `research/data/symbols.json` (as_of 2026-12-01T10:13:55Z, committed once). One file-level time, no per-quote timestamps; last known quote kept when a market is shut.
- Bars are bid-only. Tick probe stores event counts only. Contest logs hold no spreads.
- Therefore there is NO spread history and no spread at any past decision. `spread_at_decision` is `null` / `not_recorded`; the snapshot appears only as a labelled reference with its age. The backtest cost (snapshot x 1.5, constant) is a modelled assumption.
- Needed to fix this (requires approval, not done): periodic bid/ask quotes with their own timestamps from the broker spot stream (or verified tick history), stored with the bars. `spreadinfo.decision_time_spread` is ready to accept such a quote and rejects untimestamped, future or stale ones.

## Known issues not fixed (out of scope)
- `research-loop.yml` refreshes symbols only if `find data/symbols.json -mmin -1200` finds nothing, but a fresh checkout gives every file a new mtime, so the refresh probably never fires. symbols.json has not changed since 1 Dec.
- `templates.atr` has a small look-ahead in its first 14 bars (mitigated by WARMUP=150).
- The ledger only records forward trades from the next loop run onward; no history is invented.
