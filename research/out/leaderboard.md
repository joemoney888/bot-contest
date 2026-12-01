# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 13:16 UTC. Generation 11653, 214393 strategies tested over 90 instruments. 
Multiple-testing note: with 214393 candidates tried, a single in-sample result needs |t| of about 5.0 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 4.0, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 131 / -0.264 | 1 / -0.500 | -0.50 |
| 3 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.997, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 4 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.737, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 5 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.944, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.069 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 6 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.739, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 7 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.713, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 8 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.998, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 9 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.986, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 10 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.742, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |
| 11 | momentum {"n": 17, "thr": 5.967, "k_atr": 3.645, "tgt": 3.697, "hold": 21, "fade": 1} | 360 / +0.069 | 206 / +0.070 | 132 / -0.266 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
