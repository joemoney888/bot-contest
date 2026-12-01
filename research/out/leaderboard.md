# Research bot leaderboard (paper only, no orders)

Updated 2026-12-01 20:38 UTC. Generation 806, 19970 strategies tested over 90 instruments. 
Multiple-testing note: with 19970 candidates tried, a single in-sample result needs |t| of about 4.5 before it means anything; only the forward columns are clean evidence.

| # | Strategy | Train n/mean R | Val n/mean R | Holdout n/mean R | Forward n/mean R | Forward total R |
|--|--|--|--|--|--|--|
| 1 | CHAMPION ema_cross {"fast": 40, "slow": 110, "k_atr": 3.592, "tgt": 1.957, "hold": 48, "fade": 1, "htf": 1, "htf_w": 2} | 159 / +0.165 | 68 / +0.167 | 42 / +0.026 | 0 / +0.000 | +0.00 |
| 2 | ema_cross {"fast": 38, "slow": 114, "k_atr": 3.592, "tgt": 1.767, "hold": 60, "fade": 1, "htf": 1, "htf_w": 2} | 156 / +0.168 | 68 / +0.188 | 48 / -0.164 | 0 / +0.000 | +0.00 |
| 3 | ema_cross {"fast": 39, "slow": 110, "k_atr": 3.585, "tgt": 1.772, "hold": 54, "fade": 1, "htf": 1, "htf_w": 2} | 159 / +0.165 | 70 / +0.172 | 44 / -0.019 | 0 / +0.000 | +0.00 |
| 5 | ema_cross {"fast": 38, "slow": 113, "k_atr": 3.592, "tgt": 1.767, "hold": 59, "fade": 1, "htf": 1, "htf_w": 2} | 157 / +0.164 | 70 / +0.186 | 48 / -0.158 | 0 / +0.000 | +0.00 |
| 6 | ema_cross {"fast": 40, "slow": 109, "k_atr": 3.565, "tgt": 1.964, "hold": 51, "fade": 1, "htf": 1, "htf_w": 2} | 156 / +0.163 | 70 / +0.175 | 44 / -0.031 | 0 / +0.000 | +0.00 |
| 7 | ema_cross {"fast": 40, "slow": 108, "k_atr": 3.565, "tgt": 1.964, "hold": 51, "fade": 1, "htf": 1, "htf_w": 2} | 161 / +0.162 | 70 / +0.195 | 43 / -0.028 | 0 / +0.000 | +0.00 |
| 8 | ema_cross {"fast": 39, "slow": 107, "k_atr": 3.585, "tgt": 1.772, "hold": 54, "fade": 1, "htf": 1, "htf_w": 2} | 165 / +0.161 | 72 / +0.162 | 42 / -0.078 | 0 / +0.000 | +0.00 |
| 9 | ema_cross {"fast": 40, "slow": 106, "k_atr": 3.57, "tgt": 1.964, "hold": 48, "fade": 1, "htf": 1, "htf_w": 2} | 163 / +0.160 | 72 / +0.160 | 43 / -0.059 | 0 / +0.000 | +0.00 |
| 10 | ema_cross {"fast": 39, "slow": 109, "k_atr": 3.592, "tgt": 1.754, "hold": 54, "fade": 1, "htf": 1, "htf_w": 2} | 163 / +0.161 | 72 / +0.159 | 43 / -0.024 | 0 / +0.000 | +0.00 |
| 11 | ema_cross {"fast": 39, "slow": 108, "k_atr": 3.592, "tgt": 1.754, "hold": 56, "fade": 1, "htf": 1, "htf_w": 2} | 164 / +0.159 | 71 / +0.165 | 41 / -0.086 | 0 / +0.000 | +0.00 |

Costs: each round trip pays the instrument's spread x1.5; swap ignored. 'R' = profit in units of the stop distance.
