# Sweep + reclaim, Test A (price only, pre-registered). Paper only. Generated 2026-12-05 03:05 UTC

Data: 90 instruments, M15, holdout = trades entered after 2026-11-14 14:48 UTC (last 20%). Rules: see the header of `sweep_reclaim.py` (fixed before any result).

| config | all-period n | holdout n | holdout mean R | t | win % | max DD (R) | spread x2 mean R | null 97.5th pct | verdict |
|---|---|---|---|---|---|---|---|---|---|
| long@PDL R | 111 | 22 | -0.350 | -1.50 | 36 | 10.7 | -0.464 | +0.119 | INCONCLUSIVE: n 22 < 80 |
| long@PDL B | 161 | 39 | -0.259 | -1.86 | 49 | 11.5 | -0.354 | +0.006 | INCONCLUSIVE: n 39 < 80 |
| short@PDH R | 101 | 15 | -0.294 | -1.07 | 40 | 4.6 | -0.417 | +0.496 | INCONCLUSIVE: n 15 < 80 |
| short@PDH B | 147 | 21 | -0.162 | -0.94 | 62 | 5.0 | -0.271 | +0.262 | INCONCLUSIVE: n 21 < 80 |

## Detail
- long@PDL R: 22 holdout trades on 7 days; 29% of trading days >= 0R; null league mean -0.306 (sd 0.213).
- long@PDL B: 39 holdout trades on 8 days; 25% of trading days >= 0R; null league mean -0.247 (sd 0.124).
- short@PDH R: 15 holdout trades on 7 days; 29% of trading days >= 0R; null league mean -0.022 (sd 0.279).
- short@PDH B: 21 holdout trades on 8 days; 38% of trading days >= 0R; null league mean -0.020 (sd 0.152).

## Pooled long+short, variant R (declared secondary, informational only)
holdout n 37, mean -0.327 R, t -1.87, win 38%, max DD 12.3 R

## Notes
- Multiple-testing ledger: +4 configs (the four above); the pooled line is informational and adds no pass.
- Events on the same day across correlated markets are not independent, so real significance is lower than the t values suggest.
- Null league ignores the one-position rule inside a run (slightly more trades than the engine allows).
- Deviation: the prior-day range filter uses ATR20 of UTC-day ranges from the M15 bars (84 days of data), not broker D1 bars.
