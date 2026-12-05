# Ami doctor (2026-12-05 03:08 UTC)

**Verdict: FLAT: no candidate passes the audit, so Ami would stay out**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.017 | -0.047 | +0.127 | 1.0 |
| orb | -0.005 | -0.070 | +0.164 | 1.0 |
| swing_retest | -0.024 | -0.086 | -0.002 | 0.3 |
| ema_cross | -0.028 | -0.099 | +0.114 | 1.0 |
| donchian | -0.040 | -0.079 | +0.043 | 0.3 |
| va_continuation | -0.042 | -0.081 | +0.111 | 1.0 |
| va_reversion | -0.042 | -0.160 | -0.033 | 0.3 |
| tod | -0.055 | -0.094 | +0.053 | 0.3 |
| rsi_rev | -0.065 | -0.152 | +0.044 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| rsi_rev | +0.504 | +0.529 | 97 | -0.327 | holdout not positive; holdout -0.327 R does not beat random timing (null 97.5th -0.361) |
| rsi_rev | +0.504 | +0.529 | 97 | -0.327 | holdout not positive; holdout -0.327 R does not beat random timing (null 97.5th -0.361) |
| rsi_rev | +0.504 | +0.529 | 97 | -0.327 | holdout not positive; holdout -0.327 R does not beat random timing (null 97.5th -0.361) |
| rsi_rev | +0.504 | +0.529 | 97 | -0.327 | holdout not positive; holdout -0.327 R does not beat random timing (null 97.5th -0.361) |
| rsi_rev | +0.504 | +0.529 | 97 | -0.327 | holdout not positive; holdout -0.327 R does not beat random timing (null 97.5th -0.361) |
| rsi_rev | +0.504 | +0.490 | 104 | -0.283 | holdout not positive |
| rsi_rev | +0.504 | +0.490 | 104 | -0.283 | holdout not positive |
| rsi_rev | +0.504 | +0.490 | 104 | -0.283 | holdout not positive |
| rsi_rev | +0.504 | +0.490 | 104 | -0.283 | holdout not positive |
| rsi_rev | +0.504 | +0.490 | 104 | -0.283 | holdout not positive |

## Stay-out switch and shadow ledger (top 5; gate ON when last 20 completed shadow trades average >= +0.10 R, OFF below -0.05 R)

| template | shadow trades | ON % of time | mean R ungated | mean R gated | days >= 0R ungated | days >= 0R gated | max DD ungated | max DD gated |
|---|---|---|---|---|---|---|---|---|
| rsi_rev | 203 | 43 | +0.112 | +0.592 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.112 | +0.592 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.112 | +0.592 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.112 | +0.592 | 58% | 65% | 83.8 | 11.7 |
| rsi_rev | 203 | 43 | +0.112 | +0.592 | 58% | 65% | 83.8 | 11.7 |

These columns cover the whole window, including the data each candidate was selected on, so a good gated number here is NOT evidence. Evidence is only the holdout and forward columns.

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
