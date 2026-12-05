# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 03:44 UTC. Generation 4550, 124051 strategies tested over 90 instruments. 
Multiple-testing note: with 124051 candidates tried, a single in-sample result needs |t| of about 4.8 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION momentum {"n": 30, "thr": 6.0, "k_atr": 2.054, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.0, "trail": 1.616} | 44 / +0.787 | 41 / +0.921 | 32 / +0.182 | 0 / +0.000 | +0.00 |
| 2 | momentum {"n": 32, "thr": 6.0, "k_atr": 1.691, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.143, "trail": 2.1} | 50 / +0.891 | 38 / +0.895 | 32 / -0.191 | 0 / +0.000 | +0.00 |
| 4 | momentum {"n": 31, "thr": 6.0, "k_atr": 2.054, "tgt": 4.0, "hold": 39, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.0, "trail": 1.695} | 41 / +0.785 | 42 / +0.957 | 32 / -0.367 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.25, "trail": 2.742} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.25, "trail": 2.742} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.208, "trail": 2.742} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 8 | tod {"hour": 21, "trend": 10, "k_atr": 0.902, "tgt": 4.0, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.696, "trail": 1.458} | 375 / +0.464 | 177 / +0.470 | 191 / -0.171 | 0 / +0.000 | +0.00 |
| 9 | tod {"hour": 21, "trend": 11, "k_atr": 0.902, "tgt": 4.0, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.696, "trail": 1.458} | 368 / +0.463 | 172 / +0.488 | 191 / -0.157 | 0 / +0.000 | +0.00 |
| 10 | tod {"hour": 21, "trend": 13, "k_atr": 0.862, "tgt": 4.0, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.795, "trail": 1.458} | 343 / +0.438 | 166 / +0.447 | 180 / -0.188 | 0 / +0.000 | +0.00 |
| 11 | va_continuation {"look": 20, "k_out": 4, "tol": 0.341, "vz": 1.788, "rmin": 1.389, "buf": 1.152, "h0": 10, "span": 4, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 1.36} | 54 / +0.369 | 20 / +0.333 | 16 / +0.069 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
