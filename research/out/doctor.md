# Ami doctor (2026-12-05 03:46 UTC)

**Verdict: TRADE-WORTHY CANDIDATE EXISTS (still needs 30+ forward trades)**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.017 | -0.047 | +0.125 | 1.0 |
| orb | -0.005 | -0.070 | +0.164 | 1.0 |
| swing_retest | -0.024 | -0.086 | -0.002 | 0.3 |
| ema_cross | -0.028 | -0.099 | +0.114 | 1.0 |
| donchian | -0.039 | -0.079 | +0.043 | 0.3 |
| va_reversion | -0.042 | -0.160 | -0.033 | 0.3 |
| va_continuation | -0.042 | -0.081 | +0.111 | 1.0 |
| tod | -0.055 | -0.094 | +0.053 | 0.3 |
| rsi_rev | -0.065 | -0.152 | +0.044 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| momentum | +0.891 | +0.895 | 32 | -0.191 | holdout not positive; holdout -0.191 R does not beat random timing (null 97.5th +0.347) |
| momentum | +0.787 | +0.921 | 32 | +0.182 | none |
| momentum | +0.785 | +0.957 | 32 | -0.367 | holdout not positive; holdout -0.367 R does not beat random timing (null 97.5th -0.135) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.326 R does not beat random timing (null 97.5th -0.360) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.326 R does not beat random timing (null 97.5th -0.360) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| tod | +0.464 | +0.470 | 191 | -0.171 | holdout not positive |
| tod | +0.463 | +0.488 | 191 | -0.157 | holdout not positive |
| tod | +0.438 | +0.447 | 180 | -0.188 | holdout not positive |
| va_continuation | +0.369 | +0.333 | 16 | +0.069 | holdout too small (n=16) |

## Stay-out switch and shadow ledger (top 5; gate ON when last 20 completed shadow trades average >= +0.10 R, OFF below -0.05 R)

| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |
|---|---|---|---|---|---|---|---|---|
| momentum | 120 | 72 | +0.604 | +0.541 | 45% | 55% | 18.8 | 13.7 |
| momentum | 117 | 70 | +0.669 | +0.565 | 48% | 44% | 15.7 | 15.7 |
| momentum | 115 | 69 | +0.527 | +0.514 | 45% | 43% | 17.8 | 12.5 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |

These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns.

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
