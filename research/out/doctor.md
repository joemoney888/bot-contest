# Ami doctor (2026-12-06 05:24 UTC)

**Verdict: TRADE-WORTHY CANDIDATE EXISTS (still needs 30+ forward trades)**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.019 | -0.045 | +0.121 | 1.0 |
| orb | +0.002 | -0.062 | +0.167 | 1.0 |
| swing_retest | -0.024 | -0.086 | +0.003 | 0.3 |
| ema_cross | -0.027 | -0.099 | +0.118 | 1.0 |
| va_continuation | -0.033 | -0.094 | +0.108 | 1.0 |
| donchian | -0.036 | -0.076 | +0.036 | 0.3 |
| va_reversion | -0.046 | -0.172 | -0.031 | 0.3 |
| tod | -0.051 | -0.091 | +0.055 | 0.3 |
| rsi_rev | -0.060 | -0.150 | +0.055 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| momentum | +0.894 | +0.896 | 32 | -0.188 | holdout not positive; holdout -0.188 R does not beat random timing (null 97.5th +0.354) |
| momentum | +0.874 | +0.912 | 32 | +0.168 | none |
| momentum | +0.849 | +0.852 | 32 | -0.362 | holdout not positive; holdout -0.362 R does not beat random timing (null 97.5th -0.094) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.258 R does not beat random timing (null 97.5th -0.295) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.258 R does not beat random timing (null 97.5th -0.295) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| va_continuation | +0.485 | +0.607 | 14 | +0.119 | holdout too small (n=14) |
| va_continuation | +0.485 | +0.607 | 13 | +0.218 | holdout too small (n=13) |
| va_continuation | +0.485 | +0.607 | 13 | +0.218 | holdout too small (n=13) |
| tod | +0.489 | +0.483 | 175 | -0.219 | holdout not positive |

## Stay-out switch and shadow ledger (top 5; gate ON when last 20 completed shadow trades average >= +0.10 R, OFF below -0.05 R)

| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |
|---|---|---|---|---|---|---|---|---|
| momentum | 120 | 72 | +0.606 | +0.543 | 45% | 55% | 18.8 | 13.7 |
| momentum | 118 | 69 | +0.696 | +0.577 | 52% | 50% | 15.7 | 15.7 |
| momentum | 115 | 75 | +0.513 | +0.653 | 45% | 45% | 17.8 | 12.5 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |

These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns.

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
