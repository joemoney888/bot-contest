# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 19:56 UTC. Generation 472, 14092 strategies tested over 90 instruments. 
Multiple-testing note: with 14092 candidates tried, a single in-sample result needs |t| of about 4.4 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | rsi_rev {"n": 15, "lo": 18.004, "k_atr": 3.531, "tgt": 4.0, "hold": 22, "fade": 0} | 64 / +0.080 | 49 / +0.089 | 40 / -0.453 | 0 / +0.000 | +0.00 |
| 2 | orb {"hour": 16, "bars": 3, "k_atr": 4.0, "tgt": 1.559, "hold": 58, "fade": 1} | 924 / +0.065 | 380 / +0.067 | 355 / -0.263 | 0 / +0.000 | +0.00 |
| 3 | momentum {"n": 11, "thr": 5.962, "k_atr": 3.909, "tgt": 4.0, "hold": 29, "fade": 1} | 118 / +0.074 | 96 / +0.065 | 59 / -0.060 | 0 / +0.000 | +0.00 |
| 4 | momentum {"n": 17, "thr": 5.962, "k_atr": 3.821, "tgt": 4.0, "hold": 31, "fade": 1} | 286 / +0.063 | 191 / +0.112 | 134 / -0.226 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 16, "lo": 19.169, "k_atr": 3.526, "tgt": 4.0, "hold": 23, "fade": 0} | 69 / +0.063 | 52 / +0.067 | 44 / -0.430 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 24, "lo": 23.646, "k_atr": 3.899, "tgt": 4.0, "hold": 42, "fade": 0} | 42 / +0.059 | 31 / +0.057 | 42 / -0.341 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 18, "lo": 21.588, "k_atr": 3.531, "tgt": 3.638, "hold": 22, "fade": 0} | 86 / +0.055 | 68 / +0.080 | 62 / -0.473 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 14, "lo": 18.277, "k_atr": 3.191, "tgt": 4.0, "hold": 22, "fade": 0} | 110 / +0.042 | 66 / +0.100 | 57 / -0.240 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 15, "lo": 19.358, "k_atr": 3.191, "tgt": 4.0, "hold": 22, "fade": 0} | 109 / +0.046 | 73 / +0.040 | 66 / -0.291 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 23, "lo": 23.147, "k_atr": 3.531, "tgt": 4.0, "hold": 42, "fade": 0} | 46 / +0.037 | 33 / +0.072 | 45 / -0.282 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
