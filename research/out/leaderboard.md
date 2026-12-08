# Research bot leaderboard (paper only, no orders)

Updated 2026-12-08 11:57 UTC. Generation 80944, 2165468 strategies tested over 90 instruments. 
Multiple-testing note: with 2165468 candidates tried, a single in-sample result needs |t| of about 5.4 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION momentum {"n": 30, "thr": 6.0, "k_atr": 1.969, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.89} | 45 / +0.873 | 41 / +0.912 | 32 / +0.167 | 1 / +0.052 | +0.05 |
| 2 | momentum {"n": 32, "thr": 6.0, "k_atr": 1.511, "tgt": 3.957, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.143, "trail": 2.337} | 48 / +0.970 | 39 / +0.991 | 32 / -0.093 | 0 / +0.000 | +0.00 |
| 3 | momentum {"n": 30, "thr": 6.0, "k_atr": 1.968, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.887} | 45 / +0.874 | 41 / +0.912 | 32 / +0.168 | 1 / +0.052 | +0.05 |
| 4 | momentum {"n": 31, "thr": 6.0, "k_atr": 1.968, "tgt": 4.0, "hold": 41, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.0, "trail": 1.749} | 41 / +0.849 | 42 / +0.852 | 32 / -0.361 | 1 / +0.111 | +0.11 |
| 5 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 8 | va_continuation {"look": 18, "k_out": 4, "tol": 0.31, "vz": 1.827, "rmin": 1.372, "buf": 1.173, "h0": 9, "span": 5, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 44 / +0.485 | 20 / +0.607 | 14 / +0.119 | 0 / +0.000 | +0.00 |
| 9 | va_continuation {"look": 18, "k_out": 4, "tol": 0.31, "vz": 1.827, "rmin": 1.372, "buf": 1.173, "h0": 10, "span": 4, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 44 / +0.485 | 20 / +0.607 | 13 / +0.218 | 0 / +0.000 | +0.00 |
| 10 | va_continuation {"look": 18, "k_out": 4, "tol": 0.31, "vz": 1.827, "rmin": 1.372, "buf": 1.173, "h0": 11, "span": 3, "k_atr": 2.262, "tgt": 0.0, "hold": 22, "fade": 0, "htf": 1, "htf_w": 4, "be_at": 0.7, "trail": 0.481} | 44 / +0.485 | 20 / +0.607 | 13 / +0.218 | 0 / +0.000 | +0.00 |
| 11 | tod {"hour": 21, "trend": 11, "k_atr": 0.8, "tgt": 3.685, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.893, "trail": 1.503} | 329 / +0.489 | 161 / +0.483 | 175 / -0.219 | 29 / -0.671 | -19.45 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
