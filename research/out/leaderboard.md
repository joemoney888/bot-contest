# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 17:50 UTC. Generation 24060, 502265 strategies tested over 90 instruments. 
Multiple-testing note: with 502265 candidates tried, a single in-sample result needs |t| of about 5.1 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 14, "lo": 15.24, "k_atr": 3.131, "tgt": 1.224, "hold": 11, "fade": 1} | 137 / +0.157 | 22 / +0.170 | 24 / +0.036 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 14, "lo": 15.24, "k_atr": 3.131, "tgt": 1.225, "hold": 11, "fade": 1} | 137 / +0.157 | 22 / +0.170 | 24 / +0.036 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 16, "lo": 17.433, "k_atr": 3.131, "tgt": 1.225, "hold": 11, "fade": 1} | 140 / +0.153 | 24 / +0.161 | 27 / +0.117 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 12, "lo": 13.132, "k_atr": 3.131, "tgt": 1.246, "hold": 11, "fade": 1} | 133 / +0.151 | 23 / +0.151 | 23 / +0.024 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 15, "lo": 16.373, "k_atr": 3.144, "tgt": 1.064, "hold": 11, "fade": 1} | 141 / +0.146 | 24 / +0.151 | 25 / +0.091 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 11, "lo": 12.116, "k_atr": 3.149, "tgt": 1.046, "hold": 10, "fade": 1} | 141 / +0.139 | 27 / +0.139 | 23 / +0.061 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 13, "lo": 14.194, "k_atr": 3.118, "tgt": 1.07, "hold": 11, "fade": 1} | 137 / +0.138 | 24 / +0.150 | 24 / +0.056 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 10, "lo": 10.57, "k_atr": 3.152, "tgt": 1.032, "hold": 11, "fade": 1} | 136 / +0.134 | 26 / +0.140 | 21 / +0.024 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 16, "lo": 17.649, "k_atr": 3.118, "tgt": 1.07, "hold": 11, "fade": 1} | 147 / +0.130 | 26 / +0.141 | 27 / +0.150 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 17, "lo": 17.889, "k_atr": 3.144, "tgt": 1.064, "hold": 11, "fade": 1} | 140 / +0.131 | 20 / +0.129 | 25 / +0.149 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 14, "lo": 15.662, "k_atr": 3.131, "tgt": 1.246, "hold": 12, "fade": 1} | 142 / +0.129 | 25 / +0.128 | 26 / +0.067 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
