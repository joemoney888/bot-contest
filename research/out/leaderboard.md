# Research bot leaderboard (paper only, no orders)

Updated 2026-12-05 00:33 UTC. Generation 802, 23717 strategies tested over 90 instruments. 
Multiple-testing note: with 23717 candidates tried, a single in-sample result needs |t| of about 4.5 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.993, "tgt": 3.929, "hold": 44, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.148, "trail": 3.0} | 105 / +0.434 | 67 / +0.441 | 112 / +0.002 | 0 / +0.000 | +0.00 |
| 2 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.983, "hold": 31, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.28, "trail": 2.74} | 62 / +0.476 | 38 / +0.542 | 95 / -0.311 | 0 / +0.000 | +0.00 |
| 3 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.983, "hold": 31, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.0, "trail": 2.74} | 62 / +0.476 | 38 / +0.541 | 95 / -0.311 | 0 / +0.000 | +0.00 |
| 4 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.983, "hold": 31, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.0, "trail": 2.74} | 62 / +0.476 | 38 / +0.541 | 95 / -0.311 | 0 / +0.000 | +0.00 |
| 5 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.992, "tgt": 3.981, "hold": 31, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.0, "trail": 2.74} | 62 / +0.475 | 38 / +0.541 | 95 / -0.311 | 0 / +0.000 | +0.00 |
| 6 | rsi_rev {"n": 30, "lo": 27.823, "k_atr": 0.993, "tgt": 3.981, "hold": 31, "fade": 0, "htf": 0, "htf_w": 6, "be_at": 0.0, "trail": 2.74} | 62 / +0.475 | 38 / +0.541 | 95 / -0.311 | 0 / +0.000 | +0.00 |
| 7 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.993, "tgt": 2.491, "hold": 20, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.0, "trail": 2.828} | 66 / +0.448 | 39 / +0.460 | 83 / -0.223 | 0 / +0.000 | +0.00 |
| 8 | rsi_rev {"n": 24, "lo": 25.056, "k_atr": 0.993, "tgt": 2.491, "hold": 20, "fade": 0, "htf": 0, "htf_w": 4, "be_at": 0.0, "trail": 2.828} | 66 / +0.448 | 39 / +0.460 | 83 / -0.223 | 0 / +0.000 | +0.00 |
| 9 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.992, "tgt": 3.935, "hold": 44, "fade": 0, "htf": 0, "htf_w": 2, "be_at": 0.208, "trail": 2.822} | 105 / +0.443 | 67 / +0.445 | 112 / -0.022 | 0 / +0.000 | +0.00 |
| 10 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.992, "tgt": 3.935, "hold": 44, "fade": 0, "htf": 0, "htf_w": 3, "be_at": 0.208, "trail": 2.828} | 105 / +0.443 | 67 / +0.444 | 112 / -0.022 | 0 / +0.000 | +0.00 |
| 11 | rsi_rev {"n": 21, "lo": 25.056, "k_atr": 0.992, "tgt": 3.935, "hold": 44, "fade": 0, "htf": 0, "htf_w": 5, "be_at": 0.208, "trail": 2.828} | 105 / +0.443 | 67 / +0.444 | 112 / -0.022 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
