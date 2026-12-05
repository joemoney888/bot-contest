# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 00:12 UTC. Generation 274, 8909 strategies tested over 90 instruments. 
Multiple-testing note: with 8909 candidates tried, a single in-sample result needs |t| of about 4.3 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.148, "trail": 3.0} | 105 / +0.434 | 67 / +0.441 | 112 / +0.002 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.975, "hold": 31, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.0, "trail": 2.757} | 62 / +0.473 | 38 / +0.538 | 95 / -0.313 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.975, "hold": 31, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.148, "trail": 2.807} | 62 / +0.471 | 38 / +0.532 | 95 / -0.278 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.975, "hold": 31, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.0, "trail": 2.807} | 62 / +0.471 | 38 / +0.532 | 95 / -0.278 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.929, "hold": 31, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.0, "trail": 2.767} | 62 / +0.461 | 38 / +0.527 | 95 / -0.320 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.929, "hold": 31, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.148, "trail": 2.807} | 62 / +0.460 | 38 / +0.523 | 95 / -0.285 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.148, "trail": 2.828} | 105 / +0.441 | 67 / +0.442 | 112 / -0.023 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.148, "trail": 2.828} | 105 / +0.441 | 67 / +0.442 | 112 / -0.023 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.148, "trail": 3.0} | 105 / +0.434 | 67 / +0.441 | 112 / +0.002 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.148, "trail": 3.0} | 105 / +0.434 | 67 / +0.441 | 112 / +0.002 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
