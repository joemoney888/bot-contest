# Research bot leaderboard (paper only, no orders)

Updated 2026-12-02 02:58 UTC. Generation 10650, 224870 strategies tested over 90 instruments. 
Multiple-testing note: with 224870 candidates tried, a single in-sample result needs |t| of about 5.0 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 12, "lo": 20.003, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 46 / +0.810 | 38 / +0.996 | 18 / +0.207 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 11, "lo": 18.605, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 52 / +0.584 | 42 / +0.780 | 19 / -0.693 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 11, "lo": 18.28, "k_atr": 0.875, "tgt": 0.0, "hold": 56, "fade": 0, "htf": 1, "htf_w": 3} | 44 / +0.592 | 38 / +0.577 | 18 / +0.404 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 13, "lo": 21.213, "k_atr": 0.875, "tgt": 0.0, "hold": 60, "fade": 0, "htf": 1, "htf_w": 3} | 40 / +0.573 | 34 / +1.747 | 17 / +0.402 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 14, "lo": 23.435, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 45 / +0.555 | 35 / +2.612 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 15, "lo": 24.675, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 44 / +0.539 | 33 / +2.833 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 14, "lo": 23.524, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 46 / +0.514 | 36 / +2.255 | 13 / +0.068 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 18, "lo": 27.485, "k_atr": 0.8, "tgt": 0.0, "hold": 44, "fade": 0, "htf": 1, "htf_w": 2} | 40 / +0.513 | 30 / +3.478 | 11 / +0.434 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 13, "lo": 21.752, "k_atr": 0.875, "tgt": 0.0, "hold": 53, "fade": 0, "htf": 1, "htf_w": 3} | 52 / +0.512 | 42 / +1.329 | 21 / -0.448 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 14, "lo": 22.549, "k_atr": 0.875, "tgt": 0.0, "hold": 60, "fade": 0, "htf": 1, "htf_w": 3} | 41 / +0.499 | 33 / +2.622 | 17 / +0.369 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
