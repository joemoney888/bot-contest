# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 21:00 UTC. Generation 462, 13276 strategies tested over 90 instruments. 
Multiple-testing note: with 13276 candidates tried, a single in-sample result needs |t| of about 4.4 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 15, "lo": 25.534, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 60 / +0.379 | 43 / +0.456 | 16 / -0.846 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 15, "lo": 25.49, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 60 / +0.379 | 43 / +0.998 | 16 / -0.846 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 13, "lo": 22.142, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 47 / +0.361 | 32 / +1.021 | 15 / -0.357 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 14, "lo": 23.673, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 48 / +0.322 | 31 / +1.462 | 14 / +0.088 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 12, "lo": 22.781, "k_atr": 1.376, "tgt": 0.0, "hold": 45, "fade": 0, "htf": 1, "htf_w": 2} | 84 / +0.408 | 56 / +0.297 | 27 / -0.251 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 13, "lo": 24.753, "k_atr": 1.376, "tgt": 0.0, "hold": 42, "fade": 0, "htf": 1, "htf_w": 2} | 96 / +0.330 | 62 / +0.268 | 28 / -0.108 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 13, "lo": 24.166, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 79 / +0.249 | 56 / +0.546 | 25 / -0.143 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 12, "lo": 21.041, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 52 / +0.244 | 37 / +0.708 | 18 / -0.057 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 12, "lo": 22.142, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 70 / +0.228 | 48 / +0.479 | 22 / -0.227 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 13, "lo": 22.781, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 54 / +0.207 | 40 / +0.812 | 17 / -0.475 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
