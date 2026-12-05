# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 05:36 UTC. Generation 6206, 168871 strategies tested over 90 instruments. 
Multiple-testing note: with 168871 candidates tried, a single in-sample result needs |t| of about 4.9 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION momentum {"n": 30, "thr": 6.0, "k_atr": 1.964, "tgt": 4.0, "hold": 59, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.89} | 45 / +0.871 | 41 / +0.849 | 32 / +0.168 | 0 / +0.000 | +0.00 |
| 2 | momentum {"n": 32, "thr": 6.0, "k_atr": 1.684, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.143, "trail": 2.098} | 50 / +0.894 | 38 / +0.896 | 32 / -0.189 | 0 / +0.000 | +0.00 |
| 4 | momentum {"n": 31, "thr": 6.0, "k_atr": 1.964, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.752} | 41 / +0.793 | 42 / +0.804 | 32 / -0.311 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 8 | tod {"hour": 21, "trend": 12, "k_atr": 0.8, "tgt": 3.758, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.893, "trail": 1.465} | 319 / +0.477 | 161 / +0.477 | 172 / -0.232 | 0 / +0.000 | +0.00 |
| 9 | tod {"hour": 21, "trend": 11, "k_atr": 0.8, "tgt": 3.65, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.893, "trail": 1.566} | 329 / +0.490 | 161 / +0.473 | 175 / -0.224 | 0 / +0.000 | +0.00 |
| 10 | tod {"hour": 21, "trend": 10, "k_atr": 0.902, "tgt": 4.0, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.689, "trail": 1.446} | 375 / +0.469 | 177 / +0.468 | 191 / -0.169 | 0 / +0.000 | +0.00 |
| 11 | va_continuation {"look": 19, "k_out": 4, "tol": 0.264, "vz": 1.859, "rmin": 1.338, "buf": 1.187, "h0": 10, "span": 4, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 46 / +0.436 | 20 / +0.702 | 13 / +0.215 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
