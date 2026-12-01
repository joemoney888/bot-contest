# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 15:02 UTC. Generation 18280, 343511 strategies tested over 90 instruments. 
Multiple-testing note: with 343511 candidates tried, a single in-sample result needs |t| of about 5.0 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 12, "lo": 13.139, "k_atr": 3.425, "tgt": 1.139, "hold": 11, "fade": 1} | 133 / +0.139 | 23 / +0.134 | 23 / +0.018 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 14, "lo": 15.288, "k_atr": 3.29, "tgt": 0.958, "hold": 11, "fade": 1} | 142 / +0.128 | 23 / +0.126 | 25 / +0.046 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 13, "lo": 14.215, "k_atr": 3.414, "tgt": 0.939, "hold": 11, "fade": 1} | 138 / +0.125 | 24 / +0.125 | 24 / +0.046 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 15, "lo": 16.08, "k_atr": 4.0, "tgt": 0.958, "hold": 11, "fade": 1} | 134 / +0.115 | 22 / +0.118 | 23 / +0.010 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 14, "lo": 15.766, "k_atr": 3.425, "tgt": 1.139, "hold": 11, "fade": 1} | 144 / +0.110 | 27 / +0.110 | 27 / +0.021 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 11, "lo": 12.214, "k_atr": 3.069, "tgt": 1.131, "hold": 11, "fade": 1} | 140 / +0.110 | 29 / +0.117 | 24 / +0.090 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 16, "lo": 17.164, "k_atr": 3.833, "tgt": 0.836, "hold": 11, "fade": 1} | 141 / +0.112 | 25 / +0.108 | 23 / +0.053 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 13, "lo": 14.577, "k_atr": 3.29, "tgt": 0.958, "hold": 11, "fade": 1} | 144 / +0.107 | 25 / +0.125 | 28 / +0.048 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 15, "lo": 16.759, "k_atr": 3.425, "tgt": 1.139, "hold": 11, "fade": 1} | 143 / +0.119 | 26 / +0.106 | 27 / +0.062 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 19, "lo": 19.439, "k_atr": 3.833, "tgt": 0.836, "hold": 11, "fade": 1} | 141 / +0.108 | 21 / +0.106 | 28 / +0.074 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
