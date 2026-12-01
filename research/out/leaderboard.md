# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 16:47 UTC. Generation 21964, 445732 strategies tested over 90 instruments. 
Multiple-testing note: with 445732 candidates tried, a single in-sample result needs |t| of about 5.1 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 12, "lo": 13.139, "k_atr": 3.425, "tgt": 1.139, "hold": 11, "fade": 1} | 133 / +0.139 | 23 / +0.134 | 23 / +0.018 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 14, "lo": 15.221, "k_atr": 3.131, "tgt": 1.224, "hold": 11, "fade": 1} | 136 / +0.152 | 22 / +0.170 | 24 / +0.036 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 12, "lo": 13.139, "k_atr": 3.131, "tgt": 1.246, "hold": 11, "fade": 1} | 133 / +0.151 | 23 / +0.150 | 23 / +0.024 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 15, "lo": 16.373, "k_atr": 3.144, "tgt": 1.064, "hold": 11, "fade": 1} | 141 / +0.146 | 24 / +0.151 | 25 / +0.091 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 16, "lo": 17.477, "k_atr": 3.131, "tgt": 1.224, "hold": 11, "fade": 1} | 141 / +0.143 | 24 / +0.161 | 27 / +0.116 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 11, "lo": 12.116, "k_atr": 3.149, "tgt": 1.046, "hold": 10, "fade": 1} | 141 / +0.139 | 27 / +0.139 | 23 / +0.061 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 13, "lo": 14.194, "k_atr": 3.133, "tgt": 1.064, "hold": 11, "fade": 1} | 137 / +0.137 | 24 / +0.149 | 24 / +0.055 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 10, "lo": 10.57, "k_atr": 3.148, "tgt": 1.032, "hold": 11, "fade": 1} | 136 / +0.134 | 26 / +0.140 | 21 / +0.024 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 17, "lo": 17.889, "k_atr": 3.144, "tgt": 1.064, "hold": 11, "fade": 1} | 140 / +0.131 | 20 / +0.129 | 25 / +0.149 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 16, "lo": 17.649, "k_atr": 3.118, "tgt": 1.064, "hold": 11, "fade": 1} | 147 / +0.129 | 26 / +0.157 | 27 / +0.149 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 14, "lo": 15.662, "k_atr": 3.131, "tgt": 1.224, "hold": 11, "fade": 1} | 143 / +0.125 | 25 / +0.128 | 26 / +0.030 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
