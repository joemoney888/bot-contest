# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 21:42 UTC. Generation 1790, 42598 strategies tested over 90 instruments. 
Multiple-testing note: with 42598 candidates tried, a single in-sample result needs |t| of about 4.6 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 12, "lo": 20.033, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 47 / +0.769 | 38 / +0.996 | 18 / +0.207 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 11, "lo": 18.28, "k_atr": 0.875, "tgt": 0.0, "hold": 56, "fade": 0, "htf": 1, "htf_w": 3} | 44 / +0.592 | 38 / +0.577 | 18 / +0.404 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 14, "lo": 23.435, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 45 / +0.555 | 35 / +2.612 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 11, "lo": 18.836, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 53 / +0.524 | 46 / +0.614 | 22 / -0.896 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 14, "lo": 23.524, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 46 / +0.514 | 36 / +2.255 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 15, "lo": 24.721, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 45 / +0.504 | 33 / +2.833 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 13, "lo": 21.808, "k_atr": 1.357, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 43 / +0.490 | 30 / +1.229 | 12 / +0.213 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 10, "lo": 17.485, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 56 / +0.467 | 32 / +0.547 | 18 / -0.354 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 12, "lo": 20.033, "k_atr": 1.353, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 42 / +0.464 | 25 / +1.074 | 10 / +0.387 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 11, "lo": 19.162, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 51 / +0.457 | 34 / +0.473 | 17 / +0.018 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
