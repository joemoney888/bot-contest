# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 15:44 UTC. Generation 19756, 385902 strategies tested over 90 instruments. 
Multiple-testing note: with 385902 candidates tried, a single in-sample result needs |t| of about 5.1 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 12, "lo": 13.139, "k_atr": 3.425, "tgt": 1.139, "hold": 11, "fade": 1} | 133 / +0.139 | 23 / +0.134 | 23 / +0.018 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 14, "lo": 15.228, "k_atr": 3.131, "tgt": 1.246, "hold": 11, "fade": 1} | 135 / +0.151 | 22 / +0.174 | 24 / +0.039 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 12, "lo": 13.139, "k_atr": 3.131, "tgt": 1.246, "hold": 11, "fade": 1} | 133 / +0.151 | 23 / +0.150 | 23 / +0.024 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 16, "lo": 17.477, "k_atr": 3.132, "tgt": 1.222, "hold": 11, "fade": 1} | 141 / +0.143 | 24 / +0.161 | 27 / +0.116 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 13, "lo": 14.194, "k_atr": 3.131, "tgt": 1.064, "hold": 11, "fade": 1} | 137 / +0.137 | 24 / +0.149 | 24 / +0.055 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 11, "lo": 12.116, "k_atr": 3.131, "tgt": 1.013, "hold": 10, "fade": 1} | 141 / +0.135 | 27 / +0.130 | 24 / +0.068 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 16, "lo": 17.649, "k_atr": 3.133, "tgt": 1.057, "hold": 11, "fade": 1} | 147 / +0.128 | 26 / +0.155 | 27 / +0.148 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 10, "lo": 10.56, "k_atr": 3.403, "tgt": 1.119, "hold": 11, "fade": 1} | 135 / +0.128 | 26 / +0.126 | 21 / -0.012 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 13, "lo": 14.574, "k_atr": 3.131, "tgt": 1.246, "hold": 12, "fade": 1} | 139 / +0.125 | 25 / +0.124 | 26 / +0.040 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 14, "lo": 15.671, "k_atr": 3.131, "tgt": 1.222, "hold": 11, "fade": 1} | 143 / +0.125 | 26 / +0.123 | 26 / +0.030 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 15, "lo": 16.586, "k_atr": 3.155, "tgt": 1.057, "hold": 11, "fade": 1} | 146 / +0.123 | 25 / +0.138 | 25 / +0.060 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
