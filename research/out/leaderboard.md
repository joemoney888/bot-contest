# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 21:21 UTC. Generation 1191, 30252 strategies tested over 90 instruments. 
Multiple-testing note: with 30252 candidates tried, a single in-sample result needs |t| of about 4.5 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 12, "lo": 20.122, "k_atr": 0.875, "tgt": 0.0, "hold": 57, "fade": 0, "htf": 1, "htf_w": 3} | 47 / +0.737 | 40 / +1.045 | 19 / +0.349 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 14, "lo": 23.399, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 44 / +0.495 | 34 / +2.715 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 10, "lo": 17.485, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 56 / +0.467 | 32 / +0.547 | 18 / -0.354 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 13, "lo": 22.142, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 48 / +0.462 | 34 / +1.844 | 15 / -0.672 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 12, "lo": 20.033, "k_atr": 1.357, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 42 / +0.460 | 25 / +1.068 | 10 / +0.384 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 11, "lo": 19.162, "k_atr": 1.376, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 51 / +0.457 | 34 / +0.473 | 17 / +0.018 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 10, "lo": 17.485, "k_atr": 0.875, "tgt": 0.0, "hold": 54, "fade": 0, "htf": 1, "htf_w": 3} | 62 / +0.448 | 50 / +0.445 | 26 / -1.298 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 11, "lo": 18.28, "k_atr": 0.8, "tgt": 0.0, "hold": 45, "fade": 0, "htf": 1, "htf_w": 3} | 45 / +0.437 | 38 / +0.468 | 18 / -0.028 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 13, "lo": 21.808, "k_atr": 0.875, "tgt": 0.0, "hold": 45, "fade": 0, "htf": 1, "htf_w": 3} | 55 / +0.437 | 44 / +1.136 | 21 / -0.857 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 13, "lo": 21.369, "k_atr": 0.875, "tgt": 0.0, "hold": 57, "fade": 0, "htf": 1, "htf_w": 3} | 44 / +0.434 | 35 / +1.723 | 20 / +0.171 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
