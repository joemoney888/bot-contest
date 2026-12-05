# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 02:18 UTC. Generation 3091, 83507 strategies tested over 90 instruments. 
Multiple-testing note: with 83507 candidates tried, a single in-sample result needs |t| of about 4.8 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.148, "trail": 3.0} | 105 / +0.434 | 67 / +0.441 | 112 / +0.002 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.987, "hold": 31, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.0, "trail": 2.735} | 62 / +0.477 | 38 / +0.543 | 95 / -0.310 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.987, "hold": 31, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.0, "trail": 2.735} | 62 / +0.477 | 38 / +0.543 | 95 / -0.310 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.987, "hold": 31, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.0, "trail": 2.735} | 62 / +0.477 | 38 / +0.543 | 95 / -0.310 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.987, "hold": 31, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.0, "trail": 2.735} | 62 / +0.477 | 38 / +0.543 | 95 / -0.310 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.987, "hold": 31, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.0, "trail": 2.735} | 62 / +0.477 | 38 / +0.543 | 95 / -0.310 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.993, "tgt": 2.493, "hold": 20, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.0, "trail": 2.828} | 66 / +0.449 | 39 / +0.461 | 83 / -0.222 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.993, "tgt": 2.493, "hold": 20, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.148, "trail": 2.828} | 66 / +0.449 | 39 / +0.461 | 83 / -0.222 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.992, "tgt": 2.493, "hold": 20, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.0, "trail": 2.813} | 66 / +0.449 | 39 / +0.461 | 83 / -0.222 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.993, "tgt": 2.493, "hold": 20, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.0, "trail": 2.735} | 66 / +0.449 | 39 / +0.461 | 83 / -0.222 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.993, "tgt": 2.493, "hold": 20, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.148, "trail": 2.828} | 66 / +0.449 | 39 / +0.461 | 83 / -0.222 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
