# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 04:06 UTC. Generation 5037, 137168 strategies tested over 90 instruments. 
Multiple-testing note: with 137168 candidates tried, a single in-sample result needs |t| of about 4.9 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION momentum {"n": 30, "thr": 6.0, "k_atr": 2.054, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.0, "trail": 1.616} | 44 / +0.787 | 41 / +0.921 | 32 / +0.182 | 0 / +0.000 | +0.00 |
| 2 | momentum {"n": 32, "thr": 6.0, "k_atr": 1.687, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.143, "trail": 2.098} | 50 / +0.893 | 38 / +0.895 | 32 / -0.189 | 0 / +0.000 | +0.00 |
| 3 | momentum {"n": 30, "thr": 6.0, "k_atr": 1.964, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.934} | 44 / +0.802 | 41 / +0.844 | 32 / +0.160 | 0 / +0.000 | +0.00 |
| 4 | momentum {"n": 31, "thr": 6.0, "k_atr": 1.964, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 0.171, "trail": 1.695} | 41 / +0.793 | 42 / +0.808 | 32 / -0.302 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 29, "lo": 27.532, "k_atr": 0.99, "tgt": 3.993, "hold": 30, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.25, "trail": 2.741} | 64 / +0.505 | 42 / +0.529 | 97 / -0.326 | 0 / +0.000 | +0.00 |
| 8 | tod {"hour": 21, "trend": 10, "k_atr": 0.902, "tgt": 4.0, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.696, "trail": 1.446} | 375 / +0.466 | 177 / +0.468 | 191 / -0.169 | 0 / +0.000 | +0.00 |
| 9 | tod {"hour": 21, "trend": 11, "k_atr": 0.902, "tgt": 4.0, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.696, "trail": 1.446} | 368 / +0.466 | 172 / +0.486 | 191 / -0.155 | 0 / +0.000 | +0.00 |
| 10 | tod {"hour": 21, "trend": 12, "k_atr": 0.902, "tgt": 3.051, "hold": 8, "fade": 1, "htf": 1, "htf_w": 4, "be_at": 0.696, "trail": 1.446} | 358 / +0.452 | 172 / +0.453 | 187 / -0.176 | 0 / +0.000 | +0.00 |
| 11 | ema_cross {"fast": 40, "slow": 106, "k_atr": 1.755, "tgt": 4.0, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2, "be_at": 1.823, "trail": 0.27} | 109 / +0.447 | 38 / +0.426 | 32 / +0.450 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
