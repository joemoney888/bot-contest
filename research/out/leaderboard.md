# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 03:00 UTC. Generation 4066, 109813 strategies tested over 90 instruments. 
Multiple-testing note: with 109813 candidates tried, a single in-sample result needs |t| of about 4.8 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.148, "trail": 3.0} | 105 / +0.434 | 67 / +0.441 | 112 / +0.002 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.25, "trail": 2.742} | 64 / +0.504 | 42 / +0.529 | 97 / -0.327 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.208, "trail": 2.742} | 64 / +0.504 | 42 / +0.529 | 97 / -0.327 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.25, "trail": 2.742} | 64 / +0.504 | 42 / +0.529 | 97 / -0.327 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.25, "trail": 2.742} | 64 / +0.504 | 42 / +0.529 | 97 / -0.327 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.0, "trail": 2.742} | 64 / +0.504 | 42 / +0.529 | 97 / -0.327 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 28, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.029, "trail": 2.732} | 75 / +0.504 | 51 / +0.490 | 104 / -0.283 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 28, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.208, "trail": 2.732} | 75 / +0.504 | 51 / +0.490 | 104 / -0.283 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 28, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.029, "trail": 2.732} | 75 / +0.504 | 51 / +0.490 | 104 / -0.283 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 28, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.029, "trail": 2.732} | 75 / +0.504 | 51 / +0.490 | 104 / -0.283 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 28, "lo": 27.532, "k_atr": 0.99, "tgt": 3.99, "hold": 30, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.029, "trail": 2.732} | 75 / +0.504 | 51 / +0.490 | 104 / -0.283 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
