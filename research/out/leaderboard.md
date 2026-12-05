# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 17:49 UTC. Generation 18425, 493368 strategies tested over 90 instruments. 
Multiple-testing note: with 493368 candidates tried, a single in-sample result needs |t| of about 5.1 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION momentum {"n": 30, "thr": 6.0, "k_atr": 1.969, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.89} | 45 / +0.873 | 41 / +0.912 | 32 / +0.167 | 0 / +0.000 | +0.00 |
| 2 | momentum {"n": 32, "thr": 6.0, "k_atr": 1.683, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.143, "trail": 2.098} | 50 / +0.894 | 38 / +0.896 | 32 / -0.188 | 0 / +0.000 | +0.00 |
| 3 | momentum {"n": 30, "thr": 6.0, "k_atr": 1.968, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.888} | 45 / +0.874 | 41 / +0.912 | 32 / +0.168 | 0 / +0.000 | +0.00 |
| 4 | momentum {"n": 31, "thr": 6.0, "k_atr": 1.964, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.751} | 41 / +0.794 | 42 / +0.804 | 32 / -0.311 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 8 | va_continuation {"look": 18, "k_out": 4, "tol": 0.31, "vz": 1.827, "rmin": 1.372, "buf": 1.175, "h0": 10, "span": 4, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 44 / +0.484 | 21 / +0.613 | 13 / +0.218 | 0 / +0.000 | +0.00 |
| 9 | va_continuation {"look": 18, "k_out": 4, "tol": 0.31, "vz": 1.827, "rmin": 1.372, "buf": 1.175, "h0": 9, "span": 5, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 44 / +0.484 | 21 / +0.613 | 14 / +0.118 | 0 / +0.000 | +0.00 |
| 10 | va_continuation {"look": 18, "k_out": 4, "tol": 0.31, "vz": 1.827, "rmin": 1.372, "buf": 1.175, "h0": 11, "span": 3, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 44 / +0.484 | 21 / +0.613 | 13 / +0.218 | 0 / +0.000 | +0.00 |
| 11 | tod {"hour": 21, "trend": 11, "k_atr": 0.8, "tgt": 3.685, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.893, "trail": 1.503} | 329 / +0.489 | 161 / +0.483 | 175 / -0.219 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
