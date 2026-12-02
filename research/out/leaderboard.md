# Research bot leaderboard (paper only, no orders)

Updated 2026-12-02 05:04 UTC. Generation 14530, 304050 strategies tested over 90 instruments. 
Multiple-testing note: with 304050 candidates tried, a single in-sample result needs |t| of about 5.0 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 29, "lo": 34.997, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.870 | 27 / +2.668 | 9 / -0.398 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 30, "lo": 35.434, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.870 | 25 / +2.646 | 8 / -1.347 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 12, "lo": 20.003, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 46 / +0.810 | 38 / +0.996 | 18 / +0.207 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 28, "lo": 34.621, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 43 / +0.734 | 28 / +3.255 | 10 / -0.327 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 27, "lo": 34.177, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 43 / +0.732 | 29 / +3.105 | 11 / -0.408 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 11, "lo": 18.605, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 52 / +0.584 | 42 / +0.780 | 19 / -0.693 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 11, "lo": 18.28, "k_atr": 0.875, "tgt": 0.0, "hold": 56, "fade": 0, "htf": 1, "htf_w": 3} | 44 / +0.592 | 38 / +0.577 | 18 / +0.404 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 13, "lo": 21.213, "k_atr": 0.875, "tgt": 0.0, "hold": 60, "fade": 0, "htf": 1, "htf_w": 3} | 40 / +0.573 | 34 / +1.747 | 17 / +0.402 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 25, "lo": 32.921, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.571 | 28 / +3.302 | 10 / -0.294 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 30, "lo": 36.064, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 49 / +0.567 | 34 / +2.620 | 14 / -0.724 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
