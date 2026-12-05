# Ami doctor (2026-12-05 00:00 UTC)

**Verdict: FLAT: no candidate passes the audit, so Ami would stay out**

## Does any template earn before costs? (train+validation, cost gate 0.20 R, 12 random settings each)

| template | gross R/trade | net R/trade | best gross | search weight |
|---|---|---|---|---|
| momentum | +0.017 | -0.047 | +0.127 | 1.0 |
| orb | -0.005 | -0.071 | +0.164 | 1.0 |
| swing_retest | -0.024 | -0.085 | -0.002 | 0.3 |
| ema_cross | -0.028 | -0.099 | +0.114 | 1.0 |
| va_reversion | -0.039 | -0.160 | -0.033 | 0.3 |
| donchian | -0.040 | -0.079 | +0.043 | 0.3 |
| va_continuation | -0.042 | -0.081 | +0.111 | 1.0 |
| tod | -0.056 | -0.094 | +0.053 | 0.3 |
| rsi_rev | -0.066 | -0.152 | +0.041 | 0.3 |

Templates with gross edge >= 0.03 R: none. Effort moves to templates whose best settings show any gross edge; nothing is switched off for good.

## Candidate audit (top 10)

| template | train | val | holdout n | holdout | flags |
|---|---|---|---|---|---|
| (no candidates yet) | | | | | |

## What the doctor changed
- `policy.json`: template search weights above (affects where Ami searches, never what counts as evidence).
- Nothing else. Cost cap, holdout veto and forward evidence rules are fixed code and change only by a committed diff.
