# Ami doctor (2026-12-10 13:26 UTC)

**Verdict: TRADE-WORTHY CANDIDATE EXISTS (still needs 30+ forward trades)**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.020 | -0.044 | +0.094 | 1.0 |
| orb | +0.006 | -0.059 | +0.147 | 1.0 |
| swing_retest | -0.025 | -0.085 | +0.009 | 0.3 |
| va_continuation | -0.027 | -0.094 | +0.120 | 1.0 |
| donchian | -0.028 | -0.069 | +0.007 | 0.3 |
| ema_cross | -0.030 | -0.099 | +0.094 | 1.0 |
| rsi_rev | -0.049 | -0.129 | +0.061 | 1.0 |
| tod | -0.049 | -0.088 | +0.048 | 0.3 |
| va_reversion | -0.070 | -0.211 | -0.036 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| momentum | +0.971 | +0.992 | 32 | -0.061 | holdout not positive; holdout -0.123 R does not beat random timing (null 97.5th +0.171) |
| momentum | +0.874 | +0.912 | 32 | +0.168 | none |
| momentum | +0.849 | +0.852 | 32 | -0.361 | holdout not positive; holdout -0.347 R does not beat random timing (null 97.5th -0.136) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| va_continuation | +0.485 | +0.607 | 14 | +0.119 | holdout too small (n=14) |
| va_continuation | +0.485 | +0.607 | 13 | +0.218 | holdout too small (n=13) |
| va_continuation | +0.485 | +0.607 | 13 | +0.218 | holdout too small (n=13) |
| tod | +0.489 | +0.483 | 175 | -0.219 | holdout not positive |

## Stay-out switch and shadow ledger (top 5; gate ON when last 20 completed shadow trades average >= +0.10 R, OFF below -0.05 R)

| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |
|---|---|---|---|---|---|---|---|---|
| momentum | 121 | 74 | +0.670 | +0.525 | 49% | 59% | 21.4 | 17.2 |
| momentum | 120 | 68 | +0.666 | +0.577 | 49% | 50% | 15.7 | 15.7 |
| momentum | 117 | 74 | +0.486 | +0.653 | 43% | 45% | 20.0 | 12.5 |
| rsi_rev | 205 | 44 | +0.140 | +0.645 | 59% | 67% | 83.8 | 11.7 |
| rsi_rev | 205 | 44 | +0.140 | +0.645 | 59% | 67% | 83.8 | 11.7 |

These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns.

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
