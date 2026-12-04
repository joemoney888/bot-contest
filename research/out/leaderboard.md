# Research bot leaderboard (paper only, no orders)

Updated 2026-12-04 16:08 UTC. Generation 115984, 2334968 strategies tested over 90 instruments. 
Multiple-testing note: with 2334968 candidates tried, a single in-sample result needs |t| of about 5.4 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 25, "lo": 32.623, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.926 | 22 / +4.358 | 9 / -0.192 | 1 / -2.114 | -2.11 |
| 3 | rsi_rev {"n": 22, "lo": 30.73, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.896 | 24 / +4.023 | 10 / -0.362 | 1 / -2.114 | -2.11 |
| 4 | rsi_rev {"n": 23, "lo": 31.435, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.896 | 24 / +3.967 | 10 / -0.292 | 1 / -2.114 | -2.11 |
| 5 | rsi_rev {"n": 29, "lo": 34.997, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.870 | 27 / +2.668 | 9 / -0.398 | 1 / -2.114 | -2.11 |
| 6 | rsi_rev {"n": 30, "lo": 35.434, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.870 | 25 / +2.646 | 8 / -1.347 | 1 / -2.114 | -2.11 |
| 7 | rsi_rev {"n": 12, "lo": 20.003, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 46 / +0.810 | 38 / +0.996 | 18 / +0.207 | 1 / +0.140 | +0.14 |
| 8 | rsi_rev {"n": 28, "lo": 34.577, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 42 / +0.777 | 28 / +3.255 | 10 / -0.327 | 1 / -2.114 | -2.11 |
| 9 | rsi_rev {"n": 30, "lo": 35.504, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 42 / +0.777 | 25 / +2.646 | 8 / -1.347 | 1 / -2.114 | -2.11 |
| 10 | rsi_rev {"n": 27, "lo": 34.177, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 43 / +0.732 | 29 / +3.105 | 11 / -0.408 | 1 / -2.114 | -2.11 |
| 11 | rsi_rev {"n": 26, "lo": 33.703, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 45 / +0.627 | 29 / +2.655 | 10 / -0.294 | 1 / -2.114 | -2.11 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
