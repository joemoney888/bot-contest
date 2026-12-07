# Ami doctor (2026-12-07 19:03 UTC)

**Verdict: TRADE-WORTHY CANDIDATE EXISTS (still needs 30+ forward trades)**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.021 | -0.043 | +0.107 | 1.0 |
| orb | +0.009 | -0.055 | +0.160 | 1.0 |
| va_continuation | -0.022 | -0.089 | +0.145 | 1.0 |
| swing_retest | -0.025 | -0.086 | +0.006 | 0.3 |
| donchian | -0.029 | -0.068 | +0.013 | 0.3 |
| ema_cross | -0.029 | -0.097 | +0.098 | 1.0 |
| tod | -0.047 | -0.086 | +0.054 | 0.3 |
| rsi_rev | -0.049 | -0.134 | +0.070 | 1.0 |
| va_reversion | -0.062 | -0.205 | -0.036 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| momentum | +0.947 | +0.955 | 34 | -0.241 | holdout not positive; holdout -0.241 R does not beat random timing (null 97.5th +0.164) |
| momentum | +0.874 | +0.912 | 32 | +0.168 | none |
| momentum | +0.849 | +0.852 | 32 | -0.361 | holdout not positive; holdout -0.340 R does not beat random timing (null 97.5th -0.115) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.174 R does not beat random timing (null 97.5th -0.148) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive; holdout -0.174 R does not beat random timing (null 97.5th -0.148) |
| rsi_rev | +0.505 | +0.529 | 97 | -0.326 | holdout not positive |
| va_continuation | +0.485 | +0.607 | 14 | +0.119 | holdout too small (n=14) |
| va_continuation | +0.485 | +0.607 | 13 | +0.218 | holdout too small (n=13) |
| va_continuation | +0.485 | +0.607 | 13 | +0.218 | holdout too small (n=13) |
| tod | +0.489 | +0.483 | 175 | -0.219 | holdout not positive |

## Stay-out switch and shadow ledger (top 5; gate ON when last 20 completed shadow trades average >= +0.10 R, OFF below -0.05 R)

| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |
|---|---|---|---|---|---|---|---|---|
| momentum | 127 | 75 | +0.631 | +0.524 | 54% | 54% | 20.2 | 15.0 |
| momentum | 118 | 69 | +0.696 | +0.577 | 52% | 50% | 15.7 | 15.7 |
| momentum | 115 | 75 | +0.513 | +0.653 | 45% | 45% | 17.8 | 12.5 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.113 | +0.593 | 58% | 65% | 83.8 | 11.7 |

These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns.

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
