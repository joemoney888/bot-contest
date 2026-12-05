# Ami doctor (2026-12-05 10:29 UTC)

**Verdict: TRADE-WORTHY CANDIDATE EXISTS (still needs 30+ forward trades)**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.018 | -0.046 | +0.123 | 1.0 |
| orb | -0.002 | -0.067 | +0.164 | 1.0 |
| swing_retest | -0.024 | -0.086 | -0.001 | 0.3 |
| ema_cross | -0.028 | -0.099 | +0.114 | 1.0 |
| va_continuation | -0.032 | -0.094 | +0.111 | 1.0 |
| donchian | -0.039 | -0.079 | +0.039 | 0.3 |
| va_reversion | -0.042 | -0.160 | -0.033 | 0.3 |
| tod | -0.054 | -0.092 | +0.055 | 0.3 |
| rsi_rev | -0.062 | -0.149 | +0.056 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| momentum | +0.894 | +0.896 | 32 | -0.188 | holdout not positive; holdout -0.188 R does not beat random timing (null 97.5th +0.354) |
| momentum | +0.871 | +0.849 | 32 | +0.168 | none |
| momentum | +0.793 | +0.804 | 32 | -0.311 | holdout not positive; holdout -0.311 R does not beat random timing (null 97.5th -0.031) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.310 R does not beat random timing (null 97.5th -0.335) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.310 R does not beat random timing (null 97.5th -0.335) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| tod | +0.497 | +0.483 | 175 | -0.221 | holdout not positive |
| tod | +0.483 | +0.480 | 172 | -0.242 | holdout not positive |
| va_continuation | +0.470 | +0.726 | 13 | +0.217 | holdout too small (n=13) |
| va_continuation | +0.470 | +0.726 | 13 | +0.217 | holdout too small (n=13) |

## Stay-out switch and shadow ledger (top 5; gate ON when last 20 completed shadow trades average >= +0.10 R, OFF below -0.05 R)

| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |
|---|---|---|---|---|---|---|---|---|
| momentum | 120 | 72 | +0.606 | +0.543 | 45% | 55% | 18.8 | 13.7 |
| momentum | 118 | 69 | +0.673 | +0.544 | 52% | 50% | 15.7 | 15.7 |
| momentum | 115 | 75 | +0.490 | +0.637 | 45% | 45% | 17.8 | 12.5 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |

These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns.

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
